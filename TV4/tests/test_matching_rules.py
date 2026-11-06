"""Unit tests for TV4 matching rules and evaluator.

Covers:
- Metric suitability (Bounding Box vs Mask)
- 1-to-1 greedy matching (TP, FP, FN)
- Duplicate prediction penalization (FP)
- Zero-target (Negative) image handling
- Out-of-scope label filtering
- Stratified evaluation
"""

from dataclasses import dataclass
from pathlib import Path
import unittest

from TV4.src.matcher import (
    CLASSES,
    box_iou,
    match_image_predictions,
    validate_box,
)
from TV4.src.evaluator import (
    TV4Evaluator,
    evaluate_dataset,
)


@dataclass(frozen=True)
class MockSample:
    image_id: str
    stratum: str
    width: int
    height: int
    boxes: tuple[tuple[int, int, int, int], ...]
    labels: tuple[str, ...]


class MatchingRulesTests(unittest.TestCase):
    """Test suite for single-image matching rules."""

    def test_single_ground_truth_exact_match(self):
        """Case 1: Standard 1-to-1 match -> TP=1, FP=0, FN=0."""
        gt_boxes = [(10, 20, 50, 60)]
        gt_labels = ["D00"]
        pred_boxes = [(10, 20, 50, 60)]
        pred_classes = [0]  # D00
        pred_scores = [0.9]

        res = match_image_predictions(
            ground_truth_boxes=gt_boxes,
            ground_truth_labels=gt_labels,
            predicted_boxes=pred_boxes,
            predicted_class_ids=pred_classes,
            predicted_scores=pred_scores,
            confidence_threshold=0.25,
            iou_threshold=0.5,
        )

        self.assertEqual(res["tp"], 1)
        self.assertEqual(res["fp"], 0)
        self.assertEqual(res["fn"], 0)
        self.assertEqual(res["precision"], 1.0)
        self.assertEqual(res["recall"], 1.0)
        self.assertEqual(res["f1"], 1.0)
        self.assertEqual(res["gt_count"], res["tp"] + res["fn"])
        self.assertEqual(res["pred_details"][0]["status"], "TP")

    def test_right_box_wrong_class_yields_fp_and_fn(self):
        """Case 2: Exact coordinate overlap but wrong class -> TP=0, FP=1, FN=1."""
        gt_boxes = [(10, 20, 50, 60)]
        gt_labels = ["D00"]
        pred_boxes = [(10, 20, 50, 60)]
        pred_classes = [1]  # D10 (different class)
        pred_scores = [0.95]

        res = match_image_predictions(
            gt_boxes, gt_labels, pred_boxes, pred_classes, pred_scores,
            confidence_threshold=0.25, iou_threshold=0.5
        )

        self.assertEqual(res["tp"], 0)
        self.assertEqual(res["fp"], 1)
        self.assertEqual(res["fn"], 1)
        self.assertEqual(res["precision"], 0.0)
        self.assertEqual(res["recall"], 0.0)
        self.assertEqual(res["f1"], 0.0)
        self.assertEqual(res["gt_count"], res["tp"] + res["fn"])
        self.assertEqual(res["pred_details"][0]["status"], "FP")

    def test_duplicate_predictions_penalized_as_fp(self):
        """Case 3: Multiple predictions covering the same GT.

        Higher score gets TP, lower score gets FP (duplicate detection reason).
        """
        gt_boxes = [(10, 20, 50, 60)]
        gt_labels = ["D00"]
        # Two predictions on the same GT
        pred_boxes = [(10, 20, 50, 60), (12, 22, 52, 62)]
        pred_classes = [0, 0]
        pred_scores = [0.85, 0.95]  # The second pred has higher score

        res = match_image_predictions(
            gt_boxes, gt_labels, pred_boxes, pred_classes, pred_scores,
            confidence_threshold=0.25, iou_threshold=0.5
        )

        self.assertEqual(res["tp"], 1)
        self.assertEqual(res["fp"], 1)
        self.assertEqual(res["fn"], 0)
        self.assertEqual(res["gt_count"], res["tp"] + res["fn"])

        # Check pred details: the one with 0.95 is TP, the one with 0.85 is duplicate FP
        tp_pred = next(p for p in res["pred_details"] if p["status"] == "TP")
        fp_pred = next(p for p in res["pred_details"] if p["status"] == "FP")

        self.assertEqual(tp_pred["score"], 0.95)
        self.assertEqual(fp_pred["score"], 0.85)
        self.assertIn("Duplicate", fp_pred["reason"])

    def test_low_iou_prediction_fails_matching(self):
        """Case 4: Prediction overlaps GT with IoU < 0.5 -> TP=0, FP=1, FN=1."""
        gt_boxes = [(0, 0, 100, 100)]
        gt_labels = ["D20"]
        # Overlaps only by 30% area
        pred_boxes = [(50, 0, 150, 100)]
        pred_classes = [2]  # D20
        pred_scores = [0.8]

        res = match_image_predictions(
            gt_boxes, gt_labels, pred_boxes, pred_classes, pred_scores,
            confidence_threshold=0.25, iou_threshold=0.5
        )

        self.assertEqual(res["tp"], 0)
        self.assertEqual(res["fp"], 1)
        self.assertEqual(res["fn"], 1)
        self.assertEqual(res["gt_count"], res["tp"] + res["fn"])
        self.assertIn("Low IoU", res["pred_details"][0]["reason"])

    def test_negative_image_with_no_predictions(self):
        """Case 5a: Zero-target image with no predictions -> Perfect True Negative (TP=0, FP=0, FN=0)."""
        res = match_image_predictions(
            ground_truth_boxes=[],
            ground_truth_labels=[],
            predicted_boxes=[],
            predicted_class_ids=[],
            predicted_scores=[],
            confidence_threshold=0.25,
            iou_threshold=0.5,
        )

        self.assertEqual(res["gt_count"], 0)
        self.assertEqual(res["pred_count"], 0)
        self.assertEqual(res["tp"], 0)
        self.assertEqual(res["fp"], 0)
        self.assertEqual(res["fn"], 0)
        self.assertTrue(res["is_negative_image"])
        self.assertEqual(res["fp_on_negative_image"], 0)

    def test_negative_image_with_false_alarms(self):
        """Case 5b: Zero-target image with predictions -> All predictions are FP (False Alarms)."""
        pred_boxes = [(10, 10, 50, 50), (60, 60, 100, 100)]
        pred_classes = [0, 1]
        pred_scores = [0.7, 0.8]

        res = match_image_predictions(
            ground_truth_boxes=[],
            ground_truth_labels=[],
            predicted_boxes=pred_boxes,
            predicted_class_ids=pred_classes,
            predicted_scores=pred_scores,
            confidence_threshold=0.25,
            iou_threshold=0.5,
        )

        self.assertEqual(res["gt_count"], 0)
        self.assertEqual(res["pred_count"], 2)
        self.assertEqual(res["tp"], 0)
        self.assertEqual(res["fp"], 2)
        self.assertEqual(res["fn"], 0)
        self.assertTrue(res["is_negative_image"])
        self.assertEqual(res["fp_on_negative_image"], 2)
        for p in res["pred_details"]:
            self.assertEqual(p["status"], "FP")
            self.assertIn("zero-target", p["reason"])

    def test_out_of_scope_labels_ignored_in_ground_truth(self):
        """Case 6: GT contains out-of-scope labels (e.g. D40, D50).

        These must NOT match target predictions. If a prediction overlaps them, it becomes FP.
        """
        gt_boxes = [(10, 20, 50, 60), (100, 100, 200, 200)]
        gt_labels = ["D40", "D50"]  # Lane blur and Manhole - both out of scope!

        pred_boxes = [(10, 20, 50, 60)]
        pred_classes = [0]  # Predicts D00 on top of D40
        pred_scores = [0.9]

        res = match_image_predictions(
            gt_boxes, gt_labels, pred_boxes, pred_classes, pred_scores,
            confidence_threshold=0.25, iou_threshold=0.5
        )

        self.assertEqual(res["gt_count"], 0)  # Target GT count is 0
        self.assertEqual(res["tp"], 0)
        self.assertEqual(res["fp"], 1)
        self.assertEqual(res["fn"], 0)

    def test_confidence_threshold_filtering(self):
        """Case 7: Prediction below confidence threshold is ignored."""
        gt_boxes = [(10, 20, 50, 60)]
        gt_labels = ["D00"]
        pred_boxes = [(10, 20, 50, 60)]
        pred_classes = [0]
        pred_scores = [0.20]  # Below threshold 0.25

        res = match_image_predictions(
            gt_boxes, gt_labels, pred_boxes, pred_classes, pred_scores,
            confidence_threshold=0.25, iou_threshold=0.5
        )

        self.assertEqual(res["pred_count"], 0)
        self.assertEqual(res["pred_count_all_scores"], 1)
        self.assertEqual(res["tp"], 0)
        self.assertEqual(res["fp"], 0)
        self.assertEqual(res["fn"], 1)  # Missed because score was too low


class EvaluatorDatasetTests(unittest.TestCase):
    """Test suite for dataset-level and stratified evaluation."""

    def test_stratified_evaluation_with_negatives_and_duplicates(self):
        # 3 samples: 1 low contrast (positive), 1 medium contrast (negative), 1 high contrast (positive)
        samples = [
            MockSample("img_low", "Tuong_phan_thap", 600, 600, ((10, 10, 50, 50),), ("D00",)),
            MockSample("img_med", "Tuong_phan_trung_binh", 600, 600, (), ()),  # negative image
            MockSample("img_high", "Tuong_phan_cao", 600, 600, ((20, 20, 80, 80),), ("D10",)),
        ]

        predictions = [
            # Low: 1 TP, 1 duplicate FP
            {"image_id": "img_low", "boxes": [[10, 10, 50, 50], [12, 12, 48, 48]], "class_ids": [0, 0], "scores": [0.9, 0.8]},
            # Med: 1 FP on negative image
            {"image_id": "img_med", "boxes": [[100, 100, 150, 150]], "class_ids": [1], "scores": [0.7]},
            # High: 1 TP
            {"image_id": "img_high", "boxes": [[20, 20, 80, 80]], "class_ids": [1], "scores": [0.85]},
        ]

        evaluator = TV4Evaluator(confidence_threshold=0.25, iou_threshold=0.5)
        res = evaluator.evaluate(samples, predictions)

        overall = res["overall"]
        self.assertEqual(overall["images"], 3)
        self.assertEqual(overall["positive_images"], 2)
        self.assertEqual(overall["negative_images"], 1)
        self.assertEqual(overall["gt_count"], 2)
        self.assertEqual(overall["pred_count"], 4)
        self.assertEqual(overall["tp"], 2)
        self.assertEqual(overall["fp"], 2)
        self.assertEqual(overall["fn"], 0)
        self.assertEqual(overall["fp_on_negative_images"], 1)
        self.assertEqual(overall["precision"], 2 / 4)
        self.assertEqual(overall["recall"], 1.0)
        self.assertAlmostEqual(overall["f1"], 2 * 0.5 * 1.0 / 1.5)

        # Check by_stratum
        strata_map = {s["stratum"]: s for s in res["by_stratum"]}
        self.assertIn("Tuong_phan_thap", strata_map)
        self.assertIn("Tuong_phan_trung_binh", strata_map)
        self.assertIn("Tuong_phan_cao", strata_map)

        self.assertEqual(strata_map["Tuong_phan_thap"]["tp"], 1)
        self.assertEqual(strata_map["Tuong_phan_thap"]["fp"], 1)
        self.assertEqual(strata_map["Tuong_phan_trung_binh"]["fp_on_negative_images"], 1)
        self.assertEqual(strata_map["Tuong_phan_cao"]["tp"], 1)
        self.assertEqual(strata_map["Tuong_phan_cao"]["fp"], 0)


if __name__ == "__main__":
    unittest.main()
