"""Comprehensive unit and regression tests for TV4 shared metrics module.

Covers:
1. Known ground truth (mathematically pre-calculated exact metrics and PR curve)
2. Empty cases (empty dataset, empty model detections, zero-target images, missing classes)
3. Duplicate predictions (greedy confidence assignment and duplicate FP penalization)
4. Input validation and data safety guards
5. CSV and JSON export verification
"""

from dataclasses import dataclass
import math
from pathlib import Path
import shutil
import tempfile
import unittest

from TV4.src.metrics import evaluate_detections, export_evaluation_csvs
from TV4.src.matcher import CLASSES


@dataclass(frozen=True)
class ToySample:
    image_id: str
    stratum: str
    width: int
    height: int
    boxes: tuple[tuple[float, float, float, float], ...]
    labels: tuple[str, ...]


class KnownGroundTruthTests(unittest.TestCase):
    """Tests evaluating scenarios with mathematically pre-calculated exact answers."""

    def test_perfect_predictions_yield_maximum_metrics(self):
        """Case 1a: Perfect Detector.

        2 samples, 1 GT each. 2 exact predictions with score > 0.9.
        Expected: TP=2, FP=0, FN=0, P=1.0, R=1.0, F1=1.0, mAP50=1.0, mAP50-95=1.0.
        """
        samples = [
            ToySample("img_low", "Tuong_phan_thap", 600, 600, ((10.0, 10.0, 50.0, 50.0),), ("D00",)),
            ToySample("img_high", "Tuong_phan_cao", 600, 600, ((20.0, 20.0, 80.0, 80.0),), ("D10",)),
        ]
        predictions = [
            {"image_id": "img_low", "boxes": [[10.0, 10.0, 50.0, 50.0]], "class_ids": [0], "scores": [0.95]},
            {"image_id": "img_high", "boxes": [[20.0, 20.0, 80.0, 80.0]], "class_ids": [1], "scores": [0.90]},
        ]

        res = evaluate_detections(samples, predictions, confidence_threshold=0.25, iou_threshold=0.5)
        overall = res["overall"]

        self.assertEqual(overall["images"], 2)
        self.assertEqual(overall["positive_images"], 2)
        self.assertEqual(overall["negative_images"], 0)
        self.assertEqual(overall["gt_count"], 2)
        self.assertEqual(overall["pred_count"], 2)
        self.assertEqual(overall["tp"], 2)
        self.assertEqual(overall["fp"], 0)
        self.assertEqual(overall["fn"], 0)
        self.assertEqual(overall["precision"], 1.0)
        self.assertEqual(overall["recall"], 1.0)
        self.assertEqual(overall["f1"], 1.0)
        self.assertAlmostEqual(overall["map50"], 1.0)
        self.assertAlmostEqual(overall["map50_95"], 1.0)

        # Class breakdown: D00 AP=1.0, D10 AP=1.0, D20 AP=None (no D20 GT)
        class_map = {c["label"]: c for c in res["by_class"] if c["stratum"] == "ALL"}
        self.assertAlmostEqual(class_map["D00"]["map50"], 1.0)
        self.assertAlmostEqual(class_map["D10"]["map50"], 1.0)
        self.assertIsNone(class_map["D20"]["map50"])

    def test_hand_calculated_pr_curve_and_101_point_ap(self):
        """Case 1b: Exact Hand-Calculated Toy PR Curve & AP.

        1 sample, 2 GT boxes of class D00.
        4 predictions (2 correct, 1 duplicate FP, 1 background FP):
          P1: score 0.9 -> matches GT1 -> TP  (R=0.5, P=1.0)
          P2: score 0.8 -> overlaps GT1 -> duplicate FP (R=0.5, P=0.5)
          P3: score 0.7 -> matches GT2 -> TP  (R=1.0, P=2/3)
          P4: score 0.6 -> overlaps no GT -> FP (R=1.0, P=2/4=0.5)

        101-point AP calculation:
          - for r in [0.00, 0.50] (51 points): max P is 1.0
          - for r in [0.51, 1.00] (50 points): max P is 2/3
          AP = (51 * 1.0 + 50 * (2/3)) / 101 = (51 + 33.333333) / 101 = 84.333333 / 101 ~= 0.8349835
        """
        samples = [
            ToySample(
                image_id="img_toy",
                stratum="Tuong_phan_trung_binh",
                width=600,
                height=600,
                boxes=((0.0, 0.0, 10.0, 10.0), (20.0, 20.0, 30.0, 30.0)),
                labels=("D00", "D00"),
            )
        ]
        predictions = [
            {
                "image_id": "img_toy",
                "boxes": [
                    [0.0, 0.0, 10.0, 10.0],    # P1 (score 0.9)
                    [0.0, 0.0, 10.0, 10.0],    # P2 (score 0.8 - duplicate)
                    [20.0, 20.0, 30.0, 30.0],  # P3 (score 0.7)
                    [50.0, 50.0, 60.0, 60.0],  # P4 (score 0.6 - background)
                ],
                "class_ids": [0, 0, 0, 0],
                "scores": [0.9, 0.8, 0.7, 0.6],
            }
        ]

        res = evaluate_detections(samples, predictions, confidence_threshold=0.25, iou_threshold=0.5)
        overall = res["overall"]

        # Verification of operational point metrics (all 4 predictions >= 0.25)
        self.assertEqual(overall["tp"], 2)
        self.assertEqual(overall["fp"], 2)
        self.assertEqual(overall["fn"], 0)
        self.assertEqual(overall["precision"], 2 / 4)
        self.assertEqual(overall["recall"], 1.0)
        self.assertAlmostEqual(overall["f1"], 2 * 0.5 * 1.0 / 1.5)

        # Exact check of 101-point interpolated AP
        expected_ap = (51 * 1.0 + 50 * (2.0 / 3.0)) / 101.0
        self.assertAlmostEqual(overall["map50"], expected_ap, places=5)

    def test_right_box_wrong_class_isolated(self):
        """Case 1c: Right Box, Wrong Class.

        Pred matches GT coordinates exactly but class_id is different.
        Expected: TP=0, FP=1, FN=1, AP=0.0.
        """
        samples = [ToySample("img_cls", "Tuong_phan_thap", 600, 600, ((10.0, 10.0, 50.0, 50.0),), ("D00",))]
        predictions = [
            {"image_id": "img_cls", "boxes": [[10.0, 10.0, 50.0, 50.0]], "class_ids": [1], "scores": [0.99]}
        ]

        res = evaluate_detections(samples, predictions, confidence_threshold=0.25, iou_threshold=0.5)
        overall = res["overall"]

        self.assertEqual(overall["tp"], 0)
        self.assertEqual(overall["fp"], 1)
        self.assertEqual(overall["fn"], 1)
        self.assertEqual(overall["precision"], 0.0)
        self.assertEqual(overall["recall"], 0.0)
        self.assertEqual(overall["f1"], 0.0)
        self.assertEqual(overall["map50"], 0.0)


class EmptyCasesTests(unittest.TestCase):
    """Tests evaluating edge cases involving empty inputs, empty detections, zero-target images."""

    def test_empty_dataset_returns_clean_none_ap(self):
        """Case 2a: Empty Dataset (0 samples).

        Expected: images=0, map50=None, map50_95=None, no crash.
        """
        res = evaluate_detections([], [])
        overall = res["overall"]

        self.assertEqual(overall["images"], 0)
        self.assertEqual(overall["gt_count"], 0)
        self.assertEqual(overall["pred_count"], 0)
        self.assertIsNone(overall["map50"])
        self.assertIsNone(overall["map50_95"])
        self.assertEqual(len(res["by_stratum"]), 0)

    def test_empty_predictions_from_model_handled_cleanly(self):
        """Case 2b: Model outputs 0 predictions across all images.

        Expected: TP=0, FP=0, FN=Total_GT, Recall=0.0, AP=0.0, no crash.
        """
        samples = [
            ToySample("img_1", "Tuong_phan_thap", 600, 600, ((10.0, 10.0, 40.0, 40.0),), ("D00",)),
            ToySample("img_2", "Tuong_phan_cao", 600, 600, ((20.0, 20.0, 50.0, 50.0), (50.0, 50.0, 80.0, 80.0)), ("D10", "D20")),
        ]
        # Model returns empty predictions for both images
        predictions = [
            {"image_id": "img_1", "boxes": [], "class_ids": [], "scores": []},
            {"image_id": "img_2", "boxes": [], "class_ids": [], "scores": []},
        ]

        res = evaluate_detections(samples, predictions, confidence_threshold=0.25, iou_threshold=0.5)
        overall = res["overall"]

        self.assertEqual(overall["images"], 2)
        self.assertEqual(overall["gt_count"], 3)
        self.assertEqual(overall["pred_count"], 0)
        self.assertEqual(overall["tp"], 0)
        self.assertEqual(overall["fp"], 0)
        self.assertEqual(overall["fn"], 3)
        self.assertEqual(overall["recall"], 0.0)
        self.assertEqual(overall["precision"], 0.0)
        self.assertEqual(overall["f1"], 0.0)
        self.assertEqual(overall["map50"], 0.0)
        self.assertEqual(overall["map50_95"], 0.0)

    def test_negative_image_clean_vs_false_alarms(self):
        """Case 2c: Zero-target (Negative) images.

        Clean road (no pred) -> Perfect True Negative (TP=0, FP=0, FN=0).
        Clean road (with false alarms) -> All predictions are FP, fp_on_negative_images counted.
        """
        samples = [
            ToySample("clean_1", "Tuong_phan_thap", 600, 600, (), ()),
            ToySample("clean_2", "Tuong_phan_cao", 600, 600, (), ()),
        ]
        predictions = [
            # clean_1 has no predictions -> Perfect TN
            {"image_id": "clean_1", "boxes": [], "class_ids": [], "scores": []},
            # clean_2 has 2 false alarm predictions -> both are FP
            {"image_id": "clean_2", "boxes": [[10.0, 10.0, 40.0, 40.0], [50.0, 50.0, 80.0, 80.0]], "class_ids": [0, 1], "scores": [0.8, 0.7]},
        ]

        res = evaluate_detections(samples, predictions, confidence_threshold=0.25, iou_threshold=0.5)
        overall = res["overall"]

        self.assertEqual(overall["negative_images"], 2)
        self.assertEqual(overall["positive_images"], 0)
        self.assertEqual(overall["gt_count"], 0)
        self.assertEqual(overall["pred_count"], 2)
        self.assertEqual(overall["tp"], 0)
        self.assertEqual(overall["fp"], 2)
        self.assertEqual(overall["fn"], 0)
        self.assertEqual(overall["fp_on_negative_images"], 2)

    def test_missing_class_reported_as_none_and_not_diluting_mean(self):
        """Case 2d: Missing Class in Dataset.

        Dataset has only D00 (100% perfect). D10 and D20 have 0 GT.
        Expected: D10 and D20 AP is None; overall mAP is 1.0 (mean over defined classes only).
        """
        samples = [
            ToySample("img_only_d00", "Tuong_phan_thap", 600, 600, ((10.0, 10.0, 50.0, 50.0),), ("D00",))
        ]
        predictions = [
            {"image_id": "img_only_d00", "boxes": [[10.0, 10.0, 50.0, 50.0]], "class_ids": [0], "scores": [0.95]}
        ]

        res = evaluate_detections(samples, predictions)
        overall = res["overall"]

        self.assertEqual(overall["gt_count"], 1)
        self.assertEqual(overall["tp"], 1)
        self.assertAlmostEqual(overall["map50"], 1.0)

        classes_map = {c["label"]: c for c in res["by_class"] if c["stratum"] == "ALL"}
        self.assertAlmostEqual(classes_map["D00"]["map50"], 1.0)
        self.assertIsNone(classes_map["D10"]["map50"])
        self.assertIsNone(classes_map["D20"]["map50"])


class DuplicatePredictionTests(unittest.TestCase):
    """Tests evaluating duplicate prediction penalization and greedy priority."""

    def test_three_duplicate_predictions_on_single_gt(self):
        """Case 3a: 3 detections on single GT with scores 0.92, 0.75, 0.45.

        Highest score gets TP, remaining two get FP with duplicate reason.
        Summary: TP=1, FP=2, FN=0.
        """
        samples = [
            ToySample("img_dup", "Tuong_phan_cao", 600, 600, ((10.0, 10.0, 50.0, 50.0),), ("D20",))
        ]
        predictions = [
            {
                "image_id": "img_dup",
                "boxes": [
                    [10.0, 10.0, 50.0, 50.0],
                    [10.0, 10.0, 50.0, 50.0],
                    [10.0, 10.0, 50.0, 50.0],
                ],
                "class_ids": [2, 2, 2],
                "scores": [0.75, 0.92, 0.45],  # Score 0.92 is in the middle of list
            }
        ]

        res = evaluate_detections(samples, predictions, confidence_threshold=0.25, iou_threshold=0.5)
        overall = res["overall"]

        self.assertEqual(overall["tp"], 1)
        self.assertEqual(overall["fp"], 2)
        self.assertEqual(overall["fn"], 0)
        self.assertEqual(overall["gt_count"], overall["tp"] + overall["fn"])

        # Check per_image details
        per_img = res["per_image"][0]
        tp_det = next(d for d in per_img["pred_details"] if d["status"] == "TP")
        fp_dets = [d for d in per_img["pred_details"] if d["status"] == "FP"]

        self.assertEqual(tp_det["score"], 0.92)
        self.assertEqual(len(fp_dets), 2)
        for d in fp_dets:
            self.assertIn("Duplicate", d["reason"])

    def test_duplicate_below_confidence_threshold_filtered(self):
        """Case 3b: Detections below confidence threshold do not participate in operational matching."""
        samples = [
            ToySample("img_sub", "Tuong_phan_thap", 600, 600, ((10.0, 10.0, 50.0, 50.0),), ("D00",))
        ]
        predictions = [
            {
                "image_id": "img_sub",
                "boxes": [
                    [10.0, 10.0, 50.0, 50.0],
                    [10.0, 10.0, 50.0, 50.0],
                ],
                "class_ids": [0, 0],
                "scores": [0.90, 0.15],  # 0.15 is below 0.25
            }
        ]

        res = evaluate_detections(samples, predictions, confidence_threshold=0.25, iou_threshold=0.5)
        overall = res["overall"]

        self.assertEqual(overall["pred_count_all_scores"], 2)
        self.assertEqual(overall["pred_count"], 1)
        self.assertEqual(overall["tp"], 1)
        self.assertEqual(overall["fp"], 0)
        self.assertEqual(overall["fn"], 0)

    def test_two_adjacent_gts_with_greedy_matching(self):
        """Case 3c: Two adjacent GTs and two predictions."""
        samples = [
            ToySample(
                "img_adj", "Tuong_phan_trung_binh", 600, 600,
                ((10.0, 10.0, 50.0, 50.0), (60.0, 10.0, 100.0, 50.0)),
                ("D10", "D10"),
            )
        ]
        predictions = [
            {
                "image_id": "img_adj",
                "boxes": [
                    [10.0, 10.0, 50.0, 50.0],    # Matches GT1
                    [60.0, 10.0, 100.0, 50.0],  # Matches GT2
                ],
                "class_ids": [1, 1],
                "scores": [0.85, 0.90],
            }
        ]

        res = evaluate_detections(samples, predictions, confidence_threshold=0.25, iou_threshold=0.5)
        overall = res["overall"]

        self.assertEqual(overall["tp"], 2)
        self.assertEqual(overall["fp"], 0)
        self.assertEqual(overall["fn"], 0)


class InputValidationAndGuardsTests(unittest.TestCase):
    """Tests evaluating input validation error handling and file exports."""

    def test_reject_mismatched_image_ids_and_malformed_records(self):
        """Case 4a: Robustness against missing predictions or extra prediction IDs."""
        samples = [ToySample("img_a", "Tuong_phan_thap", 600, 600, (), ())]

        # Mismatched ID
        with self.assertRaises(ValueError):
            evaluate_detections(samples, [{"image_id": "img_b", "boxes": [], "class_ids": [], "scores": []}])

        # Missing prediction list
        with self.assertRaises(ValueError):
            evaluate_detections(samples, [])

        # Negative scores or > 1 scores
        with self.assertRaises(ValueError):
            evaluate_detections(samples, [{"image_id": "img_a", "boxes": [[1, 1, 10, 10]], "class_ids": [0], "scores": [1.2]}])

        # Out-of-bounds box
        with self.assertRaises(ValueError):
            evaluate_detections(samples, [{"image_id": "img_a", "boxes": [[1, 1, 700, 10]], "class_ids": [0], "scores": [0.9]}])

    def test_missing_pycocotools_raises_import_error(self):
        """Case 4c: Verifies evaluator strictly requires pycocotools 2.0.11."""
        from unittest.mock import patch

        samples = [
            ToySample("img_1", "Tuong_phan_thap", 600, 600, ((10.0, 10.0, 50.0, 50.0),), ("D00",)),
        ]
        predictions = [
            {"image_id": "img_1", "boxes": [[10.0, 10.0, 50.0, 50.0]], "class_ids": [0], "scores": [0.9]},
        ]

        with patch("importlib.util.find_spec", return_value=None):
            with self.assertRaises(ImportError) as ctx:
                evaluate_detections(samples, predictions)
            self.assertEqual(str(ctx.exception), "Cần pycocotools 2.0.11")

    def test_export_csvs_and_json(self):
        """Case 4b: Verifies CSV and JSON export utility."""
        samples = [
            ToySample("img_1", "Tuong_phan_thap", 600, 600, ((10.0, 10.0, 50.0, 50.0),), ("D00",)),
            ToySample("img_2", "Tuong_phan_cao", 600, 600, (), ()),
        ]
        predictions = [
            {"image_id": "img_1", "boxes": [[10.0, 10.0, 50.0, 50.0]], "class_ids": [0], "scores": [0.9]},
            {"image_id": "img_2", "boxes": [], "class_ids": [], "scores": []},
        ]

        res = evaluate_detections(samples, predictions)

        temp_dir = tempfile.mkdtemp()
        try:
            paths = export_evaluation_csvs(res, temp_dir)
            self.assertTrue(paths["overall"].is_file())
            self.assertTrue(paths["by_stratum"].is_file())
            self.assertTrue(paths["by_class"].is_file())
            self.assertTrue(paths["per_image"].is_file())
            self.assertTrue(paths["json"].is_file())
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
