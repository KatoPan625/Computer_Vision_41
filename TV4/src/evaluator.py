"""Core Evaluation Engine for Object Detection on Stratified Road Datasets.

Provides evaluation across contrast strata, per-class breakdown (D00/D10/D20),
granular per-image diagnostics, and mAP calculation.
"""

from collections.abc import Sequence
from contextlib import redirect_stdout
import importlib.util
import io
from math import isfinite
from numbers import Integral, Real
from typing import Any

import numpy as np

from .matcher import (
    CLASSES,
    CLASS_TO_ID,
    ID_TO_CLASS,
    box_iou,
    match_image_predictions,
    validate_box,
)


def _get_field(obj: Any, name: str, default: Any = None) -> Any:
    if hasattr(obj, name):
        return getattr(obj, name)
    if isinstance(obj, dict):
        return obj.get(name, default)
    return default


def _calculate_ap_101_point(recalls: np.ndarray, precisions: np.ndarray) -> float:
    """Calculate AP using 101-point interpolation standard (COCO standard)."""
    recall_levels = np.linspace(0.0, 1.0, 101)
    interpolated_precisions = np.zeros(101)

    for i, r_level in enumerate(recall_levels):
        mask = recalls >= r_level
        if np.any(mask):
            interpolated_precisions[i] = np.max(precisions[mask])
        else:
            interpolated_precisions[i] = 0.0

    return float(np.mean(interpolated_precisions))


def _compute_class_ap(
    gt_records: list[dict],
    pred_records: list[dict],
    iou_thresh: float,
) -> float | None:
    """Compute AP for a single class at a specific IoU threshold across pooled images."""
    total_gts = sum(len(rec["boxes"]) for rec in gt_records)
    if total_gts == 0:
        return None  # No ground truth for this class -> AP undefined

    # Flatten all predictions across images for this class
    all_preds = []
    for rec in pred_records:
        img_id = rec["image_id"]
        for b, score in zip(rec["boxes"], rec["scores"]):
            all_preds.append({"image_id": img_id, "box": b, "score": score})

    if not all_preds:
        return 0.0

    # Sort descending by score
    all_preds.sort(key=lambda x: -x["score"])

    # Prepare tracking of matched GTs per image
    matched_gt = {rec["image_id"]: [False] * len(rec["boxes"]) for rec in gt_records}
    gt_map = {rec["image_id"]: rec["boxes"] for rec in gt_records}

    tp_flags = np.zeros(len(all_preds))
    fp_flags = np.zeros(len(all_preds))

    for idx, p in enumerate(all_preds):
        img_id = p["image_id"]
        boxes = gt_map.get(img_id, [])
        matched = matched_gt.get(img_id, [])

        best_iou = 0.0
        best_gt_idx = -1
        for gt_idx, gt_box in enumerate(boxes):
            iou = box_iou(p["box"], gt_box)
            if iou > best_iou:
                best_iou = iou
                best_gt_idx = gt_idx

        if best_gt_idx >= 0 and best_iou >= iou_thresh:
            if not matched[best_gt_idx]:
                tp_flags[idx] = 1.0
                matched[best_gt_idx] = True
            else:
                # Duplicate detection on already matched GT -> False Positive
                fp_flags[idx] = 1.0
        else:
            fp_flags[idx] = 1.0

    cum_tp = np.cumsum(tp_flags)
    cum_fp = np.cumsum(fp_flags)

    recalls = cum_tp / total_gts
    precisions = cum_tp / (cum_tp + cum_fp)

    return _calculate_ap_101_point(recalls, precisions)


def _compute_fallback_map(samples: list[Any], predictions: dict[str, dict]) -> tuple[float | None, float | None, list[tuple[float | None, float | None]]]:
    """Pure Python/NumPy calculation of COCO-style mAP@0.5 and mAP@0.5:0.95."""
    iou_thresholds = np.linspace(0.5, 0.95, 10)
    per_class_results = []

    for c_id, c_name in enumerate(CLASSES):
        # Extract GTs and preds for this class
        class_gts = []
        class_preds = []
        for sample in samples:
            img_id = sample.image_id if hasattr(sample, "image_id") else sample["image_id"]
            boxes = sample.boxes if hasattr(sample, "boxes") else sample["boxes"]
            labels = sample.labels if hasattr(sample, "labels") else sample["labels"]

            c_boxes = [b for b, l in zip(boxes, labels) if l == c_name]
            class_gts.append({"image_id": img_id, "boxes": c_boxes})

            pred = predictions[img_id]
            p_boxes = [b for b, cid in zip(pred["boxes"], pred["class_ids"]) if cid == c_id]
            p_scores = [s for s, cid in zip(pred["scores"], pred["class_ids"]) if cid == c_id]
            class_preds.append({"image_id": img_id, "boxes": p_boxes, "scores": p_scores})

        # Calculate AP at each IoU threshold
        aps = [_compute_class_ap(class_gts, class_preds, thresh) for thresh in iou_thresholds]
        ap50 = aps[0]
        valid_aps = [a for a in aps if a is not None]
        map_range = float(np.mean(valid_aps)) if valid_aps else None
        per_class_results.append((ap50, map_range))

    # Mean over classes with defined GT
    valid_ap50 = [r[0] for r in per_class_results if r[0] is not None]
    valid_range = [r[1] for r in per_class_results if r[1] is not None]

    mean_ap50 = float(np.mean(valid_ap50)) if valid_ap50 else None
    mean_map_range = float(np.mean(valid_range)) if valid_range else None

    return mean_ap50, mean_map_range, per_class_results


def _compute_coco_map(samples: list[Any], predictions: dict[str, dict], max_dets: int = 100):
    """Compute mAP via pycocotools if available, otherwise use standardized fallback."""
    if not samples:
        return None, None, [(None, None)] * len(CLASSES)

    counts = [sum(label == name for sample in samples for label in _get_field(sample, "labels", [])) for name in CLASSES]
    if not any(counts):
        return None, None, [(None, None)] * len(CLASSES)

    if not importlib.util.find_spec("pycocotools"):
        return _compute_fallback_map(samples, predictions)

    from pycocotools.coco import COCO
    from pycocotools.cocoeval import COCOeval

    images, annotations, detections = [], [], []
    for image_index, sample in enumerate(samples, 1):
        img_id = sample.image_id if hasattr(sample, "image_id") else sample["image_id"]
        w = int(sample.width if hasattr(sample, "width") else sample["width"])
        h = int(sample.height if hasattr(sample, "height") else sample["height"])
        boxes = sample.boxes if hasattr(sample, "boxes") else sample["boxes"]
        labels = sample.labels if hasattr(sample, "labels") else sample["labels"]

        images.append({"id": image_index, "width": w, "height": h})
        for box, label in zip(boxes, labels):
            if label in CLASSES:
                x1, y1, x2, y2 = map(float, box)
                annotations.append({
                    "id": len(annotations) + 1,
                    "image_id": image_index,
                    "category_id": CLASSES.index(label) + 1,
                    "bbox": [x1, y1, x2 - x1, y2 - y1],
                    "area": (x2 - x1) * (y2 - y1),
                    "iscrowd": 0,
                })
        pred = predictions[img_id]
        for box, class_id, score in zip(pred["boxes"], pred["class_ids"], pred["scores"]):
            x1, y1, x2, y2 = map(float, box)
            detections.append({
                "image_id": image_index,
                "category_id": int(class_id) + 1,
                "bbox": [x1, y1, x2 - x1, y2 - y1],
                "score": float(score),
            })

    categories = [{"id": index + 1, "name": name} for index, name in enumerate(CLASSES)]
    with redirect_stdout(io.StringIO()):
        gt = COCO()
        gt.dataset = {"info": {}, "images": images, "annotations": annotations, "categories": categories}
        gt.createIndex()
        if detections:
            dt = gt.loadRes(detections)
        else:
            dt = COCO()
            dt.dataset = {"info": {}, "images": images, "annotations": [], "categories": categories}
            dt.createIndex()

        evaluation = COCOeval(gt, dt, "bbox")
        evaluation.params.imgIds = [image["id"] for image in images]
        evaluation.params.catIds = [category["id"] for category in categories]
        evaluation.params.maxDets = [1, 10, max_dets]
        evaluation.evaluate()
        evaluation.accumulate()

    precision = evaluation.eval["precision"][:, :, :, 0, -1]
    at_50 = int(np.flatnonzero(np.isclose(evaluation.params.iouThrs, 0.5))[0])

    def mean_valid(values):
        valid = values[values >= 0]
        return float(valid.mean()) if valid.size else None

    per_class = [
        (mean_valid(precision[at_50, :, index]), mean_valid(precision[:, :, index]))
        for index in range(len(CLASSES))
    ]
    return mean_valid(precision[at_50]), mean_valid(precision), per_class


def _validate_dataset_inputs(samples: list[Any], predictions: Sequence[dict[str, Any]]) -> dict[str, dict]:
    truth = {}
    for sample in samples:
        img_id = _get_field(sample, "image_id")
        stratum = _get_field(sample, "stratum")
        w = _get_field(sample, "width")
        h = _get_field(sample, "height")
        boxes = _get_field(sample, "boxes", ())
        labels = _get_field(sample, "labels", ())

        if not isinstance(img_id, str) or not img_id or img_id in truth:
            raise ValueError("Samples must have unique non-empty image IDs")
        if not isinstance(stratum, str) or not stratum:
            raise ValueError("Each sample must have a non-empty stratum")
        if any(isinstance(v, bool) or not isinstance(v, Integral) or v < 1 for v in (w, h)):
            raise ValueError("Sample dimensions (width, height) must be positive integers")
        if len(boxes) != len(labels):
            raise ValueError("Ground-truth boxes and labels must have identical length")
        if any(label not in CLASSES for label in labels):
            raise ValueError(f"Ground-truth labels must be in {CLASSES}")
        for box in boxes:
            validate_box(box, w, h)
        truth[img_id] = sample

    indexed = {}
    for pred in predictions:
        if not isinstance(pred, dict):
            raise ValueError("Each prediction record must be a dictionary")
        img_id = pred.get("image_id")
        if not isinstance(img_id, str) or img_id not in truth or img_id in indexed:
            raise ValueError("Prediction image IDs must be unique and match the samples")
        arrays = [pred.get(k) for k in ("boxes", "class_ids", "scores")]
        if any(not isinstance(val, Sequence) or isinstance(val, (str, bytes)) for val in arrays):
            raise ValueError("Predictions require 'boxes', 'class_ids' and 'scores' sequences")
        if len({len(val) for val in arrays}) != 1:
            raise ValueError("Prediction boxes, class_ids and scores must have identical length")

        sample = truth[img_id]
        sw = _get_field(sample, "width")
        sh = _get_field(sample, "height")
        for box, cid, score in zip(*arrays):
            validate_box(box, sw, sh)
            if isinstance(cid, bool) or not isinstance(cid, Integral) or not 0 <= cid < len(CLASSES):
                raise ValueError(f"class_ids must be integers in 0..{len(CLASSES)-1}")
            if isinstance(score, bool) or not isinstance(score, Real) or not isfinite(score) or not 0 <= score <= 1:
                raise ValueError("Prediction scores must be real numbers in [0, 1]")
        indexed[img_id] = pred

    if indexed.keys() != truth.keys():
        raise ValueError("Every sample must have a prediction record, including empty detections")
    return indexed


class TV4Evaluator:
    """Official Evaluator conforming to Group Computer Vision 41 protocol."""

    def __init__(self, confidence_threshold: float = 0.25, iou_threshold: float = 0.5, max_dets: int = 100):
        if isinstance(confidence_threshold, bool) or not isinstance(confidence_threshold, Real) or not 0 <= confidence_threshold <= 1:
            raise ValueError("confidence_threshold must be in [0, 1]")
        if isinstance(iou_threshold, bool) or not isinstance(iou_threshold, Real) or not 0 < iou_threshold <= 1:
            raise ValueError("iou_threshold must be in (0, 1]")
        if isinstance(max_dets, bool) or not isinstance(max_dets, Integral) or max_dets < 10:
            raise ValueError("max_dets must be integer >= 10")

        self.confidence_threshold = float(confidence_threshold)
        self.iou_threshold = float(iou_threshold)
        self.max_dets = int(max_dets)

    def evaluate(self, samples: Sequence[Any], predictions: Sequence[dict[str, Any]]) -> dict[str, Any]:
        """Run full evaluation on given samples and prediction dictionaries."""
        samples_list = list(samples)
        pred_dict = _validate_dataset_inputs(samples_list, predictions)

        if not samples_list:
            return {
                "overall": {
                    "stratum": "ALL",
                    "images": 0,
                    "positive_images": 0,
                    "negative_images": 0,
                    "gt_count": 0,
                    "pred_count": 0,
                    "pred_count_all_scores": 0,
                    "tp": 0,
                    "fp": 0,
                    "fn": 0,
                    "precision": 0.0,
                    "recall": 0.0,
                    "f1": 0.0,
                    "fp_on_negative_images": 0,
                    "map50": None,
                    "map50_95": None,
                },
                "by_stratum": [],
                "by_class": [],
                "per_image": [],
            }

        # 1. Per-image matching and analysis
        per_image_rows = []
        for sample in samples_list:
            img_id = _get_field(sample, "image_id")
            stratum = _get_field(sample, "stratum")
            w = _get_field(sample, "width")
            h = _get_field(sample, "height")
            boxes = _get_field(sample, "boxes", ())
            labels = _get_field(sample, "labels", ())

            p = pred_dict[img_id]
            match_res = match_image_predictions(
                ground_truth_boxes=boxes,
                ground_truth_labels=labels,
                predicted_boxes=p.get("boxes", []),
                predicted_class_ids=p.get("class_ids", []),
                predicted_scores=p.get("scores", []),
                confidence_threshold=self.confidence_threshold,
                iou_threshold=self.iou_threshold,
                image_width=w,
                image_height=h,
            )

            per_image_rows.append({
                "image_id": img_id,
                "stratum": stratum,
                "width": w,
                "height": h,
                **match_res,
            })

        # 2. Stratified Summaries
        strata = sorted({row["stratum"] for row in per_image_rows})
        summaries = []
        classes_records = []

        for stratum in [*strata, "ALL"]:
            if stratum == "ALL":
                sub_samples = samples_list
                sub_rows = per_image_rows
            else:
                sub_samples = [s for s in samples_list if (s.stratum if hasattr(s, "stratum") else s["stratum"]) == stratum]
                sub_rows = [r for r in per_image_rows if r["stratum"] == stratum]

            total_imgs = len(sub_rows)
            pos_imgs = sum(1 for r in sub_rows if r["gt_count"] > 0)
            neg_imgs = sum(1 for r in sub_rows if r["gt_count"] == 0)
            tot_gt = sum(r["gt_count"] for r in sub_rows)
            tot_pred = sum(r["pred_count"] for r in sub_rows)
            tot_pred_all = sum(r["pred_count_all_scores"] for r in sub_rows)
            tot_tp = sum(r["tp"] for r in sub_rows)
            tot_fp = sum(r["fp"] for r in sub_rows)
            tot_fn = sum(r["fn"] for r in sub_rows)
            tot_fp_neg = sum(r["fp_on_negative_image"] for r in sub_rows)

            prec = tot_tp / (tot_tp + tot_fp) if (tot_tp + tot_fp) > 0 else 0.0
            rec = tot_tp / (tot_tp + tot_fn) if (tot_tp + tot_fn) > 0 else 0.0
            f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0

            map50, map50_95, class_aps = _compute_coco_map(sub_samples, pred_dict, self.max_dets)

            summaries.append({
                "stratum": stratum,
                "images": total_imgs,
                "positive_images": pos_imgs,
                "negative_images": neg_imgs,
                "gt_count": tot_gt,
                "pred_count": tot_pred,
                "pred_count_all_scores": tot_pred_all,
                "tp": tot_tp,
                "fp": tot_fp,
                "fn": tot_fn,
                "precision": prec,
                "recall": rec,
                "f1": f1,
                "fp_on_negative_images": tot_fp_neg,
                "map50": map50,
                "map50_95": map50_95,
            })

            for c_id, name in enumerate(CLASSES):
                c_gt_count = sum(
                    sum(1 for l in (s.labels if hasattr(s, "labels") else s["labels"]) if l == name)
                    for s in sub_samples
                )
                ap50, ap50_95 = class_aps[c_id]
                classes_records.append({
                    "stratum": stratum,
                    "class_id": c_id,
                    "label": name,
                    "gt_count": c_gt_count,
                    "map50": ap50,
                    "map50_95": ap50_95,
                })

        return {
            "overall": summaries[-1],
            "by_stratum": summaries[:-1],
            "by_class": classes_records,
            "per_image": per_image_rows,
        }


def evaluate_dataset(
    samples: Sequence[Any],
    predictions: Sequence[dict[str, Any]],
    confidence_threshold: float = 0.25,
    iou_threshold: float = 0.5,
    max_dets: int = 100,
) -> dict[str, Any]:
    """Convenience functional interface for TV4 evaluation."""
    evaluator = TV4Evaluator(
        confidence_threshold=confidence_threshold,
        iou_threshold=iou_threshold,
        max_dets=max_dets,
    )
    return evaluator.evaluate(samples, predictions)
