from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd
import yaml


def load_config(config_path: str = "config/config.yaml") -> dict:
    with open(config_path, "r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def plot_tradeoff_curves(results_csv: Path, output_dir: Path) -> None:
    raise NotImplementedError("Implement storage vs quality trade-off plots.")


def visualize_artifacts(sample_paths: dict[str, Path], output_dir: Path) -> None:
    raise NotImplementedError("Implement blocking, banding, and moire artifact visualizations.")


def main() -> None:
    config = load_config()
    tables_dir = Path(config["outputs"]["tables_dir"])
    figures_dir = Path(config["outputs"]["figures_dir"])
    plot_tradeoff_curves(tables_dir / "experiment_results.csv", figures_dir)


if __name__ == "__main__":
    main()
