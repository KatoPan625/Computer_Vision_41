"""Run the four inference-time E3 ablation modes on the frozen 27-image Evaluation set.

Run from the repository root:
    python TV1/run_e3_ablation.py

Uses the trained TV3 P checkpoint, the locked threshold in TV1/results/e3/selection_p.json,
TV2 dataset loader, and TV4 shared evaluator. No training or threshold tuning occurs.
"""
from __future__ import annotations

import csv
import hashlib
import importlib.metadata
import importlib.util
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TV2_ROOT = ROOT / "TV2"
TV3_ROOT = ROOT / "TV3"
DATA_ROOT = ROOT / "TV1" / "Du_lieu_thu_nghiem"
SELECTION_PATH = ROOT / "TV1" / "results" / "e3" / "selection_p.json"
OUTPUT_DIR = ROOT / "TV1" / "results" / "e3" / "evaluation"
EXPECTED_CHECKPOINT_SHA256 = "972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e"

# Keep Ultralytics caches local and prevent downloads/autoinstall during evaluation.
os.environ.setdefault("YOLO_CONFIG_DIR", str(TV3_ROOT / ".cache" / "ultralytics"))
os.environ.setdefault("MPLCONFIGDIR", str(TV3_ROOT / ".cache" / "matplotlib"))
os.environ.setdefault("YOLO_OFFLINE", "True")
os.environ.setdefault("YOLO_AUTOINSTALL", "False")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(TV2_ROOT))

MODES = {
    "full": {"enable_c_block": True, "enable_clahe": True, "enable_ca": True},
    "clahe_off": {"enable_c_block": True, "enable_clahe": False, "enable_ca": True},
    "ca_off": {"enable_c_block": True, "enable_clahe": True, "enable_ca": False},
    "both_off": {"enable_c_block": True, "enable_clahe": False, "enable_ca": False},
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def find_checkpoint() -> Path:
    matches = []
    for path in TV3_ROOT.rglob("best.pt"):
        try:
            if sha256_file(path) == EXPECTED_CHECKPOINT_SHA256:
                matches.append(path)
        except OSError:
            pass
    if len(matches) != 1:
        raise FileNotFoundError(
            f"Expected exactly one checkpoint with agreed SHA256 under {TV3_ROOT}; found {len(matches)}."
        )
    return matches[0]


def read_bgr(path: Path):
    import cv2
    import numpy as np

    raw = np.fromfile(str(path), dtype=np.uint8)
    image = cv2.imdecode(raw, cv2.IMREAD_COLOR)
    if image is None:
        raise RuntimeError(f"Cannot decode image: {path}")
    return image


def write_json_exclusive(path: Path, value) -> None:
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


def main() -> None:
    import torch
    from TV2.src.dataset import load_samples
    from TV3.src.proposed_method.detector import load_checkpoint
    from TV4.src.metrics import evaluate_detections

    if not DATA_ROOT.is_dir():
        raise FileNotFoundError(f"Dataset root not found: {DATA_ROOT}")
    if not SELECTION_PATH.is_file():
        raise FileNotFoundError(f"Locked calibration record not found: {SELECTION_PATH}")

    selection = json.loads(SELECTION_PATH.read_text(encoding="utf-8"))
    if selection.get("status") != "calibrated_and_locked":
        raise ValueError("Threshold selection is not marked calibrated_and_locked")
    threshold = float(selection.get("chosen_cutoff"))
    if abs(threshold - 0.30) > 1e-12:
        raise ValueError(f"Expected agreed locked threshold 0.30, found {threshold}")

    samples = load_samples(DATA_ROOT, split="Evaluation", classes=("D00", "D10", "D20"))
    if len(samples) != 27:
        raise ValueError(f"Expected 27 Evaluation images, found {len(samples)}")
    tier_counts = {}
    for sample in samples:
        tier_counts[sample.stratum] = tier_counts.get(sample.stratum, 0) + 1
    if sorted(tier_counts.values()) != [9, 9, 9]:
        raise ValueError(f"Expected 9 images per contrast tier, got {tier_counts}")

    checkpoint = find_checkpoint()
    checkpoint_sha = sha256_file(checkpoint)
    has_pycocotools = importlib.util.find_spec("pycocotools") is not None
    scoring = {
        "evaluator": "TV4.src.metrics.evaluate_detections",
        "ap_implementation": "pycocotools" if has_pycocotools else "TV4 NumPy fallback",
        "pycocotools_version": importlib.metadata.version("pycocotools") if has_pycocotools else None,
    }
    torch.set_num_threads(4)
    detector = load_checkpoint(checkpoint)
    cfg = detector.config
    if (cfg.imgsz, cfg.clip_limit, cfg.tile_grid_size, cfg.reduction) != (640, 2.0, (8, 8), 8):
        raise ValueError(f"Checkpoint architecture/preprocessing config differs from agreed P: {cfg}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    comparison_rows = []
    all_results = {}

    for mode_name, flags in MODES.items():
        detector.set_ablation(**flags)  # Explicitly reset every flag for every mode.
        predictions = []
        for index, sample in enumerate(samples, start=1):
            pred = detector.predict(read_bgr(sample.image_path))  # raw BGR only
            if not (len(pred["boxes"]) == len(pred["class_ids"]) == len(pred["scores"])):
                raise RuntimeError(f"Prediction arrays differ in length for {sample.image_id}/{mode_name}")
            predictions.append({"image_id": sample.image_id, **pred})
            print(f"[{mode_name} {index:02d}/27] {sample.image_id}: {len(pred['boxes'])} detections")

        metrics = evaluate_detections(
            samples, predictions,
            confidence_threshold=threshold,
            iou_threshold=0.5,
            max_dets=100,
        )
        overall = metrics["overall"]
        row = {
            "mode": mode_name,
            "clahe": flags["enable_clahe"],
            "coordinate_attention": flags["enable_ca"],
            "threshold": threshold,
            "images": overall["images"],
            "tp": overall["tp"],
            "fp": overall["fp"],
            "fn": overall["fn"],
            "precision": overall["precision"],
            "recall": overall["recall"],
            "f1": overall["f1"],
            "map50": overall["map50"],
            "map50_95": overall["map50_95"],
        }
        comparison_rows.append(row)
        all_results[mode_name] = {
            "flags": flags,
            "predictions": predictions,
            "metrics": metrics,
        }
        write_json_exclusive(OUTPUT_DIR / f"predictions_{mode_name}.json", predictions)
        write_json_exclusive(OUTPUT_DIR / f"metrics_{mode_name}.json", metrics)
        print(
            f"[{mode_name}] mAP50={overall['map50']}, mAP50-95={overall['map50_95']}, "
            f"P={overall['precision']:.6f}, R={overall['recall']:.6f}, F1={overall['f1']:.6f} "
            f"(TP={overall['tp']}, FP={overall['fp']}, FN={overall['fn']})"
        )

    comparison_path = OUTPUT_DIR / "e3_comparison.csv"
    with comparison_path.open("x", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(comparison_rows[0].keys()))
        writer.writeheader()
        writer.writerows(comparison_rows)

    manifest = {
        "experiment": "E3 inference-time ablation",
        "checkpoint": str(checkpoint.relative_to(ROOT)),
        "checkpoint_sha256": checkpoint_sha,
        "threshold": threshold,
        "threshold_source": str(SELECTION_PATH.relative_to(ROOT)),
        "split": "Evaluation",
        "image_count": len(samples),
        "tier_counts": tier_counts,
        "modes": MODES,
        "scoring": scoring,
        "metrics": comparison_rows,
        "note": "No retraining. Same trained P checkpoint, same 27 Evaluation images, same locked threshold for all modes.",
    }
    write_json_exclusive(OUTPUT_DIR / "e3_run_manifest.json", manifest)

    print("\nSUCCESS: E3 ablation completed on all 27 Evaluation images in all 4 modes.")
    print(f"Comparison CSV: {comparison_path}")
    print(f"Output folder: {OUTPUT_DIR}")
    print("Reminder: this is inference-time ablation; no component-specific retraining was performed.")


if __name__ == "__main__":
    main()
