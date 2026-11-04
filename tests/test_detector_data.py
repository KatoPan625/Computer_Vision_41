from dataclasses import replace
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from src.image_io import read_image, write_image
from src.dataset import Sample
from src.detector_data import apply_clahe, create_inner_split, prepare_development, to_yolo_labels


class DetectorDataTests(unittest.TestCase):
    @staticmethod
    def sample(identifier="example", tier="tier", labels=("D10",), boxes=((10, 20, 50, 60),)):
        return Sample(identifier, tier, Path(identifier + ".png"), Path(identifier + ".xml"),
                      100, 80, boxes, labels)

    def test_yolo_conversion_round_trip_and_empty_labels(self):
        sample = self.sample()
        values = to_yolo_labels(sample).split()
        self.assertEqual(values, ["1", "0.3", "0.5", "0.4", "0.5"])
        _, x, y, width, height = map(float, values)
        np.testing.assert_allclose([(x - width / 2) * 100, (y - height / 2) * 80,
                                    (x + width / 2) * 100, (y + height / 2) * 80],
                                   [10, 20, 50, 60], rtol=0, atol=1e-10)
        self.assertEqual(to_yolo_labels(self.sample(labels=(), boxes=())), "")
        with self.assertRaises(ValueError):
            to_yolo_labels(self.sample(labels=("D40",)))

    def test_split_is_disjoint_deterministic_stratified_and_keeps_negative_validation(self):
        samples = [self.sample(f"{tier}_{index}", tier, labels=(() if index == 0 else ("D00", "D10", "D20")),
                               boxes=(() if index == 0 else ((10, 20, 50, 60),) * 3))
                   for tier in ("low", "mid", "high") for index in range(4)]
        split = create_inner_split(samples, val_per_tier=2)
        self.assertEqual(split, create_inner_split(list(reversed(samples)), val_per_tier=2))
        self.assertEqual(len(split["val_ids"]), 6)
        self.assertEqual(len(split["train_ids"]), 6)
        self.assertFalse(set(split["val_ids"]) & set(split["train_ids"]))
        for tier in ("low", "mid", "high"):
            self.assertIn(f"{tier}_0", split["val_ids"])
            self.assertEqual(sum(identifier.startswith(tier) for identifier in split["val_ids"]), 2)

    def test_clahe_preserves_shape_type_and_input_and_is_deterministic(self):
        image = np.full((50, 60, 3), 120, np.uint8)
        image[20:40, 30:32] = 110
        original = image.copy()
        result = apply_clahe(image)
        self.assertEqual(result.shape, image.shape)
        self.assertEqual(result.dtype, np.uint8)
        np.testing.assert_array_equal(image, original)
        np.testing.assert_array_equal(result, apply_clahe(image))
        for settings in ({"clip_limit": 0}, {"tile_grid_size": 0}, {"tile_grid_size": 2.5}):
            with self.subTest(settings=settings), self.assertRaises(ValueError):
                apply_clahe(image, **settings)

    def test_prepare_only_development_exports_raw_clahe_labels_and_hashes(self):
        with TemporaryDirectory(dir=Path(__file__).parent) as directory:
            root, output = Path(directory) / "data", Path(directory) / "derived"
            tiers = ("Tuong_phan_thap", "Tuong_phan_trung_binh", "Tuong_phan_cao")
            source_hashes = {}
            for tier in tiers:
                images = root / "Chia_tap_du_lieu" / "Development" / tier
                xml = images.parent / "XML_tuong_ung" / tier
                images.mkdir(parents=True)
                xml.mkdir(parents=True)
                for index in range(4):
                    identifier = f"{tier}_{index}"
                    image = np.full((80, 100, 3), 120 + index, dtype=np.uint8)
                    image[20:60, 10:50] = 100
                    write_image(images / (identifier + ".png"), image)
                    objects = "" if index == 0 else "".join(
                        f"<object><name>{label}</name><bndbox><xmin>11</xmin><ymin>21</ymin>"
                        "<xmax>50</xmax><ymax>60</ymax></bndbox></object>" for label in ("D00", "D10", "D20"))
                    annotation = xml / (identifier + ".xml")
                    annotation.write_text(f"<annotation><filename>{identifier}.png</filename>"
                                          "<size><width>100</width><height>80</height></size>"
                                          f"{objects}</annotation>", encoding="utf-8")
                    for path in (annotation, images / (identifier + ".png")):
                        source_hashes[path] = hashlib.sha256(path.read_bytes()).hexdigest()
            manifest = prepare_development(root, output, val_per_tier=2)
            self.assertTrue(manifest["source_unchanged"])
            self.assertEqual(len(manifest["samples"]), 12)
            for sample in manifest["samples"]:
                part, identifier = sample["partition"], sample["image_id"]
                self.assertTrue((output / "raw/images" / part / (identifier + ".png")).is_file())
                raw_label = output / "raw/labels" / part / (identifier + ".txt")
                self.assertEqual(raw_label.read_bytes(),
                                 (output / "clahe/labels" / part / (identifier + ".txt")).read_bytes())
                if identifier.endswith("_0"):
                    self.assertEqual(raw_label.read_text(), "")
            self.assertTrue((output / "raw/data.yaml").is_file())
            self.assertEqual(json.loads((output / "split.json").read_text())["seed"], 42)
            self.assertEqual(source_hashes,
                             {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in source_hashes})
            with self.assertRaises(FileExistsError):
                prepare_development(root, output, val_per_tier=2)
            with self.assertRaises(ValueError):
                prepare_development(root, root / "forbidden", val_per_tier=2)

    def test_invalid_split_and_annotation_settings_fail(self):
        sample = self.sample()
        for options in ({"val_per_tier": 0}, {"val_per_tier": True}, {"seed": True}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                create_inner_split([sample], **options)
        with self.assertRaises(ValueError):
            create_inner_split([sample, sample], val_per_tier=1)
        with self.assertRaises(ValueError):
            to_yolo_labels(replace(sample, boxes=((0, 0, 101, 80),)))


if __name__ == "__main__":
    unittest.main()
