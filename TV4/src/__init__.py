"""TV4 - Evaluator, Unified Runner, and E2 Experiments."""

from .matcher import (
    CLASSES,
    CLASS_TO_ID,
    ID_TO_CLASS,
    box_iou,
    match_image_predictions,
    validate_box,
)
from .evaluator import (
    TV4Evaluator,
    evaluate_dataset,
)
from .metrics import (
    evaluate_detections,
    export_evaluation_csvs,
)

__all__ = [
    "CLASSES",
    "CLASS_TO_ID",
    "ID_TO_CLASS",
    "box_iou",
    "validate_box",
    "match_image_predictions",
    "TV4Evaluator",
    "evaluate_dataset",
    "evaluate_detections",
    "export_evaluation_csvs",
]
