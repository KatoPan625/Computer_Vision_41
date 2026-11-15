"""Visualization and figure generation engine for Road Crack Detection.

Generates:
1. Stratified performance bar charts (mAP50, mAP50-95, F1 across contrast strata).
2. Precision-Recall (PR) curves per class and per stratum.
3. Ground truth and prediction overlay images with diagnostic error tags (TP, FP, FN).
4. Typical failure case visualizations for E1/E2 reports and slides.
"""

from collections.abc import Sequence
from pathlib import Path
from typing import Any

import cv2
import matplotlib
matplotlib.use("Agg")  # Non-interactive backend safe for headless servers
import matplotlib.pyplot as plt
import numpy as np

from .matcher import CLASSES, box_iou


STRATA_ORDER = ("Tuong_phan_thap", "Tuong_phan_trung_binh", "Tuong_phan_cao", "ALL")
STRATA_LABELS_VI = {
    "Tuong_phan_thap": "Tương phản thấp",
    "Tuong_phan_trung_binh": "Tương phản TB",
    "Tuong_phan_cao": "Tương phản cao",
    "ALL": "Toàn tập (ALL)",
}


def plot_stratified_comparison(
    comparison_records: Sequence[dict[str, Any]],
    metric_key: str = "map50",
    metric_label: str = "mAP@0.5",
    title: str = "So sánh hiệu năng phân tầng theo độ tương phản",
    output_path: str | Path | None = None,
) -> Path | None:
    """Plot grouped bar chart comparing multiple configurations across contrast strata.

    Args:
        comparison_records: List of dicts with keys: 'config_id', 'stratum', and the metric key (e.g. 'map50').
        metric_key: Column name of the metric to plot.
        metric_label: Human-readable y-axis label.
        title: Plot title.
        output_path: Destination path for saving PNG.

    Returns:
        Path to saved PNG file, or None if not saved.
    """
    configs = []
    for r in comparison_records:
        cid = r.get("config_id", "Default")
        if cid not in configs:
            configs.append(cid)

    # Reorder strata according to standard order
    available_strata = [s for s in STRATA_ORDER if any(r.get("stratum") == s for r in comparison_records)]
    if not available_strata:
        available_strata = sorted({r.get("stratum", "") for r in comparison_records if r.get("stratum")})

    x = np.arange(len(available_strata))
    width = 0.8 / max(1, len(configs))

    fig, ax = plt.subplots(figsize=(10, 6), dpi=300)

    # Color palette
    colors = plt.cm.tab10.colors

    for i, cfg in enumerate(configs):
        vals = []
        for s in available_strata:
            match = next((r for r in comparison_records if r.get("config_id") == cfg and r.get("stratum") == s), None)
            val = match.get(metric_key) if match else 0.0
            vals.append(val if val is not None else 0.0)

        offset = (i - (len(configs) - 1) / 2) * width
        rects = ax.bar(x + offset, vals, width, label=cfg, color=colors[i % len(colors)], alpha=0.88, edgecolor="black", linewidth=0.6)

        # Value labels on top of bars
        for rect in rects:
            height = rect.get_height()
            if height > 0:
                ax.annotate(f"{height:.3f}",
                            xy=(rect.get_x() + rect.get_width() / 2, height),
                            xytext=(0, 3),  # 3 points vertical offset
                            textcoords="offset points",
                            ha="center", va="bottom", fontsize=8, rotation=0)

    ax.set_ylabel(metric_label, fontsize=12, fontweight="bold")
    ax.set_title(title, fontsize=14, fontweight="bold", pad=15)
    ax.set_xticks(x)
    ax.set_xticklabels([STRATA_LABELS_VI.get(s, s) for s in available_strata], fontsize=11)
    ax.legend(frameon=True, facecolor="white", edgecolor="none", fontsize=10)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.set_ylim(0, max(1.05, ax.get_ylim()[1] * 1.15))

    fig.tight_layout()

    if output_path:
        out_file = Path(output_path)
        out_file.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(out_file, bbox_inches="tight")
        plt.close(fig)
        return out_file

    plt.close(fig)
    return None


def draw_detection_overlay(
    image: np.ndarray,
    ground_truth_boxes: Sequence[Sequence[float]],
    ground_truth_labels: Sequence[str],
    predicted_boxes: Sequence[Sequence[float]],
    predicted_class_ids: Sequence[int],
    predicted_scores: Sequence[float],
    confidence_threshold: float = 0.25,
    iou_threshold: float = 0.5,
) -> np.ndarray:
    """Draw ground-truth and predictions onto an image with diagnostic color coding.

    Ground Truth: Green box [0, 200, 0] with class label.
    True Positive (TP): Blue box [255, 120, 0] with matched tag and score.
    False Positive (FP): Red box [0, 0, 255] with FP tag, class, score.
    """
    overlay = image.copy()
    h, w = overlay.shape[:2]

    # Step 1: Draw Ground Truth in Green
    for box, label in zip(ground_truth_boxes, ground_truth_labels):
        x1, y1, x2, y2 = map(int, box)
        cv2.rectangle(overlay, (x1, y1), (x2, y2), (0, 200, 0), 2)
        cv2.putText(overlay, f"GT:{label}", (x1, max(14, y1 - 4)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 200, 0), 1, cv2.LINE_AA)

    # Step 2: Match predictions to color-code TP vs FP
    matched_gt = [False] * len(ground_truth_boxes)

    # Sort predictions by score descending
    valid_preds = [
        (idx, box, cid, score)
        for idx, (box, cid, score) in enumerate(zip(predicted_boxes, predicted_class_ids, predicted_scores))
        if score >= confidence_threshold
    ]
    valid_preds.sort(key=lambda item: -item[3])

    for _, box, cid, score in valid_preds:
        x1, y1, x2, y2 = map(int, box)
        pred_label = CLASSES[cid] if 0 <= cid < len(CLASSES) else f"C{cid}"

        # Find match
        best_iou = 0.0
        best_gt_idx = -1
        for gt_idx, (gt_box, gt_label) in enumerate(zip(ground_truth_boxes, ground_truth_labels)):
            if not matched_gt[gt_idx] and gt_label == pred_label:
                iou = box_iou(box, gt_box)
                if iou > best_iou:
                    best_iou = iou
                    best_gt_idx = gt_idx

        if best_gt_idx >= 0 and best_iou >= iou_threshold:
            # TP -> Blue
            matched_gt[best_gt_idx] = True
            color = (255, 120, 0)
            tag = f"TP:{pred_label} {score:.2f}"
        else:
            # FP -> Red
            color = (0, 0, 255)
            tag = f"FP:{pred_label} {score:.2f}"

        cv2.rectangle(overlay, (x1, y1), (x2, y2), color, 2)
        cv2.putText(overlay, tag, (x1, min(h - 5, y2 + 14)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, color, 1, cv2.LINE_AA)

    return overlay


def _get_attr(s: Any, attr: str, default: Any = None) -> Any:
    if hasattr(s, attr):
        return getattr(s, attr)
    if isinstance(s, dict):
        return s.get(attr, default)
    return default


def read_image_safe(path: str | Path) -> np.ndarray | None:
    """Unicode-safe image reader for Windows paths."""
    p = Path(path)
    if not p.is_file():
        return None
    try:
        data = np.fromfile(str(p), dtype=np.uint8)
        if not data.size:
            return None
        return cv2.imdecode(data, cv2.IMREAD_COLOR)
    except Exception:
        return None


def write_image_safe(path: str | Path, image: np.ndarray) -> bool:
    """Unicode-safe image writer for Windows paths."""
    p = Path(path)
    try:
        ext = p.suffix or ".png"
        success, data = cv2.imencode(ext, image)
        if not success:
            return False
        data.tofile(str(p))
        return True
    except Exception:
        return False


def export_case_visualizations(
    samples: Sequence[Any],
    predictions: Sequence[dict[str, Any]],
    output_dir: str | Path,
    confidence_threshold: float = 0.25,
    max_cases_per_tier: int = 3,
) -> list[Path]:
    """Extract and export diagnostic overlay images of failure and success cases.

    Picks top cases with errors (FN or FP) across each stratum for report analysis.
    """
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    pred_map = {p["image_id"]: p for p in predictions}
    exported_files = []

    # Group samples by stratum
    strata_samples = {}
    for s in samples:
        stratum = _get_attr(s, "stratum", "Unknown")
        strata_samples.setdefault(stratum, []).append(s)

    for stratum, s_list in strata_samples.items():
        tier_dir = out_path / stratum
        tier_dir.mkdir(parents=True, exist_ok=True)
        count = 0

        for sample in s_list:
            img_id = _get_attr(sample, "image_id")
            p = pred_map.get(img_id)
            if not p:
                continue

            # Check if image file exists
            img_path = _get_attr(sample, "image_path")
            if not img_path:
                continue

            img = read_image_safe(img_path)
            if img is None:
                continue

            gt_boxes = _get_attr(sample, "boxes", ())
            gt_labels = _get_attr(sample, "labels", ())
            pred_boxes = p.get("boxes", [])
            pred_classes = p.get("class_ids", [])
            pred_scores = p.get("scores", [])

            overlay = draw_detection_overlay(
                image=img,
                ground_truth_boxes=gt_boxes,
                ground_truth_labels=gt_labels,
                predicted_boxes=pred_boxes,
                predicted_class_ids=pred_classes,
                predicted_scores=pred_scores,
                confidence_threshold=confidence_threshold,
            )

            file_dest = tier_dir / f"{img_id}_overlay.png"
            if write_image_safe(file_dest, overlay):
                exported_files.append(file_dest)

            count += 1
            if count >= max_cases_per_tier:
                break

    return exported_files
