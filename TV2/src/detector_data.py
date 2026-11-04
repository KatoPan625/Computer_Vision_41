"""Derived detector data from Development only; source images/XML are immutable."""

from collections import Counter
from hashlib import sha256
import json
from math import isfinite
from numbers import Real
from pathlib import Path
import random

import cv2
import numpy as np

from src.image_io import read_image, write_image
from src.dataset import Sample, load_samples


CLASSES = ("D00", "D10", "D20")


def to_yolo_labels(sample: Sample) -> str:
    """Convert validated half-open pixel boxes to zero-indexed normalized xywh."""
    if (sample.width <= 0 or sample.height <= 0
            or len(sample.boxes) != len(sample.labels)):
        raise ValueError("Invalid sample dimensions or box/label alignment")
    rows = []
    for box, label in zip(sample.boxes, sample.labels):
        if label not in CLASSES or len(box) != 4:
            raise ValueError("Expected a target class and four box coordinates")
        if any(isinstance(value, bool) or not isinstance(value, Real) or not isfinite(value)
               for value in box):
            raise ValueError("Box coordinates must be finite numbers")
        x1, y1, x2, y2 = box
        if not (0 <= x1 < x2 <= sample.width and 0 <= y1 < y2 <= sample.height):
            raise ValueError("Box must lie inside the original image")
        values = ((x1 + x2) / (2 * sample.width), (y1 + y2) / (2 * sample.height),
                  (x2 - x1) / sample.width, (y2 - y1) / sample.height)
        rows.append(f"{CLASSES.index(label)} " + " ".join(f"{value:.12g}" for value in values))
    return "\n".join(rows) + ("\n" if rows else "")


def apply_clahe(image_bgr: np.ndarray, clip_limit: float = 2.0,
                tile_grid_size: int = 8) -> np.ndarray:
    """Apply CLAHE to LAB lightness, preserving original spatial coordinates."""
    if (not isinstance(image_bgr, np.ndarray) or image_bgr.dtype != np.uint8
            or image_bgr.ndim != 3 or image_bgr.shape[2] != 3 or not image_bgr.size):
        raise ValueError("Expected a nonempty uint8 BGR image")
    if (isinstance(clip_limit, bool) or not isinstance(clip_limit, Real)
            or not isfinite(clip_limit) or clip_limit <= 0):
        raise ValueError("clip_limit must be finite and positive")
    if (isinstance(tile_grid_size, bool) or not isinstance(tile_grid_size, int)
            or tile_grid_size < 1):
        raise ValueError("tile_grid_size must be a positive integer")
    lab = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2LAB)
    clahe = cv2.createCLAHE(clipLimit=float(clip_limit), tileGridSize=(tile_grid_size, tile_grid_size))
    lab[:, :, 0] = clahe.apply(lab[:, :, 0])
    return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)


def create_inner_split(samples: list[Sample], seed: int = 42,
                       val_per_tier: int = 6) -> dict:
    """Find a deterministic label-only split, never using detector scores.

    Validation contains the requested number per tier and an image without target
    GT in each tier where one exists. Classes present in at least two images must
    occur in both partitions. Unsatisfied constraints fail rather than hide a class.
    """
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an integer")
    if isinstance(val_per_tier, bool) or not isinstance(val_per_tier, int) or val_per_tier < 1:
        raise ValueError("val_per_tier must be a positive integer")
    samples = sorted(samples, key=lambda sample: (sample.stratum, sample.image_id))
    if not samples or len({sample.image_id for sample in samples}) != len(samples):
        raise ValueError("Samples must be nonempty with unique IDs")
    groups = {}
    for sample in samples:
        to_yolo_labels(sample)
        groups.setdefault(sample.stratum, []).append(sample)
    if any(len(group) <= val_per_tier for group in groups.values()):
        raise ValueError("Each tier needs at least one training image after validation selection")
    frequencies = Counter(label for sample in samples for label in set(sample.labels))
    required = {label for label, count in frequencies.items() if count >= 2}
    rng = random.Random(seed)
    # Bounded search enforces labels/strata only; it never selects for model performance.
    for _ in range(10000):
        train, validation = [], []
        for group in groups.values():
            shuffled = group.copy()
            rng.shuffle(shuffled)
            validation.extend(shuffled[:val_per_tier])
            train.extend(shuffled[val_per_tier:])
        val_labels = {label for sample in validation for label in sample.labels}
        train_labels = {label for sample in train for label in sample.labels}
        if not required <= val_labels or not required <= train_labels:
            continue
        if any(any(not sample.boxes for sample in group)
               and not any(sample.stratum == tier and not sample.boxes for sample in validation)
               for tier, group in groups.items()):
            continue
        return {"train_ids": sorted(sample.image_id for sample in train),
                "val_ids": sorted(sample.image_id for sample in validation)}
    raise ValueError("Cannot satisfy label/negative/stratum split constraints within 10000 seeded trials")


def _write_json(path: Path, value) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def prepare_development(data_root: Path, output: Path, seed: int = 42,
                        val_per_tier: int = 6, clahe_config: dict | None = None) -> dict:
    """Export paired raw/CLAHE images and labels without discovering another split."""
    data_root, output = Path(data_root).resolve(), Path(output).resolve()
    if output == data_root or output.is_relative_to(data_root):
        raise ValueError("Output must be outside the source dataset")
    if output.exists():
        raise FileExistsError(f"Output already exists: {output}")
    if clahe_config is not None and (not isinstance(clahe_config, dict)
                                    or clahe_config.keys() - {"clip_limit", "tile_grid_size"}):
        raise ValueError("Unknown CLAHE configuration")
    clahe = {"clip_limit": 2.0, "tile_grid_size": 8} | (clahe_config or {})
    apply_clahe(np.zeros((2, 2, 3), dtype=np.uint8), **clahe)
    samples = load_samples(data_root, "Development", CLASSES)
    split_ids = create_inner_split(samples, seed, val_per_tier)
    val_ids = set(split_ids["val_ids"])
    source_paths = [path for sample in samples for path in (sample.image_path, sample.annotation_path)]

    def hashes():
        return {path.relative_to(data_root).as_posix(): sha256(path.read_bytes()).hexdigest()
                for path in source_paths}

    before = hashes()
    output.mkdir(parents=True)
    for variant in ("raw", "clahe"):
        for kind in ("images", "labels"):
            for partition in ("train", "val"):
                (output / variant / kind / partition).mkdir(parents=True)
    records = []
    for sample in samples:
        image = read_image(sample.image_path)
        if image.shape[:2] != (sample.height, sample.width):
            raise ValueError(f"Decoded size differs from XML: {sample.image_path}")
        partition = "val" if sample.image_id in val_ids else "train"
        labels = to_yolo_labels(sample)
        for variant, derived in (("raw", image), ("clahe", apply_clahe(image, **clahe))):
            write_image(output / variant / "images" / partition / (sample.image_id + ".png"), derived)
            (output / variant / "labels" / partition / (sample.image_id + ".txt")).write_text(labels, encoding="utf-8")
        records.append({"image_id": sample.image_id, "stratum": sample.stratum,
                        "image_path": str(sample.image_path), "annotation_path": str(sample.annotation_path),
                        "width": sample.width, "height": sample.height,
                        "boxes": sample.boxes, "class_ids": [CLASSES.index(label) for label in sample.labels],
                        "partition": partition,
                        "image_sha256": before[sample.image_path.relative_to(data_root).as_posix()],
                        "annotation_sha256": before[sample.annotation_path.relative_to(data_root).as_posix()]})
    dataset_paths = {}
    for variant in ("raw", "clahe"):
        path = output / variant / "data.yaml"
        path.write_text(f"path: {json.dumps((output / variant).as_posix())}\n"
                        "train: images/train\nval: images/val\n"
                        f"names: {json.dumps(list(CLASSES))}\n", encoding="utf-8")
        dataset_paths[variant] = str(path)
    after = hashes()
    manifest = {"split": "Development", "classes": list(CLASSES),
                "coordinate_assumption": "VOC 1-based inclusive to zero-based half-open",
                "samples": records, "split_ids": split_ids, "dataset_paths": dataset_paths,
                "clahe": clahe, "source_hashes_before": before, "source_hashes_after": after,
                "source_unchanged": before == after}
    _write_json(output / "manifest.json", manifest)
    _write_json(output / "split.json", {**split_ids, "seed": seed, "val_per_tier": val_per_tier,
                                       "selection": "label-only seeded stratified search; classes in both partitions when >=2 images; negative validation per available tier"})
    if before != after:
        raise ValueError("Development source changed during export; investigate partial output")
    return manifest
