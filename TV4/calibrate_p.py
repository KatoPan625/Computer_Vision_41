"""Tool to officially calibrate and lock the confidence cutoff for Model P.

Usage:
    python -m TV4.calibrate_p --predictions <path_to_p_predictions.json> --output results/p_calibration

Evaluates candidate thresholds on the 18 inner-validation Development images,
picks the threshold achieving maximum micro-F1 (tie-break on higher confidence),
and outputs:
- thresholds.csv (full diagnostic table)
- selection_p.json (official decision record)
"""

import argparse
import csv
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


from TV4.src.metrics import evaluate_detections
from TV4.src.runner import load_dataset_samples


# 12 candidate thresholds identical to TV2 baseline calibration
CANDIDATE_THRESHOLDS = (0.005, 0.01, 0.025, 0.05, 0.075, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50)


def calibrate_and_lock_p(
    predictions_path: str | Path,
    output_dir: str | Path,
    data_root: str | Path = "Du_lieu_thu_nghiem",
    split_json_path: str | Path = "TV2/reports/tv2_development/split.json",
) -> dict:
    pred_path = Path(predictions_path).resolve()
    if not pred_path.is_file():
        raise FileNotFoundError(f"Predictions file not found: {pred_path}")

    out_dir = Path(output_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Read predictions
    with open(pred_path, encoding="utf-8") as f:
        predictions = json.load(f)

    pred_sha = sha256(pred_path.read_bytes()).hexdigest()

    # 2. Read 18 inner-validation IDs
    split_path = Path(split_json_path).resolve()
    with open(split_path, encoding="utf-8") as f:
        split_data = json.load(f)
    val_ids = set(split_data.get("val_ids", []))
    if len(val_ids) != 18:
        raise ValueError(f"Expected exactly 18 validation IDs, got {len(val_ids)}")

    # 3. Load samples and filter to validation
    all_samples = load_dataset_samples(data_root, split="Development")
    val_samples = [s for s in all_samples if (s.get("image_id") if isinstance(s, dict) else getattr(s, "image_id", None)) in val_ids]
    if len(val_samples) != 18:
        raise ValueError(f"Found {len(val_samples)} validation samples on disk, expected 18")

    held_out_preds = [p for p in predictions if p["image_id"] in val_ids]
    if len(held_out_preds) != 18:
        raise ValueError(f"Predictions contain {len(held_out_preds)} validation records, expected 18")

    # 4. Sweep thresholds
    trials = []
    for thresh in CANDIDATE_THRESHOLDS:
        res = evaluate_detections(val_samples, held_out_preds, confidence_threshold=thresh, iou_threshold=0.5)
        overall = res["overall"]
        trials.append({
            "model_id": "P",
            "confidence_threshold": thresh,
            "images": overall["images"],
            "gt_count": overall["gt_count"],
            "pred_count": overall["pred_count"],
            "tp": overall["tp"],
            "fp": overall["fp"],
            "fn": overall["fn"],
            "precision": overall["precision"],
            "recall": overall["recall"],
            "f1": overall["f1"],
            "fp_on_negative_images": overall["fp_on_negative_images"],
            "map50": overall["map50"],
            "map50_95": overall["map50_95"],
        })

    # 5. Selection rule: Max micro-F1; highest confidence on ties
    best = max(trials, key=lambda r: (r["f1"], r["confidence_threshold"]))
    chosen_cutoff = best["confidence_threshold"]

    # 6. Save thresholds.csv
    csv_path = out_dir / "thresholds.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(trials[0].keys()))
        writer.writeheader()
        writer.writerows(trials)

    # 7. Save selection_p.json
    selection_record = {
        "status": "calibrated_and_locked",
        "created_at": datetime.now().astimezone().isoformat(),
        "model_id": "P",
        "split": "Development inner_validation (18 images)",
        "selection_rule": "maximum micro-F1; highest confidence on ties",
        "chosen_cutoff": chosen_cutoff,
        "best_trial": best,
        "prediction_file": str(pred_path),
        "prediction_sha256": pred_sha,
        "trials_count": len(trials),
        "guidance_for_e3": f"Lock confidence_threshold={chosen_cutoff} across all 4 ablation variants and strata in E3."
    }
    json_path = out_dir / "selection_p.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(selection_record, f, indent=2, ensure_ascii=False)

    print(f"\n[TV4 CALIBRATION] Ket qua chot cho Model P:")
    print(f"-> Cutoff duoc chon: {chosen_cutoff}")
    print(f"-> F1 tren 18 anh validation: {best['f1']:.6f} (TP={best['tp']}, FP={best['fp']}, FN={best['fn']})")
    print(f"-> File tong hop da luu tai: {csv_path}")
    print(f"-> Quyet dinh chot da luu tai: {json_path}\n")

    return selection_record


def main():
    parser = argparse.ArgumentParser(description="Calibrate and lock confidence threshold for Model P")
    parser.add_argument("--predictions", type=Path, required=True, help="Path to P predictions JSON")
    parser.add_argument("--output", type=Path, default=Path("results/p_calibration"), help="Output directory")
    parser.add_argument("--data-root", type=Path, default=Path("Du_lieu_thu_nghiem"), help="Path to dataset root")
    parser.add_argument("--split-json", type=Path, default=Path("TV2/reports/tv2_development/split.json"), help="Split JSON path")
    args = parser.parse_args()

    calibrate_and_lock_p(
        predictions_path=args.predictions,
        output_dir=args.output,
        data_root=args.data_root,
        split_json_path=args.split_json,
    )


if __name__ == "__main__":
    main()
