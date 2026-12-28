import logging
import platform
import time
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from PIL import Image, ImageOps

TRACKED_LIBRARIES = (
    "Pillow",
    "scikit-image",
    "opencv-python",
    "numpy",
    "pandas",
    "matplotlib",
    "PyYAML",
)


def setup_logger(log_path: Path, name: str = "pipeline") -> logging.Logger:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        file_handler.setFormatter(formatter)
        stream_handler = logging.StreamHandler()
        stream_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
        logger.addHandler(stream_handler)
    return logger


def collect_environment_info(seed: int) -> dict:
    libraries = {}
    for pkg in TRACKED_LIBRARIES:
        try:
            libraries[pkg] = version(pkg)
        except PackageNotFoundError:
            libraries[pkg] = "not-installed"
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "seed": seed,
        "python_version": platform.python_version(),
        "libraries": libraries,
    }


def log_run_metadata(logger: logging.Logger, seed: int) -> None:
    env_info = collect_environment_info(seed)
    logger.info("timestamp=%s | seed=%s | python=%s", env_info["timestamp"], env_info["seed"], env_info["python_version"])
    lib_summary = ", ".join(f"{name}={ver}" for name, ver in env_info["libraries"].items())
    logger.info("libraries: %s", lib_summary)


def log_stage_metrics(
    logger: logging.Logger,
    stage: str,
    input_count: int,
    output_count: int,
    data_size_bytes: int,
    duration_sec: float,
) -> None:
    size_mb = data_size_bytes / (1024 * 1024)
    logger.info(
        "stage=%s | input=%d | output=%d | size_bytes=%d (%.2f MB) | duration=%.4fs",
        stage,
        input_count,
        output_count,
        data_size_bytes,
        size_mb,
        duration_sec,
    )


def load_config(config_path: str = "config/config.yaml") -> dict:
    with open(config_path, "r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def load_and_fix_exif(image_path: Path) -> Image.Image:
    return ImageOps.exif_transpose(Image.open(image_path))


def resize_short_side(
    image: Image.Image,
    short_side: int,
    resample: Image.Resampling = Image.Resampling.BILINEAR,
) -> Image.Image:
    width, height = image.size
    if width <= height:
        new_width, new_height = short_side, round(height * short_side / width)
    else:
        new_width, new_height = round(width * short_side / height), short_side
    return image.resize((new_width, new_height), resample)


def split_dataset(
    df: pd.DataFrame,
    split_ratio: dict,
    seed: int,
) -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    parts: dict[str, list[pd.DataFrame]] = {"train": [], "val": [], "test": []}
    for _, group in df.groupby("class", sort=False):
        idx = group.index.to_numpy()
        rng.shuffle(idx)
        n = len(idx)
        n_val = int(round(n * split_ratio["val_ratio"]))
        n_test = int(round(n * split_ratio["test_ratio"]))
        parts["val"].append(group.loc[idx[:n_val]])
        parts["test"].append(group.loc[idx[n_val:n_val + n_test]])
        parts["train"].append(group.loc[idx[n_val + n_test:]])
    return {name: pd.concat(chunks) for name, chunks in parts.items()}


def convert_color_space(image: Image.Image, color_space: str = "RGB") -> np.ndarray:
    return np.asarray(image.convert(color_space))


def augment_train_image(
    image: np.ndarray,
    aug_config: dict,
    rng: np.random.Generator,
) -> list[tuple[str, np.ndarray]]:
    variants: list[tuple[str, np.ndarray]] = []
    if aug_config.get("horizontal_flip", False):
        variants.append(("hflip", image[:, ::-1, :].copy()))
    degrees = aug_config.get("rotation_degrees", 0)
    if degrees:
        angle = float(rng.uniform(-degrees, degrees))
        rotated = Image.fromarray(image).rotate(
            angle, resample=Image.Resampling.BILINEAR, fillcolor=0
        )
        variants.append(("rot", np.asarray(rotated)))
    return variants


def normalize_image(
    image: np.ndarray,
    value_range: tuple[float, float] = (0.0, 1.0),
) -> np.ndarray:
    low, high = value_range
    # Normalisasi dihitung float32 (cepat), lalu disimpan float16 (hemat).
    return (low + (image.astype(np.float32) / 255.0) * (high - low)).astype(np.float16)


def run_pipeline(config: dict, logger: logging.Logger | None = None) -> None:
    logger = logger or logging.getLogger("pipeline")
    paths = config["paths"]
    pipe = config["pipeline"]
    seed = int(config["project"]["seed"])
    raw_dir = Path(paths["raw_dir"])
    processed_dir = Path(paths["processed_dir"])
    sample_dir = Path(paths["sample_processed_dir"])

    df = pd.read_csv(paths["data_ids_csv"])
    df["image_path"] = [raw_dir / cls / name for cls, name in zip(df["class"], df["filename"])]
    df["stem"] = df["filename"].map(lambda name: Path(name).stem)

    # Tahap 1: pembacaan citra & koreksi orientasi EXIF.
    start = time.perf_counter()
    df["img"] = df["image_path"].map(load_and_fix_exif)
    log_stage_metrics(
        logger, "1_exif", len(df), len(df),
        sum(im.width * im.height * len(im.getbands()) for im in df["img"]),
        time.perf_counter() - start,
    )

    # Tahap 2: resize sisi pendek dengan interpolasi dari config.
    start = time.perf_counter()
    short_side = int(pipe["resize_short_side"])
    resample = getattr(Image.Resampling, pipe["interpolation"].upper())
    df["img"] = df["img"].map(lambda im: resize_short_side(im, short_side, resample))
    log_stage_metrics(
        logger, "2_resize", len(df), len(df),
        sum(im.width * im.height * len(im.getbands()) for im in df["img"]),
        time.perf_counter() - start,
    )

    # Tahap 3: split train/val/test sebelum augmentasi (anti data leakage).
    start = time.perf_counter()
    sets = split_dataset(df, pipe["split"], seed)
    counts = {name: len(sub) for name, sub in sets.items()}
    assert sum(counts.values()) == len(df), "split tidak boleh menambah/menghapus data"
    assert pd.concat(list(sets.values())).index.is_unique, "split harus tanpa duplikasi antar set"
    log_stage_metrics(
        logger, "3_split", len(df), len(df),
        sum(im.width * im.height * len(im.getbands()) for im in df["img"]),
        time.perf_counter() - start,
    )
    logger.info("split_counts train=%d val=%d test=%d", counts["train"], counts["val"], counts["test"])

    # Tahap 4: transformasi ruang warna & augmentasi khusus data latih.
    start = time.perf_counter()
    color_space = pipe["color_space"]
    aug_cfg = pipe["train_only_augmentation"]
    rng = np.random.default_rng(seed)
    outputs: list[dict] = []
    input_count = sum(counts.values())
    for split_name, sub in sets.items():
        for _, row in sub.iterrows():
            arr = convert_color_space(row["img"], color_space)
            outputs.append({"set": split_name, "class": row["class"], "stem": row["stem"], "suffix": "", "arr": arr})
            if split_name == "train" and aug_cfg.get("enabled", False):
                for suffix, aug in augment_train_image(arr, aug_cfg, rng):
                    outputs.append({"set": "train", "class": row["class"], "stem": row["stem"], "suffix": f"_aug_{suffix}", "arr": aug})
    log_stage_metrics(
        logger, "4_color_augment", input_count, len(outputs),
        sum(o["arr"].nbytes for o in outputs),
        time.perf_counter() - start,
    )

    # Tahap 5: normalisasi nilai piksel.
    start = time.perf_counter()
    if pipe["normalization"]["method"] != "minmax_0_1":
        raise ValueError("normalization method tidak didukung")
    value_range = (0.0, 1.0)
    for out in outputs:
        out["arr"] = normalize_image(out["arr"], value_range)
    log_stage_metrics(
        logger, "5_normalize", len(outputs), len(outputs),
        sum(o["arr"].nbytes for o in outputs),
        time.perf_counter() - start,
    )

    # Simpan hasil terproses dan sampel visual.
    for out in outputs:
        dest_dir = processed_dir / out["set"] / out["class"]
        dest_dir.mkdir(parents=True, exist_ok=True)
        np.save(dest_dir / f"{out['stem']}{out['suffix']}.npy", out["arr"])

    sample_dir.mkdir(parents=True, exist_ok=True)
    for cls, group in sets["train"].groupby("class", sort=False):
        row = group.iloc[0]
        stem = row["stem"]
        exif = load_and_fix_exif(row["image_path"])
        resized = resize_short_side(exif, short_side, resample)
        arr = convert_color_space(resized, color_space)
        exif.save(sample_dir / f"{cls}_{stem}_01_exif.png")
        resized.save(sample_dir / f"{cls}_{stem}_02_resize.png")
        augs = augment_train_image(arr, aug_cfg, rng)
        if augs:
            Image.fromarray(augs[0][1]).save(sample_dir / f"{cls}_{stem}_03_aug.png")
        norm_viz = (normalize_image(arr, value_range) * 255).astype(np.uint8)
        Image.fromarray(norm_viz).save(sample_dir / f"{cls}_{stem}_04_norm.png")


def main() -> None:
    config = load_config()
    log_path = Path(config["paths"]["log_file"])
    logger = setup_logger(log_path, name="pipeline")
    log_run_metadata(logger, config["project"]["seed"])
    run_pipeline(config, logger)


if __name__ == "__main__":
    main()
