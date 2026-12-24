import logging
import platform
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
import numpy as np
import pandas as pd
import yaml
from PIL import Image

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
    raise NotImplementedError("Implement image loading and EXIF orientation fix.")


def resize_short_side(image: Image.Image, short_side: int) -> Image.Image:
    raise NotImplementedError("Implement aspect-ratio preserving resize by short side.")


def split_dataset(
    df: pd.DataFrame,
    split_ratio: dict,
    seed: int,
) -> dict[str, pd.DataFrame]:
    raise NotImplementedError("Implement stratified train/val/test split before augmentation.")


def convert_color_space(image: Image.Image, color_space: str = "RGB") -> np.ndarray:
    raise NotImplementedError("Implement color space conversion.")


def augment_train_image(
    image: np.ndarray,
    aug_config: dict,
    seed: int | None = None,
) -> np.ndarray:
    raise NotImplementedError("Implement train-only image augmentation.")


def normalize_image(
    image: np.ndarray,
    value_range: tuple[float, float] = (0.0, 1.0),
) -> np.ndarray:
    raise NotImplementedError("Implement pixel intensity normalization.")


def run_pipeline(config: dict, logger: logging.Logger | None = None) -> None:
    raise NotImplementedError("Implement the 5-stage preprocessing pipeline.")


def main() -> None:
    config = load_config()
    log_path = Path(config["outputs"]["logs_dir"]) / "pipeline_run.log"
    logger = setup_logger(log_path, name="pipeline")
    log_run_metadata(logger, config["project"]["seed"])
    run_pipeline(config, logger)


if __name__ == "__main__":
    main()
