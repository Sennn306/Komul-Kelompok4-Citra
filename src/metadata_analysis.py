from pathlib import Path
import pandas as pd
import yaml
from PIL import Image


def load_config(config_path: str = "config/config.yaml") -> dict:
    with open(config_path, "r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def extract_image_metadata(image_path: Path, dpi: int = 300) -> dict:
    raise NotImplementedError("Implement image metadata extraction.")


def compute_compression_metrics(
    file_size_bytes: int,
    width: int,
    height: int,
    channels: int,
    bit_depth: int = 8,
) -> dict:
    raise NotImplementedError("Implement raw size, compression ratio, and bpp calculation.")


def compute_print_size_cm(width: int, height: int, dpi: int = 300) -> tuple[float, float]:
    raise NotImplementedError("Implement print size calculation in cm.")


def analyze_dataset(raw_dir: Path, output_csv: Path, dpi: int = 300) -> pd.DataFrame:
    raise NotImplementedError("Implement dataset metadata analysis.")


def main() -> None:
    config = load_config()
    raw_dir = Path(config["dataset"]["raw_dir"])
    meta_cfg = config["metadata"]
    analyze_dataset(
        raw_dir=raw_dir,
        output_csv=Path(meta_cfg["output_table"]),
        dpi=meta_cfg["print_dpi"],
    )


if __name__ == "__main__":
    main()
