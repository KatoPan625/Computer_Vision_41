from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from src.dataset import load_samples


TIERS = ("Tuong_phan_cao", "Tuong_phan_thap", "Tuong_phan_trung_binh")


class LoadSamplesTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory(dir=Path(__file__).resolve().parent)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for tier in TIERS:
            (self.root / "Chia_tap_du_lieu" / "Development" / tier).mkdir(
                parents=True
            )
            (self.root / "Chia_tap_du_lieu" / "Development" / "XML_tuong_ung" / tier).mkdir(
                parents=True
            )

    def sample(self, filename="road.jpg", tier="Tuong_phan_thap", objects="", **metadata):
        split = self.root / "Chia_tap_du_lieu" / "Development"
        image_path = split / tier / filename
        image_path.write_bytes(b"image decoding belongs to the runner")
        xml_path = split / "XML_tuong_ung" / tier / f"{image_path.stem}.xml"
        xml_path.write_text(
            "<annotation>"
            f"<filename>{metadata.get('xml_filename', filename)}</filename>"
            f"<size><width>{metadata.get('width', 10)}</width>"
            f"<height>{metadata.get('height', 8)}</height></size>"
            f"{objects}</annotation>",
            encoding="utf-8",
        )
        return image_path, xml_path

    @staticmethod
    def object(label, xmin=1, ymin=1, xmax=10, ymax=8):
        return (
            f"<object><name>{label}</name><bndbox>"
            f"<xmin>{xmin}</xmin><ymin>{ymin}</ymin>"
            f"<xmax>{xmax}</xmax><ymax>{ymax}</ymax>"
            "</bndbox></object>"
        )

    def test_converts_target_boxes_and_keeps_labels_aligned(self):
        image, xml = self.sample(
            objects=self.object("D20", 2, 3, 7, 8)
            + self.object("D40", 0)
            + self.object("D00", 1, 1, 1, 1)
        )

        samples = load_samples(self.root)

        self.assertEqual(len(samples), 1)
        sample = samples[0]
        self.assertEqual(sample.image_id, "road")
        self.assertEqual(sample.stratum, "Tuong_phan_thap")
        self.assertEqual((sample.image_path, sample.annotation_path), (image, xml))
        self.assertEqual((sample.width, sample.height), (10, 8))
        self.assertEqual(sample.boxes, ((1, 2, 7, 8), (0, 0, 1, 1)))
        self.assertEqual(sample.labels, ("D20", "D00"))

    def test_keeps_images_without_selected_target_boxes(self):
        self.sample("empty.jpg")
        self.sample("other.jpg", objects=self.object("D40", 0))
        self.sample("unselected.jpg", objects=self.object("D00"))

        samples = load_samples(self.root, classes=("D10",))

        self.assertEqual([sample.image_id for sample in samples], ["empty", "other", "unselected"])
        self.assertTrue(all(sample.boxes == sample.labels == () for sample in samples))

    def test_sorts_by_tier_then_filename_and_reads_only_requested_split(self):
        self.sample("z.jpg", tier="Tuong_phan_cao")
        self.sample("a.png", tier="Tuong_phan_cao")
        self.sample("b.jpg", tier="Tuong_phan_thap")
        evaluation = self.root / "Chia_tap_du_lieu" / "Evaluation"
        evaluation.mkdir()
        (evaluation / "malformed.xml").write_text("not XML", encoding="utf-8")

        samples = load_samples(self.root)

        self.assertEqual([sample.image_id for sample in samples], ["a", "z", "b"])

    def test_rejects_invalid_split_or_class_selection(self):
        for options in ({"split": "development"}, {"classes": ()}, {"classes": ("D40",)}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                load_samples(self.root, **options)

    def test_rejects_missing_required_directory(self):
        directory = self.root / "Chia_tap_du_lieu" / "Development" / TIERS[0]
        directory.rmdir()

        with self.assertRaises(FileNotFoundError):
            load_samples(self.root)

    def test_rejects_missing_xml(self):
        _, xml = self.sample()
        xml.unlink()

        with self.assertRaises(FileNotFoundError):
            load_samples(self.root)

    def test_rejects_malformed_xml(self):
        _, xml = self.sample()
        xml.write_text("<annotation>", encoding="utf-8")

        with self.assertRaises(ValueError):
            load_samples(self.root)

    def test_rejects_wrong_or_missing_filename_metadata(self):
        for filename in ("wrong.jpg", ""):
            with self.subTest(filename=filename):
                self.sample(xml_filename=filename)
                with self.assertRaises(ValueError):
                    load_samples(self.root)

    def test_rejects_nonpositive_or_noninteger_dimensions(self):
        for dimensions in ({"width": 0}, {"height": -1}, {"width": "10.5"}, {"height": ""}):
            with self.subTest(dimensions=dimensions):
                self.sample(**dimensions)
                with self.assertRaises(ValueError):
                    load_samples(self.root)

    def test_rejects_missing_or_invalid_target_bounding_boxes(self):
        objects = (
            "<object><name>D00</name></object>",
            self.object("D00", xmin=0),
            self.object("D00", ymin=0),
            self.object("D00", xmin=8, xmax=7),
            self.object("D00", ymin=7, ymax=6),
            self.object("D00", xmax=11),
            self.object("D00", ymax=9),
            self.object("D00", xmin="1.5"),
        )
        for invalid in objects:
            with self.subTest(object=invalid):
                self.sample(objects=invalid)
                with self.assertRaises(ValueError):
                    load_samples(self.root)

    def test_rejects_duplicate_image_ids_across_tiers(self):
        self.sample(tier=TIERS[0])
        self.sample(tier=TIERS[1])

        with self.assertRaises(ValueError):
            load_samples(self.root)


if __name__ == "__main__":
    unittest.main()
