"""Class-aware detector diagnostics and one COCO bbox AP backend for every model.

AP pools predictions across images, uses scores at all supplied confidences, and
excludes categories without GT (reported as None). Auxiliary P/R/F1 uses one
locked confidence threshold, IoU threshold and score-ordered one-to-one matching.
"""

from collections.abc import Sequence
from contextlib import redirect_stdout
import io
from math import isfinite
from numbers import Integral, Real

import numpy as np

from src.box_utils import box_iou


CLASSES = ("D00", "D10", "D20")


def _real(value, name, minimum, maximum, *, inclusive_minimum=True):
    if (isinstance(value, bool) or not isinstance(value, Real) or not isfinite(value)
            or not minimum <= value <= maximum or (not inclusive_minimum and value == minimum)):
        raise ValueError(f"{name} must be finite and in the permitted range")


def _box(box, width, height):
    box_iou(box, box)
    if box[2] > width or box[3] > height:
        raise ValueError("Box exceeds original image bounds")


def _validate(samples, predictions):
    truth = {}
    for sample in samples:
        if not isinstance(sample.image_id, str) or not sample.image_id or sample.image_id in truth:
            raise ValueError("Samples must have unique nonempty image IDs")
        if not isinstance(sample.stratum, str) or not sample.stratum:
            raise ValueError("Each sample needs a stratum")
        if any(isinstance(v, bool) or not isinstance(v, Integral) or v < 1
               for v in (sample.width, sample.height)):
            raise ValueError("Sample dimensions must be positive integers")
        if len(sample.boxes) != len(sample.labels) or any(label not in CLASSES for label in sample.labels):
            raise ValueError("Ground-truth boxes and D00/D10/D20 labels must align")
        for box in sample.boxes:
            _box(box, sample.width, sample.height)
        truth[sample.image_id] = sample
    indexed = {}
    for prediction in predictions:
        if not isinstance(prediction, dict):
            raise ValueError("Each prediction must be an object")
        image_id = prediction.get("image_id")
        if not isinstance(image_id, str) or image_id not in truth or image_id in indexed:
            raise ValueError("Prediction image IDs must be unique and match the samples")
        arrays = [prediction.get(key) for key in ("boxes", "class_ids", "scores")]
        if any(not isinstance(value, Sequence) or isinstance(value, (str, bytes)) for value in arrays):
            raise ValueError("Predictions require boxes, class_ids and scores lists")
        if len({len(value) for value in arrays}) != 1:
            raise ValueError("Prediction boxes, class_ids and scores must align")
        sample = truth[image_id]
        for box, class_id, score in zip(*arrays):
            _box(box, sample.width, sample.height)
            if isinstance(class_id, bool) or not isinstance(class_id, Integral) or not 0 <= class_id < len(CLASSES):
                raise ValueError("class_ids must be integers 0, 1 or 2")
            _real(score, "score", 0, 1)
        indexed[image_id] = prediction
    if indexed.keys() != truth.keys():
        raise ValueError("Every sample must have a prediction record, including empty detections")
    return indexed


def _pr_image(sample, prediction, confidence, threshold):
    selected = [index for index, score in enumerate(prediction["scores"]) if score >= confidence]
    selected.sort(key=lambda index: (-prediction["scores"][index], index))
    used = set()
    for index in selected:
        class_id = prediction["class_ids"][index]
        eligible = [(box_iou(prediction["boxes"][index], box), gt_index)
                    for gt_index, (box, label) in enumerate(zip(sample.boxes, sample.labels))
                    if gt_index not in used and label == CLASSES[class_id]]
        if eligible:
            iou, gt_index = min(eligible, key=lambda item: (-item[0], item[1]))
            if iou >= threshold:
                used.add(gt_index)
    tp, fp, fn = len(used), len(selected) - len(used), len(sample.boxes) - len(used)
    return {"image_id": sample.image_id, "stratum": sample.stratum,
            "width": sample.width, "height": sample.height,
            "gt_count": len(sample.boxes), "pred_count_all_scores": len(prediction["boxes"]),
            "pred_count": len(selected), "tp": tp, "fp": fp, "fn": fn,
            "precision": tp / (tp + fp) if tp + fp else 0.0,
            "recall": tp / (tp + fn) if tp + fn else 0.0,
            "f1": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0.0}


def _coco_ap(samples, predictions, max_dets):
    counts = [sum(label == name for sample in samples for label in sample.labels) for name in CLASSES]
    if not any(counts):
        return None, None, [(None, None)] * len(CLASSES)
    try:
        from pycocotools.coco import COCO
        from pycocotools.cocoeval import COCOeval
    except ImportError as error:
        raise ImportError("pycocotools is required for detector mAP; install detector dependencies") from error

    images, annotations, detections = [], [], []
    for image_index, sample in enumerate(samples, 1):
        images.append({"id": image_index, "width": int(sample.width), "height": int(sample.height)})
        for box, label in zip(sample.boxes, sample.labels):
            x1, y1, x2, y2 = map(float, box)
            annotations.append({"id": len(annotations) + 1, "image_id": image_index,
                                "category_id": CLASSES.index(label) + 1,
                                "bbox": [x1, y1, x2 - x1, y2 - y1],
                                "area": (x2 - x1) * (y2 - y1), "iscrowd": 0})
        prediction = predictions[sample.image_id]
        for box, class_id, score in zip(prediction["boxes"], prediction["class_ids"], prediction["scores"]):
            x1, y1, x2, y2 = map(float, box)
            detections.append({"image_id": image_index, "category_id": int(class_id) + 1,
                               "bbox": [x1, y1, x2 - x1, y2 - y1], "score": float(score)})
    categories = [{"id": index + 1, "name": name} for index, name in enumerate(CLASSES)]
    with redirect_stdout(io.StringIO()):
        gt = COCO()
        gt.dataset = {"info": {}, "images": images, "annotations": annotations, "categories": categories}
        gt.createIndex()
        if detections:
            dt = gt.loadRes(detections)
        else:
            # COCO.loadRes indexes res[0]; construct the official empty result index.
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

    per_class = [(mean_valid(precision[at_50, :, index]), mean_valid(precision[:, :, index]))
                 for index in range(len(CLASSES))]
    return mean_valid(precision[at_50]), mean_valid(precision), per_class


def _summary(rows, stratum):
    tp, fp, fn = (sum(row[key] for row in rows) for key in ("tp", "fp", "fn"))
    return {"stratum": stratum, "images": len(rows),
            "positive_images": sum(row["gt_count"] > 0 for row in rows),
            "negative_images": sum(row["gt_count"] == 0 for row in rows),
            "gt_count": sum(row["gt_count"] for row in rows),
            "pred_count": sum(row["pred_count"] for row in rows),
            "pred_count_all_scores": sum(row["pred_count_all_scores"] for row in rows),
            "tp": tp, "fp": fp, "fn": fn,
            "precision": tp / (tp + fp) if tp + fp else 0.0,
            "recall": tp / (tp + fn) if tp + fn else 0.0,
            "f1": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0.0,
            "fp_on_negative_images": sum(row["fp"] for row in rows if row["gt_count"] == 0)}


def evaluate_detections(samples, predictions: list[dict], confidence_threshold: float = 0.25,
                        iou_threshold: float = 0.5, max_dets: int = 100) -> dict:
    """Evaluate already-selected samples; no filesystem access or split discovery.

    max_dets is COCO's per-image/category AP cap. P/R/F1 counts every supplied
    detection at the fixed confidence threshold; AP uses all supplied scores.
    """
    _real(confidence_threshold, "confidence_threshold", 0, 1)
    _real(iou_threshold, "iou_threshold", 0, 1, inclusive_minimum=False)
    if isinstance(max_dets, bool) or not isinstance(max_dets, Integral) or max_dets < 10:
        raise ValueError("max_dets must be an integer >= 10")
    samples = list(samples)
    indexed = _validate(samples, predictions)
    rows = [_pr_image(sample, indexed[sample.image_id], confidence_threshold, iou_threshold)
            for sample in samples]
    strata = sorted({sample.stratum for sample in samples})
    summaries, classes = [], []
    for stratum in [*strata, "ALL"]:
        selected = samples if stratum == "ALL" else [s for s in samples if s.stratum == stratum]
        selected_rows = rows if stratum == "ALL" else [r for r in rows if r["stratum"] == stratum]
        summary = _summary(selected_rows, stratum)
        map50, map50_95, ap_class = _coco_ap(selected, indexed, int(max_dets))
        summary.update(map50=map50, map50_95=map50_95)
        summaries.append(summary)
        for class_id, (name, (ap50, ap50_95)) in enumerate(zip(CLASSES, ap_class)):
            classes.append({"stratum": stratum, "class_id": class_id, "label": name,
                            "gt_count": sum(label == name for s in selected for label in s.labels),
                            "map50": ap50, "map50_95": ap50_95})
    return {"overall": summaries[-1], "by_stratum": summaries[:-1],
            "by_class": classes, "per_image": rows}
