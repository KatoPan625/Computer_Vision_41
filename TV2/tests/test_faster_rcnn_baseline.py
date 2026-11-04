from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
import torch

from src.dataset import Sample
from src.faster_rcnn_baseline import image_to_tensor, make_target, predict_faster, train_faster


def sample(root, image_id="road", labels=("D00", "D20"), boxes=((1, 2, 5, 7), (3, 4, 8, 9))):
    return Sample(image_id, "Tuong_phan_thap", root / f"{image_id}.png",
                  root / f"{image_id}.xml", 10, 10, boxes, labels)


class FasterRCNNBaselineTests(unittest.TestCase):
    def test_target_maps_three_classes_after_background(self):
        target = make_target(sample(Path("unused")))
        self.assertEqual(target["labels"].tolist(), [1, 3])
        self.assertEqual(target["boxes"].dtype, torch.float32)
        self.assertEqual(target["labels"].dtype, torch.int64)
        self.assertEqual(target["boxes"].tolist(), [[1, 2, 5, 7], [3, 4, 8, 9]])

    def test_negative_target_has_correct_empty_shapes(self):
        target = make_target(sample(Path("unused"), boxes=(), labels=()))
        self.assertEqual(tuple(target["boxes"].shape), (0, 4))
        self.assertEqual(tuple(target["labels"].shape), (0,))

    def test_bgr_uint8_converts_to_rgb_float_without_mutating_input(self):
        image = np.array([[[10, 20, 30]]], dtype=np.uint8)
        tensor = image_to_tensor(image)
        np.testing.assert_array_equal(image, [[[10, 20, 30]]])
        torch.testing.assert_close(tensor[:, 0, 0], torch.tensor([30, 20, 10]) / 255)
        for bad in (np.zeros((2, 2)), np.zeros((0, 2, 3), dtype=np.uint8)):
            with self.assertRaises(ValueError):
                image_to_tensor(bad)

    def test_inference_exports_original_boxes_scores_and_zero_based_classes(self):
        class Model:
            def eval(self):
                return self

            def __call__(self, images):
                self.input = images[0]
                return [{"boxes": torch.tensor([[1., 2., 5., 7.], [3., 4., 8., 9.]]),
                         "labels": torch.tensor([1, 3]), "scores": torch.tensor([.9, .6])}]

        model = Model()
        prediction = predict_faster(model, np.zeros((10, 10, 3), dtype=np.uint8))
        self.assertEqual(prediction["class_ids"], [0, 2])
        self.assertEqual(prediction["boxes"], [[1, 2, 5, 7], [3, 4, 8, 9]])
        self.assertEqual(tuple(model.input.shape), (3, 10, 10))
        self.assertAlmostEqual(prediction["scores"][0], .9, places=6)

    def test_output_inside_source_or_overwrite_is_rejected_before_loading_images(self):
        with TemporaryDirectory(dir=Path(__file__).parent) as directory:
            root = Path(directory)
            items = [sample(root / "data", "train"), sample(root / "data", "val")]
            for output in (root / "data" / "output", root):
                with self.subTest(output=output), self.assertRaises((ValueError, FileExistsError)):
                    train_faster(items, ["train"], ["val"], output, root / "missing.pt")

    def test_overlapping_or_unknown_ids_rejected_before_training(self):
        with TemporaryDirectory(dir=Path(__file__).parent) as directory:
            root = Path(directory)
            items = [sample(root / "data", "train"), sample(root / "data", "val")]
            for train, val in ((["train"], ["train"]), (["missing"], ["val"])):
                with self.subTest(train=train, val=val), self.assertRaises(ValueError):
                    train_faster(items, train, val, root / "new", root / "missing.pt")


if __name__ == "__main__":
    unittest.main()
