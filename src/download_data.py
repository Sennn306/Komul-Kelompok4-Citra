from pathlib import Path
import yaml


def load_config(config_path: str = "config/config.yaml") -> dict:
    with open(config_path, "r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def download_trashnet(raw_dir: Path) -> None:
    raise NotImplementedError("Implement TrashNet download logic.")


def select_subset(
    raw_dir: Path,
    ids_file: Path,
    min_images: int,
    min_classes: int,
    seed: int,
) -> None:
    raise NotImplementedError("Implement subset selection and CSV export.")


def main() -> None:
    config = load_config()
    dataset_cfg = config["dataset"]
    raw_dir = Path(dataset_cfg["raw_dir"])
    ids_file = Path(dataset_cfg["ids_file"])

    download_trashnet(raw_dir)
    select_subset(
        raw_dir=raw_dir,
        ids_file=ids_file,
        min_images=dataset_cfg["min_images"],
        min_classes=dataset_cfg["min_classes"],
        seed=config["project"]["seed"],
    )


if __name__ == "__main__":
    main()
