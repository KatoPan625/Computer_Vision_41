"""Run trained Model P (all components ON) on the frozen 18-image inner-validation split.

Run from the repository root:
  python TV1/run_p_inner_validation.py

Writes TV1/results/e3/predictions_p_val.json for TV4 calibration.
The script reads only Development images listed in TV2's split.json.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TV2_ROOT = ROOT / "TV2"
TV3_ROOT = ROOT / "TV3"
DATA_ROOT = ROOT / "TV1" / "Du_lieu_thu_nghiem"
SPLIT_PATH = TV2_ROOT / "reports" / "tv2_development" / "split.json"
OUTPUT_DIR = ROOT / "TV1" / "results" / "e3"
PREDICTIONS_PATH = OUTPUT_DIR / "predictions_p_val.json"
EXPECTED_CHECKPOINT_SHA256 = "972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e"

# Configure Ultralytics before importing the model package; keep all caches local.
os.environ.setdefault("YOLO_CONFIG_DIR", str(TV3_ROOT / ".cache" / "ultralytics"))
os.environ.setdefault("MPLCONFIGDIR", str(TV3_ROOT / ".cache" / "matplotlib"))
os.environ.setdefault("YOLO_OFFLINE", "True")
os.environ.setdefault("YOLO_AUTOINSTALL", "False")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(TV2_ROOT))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def find_checkpoint() -> Path:
    candidates = []
    for path in TV3_ROOT.rglob("best.pt"):
        try:
            if sha256_file(path) == EXPECTED_CHECKPOINT_SHA256:
                candidates.append(path)
        except OSError:
            continue
    if len(candidates) != 1:
        raise FileNotFoundError(
            "Expected exactly one Khôi best.pt with the agreed SHA256; "
            f"found {len(candidates)} under {TV3_ROOT}. Do not substitute yolov8s pretrained weights."
        )
    return candidates[0]


def read_bgr(path: Path):
    import cv2
    import numpy as np

    raw = np.fromfile(str(path), dtype=np.uint8)
    image = cv2.imdecode(raw, cv2.IMREAD_COLOR)
    if image is None:
        raise RuntimeError(f"Cannot decode image: {path}")
    return image


def main() -> None:
    import torch
    from TV2.src.dataset import load_samples
    from TV3.src.proposed_method.detector import load_checkpoint

    if not SPLIT_PATH.is_file():
        raise FileNotFoundError(f"Missing split file: {SPLIT_PATH}")
    if not DATA_ROOT.is_dir():
        raise FileNotFoundError(f"Missing dataset root: {DATA_ROOT}")
    if PREDICTIONS_PATH.exists():
        raise FileExistsError(
            f"Refusing to overwrite existing predictions: {PREDICTIONS_PATH}. "
            "Move/rename the previous run first if a rerun is intentional."
        )

    split_data = json.loads(SPLIT_PATH.read_text(encoding="utf-8"))
    val_ids = split_data.get("val_ids", [])
    if len(val_ids) != 18 or len(set(val_ids)) != 18:
        raise ValueError(f"Expected 18 unique inner-validation IDs, got {len(val_ids)}")

    all_samples = load_samples(DATA_ROOT, split="Development", classes=("D00", "D10", "D20"))
    sample_by_id = {sample.image_id: sample for sample in all_samples}
    missing = [image_id for image_id in val_ids if image_id not in sample_by_id]
    if missing:
        raise FileNotFoundError(f"Validation images/XML missing from Development: {missing}")
    samples = [sample_by_id[image_id] for image_id in val_ids]

    # Confirm six samples in each contrast stratum before inference.
    tier_counts = {}
    for sample in samples:
        tier_counts[sample.stratum] = tier_counts.get(sample.stratum, 0) + 1
    if sorted(tier_counts.values()) != [6, 6, 6]:
        raise ValueError(f"Expected 6 validation images per contrast tier, got {tier_counts}")

    checkpoint = find_checkpoint()
    checkpoint_sha = sha256_file(checkpoint)
    torch.set_num_threads(4)
    detector = load_checkpoint(checkpoint)
    # Explicitly set all flags on every run; never inherit a previous ablation mode.
    detector.set_ablation(enable_c_block=True, enable_clahe=True, enable_ca=True)
    cfg = detector.config
    if not (cfg.enable_c_block and cfg.enable_clahe and cfg.enable_ca):
        raise RuntimeError(f"Full-P configuration is not all-ON: {cfg}")
    if (cfg.imgsz, cfg.clip_limit, cfg.tile_grid_size, cfg.reduction) != (640, 2.0, (8, 8), 8):
        raise RuntimeError(f"Checkpoint P config differs from the agreed candidate: {cfg}")

    predictions = []
    for index, sample in enumerate(samples, start=1):
        image = read_bgr(sample.image_path)  # raw BGR; do NOT feed precomputed CLAHE images
        pred = detector.predict(image)
        if not (len(pred["boxes"]) == len(pred["class_ids"]) == len(pred["scores"])):
            raise RuntimeError(f"Prediction arrays have inconsistent lengths for {sample.image_id}")
        predictions.append({"image_id": sample.image_id, **pred})
        print(f"[{index:02d}/18] {sample.image_id}: {len(pred['boxes'])} detections")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    # JSON is deliberately a top-level list, matching TV4/calibrate_p.py's input schema.
    with PREDICTIONS_PATH.open("x", encoding="utf-8") as stream:
        json.dump(predictions, stream, ensure_ascii=False, allow_nan=False)
        stream.write("\n")

    run_record = {
        "model_id": "P",
        "mode": "full",
        "enable_c_block": True,
        "enable_clahe": True,
        "enable_ca": True,
        "checkpoint": str(checkpoint.relative_to(ROOT)),
        "checkpoint_sha256": checkpoint_sha,
        "config": {
            "imgsz": cfg.imgsz,
            "clip_limit": cfg.clip_limit,
            "tile_grid_size": list(cfg.tile_grid_size),
            "reduction": cfg.reduction,
        },
        "split": "Development inner-validation",
        "split_seed": split_data.get("seed"),
        "image_count": len(predictions),
        "validation_ids": val_ids,
        "tier_counts": tier_counts,
        "prediction_file": str(PREDICTIONS_PATH.relative_to(ROOT)),
        "prediction_sha256": sha256_file(PREDICTIONS_PATH),
        "torch_version": torch.__version__,
        "torch_threads": torch.get_num_threads(),
        "note": "Inference-time Full P; raw BGR inputs; CLAHE and Coordinate Attention ON.",
    }
    record_path = OUTPUT_DIR / "predictions_p_val_run.json"
    with record_path.open("x", encoding="utf-8") as stream:
        json.dump(run_record, stream, ensure_ascii=False, indent=2)
        stream.write("\n")

    print("\nSUCCESS: Full-P inner-validation predictions saved.")
    print(f"Predictions: {PREDICTIONS_PATH}")
    print(f"Run record:  {record_path}")
    print(f"Checkpoint SHA256: {checkpoint_sha}")
    print("Next: calibrate this file on the same 18 IDs using the patched TV4 calibrator.")


if __name__ == "__main__":
    main()
