from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from io import BytesIO
import logging
from pathlib import Path
import platform
import time

import numpy as np
import pandas as pd
from PIL import Image
from skimage.metrics import peak_signal_noise_ratio, structural_similarity
import yaml

TRACKED_LIBRARIES = (
    "Pillow",
    "scikit-image",
    "opencv-python",
    "numpy",
    "pandas",
    "matplotlib",
    "PyYAML",
)
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
COLUMN_ORDER = [
    "filename",
    "class",
    "format",
    "width_px",
    "height_px",
    "mode",
    "channels",
    "bit_depth",
    "file_size_bytes",
    "raw_size_bytes",
    "compression_ratio",
    "bpp",
    "print_width_cm",
    "print_height_cm",
    "print_dpi",
]
FORMAT_COMPARISON_COLUMNS = [
    "filename",
    "class",
    "format",
    "width_px",
    "height_px",
    "file_size_bytes",
    "raw_size_bytes",
    "compression_ratio",
    "bpp",
    "print_width_cm",
    "print_height_cm",
    "print_dpi",
    "encode_time_ms",
    "psnr_db",
    "ssim",
]
BIT_DEPTH_BY_MODE = {
    "1": 1,
    "L": 8,
    "P": 8,
    "RGB": 8,
    "RGBA": 8,
    "LA": 8,
    "CMYK": 8,
    "YCbCr": 8,
    "I": 32,
    "F": 32,
}


def load_config(config_path: str = "config/config.yaml") -> dict:
    with open(config_path, "r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def setup_logger(log_path: Path, name: str = "metadata_analysis") -> logging.Logger:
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
    lib_summary = ", ".join(f"{name}={ver}" for name, ver in env_info["libraries"].items())
    logger.info("libraries: %s", lib_summary)


def compute_compression_metrics(
    file_size_bytes: int,
    width: int,
    height: int,
    channels: int,
    bit_depth: int = 8,
) -> dict:
    raw_size_bytes = width * height * channels * (bit_depth / 8)
    return {
        "raw_size_bytes": int(raw_size_bytes),
        "compression_ratio": raw_size_bytes / file_size_bytes,
        "bpp": (file_size_bytes * 8) / (width * height),
    }


def compute_print_size_cm(width: int, height: int, dpi: int = 300) -> tuple[float, float]:
    inch_to_cm = 2.54
    return (width / dpi) * inch_to_cm, (height / dpi) * inch_to_cm


def iter_image_paths(raw_dir: Path) -> list[Path]:
    return sorted(
        path
        for class_dir in sorted(raw_dir.iterdir())
        if class_dir.is_dir()
        for path in sorted(class_dir.iterdir())
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
    )


def extract_image_metadata(image_path: Path, dpi: int = 300) -> dict:
    with Image.open(image_path) as image:
        width, height = image.size
        mode = image.mode
        fmt = image.format
    channels = Image.getmodebands(mode)
    bit_depth = BIT_DEPTH_BY_MODE.get(mode, 8)
    file_size_bytes = image_path.stat().st_size
    print_width_cm, print_height_cm = compute_print_size_cm(width, height, dpi)
    metrics = compute_compression_metrics(
        file_size_bytes, width, height, channels, bit_depth
    )
    return {
        "filename": image_path.name,
        "class": image_path.parent.name,
        "format": fmt,
        "width_px": width,
        "height_px": height,
        "mode": mode,
        "channels": channels,
        "bit_depth": bit_depth,
        "file_size_bytes": file_size_bytes,
        "print_width_cm": print_width_cm,
        "print_height_cm": print_height_cm,
        "print_dpi": dpi,
        **metrics,
    }


def analyze_dataset(raw_dir: Path, output_csv: Path, dpi: int = 300) -> pd.DataFrame:
    rows = [
        extract_image_metadata(path, dpi=dpi)
        for path in iter_image_paths(raw_dir)
    ]
    df = pd.DataFrame(rows, columns=COLUMN_ORDER)
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_csv, index=False)
    return df


def _compute_psnr(reference: np.ndarray, decoded: np.ndarray) -> float:
    with np.errstate(divide="ignore"):
        return peak_signal_noise_ratio(reference, decoded, data_range=255)


def encode_format_variants(
    image: Image.Image,
    formats: list[str],
    jpeg_quality: int,
    temp_dir: Path,
    dpi: int,
) -> list[dict]:
    rgb_image = image.convert("RGB")
    reference = np.asarray(rgb_image)
    height, width, channels = reference.shape
    bit_depth = reference.dtype.itemsize * 8
    temp_dir.mkdir(parents=True, exist_ok=True)
    variants = []
    for fmt in formats:
        start = time.perf_counter()
        buffer = BytesIO()
        save_kwargs = {"format": fmt}
        if fmt.upper() == "JPEG":
            save_kwargs["quality"] = jpeg_quality
        rgb_image.save(buffer, **save_kwargs)
        encoded = buffer.getvalue()
        duration_ms = (time.perf_counter() - start) * 1000
        (temp_dir / f"format_check.{fmt.lower()}").write_bytes(encoded)
        with Image.open(BytesIO(encoded)) as decoded_image:
            decoded = np.asarray(decoded_image.convert("RGB"))
        metrics = compute_compression_metrics(
            len(encoded), width, height, channels, bit_depth
        )
        print_width_cm, print_height_cm = compute_print_size_cm(width, height, dpi)
        variants.append(
            {
                "format": fmt.upper(),
                "width_px": width,
                "height_px": height,
                "file_size_bytes": len(encoded),
                "print_width_cm": print_width_cm,
                "print_height_cm": print_height_cm,
                "print_dpi": dpi,
                "encode_time_ms": duration_ms,
                "psnr_db": _compute_psnr(reference, decoded),
                "ssim": structural_similarity(
                    reference, decoded, channel_axis=2, data_range=255
                ),
                **metrics,
            }
        )
    return variants


def analyze_format_comparison(
    raw_dir: Path,
    output_csv: Path,
    dpi: int,
    formats: list[str],
    jpeg_quality: int,
    temp_dir: Path,
) -> pd.DataFrame:
    rows = []
    for path in iter_image_paths(raw_dir):
        with Image.open(path) as image:
            variants = encode_format_variants(
                image, formats, jpeg_quality, temp_dir, dpi
            )
        for variant in variants:
            rows.append({"filename": path.name, "class": path.parent.name, **variant})
    df = pd.DataFrame(rows, columns=FORMAT_COMPARISON_COLUMNS)
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_csv, index=False)
    return df


def main() -> None:
    config = load_config()
    paths_cfg = config["paths"]
    logger = setup_logger(Path(paths_cfg["log_file"]), name="metadata_analysis")
    log_run_metadata(logger, int(config["project"]["seed"]))
    raw_dir = Path(paths_cfg["raw_dir"])
    tables_dir = Path(paths_cfg["tables_dir"])
    temp_dir = tables_dir.parent / "temp"
    dpi = int(config["format_comparison"]["print_dpi"])
    formats = list(config["format_comparison"]["formats"])
    jpeg_quality = int(config["experiments"]["baseline"]["jpeg_quality"])
    logger.info(
        "config: formats=%s | jpeg_quality=%d | print_dpi=%d",
        formats,
        jpeg_quality,
        dpi,
    )

    start = time.perf_counter()
    df = analyze_dataset(
        raw_dir=raw_dir,
        output_csv=tables_dir / "metadata_summary.csv",
        dpi=dpi,
    )
    duration = time.perf_counter() - start
    total_size_bytes = int(df["file_size_bytes"].sum())
    logger.info(
        "stage=%s | input=%d | output=%d | size_bytes=%d (%.2f MB) | duration=%.4fs",
        "metadata_analysis",
        len(df),
        len(df),
        total_size_bytes,
        total_size_bytes / (1024 * 1024),
        duration,
    )

    start = time.perf_counter()
    comparison = analyze_format_comparison(
        raw_dir=raw_dir,
        output_csv=tables_dir / "format_comparison.csv",
        dpi=dpi,
        formats=formats,
        jpeg_quality=jpeg_quality,
        temp_dir=temp_dir,
    )
    duration = time.perf_counter() - start
    total_size_bytes = int(comparison["file_size_bytes"].sum())
    logger.info(
        "stage=%s | input=%d | output=%d | size_bytes=%d (%.2f MB) | duration=%.4fs",
        "format_comparison",
        len(iter_image_paths(raw_dir)),
        len(comparison),
        total_size_bytes,
        total_size_bytes / (1024 * 1024),
        duration,
    )


if __name__ == "__main__":
    main()
