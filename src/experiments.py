from pathlib import Path
import numpy as np
import pandas as pd
import yaml


def load_config(config_path: str = "config/config.yaml") -> dict:
    with open(config_path, "r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def apply_resize(image: np.ndarray, short_side: int) -> np.ndarray:
    raise NotImplementedError("Implement resize transform for experiments.")


def apply_jpeg_compression(image: np.ndarray, quality: int) -> tuple[np.ndarray, int]:
    raise NotImplementedError("Implement JPEG compression and return image with byte size.")


def apply_color_quantization(image: np.ndarray, levels: int) -> np.ndarray:
    raise NotImplementedError("Implement color quantization.")


def evaluate_metrics(reference: np.ndarray, processed: np.ndarray) -> dict[str, float]:
    raise NotImplementedError("Implement PSNR and SSIM evaluation.")


def run_experiments(config: dict) -> pd.DataFrame:
    raise NotImplementedError("Implement 3x3 parameter experiment runner.")


def main() -> None:
    config = load_config()
    run_experiments(config)


if __name__ == "__main__":
    main()
