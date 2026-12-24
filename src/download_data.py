from collections import Counter
import csv
from pathlib import Path
import random
import shutil
import tempfile
import urllib.request
import zipfile

import yaml

try:
    from tqdm import tqdm
except ImportError:
    tqdm = None

DEFAULT_SOURCE_URL = (
    "https://github.com/garythung/trashnet/raw/master/data/dataset-resized.zip"
)
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
CSV_FIELDNAMES = ["id", "filename", "class", "source_url"]


def load_config(config_path: str = "config/config.yaml") -> dict:
    with open(config_path, "r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def is_subset_ready(
    raw_dir: Path,
    ids_file: Path,
    classes: list[str],
    images_per_class: int,
    min_images: int,
) -> bool:
    if not ids_file.is_file():
        return False

    expected_total = len(classes) * images_per_class
    if expected_total < min_images:
        return False

    with open(ids_file, "r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != CSV_FIELDNAMES:
            return False
        rows = list(reader)

    if len(rows) != expected_total:
        return False

    class_set = set(classes)
    counts: Counter[str] = Counter()
    for row in rows:
        cls = row.get("class", "")
        filename = row.get("filename", "")
        if cls not in class_set or not filename:
            return False
        img_path = raw_dir / cls / filename
        if not img_path.is_file() or img_path.stat().st_size == 0:
            return False
        counts[cls] += 1

    return set(counts.keys()) == class_set and all(
        counts[cls] == images_per_class for cls in classes
    )


def download_archive(source_url: str, dest_zip: Path) -> None:
    request = urllib.request.Request(
        source_url,
        headers={"User-Agent": "TubesKomulCitra4/1.0"},
    )
    chunk_size = 65536
    with urllib.request.urlopen(request) as response, open(dest_zip, "wb") as out_file:
        total_header = response.headers.get("Content-Length")
        total_bytes = int(total_header) if total_header and total_header.isdigit() else None
        progress = (
            tqdm(total=total_bytes, unit="B", unit_scale=True, desc="Downloading TrashNet")
            if tqdm is not None
            else None
        )
        try:
            while True:
                chunk = response.read(chunk_size)
                if not chunk:
                    break
                out_file.write(chunk)
                if progress is not None:
                    progress.update(len(chunk))
        finally:
            if progress is not None:
                progress.close()


def collect_zip_members_by_class(
    archive: zipfile.ZipFile,
    classes: list[str],
) -> dict[str, list[str]]:
    class_set = set(classes)
    members_by_class: dict[str, list[str]] = {cls: [] for cls in classes}
    for info in archive.infolist():
        if info.is_dir():
            continue
        member_path = Path(info.filename)
        if "__MACOSX" in member_path.parts:
            continue
        if member_path.name.startswith("."):
            continue
        if member_path.suffix.lower() not in IMAGE_EXTENSIONS:
            continue
        parent_name = member_path.parent.name
        if parent_name in class_set:
            members_by_class[parent_name].append(info.filename)

    for cls in classes:
        members_by_class[cls].sort()
    return members_by_class


def extract_reproducible_subset(
    zip_path: Path,
    raw_dir: Path,
    ids_file: Path,
    classes: list[str],
    images_per_class: int,
    min_images: int,
    seed: int,
    source_url: str,
) -> list[dict[str, str]]:
    expected_total = len(classes) * images_per_class
    if expected_total < min_images:
        raise ValueError(
            f"Target subset ({expected_total}) is smaller than min_images ({min_images})."
        )

    raw_dir.mkdir(parents=True, exist_ok=True)
    ids_file.parent.mkdir(parents=True, exist_ok=True)

    rng = random.Random(seed)
    records: list[dict[str, str]] = []
    idx = 1

    with zipfile.ZipFile(zip_path, "r") as archive:
        members_by_class = collect_zip_members_by_class(archive, classes)

        for cls in classes:
            candidates = members_by_class[cls]
            if len(candidates) < images_per_class:
                raise ValueError(
                    f"Class '{cls}' only has {len(candidates)} images; "
                    f"need {images_per_class}."
                )

            selected = sorted(rng.sample(candidates, images_per_class))
            selected_names = {Path(member).name for member in selected}

            class_dir = raw_dir / cls
            class_dir.mkdir(parents=True, exist_ok=True)
            for existing in class_dir.iterdir():
                if (
                    existing.is_file()
                    and existing.suffix.lower() in IMAGE_EXTENSIONS
                    and existing.name not in selected_names
                ):
                    existing.unlink()

            for member in selected:
                filename = Path(member).name
                dest_path = class_dir / filename
                with archive.open(member, "r") as src, open(dest_path, "wb") as dst:
                    shutil.copyfileobj(src, dst)

                records.append(
                    {
                        "id": f"trashnet_{idx:04d}",
                        "filename": filename,
                        "class": cls,
                        "source_url": f"{source_url}#{member}",
                    }
                )
                idx += 1

    with open(ids_file, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=CSV_FIELDNAMES,
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(records)

    return records


def main() -> None:
    config = load_config()
    project_cfg = config["project"]
    paths_cfg = config["paths"]

    seed = int(project_cfg["seed"])
    classes = list(project_cfg["classes"])
    min_images = int(project_cfg["min_images"])
    images_per_class = int(project_cfg["images_per_class"])
    raw_dir = Path(paths_cfg["raw_dir"])
    ids_file = Path(paths_cfg["data_ids_csv"])
    source_url = project_cfg.get("source_url", DEFAULT_SOURCE_URL)

    if is_subset_ready(raw_dir, ids_file, classes, images_per_class, min_images):
        total = len(classes) * images_per_class
        print(
            f"Dataset subset already ready ({total} images across {len(classes)} classes). "
            f"Skipping download."
        )
        return

    with tempfile.TemporaryDirectory() as tmp_dir:
        zip_path = Path(tmp_dir) / "dataset-resized.zip"
        print(f"Downloading TrashNet archive from {source_url} ...")
        download_archive(source_url, zip_path)
        records = extract_reproducible_subset(
            zip_path=zip_path,
            raw_dir=raw_dir,
            ids_file=ids_file,
            classes=classes,
            images_per_class=images_per_class,
            min_images=min_images,
            seed=seed,
            source_url=source_url,
        )

    print(
        f"Saved {len(records)} images ({images_per_class} per class across {len(classes)} classes) "
        f"to {raw_dir} and recorded index in {ids_file}."
    )


if __name__ == "__main__":
    main()
