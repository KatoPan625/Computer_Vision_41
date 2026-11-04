import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import torch

from src.dataset import Sample
from src.yolo_baseline import predict_yolo, train_yolo


class FakePredictor:
    names = {0: "D00", 1: "D10", 2: "D20"}

    def predict(self, source, **kwargs):
        self.source, self.kwargs = source, kwargs
        boxes = SimpleNamespace(xyxy=torch.tensor([[1., 2., 5., 7.]]),
                                cls=torch.tensor([1.]), conf=torch.tensor([.8]))
        return [SimpleNamespace(boxes=boxes)]


class YOLOBaselineTests(unittest.TestCase):
    def test_prediction_exports_canonical_boxes_classes_and_scores(self):
        model = FakePredictor()
        image = np.zeros((10, 10, 3), dtype=np.uint8)
        result = predict_yolo(model, image)
        self.assertEqual(result["boxes"], [[1, 2, 5, 7]])
        self.assertEqual(result["class_ids"], [1])
        self.assertAlmostEqual(result["scores"][0], .8)
        self.assertEqual((model.kwargs["conf"], model.kwargs["iou"], model.kwargs["max_det"]),
                         (.001, .5, 100))
        self.assertIs(model.source, image)

    def test_clahe_is_applied_once_to_original_inference_input(self):
        model = FakePredictor()
        image = np.zeros((10, 10, 3), dtype=np.uint8)
        processed = np.full_like(image, 10)
        with patch("src.yolo_baseline.apply_clahe", return_value=processed) as transform:
            predict_yolo(model, image, preprocess="clahe")
        transform.assert_called_once_with(image)
        self.assertIs(model.source, processed)
        self.assertFalse(image.any())

    def test_invalid_input_or_class_mapping_is_rejected(self):
        for kwargs in ({"preprocess": "unknown"}, {"imgsz": 0}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                predict_yolo(FakePredictor(), np.zeros((10, 10, 3), dtype=np.uint8), **kwargs)
        model = FakePredictor()
        model.names = {0: "person", 1: "bicycle", 2: "car"}
        with self.assertRaises(ValueError):
            predict_yolo(model, np.zeros((10, 10, 3), dtype=np.uint8))

    def fixture(self, root):
        dataset = root / "derived" / "raw"
        dataset.mkdir(parents=True)
        yaml = dataset / "data.yaml"
        yaml.write_text('path: "' + dataset.as_posix() + '"\ntrain: images/train\nval: images/val\nnames: [D00, D10, D20]\n', encoding="utf-8")
        sample = Sample("val", "Tuong_phan_thap", root / "source" / "val.png",
                        root / "source" / "val.xml", 10, 10, ((1, 2, 5, 7),), ("D00",))
        (dataset.parent / "manifest.json").write_text(json.dumps({
            "split": "Development", "dataset_paths": {"raw": str(yaml)},
            "split_ids": {"train_ids": ["train"], "val_ids": ["val"]}}), encoding="utf-8")
        weights = root / "initial.pt"
        weights.write_bytes(b"initial-fixture")
        return yaml, sample, weights

    def test_training_uses_common_ap50_checkpoint_and_ignores_final_extra_callback(self):
        with TemporaryDirectory(dir=Path(__file__).parent) as directory:
            root = Path(directory)
            yaml, sample, weights = self.fixture(root)
            output = root / "run"

            class TrainerModel:
                def __init__(self):
                    self.callbacks = {}

                def add_callback(self, event, callback):
                    self.callbacks.setdefault(event, []).append(callback)

                def train(self, **kwargs):
                    self.kwargs = kwargs
                    last = output / "weights" / "last.pt"
                    last.parent.mkdir(parents=True)
                    for epoch in range(3):
                        if epoch < 2:
                            last.write_bytes(f"epoch-{epoch}".encode())
                        trainer = SimpleNamespace(epoch=epoch, last=last)
                        for callback in self.callbacks["on_fit_epoch_end"]:
                            callback(trainer)

            model = TrainerModel()
            with patch("src.yolo_baseline.load_yolo", return_value=model):
                with patch("src.yolo_baseline.read_image", return_value=np.zeros((10, 10, 3), dtype=np.uint8)):
                    with patch("src.yolo_baseline.predict_yolo", return_value={"boxes": [], "class_ids": [], "scores": []}):
                        with patch("src.detector_metrics.evaluate_detections", side_effect=[
                                {"overall": {"map50": .2, "map50_95": .1}},
                                {"overall": {"map50": .1, "map50_95": .05}}]):
                            result = train_yolo(yaml, [sample], output, weights, epochs=2)
            self.assertEqual(result["best_epoch"], 1)
            self.assertEqual(result["best_map50"], .2)
            self.assertEqual(Path(result["best_checkpoint"]).read_bytes(), b"epoch-0")
            with Path(result["history_path"]).open(encoding="utf-8-sig", newline="") as stream:
                self.assertEqual(len(list(csv.DictReader(stream))), 2)
            self.assertEqual(model.kwargs["optimizer"], "AdamW")
            self.assertEqual(model.kwargs["freeze"], 10)
            self.assertEqual(model.kwargs["workers"], 0)
            self.assertFalse(model.kwargs["amp"])
            for key in ("mosaic", "mixup", "degrees", "translate", "scale", "hsv_h", "hsv_s", "hsv_v", "fliplr", "flipud"):
                self.assertEqual(model.kwargs[key], 0, key)

    def test_training_rejects_evaluation_manifest_and_existing_output(self):
        with TemporaryDirectory(dir=Path(__file__).parent) as directory:
            root = Path(directory)
            yaml, sample, weights = self.fixture(root)
            with self.assertRaises(FileExistsError):
                train_yolo(yaml, [sample], root, weights)
            manifest = yaml.parent.parent / "manifest.json"
            content = json.loads(manifest.read_text("utf-8"))
            content["split"] = "Evaluation"
            manifest.write_text(json.dumps(content), encoding="utf-8")
            with self.assertRaises(ValueError):
                train_yolo(yaml, [sample], root / "run", weights)


if __name__ == "__main__":
    unittest.main()
