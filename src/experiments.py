import io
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
from skimage.metrics import peak_signal_noise_ratio, structural_similarity
from tqdm import tqdm

try:
    from src import pipeline as pipeline_module
except ImportError:
    import pipeline as pipeline_module

TRACKED_LIBRARIES = (
    "Pillow",
    "scikit-image",
    "opencv-python",
    "numpy",
    "pandas",
    "matplotlib",
    "PyYAML",
)

INTERPOLATION_MAP = {
    "nearest": Image.Resampling.NEAREST,
    "bilinear": Image.Resampling.BILINEAR,
    "bicubic": Image.Resampling.BICUBIC,
    "lanczos": Image.Resampling.LANCZOS,
}


def setup_logger(log_path: Path, name: str = "experiments") -> logging.Logger:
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
    logger.info(
        "timestamp=%s | seed=%s | python=%s",
        env_info["timestamp"],
        env_info["seed"],
        env_info["python_version"],
    )
    lib_summary = ", ".join(
        f"{name}={ver}" for name, ver in env_info["libraries"].items()
    )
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


def _get_resampling(interpolation: str) -> Image.Resampling:
    return INTERPOLATION_MAP.get(interpolation.lower(), Image.Resampling.BILINEAR)


def _load_reference_image(image_path: Path, color_space: str = "RGB") -> np.ndarray:
    try:
        pil_img = pipeline_module.load_and_fix_exif(image_path)
    except NotImplementedError:
        with Image.open(image_path) as img:
            pil_img = ImageOps.exif_transpose(img).copy()
    return np.asarray(pil_img.convert(color_space), dtype=np.uint8)


def apply_resize(
    image: np.ndarray,
    short_side: int,
    interpolation: str = "bilinear",
) -> np.ndarray:
    pil_img = Image.fromarray(image)
    try:
        resized_pil = pipeline_module.resize_short_side(pil_img, short_side)
        return np.asarray(resized_pil, dtype=np.uint8)
    except NotImplementedError:
        width, height = pil_img.size
        scale = short_side / min(width, height)
        new_width = max(1, int(round(width * scale)))
        new_height = max(1, int(round(height * scale)))
        resized_pil = pil_img.resize(
            (new_width, new_height),
            resample=_get_resampling(interpolation),
        )
        return np.asarray(resized_pil, dtype=np.uint8)


def apply_jpeg_compression(image: np.ndarray, quality: int) -> tuple[np.ndarray, int]:
    buffer = io.BytesIO()
    Image.fromarray(image).save(buffer, format="JPEG", quality=int(quality))
    size_bytes = buffer.tell()
    buffer.seek(0)
    with Image.open(buffer) as decoded:
        decoded_array = np.asarray(decoded.convert("RGB"), dtype=np.uint8)
    return decoded_array, size_bytes


def apply_color_quantization(image: np.ndarray, levels: int) -> np.ndarray:
    if levels >= 256:
        return image.copy()
    if levels < 2:
        raise ValueError("Color quantization levels must be >= 2.")
    scaled = np.round(image.astype(np.float32) / 255.0 * (levels - 1))
    reconstructed = scaled * (255.0 / (levels - 1))
    return np.clip(np.round(reconstructed), 0, 255).astype(np.uint8)


def evaluate_metrics(
    reference: np.ndarray,
    processed: np.ndarray,
    align_reference: bool = True,
    interpolation: str = "bilinear",
) -> dict[str, float]:
    aligned = processed
    if align_reference and processed.shape[:2] != reference.shape[:2]:
        ref_height, ref_width = reference.shape[:2]
        aligned = np.asarray(
            Image.fromarray(processed).resize(
                (ref_width, ref_height),
                resample=_get_resampling(interpolation),
            ),
            dtype=np.uint8,
        )

    psnr_val = float(peak_signal_noise_ratio(reference, aligned, data_range=255))
    ssim_val = float(
        structural_similarity(
            reference,
            aligned,
            data_range=255,
            channel_axis=-1,
        )
    )
    return {"PSNR": psnr_val, "SSIM": ssim_val}


def _collect_image_paths(config: dict) -> list[Path]:
    raw_dir = Path(config["paths"]["raw_dir"])
    ids_csv = Path(config["paths"]["data_ids_csv"])
    df_ids = pd.read_csv(ids_csv)

    image_paths: list[Path] = []
    for row in df_ids.itertuples(index=False):
        img_path = raw_dir / str(row._2) / str(row.filename) if hasattr(row, "_2") else raw_dir / str(getattr(row, "class")) / str(row.filename)
        if not img_path.exists():
            raise FileNotFoundError(
                f"Image not found: {img_path}. Run 'python src/download_data.py' first."
            )
        image_paths.append(img_path)
    return image_paths


def _build_experiment_plan(config: dict) -> list[dict]:
    exp_cfg = config["experiments"]
    base = exp_cfg["baseline"]
    plan: list[dict] = []

    for short_side in exp_cfg["short_side_levels"]:
        plan.append(
            {
                "parameter": "short_side",
                "level": int(short_side),
                "short_side": int(short_side),
                "jpeg_quality": int(base["jpeg_quality"]),
                "color_levels": int(base["color_levels"]),
            }
        )

    for quality in exp_cfg["jpeg_quality_levels"]:
        plan.append(
            {
                "parameter": "jpeg_quality",
                "level": int(quality),
                "short_side": int(base["short_side"]),
                "jpeg_quality": int(quality),
                "color_levels": int(base["color_levels"]),
            }
        )

    for levels in exp_cfg["color_levels"]:
        plan.append(
            {
                "parameter": "color_levels",
                "level": int(levels),
                "short_side": int(base["short_side"]),
                "jpeg_quality": int(base["jpeg_quality"]),
                "color_levels": int(levels),
            }
        )

    return plan


def run_experiments(config: dict, logger: logging.Logger | None = None) -> pd.DataFrame:
    image_paths = _collect_image_paths(config)
    plan = _build_experiment_plan(config)
    pipe_cfg = config["pipeline"]
    exp_cfg = config["experiments"]

    interpolation = str(pipe_cfg.get("interpolation", "bilinear"))
    color_space = str(pipe_cfg.get("color_space", "RGB"))
    align_reference = bool(exp_cfg.get("reference_alignment", True))

    references = [_load_reference_image(p, color_space=color_space) for p in image_paths]
    rows: list[dict] = []

    for spec in plan:
        param = spec["parameter"]
        level = spec["level"]
        stage_name = f"experiment_{param}_{level}"

        sizes_bytes: list[int] = []
        times_sec: list[float] = []
        psnr_scores: list[float] = []
        ssim_scores: list[float] = []

        stage_start = time.perf_counter()
        for ref_img in tqdm(references, desc=stage_name, leave=False):
            img_start = time.perf_counter()
            resized = apply_resize(ref_img, spec["short_side"], interpolation=interpolation)
            quantized = apply_color_quantization(resized, spec["color_levels"])
            compressed, size_bytes = apply_jpeg_compression(quantized, spec["jpeg_quality"])
            img_elapsed = time.perf_counter() - img_start

            metrics = evaluate_metrics(
                ref_img,
                compressed,
                align_reference=align_reference,
                interpolation=interpolation,
            )
            sizes_bytes.append(size_bytes)
            times_sec.append(img_elapsed)
            psnr_scores.append(metrics["PSNR"])
            ssim_scores.append(metrics["SSIM"])

        stage_duration = time.perf_counter() - stage_start
        total_bytes = int(sum(sizes_bytes))

        if logger is not None:
            log_stage_metrics(
                logger=logger,
                stage=stage_name,
                input_count=len(references),
                output_count=len(sizes_bytes),
                data_size_bytes=total_bytes,
                duration_sec=stage_duration,
            )

        finite_psnr = [v for v in psnr_scores if np.isfinite(v)]
        rows.append(
            {
                "parameter": param,
                "level": level,
                "short_side": spec["short_side"],
                "jpeg_quality": spec["jpeg_quality"],
                "color_levels": spec["color_levels"],
                "num_images": len(references),
                "total_size_mb": round(total_bytes / (1024 * 1024), 4),
                "avg_size_kb": round(float(np.mean(sizes_bytes)) / 1024.0, 2),
                "total_time_sec": round(stage_duration, 4),
                "avg_time_ms": round(float(np.mean(times_sec)) * 1000.0, 2),
                "avg_psnr_db": round(float(np.mean(finite_psnr)), 2) if finite_psnr else float("inf"),
                "std_psnr_db": round(float(np.std(finite_psnr)), 2) if finite_psnr else 0.0,
                "avg_ssim": round(float(np.mean(ssim_scores)), 4),
                "std_ssim": round(float(np.std(ssim_scores)), 4),
            }
        )

    results_df = pd.DataFrame(rows)
    tables_dir = Path(config["paths"]["tables_dir"])
    tables_dir.mkdir(parents=True, exist_ok=True)
    output_csv = tables_dir / "experiment_results.csv"
    results_df.to_csv(output_csv, index=False)

    if logger is not None:
        logger.info("Saved experiment results to %s (%d rows).", output_csv, len(results_df))

    return results_df


def main() -> None:
    config = load_config()
    log_path = Path(config["paths"]["log_file"])
    logger = setup_logger(log_path, name="experiments")
    log_run_metadata(logger, int(config["project"]["seed"]))
    results_df = run_experiments(config, logger)
    print("\n=== Ringkasan Hasil Eksperimen 3x3 ===")
    print(results_df.to_string(index=False))


if __name__ == "__main__":
    main()