from pathlib import Path
import numpy as np
import pandas as pd
import yaml
from PIL import Image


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


def run_pipeline(config: dict) -> None:
    raise NotImplementedError("Implement the 5-stage preprocessing pipeline.")


def main() -> None:
    config = load_config()
    run_pipeline(config)


if __name__ == "__main__":
    main()
