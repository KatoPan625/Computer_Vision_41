"""Matching engine for bounding-box object detection in road crack detection.

Implements greedy confidence-ordered 1-to-1 matching, class-aware filtering,
strict duplicate prediction penalization (FP), and zero-target image handling.
"""

from collections.abc import Sequence
from math import isfinite
from numbers import Integral, Real
from typing import Any


CLASSES: tuple[str, ...] = ("D00", "D10", "D20")
CLASS_TO_ID: dict[str, int] = {name: idx for idx, name in enumerate(CLASSES)}
ID_TO_CLASS: dict[int, str] = {idx: name for idx, name in enumerate(CLASSES)}


def validate_box(box: Sequence[float], image_width: float | None = None, image_height: float | None = None) -> tuple[float, float, float, float]:
    """Validate 4-element coordinates [x1, y1, x2, y2]."""
    if isinstance(box, (str, bytes)) or not isinstance(box, Sequence) or len(box) != 4:
        raise ValueError("A bounding box must contain exactly 4 numeric coordinates [x1, y1, x2, y2]")
    if any(isinstance(v, bool) or not isinstance(v, Real) or not isfinite(v) for v in box):
        raise ValueError("Bounding box coordinates must be finite real numbers")
    x1, y1, x2, y2 = map(float, box)
    if x1 < 0 or y1 < 0:
        raise ValueError(f"Box coordinates must be non-negative: got ({x1}, {y1})")
    if x2 <= x1 or y2 <= y1:
        raise ValueError(f"Box width and height must be strictly positive: got ({x1}, {y1}, {x2}, {y2})")
    if image_width is not None and x2 > image_width:
        raise ValueError(f"Box x2 ({x2}) exceeds image width ({image_width})")
    if image_height is not None and y2 > image_height:
        raise ValueError(f"Box y2 ({y2}) exceeds image height ({image_height})")
    return (x1, y1, x2, y2)


def box_iou(a: Sequence[float], b: Sequence[float]) -> float:
    """Calculate Intersection-over-Union (IoU) between two bounding boxes."""
    ax1, ay1, ax2, ay2 = validate_box(a)
    bx1, by1, bx2, by2 = validate_box(b)

    inter_x1 = max(ax1, bx1)
    inter_y1 = max(ay1, by1)
    inter_x2 = min(ax2, bx2)
    inter_y2 = min(ay2, by2)

    inter_w = max(0.0, inter_x2 - inter_x1)
    inter_h = max(0.0, inter_y2 - inter_y1)
    intersection = inter_w * inter_h

    area_a = (ax2 - ax1) * (ay2 - ay1)
    area_b = (bx2 - bx1) * (by2 - by1)
    union = area_a + area_b - intersection

    if union <= 0.0:
        return 0.0
    return intersection / union


def match_image_predictions(
    ground_truth_boxes: Sequence[Sequence[float]],
    ground_truth_labels: Sequence[str],
    predicted_boxes: Sequence[Sequence[float]],
    predicted_class_ids: Sequence[int],
    predicted_scores: Sequence[float],
    confidence_threshold: float = 0.25,
    iou_threshold: float = 0.5,
    image_width: int | None = None,
    image_height: int | None = None,
) -> dict[str, Any]:
    """Perform greedy 1-to-1 matching for a single image.

    Rules enforced:
    1. Scope: Only classes in CLASSES ('D00', 'D10', 'D20') are evaluated.
       Out-of-scope ground truths are ignored.
    2. Confidence filter: Predictions with score < confidence_threshold are discarded.
    3. Order: Remaining predictions are processed in descending order of score.
    4. One-to-One: Each GT box can be matched at most once.
    5. Class-aware: A prediction of class C can only match a GT of class C.
    6. Duplicates: Subsequent predictions covering an already-matched GT are False Positives.
    7. Zero-target: On images without target GTs, all qualifying predictions are False Positives; FN is 0.

    Returns:
        dict containing:
            tp, fp, fn counts,
            precision, recall, f1,
            gt_count, pred_count,
            pred_details: list of classification for each selected prediction,
            gt_details: list of match status for each GT.
    """
    if isinstance(confidence_threshold, bool) or not isinstance(confidence_threshold, Real) or not 0 <= confidence_threshold <= 1:
        raise ValueError("confidence_threshold must be a real number in [0, 1]")
    if isinstance(iou_threshold, bool) or not isinstance(iou_threshold, Real) or not 0 < iou_threshold <= 1:
        raise ValueError("iou_threshold must be a real number in (0, 1]")

    # Validate ground truth inputs
    if len(ground_truth_boxes) != len(ground_truth_labels):
        raise ValueError("Length of ground_truth_boxes and ground_truth_labels must match")

    valid_gts = []
    for idx, (box, label) in enumerate(zip(ground_truth_boxes, ground_truth_labels)):
        vbox = validate_box(box, image_width, image_height)
        if label in CLASSES:
            valid_gts.append({
                "gt_index": idx,
                "box": vbox,
                "label": label,
                "class_id": CLASS_TO_ID[label],
                "matched": False,
                "matched_pred_index": None,
                "matched_iou": 0.0,
            })

    # Validate prediction inputs
    n_preds = len(predicted_boxes)
    if not (len(predicted_class_ids) == n_preds and len(predicted_scores) == n_preds):
        raise ValueError("Prediction boxes, class_ids and scores must have identical lengths")

    validated_preds = []
    for idx in range(n_preds):
        p_box = validate_box(predicted_boxes[idx], image_width, image_height)
        c_id = predicted_class_ids[idx]
        score = predicted_scores[idx]
        if isinstance(c_id, bool) or not isinstance(c_id, Integral) or not 0 <= c_id < len(CLASSES):
            raise ValueError(f"predicted_class_id must be integer in 0..{len(CLASSES)-1}, got {c_id}")
        if isinstance(score, bool) or not isinstance(score, Real) or not isfinite(score) or not 0 <= score <= 1:
            raise ValueError(f"predicted_score must be in [0, 1], got {score}")
        validated_preds.append({
            "pred_index": idx,
            "box": p_box,
            "class_id": int(c_id),
            "label": ID_TO_CLASS[int(c_id)],
            "score": float(score),
        })

    # Step 1: Filter by confidence threshold
    selected_preds = [p for p in validated_preds if p["score"] >= confidence_threshold]

    # Step 2: Sort descending by score (with stable index tie-break)
    selected_preds.sort(key=lambda p: (-p["score"], p["pred_index"]))

    # Step 3: Greedy one-to-one matching
    tp_count = 0
    fp_count = 0

    pred_details = []
    for p in selected_preds:
        # Search among unmatched GTs with identical class
        best_gt = None
        best_iou = 0.0

        for gt in valid_gts:
            if gt["matched"] or gt["class_id"] != p["class_id"]:
                continue
            iou = box_iou(p["box"], gt["box"])
            if iou > best_iou:
                best_iou = iou
                best_gt = gt

        if best_gt is not None and best_iou >= iou_threshold:
            # Match succeeded -> True Positive
            best_gt["matched"] = True
            best_gt["matched_pred_index"] = p["pred_index"]
            best_gt["matched_iou"] = best_iou
            tp_count += 1
            pred_details.append({
                **p,
                "status": "TP",
                "matched_gt_index": best_gt["gt_index"],
                "iou": best_iou,
                "reason": "Matched 1-to-1 with ground truth",
            })
        else:
            # Match failed -> False Positive
            # Reason diagnosis:
            # Check if this prediction overlaps an already matched GT of the same class (duplicate)
            duplicate_gt = None
            max_dup_iou = 0.0
            for gt in valid_gts:
                if gt["matched"] and gt["class_id"] == p["class_id"]:
                    iou = box_iou(p["box"], gt["box"])
                    if iou >= iou_threshold and iou > max_dup_iou:
                        max_dup_iou = iou
                        duplicate_gt = gt

            if duplicate_gt is not None:
                reason = f"Duplicate detection on GT #{duplicate_gt['gt_index']} (already matched with higher score)"
            elif len(valid_gts) == 0:
                reason = "False positive on zero-target (clean) image"
            elif best_gt is not None and best_iou < iou_threshold:
                reason = f"Low IoU ({best_iou:.3f} < {iou_threshold})"
            else:
                reason = "No overlapping ground truth of same class"

            fp_count += 1
            pred_details.append({
                **p,
                "status": "FP",
                "matched_gt_index": None,
                "iou": best_iou,
                "reason": reason,
            })

    # Step 4: False Negatives are remaining unmatched GTs
    fn_count = sum(1 for gt in valid_gts if not gt["matched"])
    gt_details = valid_gts

    # Metrics calculation
    total_gt = len(valid_gts)
    total_pred = len(selected_preds)

    precision = tp_count / (tp_count + fp_count) if (tp_count + fp_count) > 0 else 0.0
    recall = tp_count / (tp_count + fn_count) if (tp_count + fn_count) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    return {
        "gt_count": total_gt,
        "pred_count": total_pred,
        "pred_count_all_scores": len(validated_preds),
        "tp": tp_count,
        "fp": fp_count,
        "fn": fn_count,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "is_negative_image": total_gt == 0,
        "fp_on_negative_image": fp_count if total_gt == 0 else 0,
        "pred_details": pred_details,
        "gt_details": gt_details,
    }
