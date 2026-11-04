"""Validated intersection-over-union for original-image half-open boxes."""

from collections.abc import Sequence
from math import isfinite
from numbers import Real


def _validate_box(box: Sequence[float]) -> Sequence[float]:
    if isinstance(box, (str, bytes)) or not isinstance(box, Sequence) or len(box) != 4:
        raise ValueError("A box must contain four numeric coordinates")
    if any(isinstance(value, bool) or not isinstance(value, Real) or not isfinite(value)
           for value in box):
        raise ValueError("Box coordinates must be finite numbers")
    x1, y1, x2, y2 = box
    if x1 < 0 or y1 < 0 or x2 <= x1 or y2 <= y1:
        raise ValueError("Boxes must have nonnegative origins and positive width and height")
    return box


def box_iou(a: Sequence[float], b: Sequence[float]) -> float:
    """Return intersection over union for two valid half-open boxes."""
    ax1, ay1, ax2, ay2 = _validate_box(a)
    bx1, by1, bx2, by2 = _validate_box(b)
    intersection = max(0, min(ax2, bx2) - max(ax1, bx1)) * max(
        0, min(ay2, by2) - max(ay1, by1)
    )
    union = (ax2 - ax1) * (ay2 - ay1) + (bx2 - bx1) * (by2 - by1) - intersection
    return intersection / union
