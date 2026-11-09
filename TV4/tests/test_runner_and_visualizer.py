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

from TV4.src.runner import UnifiedRunner, calibrate_confidence_threshold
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
        survey_res = runner.run_parameter_survey_e2(
            samples=self.samples,
            base_predictions=self.preds_a,
            parameter_name="confidence_threshold",
            parameter_values=[0.1, 0.25, 0.5],
        )

        self.assertTrue(survey_res["survey_csv"].is_file())
        self.assertEqual(len(survey_res["survey_records"]), 3)

    def test_auto_calibration(self):
        """Verifies automatic threshold calibration on samples."""
        best_thresh, trials = calibrate_confidence_threshold(
            val_samples=self.samples,
            predictions=self.preds_a,
            candidate_thresholds=[0.1, 0.5, 0.9],
        )

        self.assertIn(best_thresh, [0.1, 0.5, 0.9])
        self.assertEqual(len(trials), 3)


if __name__ == "__main__":
    unittest.main()
