import importlib.util
import math
from pathlib import Path
import unittest

from src.dataset import Sample
from src.detector_metrics import evaluate_detections


def sample(name="positive", boxes=((10, 20, 50, 60),), labels=("D00",), tier="low"):
    return Sample(name, tier, Path(name + ".jpg"), Path(name + ".xml"),
                  100, 80, tuple(boxes), tuple(labels))


def prediction(name="positive", boxes=((10, 20, 50, 60),), classes=(0,), scores=(0.9,)):
    return {"image_id": name, "boxes": [list(box) for box in boxes],
            "class_ids": list(classes), "scores": list(scores)}


class DetectorMetricValidationTests(unittest.TestCase):
    def test_missing_duplicate_unknown_and_misaligned_predictions_are_rejected(self):
        truth = [sample()]
        bad = [[], [prediction(), prediction()], [prediction(name="wrong")],
               [{"image_id": "positive", "boxes": [[10, 20, 50, 60]],
                 "class_ids": [], "scores": [0.9]}]]
        for predictions in bad:
            with self.subTest(predictions=predictions), self.assertRaises(ValueError):
                evaluate_detections(truth, predictions)

    def test_invalid_boxes_classes_scores_and_parameters_are_rejected(self):
        for kwargs in ({"boxes": ((0, 0, 101, 80),)}, {"boxes": ((0, 0, 0, 1),)},
                       {"classes": (3,)}, {"classes": (True,)}, {"classes": (1.0,)},
                       {"scores": (math.nan,)}, {"scores": (1.1,)},
                       {"scores": (True,)}, {"scores": (-0.1,)}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                evaluate_detections([sample()], [prediction(**kwargs)])
        for kwargs in ({"confidence_threshold": -0.1}, {"confidence_threshold": math.nan},
                       {"iou_threshold": 0}, {"max_dets": 0}, {"max_dets": True}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                evaluate_detections([sample()], [prediction()], **kwargs)

    def test_duplicate_sample_ids_and_bad_ground_truth_are_rejected(self):
        for samples in ([sample(), sample()], [sample(boxes=((0, 0, 101, 80),))],
                        [sample(labels=("D40",))], [sample(labels=())]):
            with self.subTest(samples=samples), self.assertRaises(ValueError):
                evaluate_detections(samples, [prediction()])

    def test_empty_population_has_no_defined_ap(self):
        result = evaluate_detections([], [])
        self.assertEqual(result["overall"]["images"], 0)
        self.assertIsNone(result["overall"]["map50"])
        self.assertIsNone(result["overall"]["map50_95"])


@unittest.skipUnless(importlib.util.find_spec("pycocotools"), "pycocotools not installed")
class DetectorMetricCocoTests(unittest.TestCase):
    def test_perfect_predictions_have_ap_one_and_missing_classes_are_na(self):
        result = evaluate_detections([sample()], [prediction()])
        self.assertAlmostEqual(result["overall"]["map50"], 1)
        self.assertAlmostEqual(result["overall"]["map50_95"], 1)
        self.assertEqual((result["overall"]["tp"], result["overall"]["fp"],
                          result["overall"]["fn"]), (1, 0, 0))
        absent = [r for r in result["by_class"] if r["stratum"] == "ALL" and r["class_id"] == 1][0]
        self.assertIsNone(absent["map50"])
        self.assertEqual(absent["gt_count"], 0)

    def test_right_box_wrong_class_is_false_positive_and_false_negative(self):
        result = evaluate_detections([sample()], [prediction(classes=(1,))])
        self.assertEqual((result["overall"]["tp"], result["overall"]["fp"],
                          result["overall"]["fn"]), (0, 1, 1))
        self.assertEqual(result["overall"]["map50"], 0)

    def test_duplicate_predictions_and_negative_images_keep_false_positives(self):
        truth = [sample(), sample("negative", boxes=(), labels=())]
        predictions = [prediction(boxes=((10, 20, 50, 60),) * 2,
                                  classes=(0, 0), scores=(0.9, 0.8)),
                       prediction("negative")]
        result = evaluate_detections(truth, predictions)
        self.assertEqual((result["overall"]["tp"], result["overall"]["fp"],
                          result["overall"]["fn"]), (1, 2, 0))
        self.assertEqual(result["overall"]["negative_images"], 1)
        self.assertEqual(result["overall"]["fp_on_negative_images"], 1)

    def test_empty_detections_have_zero_ap_without_loadres_crash(self):
        result = evaluate_detections([sample()], [prediction(boxes=(), classes=(), scores=())])
        self.assertEqual((result["overall"]["tp"], result["overall"]["fn"]), (0, 1))
        self.assertEqual(result["overall"]["map50"], 0)
        self.assertEqual(result["overall"]["map50_95"], 0)

    def test_ap_uses_low_confidence_detections_but_pr_uses_locked_threshold(self):
        result = evaluate_detections([sample()], [prediction(scores=(0.1,))], confidence_threshold=0.25)
        self.assertAlmostEqual(result["overall"]["map50"], 1)
        self.assertEqual((result["overall"]["tp"], result["overall"]["fn"]), (0, 1))

    def test_overall_ap_is_pooled_not_mean_of_stratum_ap(self):
        truth = [sample("correct", tier="low"), sample("miss1", tier="high"), sample("miss2", tier="high")]
        predictions = [prediction("correct"), prediction("miss1", boxes=(), classes=(), scores=()),
                       prediction("miss2", boxes=(), classes=(), scores=())]
        result = evaluate_detections(truth, predictions)
        self.assertAlmostEqual(result["overall"]["map50"], 34 / 101)
        self.assertNotAlmostEqual(result["overall"]["map50"],
                                  sum(r["map50"] for r in result["by_stratum"]) / 2)

    def test_auxiliary_matching_follows_confidence_not_highest_iou_first(self):
        truth = [sample(boxes=((0, 0, 10, 10), (10, 0, 20, 10)), labels=("D00", "D00"))]
        pred = prediction(boxes=((0, 0, 20, 10), (0, 0, 10, 10)),
                          classes=(0, 0), scores=(0.9, 0.8))
        result = evaluate_detections(truth, [pred])
        self.assertEqual((result["overall"]["tp"], result["overall"]["fp"],
                          result["overall"]["fn"]), (1, 1, 1))


if __name__ == "__main__":
    unittest.main()
