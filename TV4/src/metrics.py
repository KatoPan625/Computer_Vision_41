"""Shared metrics module for Object Detection in Road Crack Analysis.

Exposes the standardized `evaluate_detections` function compatible with all team members
(TV1, TV2, TV3, TV4, TV5), supporting contrast-level stratification, per-class breakdown,
per-image diagnostics, strict duplicate prediction penalization, and negative image accounting.
"""

from collections.abc import Sequence
import csv
import json
from numbers import Integral, Real
from pathlib import Path
from typing import Any

from .evaluator import TV4Evaluator
from .matcher import CLASSES, CLASS_TO_ID, ID_TO_CLASS, box_iou, validate_box


def evaluate_detections(
    samples: Sequence[Any],
    predictions: Sequence[dict[str, Any]],
    confidence_threshold: float = 0.25,
    iou_threshold: float = 0.5,
    max_dets: int = 100,
) -> dict[str, Any]:
    """Shared evaluation entry point conforming to Group CV41 protocol.

    Args:
        samples: Sequence of sample objects or dicts with attributes:
            - image_id: str
            - stratum: str ('Tuong_phan_thap', 'Tuong_phan_trung_binh', 'Tuong_phan_cao')
            - width: int
            - height: int
            - boxes: Sequence of [x1, y1, x2, y2]
            - labels: Sequence of str ('D00', 'D10', 'D20')
        predictions: Sequence of prediction dicts:
            - image_id: str (must match a sample)
            - boxes: Sequence of [x1, y1, x2, y2]
            - class_ids: Sequence of int (0, 1, 2)
            - scores: Sequence of float [0, 1]
        confidence_threshold: Cutoff score for operational P/R/F1 (default: 0.25)
        iou_threshold: Match IoU threshold for 1-to-1 matching (default: 0.5)
        max_dets: Maximum detections cap for AP calculation (default: 100)

    Returns:
        dict with keys:
            - 'overall': Summary dict across all samples
            - 'by_stratum': List of summary dicts for each stratum
            - 'by_class': List of per-class AP records per stratum
            - 'per_image': List of detailed matching records per image
    """
    evaluator = TV4Evaluator(
        confidence_threshold=confidence_threshold,
        iou_threshold=iou_threshold,
        max_dets=max_dets,
    )
    return evaluator.evaluate(samples, predictions)


def export_evaluation_csvs(evaluation_result: dict[str, Any], output_directory: str | Path) -> dict[str, Path]:
    """Export evaluation summary, stratum, class, and per-image results to standard CSVs.

    Creates:
    - summary_overall.csv
    - summary_by_stratum.csv
    - summary_by_class.csv
    - per_image.csv
    - evaluation_full.json
    """
    out_dir = Path(output_directory)
    out_dir.mkdir(parents=True, exist_ok=True)

    paths = {}

    # 1. Overall Summary CSV
    overall_path = out_dir / "summary_overall.csv"
    overall_data = evaluation_result["overall"]
    with open(overall_path, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(overall_data.keys()))
        writer.writeheader()
        writer.writerow(overall_data)
    paths["overall"] = overall_path

    # 2. Stratum Summary CSV
    stratum_path = out_dir / "summary_by_stratum.csv"
    by_stratum = evaluation_result["by_stratum"]
    if by_stratum:
        with open(stratum_path, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(by_stratum[0].keys()))
            writer.writeheader()
            writer.writerows(by_stratum)
        paths["by_stratum"] = stratum_path

    # 3. Class Summary CSV
    class_path = out_dir / "summary_by_class.csv"
    by_class = evaluation_result["by_class"]
    if by_class:
        with open(class_path, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(by_class[0].keys()))
            writer.writeheader()
            writer.writerows(by_class)
        paths["by_class"] = class_path

    # 4. Per-Image CSV
    per_image_path = out_dir / "per_image.csv"
    per_image = evaluation_result["per_image"]
    if per_image:
        # Exclude complex nested details for clean flat CSV
        flat_fields = [
            "image_id", "stratum", "width", "height", "gt_count",
            "pred_count", "pred_count_all_scores", "tp", "fp", "fn",
            "precision", "recall", "f1", "is_negative_image", "fp_on_negative_image"
        ]
        with open(per_image_path, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=flat_fields)
            writer.writeheader()
            for r in per_image:
                row = {k: r.get(k) for k in flat_fields}
                writer.writerow(row)
        paths["per_image"] = per_image_path

    # 5. Full JSON representation
    json_path = out_dir / "evaluation_full.json"
    with open(json_path, mode="w", encoding="utf-8") as f:
        json.dump(evaluation_result, f, indent=2, ensure_ascii=False)
    paths["json"] = json_path

    return paths
