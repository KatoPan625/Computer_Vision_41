"""Unit tests for TV4 Unified Runner, Visualizer, and Multi-Configuration Suite.

Verifies:
1. Multi-configuration execution across models/variants.
2. Complete generation of comparison CSVs (stratum, class, per-image).
3. Plot generation (grouped bar chart across contrast strata).
4. Detection overlay rendering with TP/FP color coding.
5. Parameter survey execution for Experiment E2.
6. Automatic confidence calibration mechanism.
"""

from dataclasses import dataclass
from pathlib import Path
import shutil
import tempfile
import unittest

import numpy as np

from TV4.src.runner import (
    UnifiedRunner,
    calibrate_confidence_threshold,
    load_official_inner_val_ids,
)
from TV4.src.visualizer import draw_detection_overlay, plot_stratified_comparison


@dataclass(frozen=True)
class MockSample:
    image_id: str
    stratum: str
    width: int
    height: int
    boxes: tuple[tuple[float, float, float, float], ...]
    labels: tuple[str, ...]
    image_path: Path | None = None
    annotation_path: Path | None = None


class RunnerAndVisualizerTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.output_root = Path(self.temp_dir) / "runner_output"

        # 3 mock samples spanning 3 strata
        self.samples = [
            MockSample("img_low", "Tuong_phan_thap", 600, 600, ((10.0, 10.0, 50.0, 50.0),), ("D00",)),
            MockSample("img_med", "Tuong_phan_trung_binh", 600, 600, ((20.0, 20.0, 80.0, 80.0),), ("D10",)),
            MockSample("img_high", "Tuong_phan_cao", 600, 600, ((30.0, 30.0, 90.0, 90.0),), ("D20",)),
        ]

        # 2 different mock prediction sets
        self.preds_a = [
            {"image_id": "img_low", "boxes": [[10.0, 10.0, 50.0, 50.0]], "class_ids": [0], "scores": [0.85]},
            {"image_id": "img_med", "boxes": [[20.0, 20.0, 80.0, 80.0]], "class_ids": [1], "scores": [0.90]},
            {"image_id": "img_high", "boxes": [], "class_ids": [], "scores": []},  # Miss high
        ]

        self.preds_b = [
            {"image_id": "img_low", "boxes": [[10.0, 10.0, 50.0, 50.0]], "class_ids": [0], "scores": [0.95]},
            {"image_id": "img_med", "boxes": [[20.0, 20.0, 80.0, 80.0]], "class_ids": [1], "scores": [0.92]},
            {"image_id": "img_high", "boxes": [[30.0, 30.0, 90.0, 90.0]], "class_ids": [2], "scores": [0.88]},  # Caught high
        ]

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_multi_configuration_runner_outputs_all_csvs_and_plots(self):
        """Verifies multi-config runner saves per-image, per-tier, and comparison CSVs."""
        configs = [
            {"config_id": "Baseline_A", "predictions": self.preds_a, "confidence_threshold": 0.25},
            {"config_id": "Method_P", "predictions": self.preds_b, "confidence_threshold": 0.25},
        ]

        runner = UnifiedRunner(data_root="Du_lieu_thu_nghiem", output_root=self.output_root)
        results = runner.run_multi_configuration(
            samples=self.samples,
            configs=configs,
            generate_plots=True,
            export_overlays=False,
        )

        # 1. Global comparison CSVs
        self.assertTrue(results["comparison_summary"].is_file())
        self.assertTrue(results["comparison_by_class"].is_file())

        # 2. Per-config directories & CSVs
        for cfg_id in ("Baseline_A", "Method_P"):
            cfg_dir = self.output_root / cfg_id
            self.assertTrue((cfg_dir / "summary_by_stratum.csv").is_file())
            self.assertTrue((cfg_dir / "summary_by_class.csv").is_file())
            self.assertTrue((cfg_dir / "per_image.csv").is_file())
            self.assertTrue((cfg_dir / "evaluation_full.json").is_file())

        # 3. Figures
        self.assertTrue(results["figures"]["map50_plot"].is_file())
        self.assertGreater(results["figures"]["map50_plot"].stat().st_size, 1000)
        self.assertTrue(results["figures"]["f1_plot"].is_file())

    def test_detection_overlay_drawing(self):
        """Verifies detection overlay draws bounding boxes without crashing."""
        dummy_img = np.zeros((600, 600, 3), dtype=np.uint8)
        gt_boxes = [(10.0, 10.0, 50.0, 50.0)]
        gt_labels = ["D00"]
        pred_boxes = [(10.0, 10.0, 50.0, 50.0), (100.0, 100.0, 150.0, 150.0)]
        pred_classes = [0, 1]
        pred_scores = [0.95, 0.80]

        overlay = draw_detection_overlay(
            image=dummy_img,
            ground_truth_boxes=gt_boxes,
            ground_truth_labels=gt_labels,
            predicted_boxes=pred_boxes,
            predicted_class_ids=pred_classes,
            predicted_scores=pred_scores,
            confidence_threshold=0.25,
        )

        self.assertEqual(overlay.shape, (600, 600, 3))
        self.assertIsInstance(overlay, np.ndarray)
        # Not completely black since boxes were drawn
        self.assertGreater(np.sum(overlay), 0)

    def test_parameter_survey_e2(self):
        """Verifies parameter survey runner for Experiment E2."""
        runner = UnifiedRunner(data_root="Du_lieu_thu_nghiem", output_root=self.output_root)

        # 1. Parameter survey for confidence_threshold with base_predictions
        survey_res = runner.run_parameter_survey_e2(
            samples=self.samples,
            base_predictions=self.preds_a,
            parameter_name="confidence_threshold",
            parameter_values=[0.1, 0.25, 0.5],
        )

        self.assertTrue(survey_res["survey_csv"].is_file())
        self.assertEqual(len(survey_res["survey_records"]), 3)

        # 2. Parameter survey for model/preprocessing parameters (e.g. clip_limit) without predictions_by_value must raise ValueError
        with self.assertRaises(ValueError) as ctx:
            runner.run_parameter_survey_e2(
                samples=self.samples,
                base_predictions=self.preds_a,
                parameter_name="clip_limit",
                parameter_values=[1, 2, 4],
            )
        self.assertIn("bắt buộc phải nhận 'predictions_by_value'", str(ctx.exception))

        # 3. Parameter survey for clip_limit with predictions_by_value must succeed and produce different results
        survey_clip_res = runner.run_parameter_survey_e2(
            samples=self.samples,
            parameter_name="clip_limit",
            parameter_values=[1, 2, 4],
            predictions_by_value={
                1: self.preds_a,
                2: self.preds_b,
                4: self.preds_a,
            },
            confidence_threshold=0.30,
        )
        self.assertTrue(survey_clip_res["survey_csv"].is_file())
        self.assertEqual(len(survey_clip_res["survey_records"]), 3)
        # Verify that record 1 and record 2 differ because different predictions were evaluated
        rec1 = survey_clip_res["survey_records"][0]
        rec2 = survey_clip_res["survey_records"][1]
        self.assertNotEqual(rec1["tp"], rec2["tp"])

    def test_auto_calibration_requires_18_inner_validation_ids(self):
        """Verifies calibration requires explicit official 18 inner-validation IDs."""
        # 1. Raising ValueError when validation_ids is not passed
        with self.assertRaises(ValueError) as ctx:
            calibrate_confidence_threshold(
                samples=self.samples,
                predictions=self.preds_a,
                candidate_thresholds=[0.1, 0.5, 0.9],
            )
        self.assertIn("bắt buộc phải truyền riêng 18 ID inner-validation", str(ctx.exception))

        # 2. Raising ValueError when invalid IDs are passed
        with self.assertRaises(ValueError) as ctx:
            calibrate_confidence_threshold(
                samples=self.samples,
                predictions=self.preds_a,
                validation_ids=["wrong_id_1", "wrong_id_2"],
            )
        self.assertIn("không khớp với 18 ID inner-validation chính thức", str(ctx.exception))

        # 3. Successful calibration when 18 official inner-validation IDs and matching samples are provided
        official_val_ids = load_official_inner_val_ids()
        self.assertEqual(len(official_val_ids), 18)

        # Build 18 mock samples and predictions matching official IDs
        mock_val_samples = []
        mock_val_preds = []
        for i, val_id in enumerate(sorted(official_val_ids)):
            tier = "Tuong_phan_thap" if i < 6 else ("Tuong_phan_trung_binh" if i < 12 else "Tuong_phan_cao")
            mock_val_samples.append(
                MockSample(val_id, tier, 600, 600, ((10.0, 10.0, 50.0, 50.0),), ("D00",))
            )
            mock_val_preds.append({
                "image_id": val_id,
                "boxes": [[10.0, 10.0, 50.0, 50.0]],
                "class_ids": [0],
                "scores": [0.85],
            })

        best_thresh, trials = calibrate_confidence_threshold(
            samples=mock_val_samples,
            predictions=mock_val_preds,
            candidate_thresholds=[0.1, 0.5, 0.9],
            validation_ids=official_val_ids,
        )
        self.assertIn(best_thresh, [0.1, 0.5, 0.9])
        self.assertEqual(len(trials), 3)

    def test_e1_e3_e4_fixed_cutoff_enforcement(self):
        """Verifies E1, E3, and E4 only accept fixed cutoff (P = 0.30) and reject auto."""
        runner = UnifiedRunner(data_root="Du_lieu_thu_nghiem", output_root=self.output_root)

        # 1. Config with experiment E3 and 'auto' must raise ValueError
        bad_e3_config = [{
            "config_id": "E3_Ablation_Full",
            "experiment": "E3",
            "predictions": self.preds_b,
            "confidence_threshold": "auto",
        }]
        with self.assertRaises(ValueError) as ctx:
            runner.run_multi_configuration(self.samples, bad_e3_config, generate_plots=False, export_overlays=False)
        self.assertIn("chỉ nhận cutoff cố định", str(ctx.exception))

        # 2. Config with config_id prefix E1_ and 'auto' must raise ValueError
        bad_e1_config = [{
            "config_id": "E1_Baseline_A",
            "predictions": self.preds_a,
            "confidence_threshold": "auto",
        }]
        with self.assertRaises(ValueError) as ctx:
            runner.run_multi_configuration(self.samples, bad_e1_config, generate_plots=False, export_overlays=False)
        self.assertIn("chỉ nhận cutoff cố định", str(ctx.exception))

        # 3. Config with E4 and omitted cutoff defaults to fixed 0.30 for P
        e4_config = [{
            "config_id": "E4_Model_P",
            "experiment": "E4",
            "predictions": self.preds_b,
        }]
        res = runner.run_multi_configuration(self.samples, e4_config, generate_plots=False, export_overlays=False)
        per_config_res = res["per_config"]["E4_Model_P"]
        self.assertEqual(per_config_res["confidence_threshold"], 0.30)


if __name__ == "__main__":
    unittest.main()
