import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from src.image_io import read_image, write_csv, write_image


class ImageIOTests(unittest.TestCase):
    def test_png_round_trip_supports_vietnamese_path(self):
        with TemporaryDirectory(dir=Path(__file__).parent) as directory:
            path = Path(directory) / 'ảnh vết nứt.png'
            image = np.full((10, 12, 3), 128, dtype=np.uint8)
            write_image(path, image)
            np.testing.assert_array_equal(read_image(path), image)

    def test_unreadable_image_fails_instead_of_being_skipped(self):
        with TemporaryDirectory(dir=Path(__file__).parent) as directory:
            path = Path(directory) / 'bad.jpg'
            path.write_bytes(b'not an image')
            with self.assertRaises(ValueError):
                read_image(path)

    def test_csv_keeps_utf8_bom_column_order_and_quoted_content(self):
        rows = [{'image_id': 'ảnh, số 1', 'note': 'dòng một\ndòng hai', 'score': 0.5}]
        with TemporaryDirectory(dir=Path(__file__).parent) as directory:
            path = Path(directory) / 'kết quả.csv'
            write_csv(path, rows)
            self.assertTrue(path.read_bytes().startswith(b'\xef\xbb\xbf'))
            with path.open(encoding='utf-8-sig', newline='') as stream:
                reader = csv.DictReader(stream)
                self.assertEqual(reader.fieldnames, list(rows[0]))
                self.assertEqual(list(reader), [{'image_id': 'ảnh, số 1',
                                                 'note': 'dòng một\ndòng hai', 'score': '0.5'}])

    def test_csv_empty_rows_are_readable_as_empty_utf8(self):
        with TemporaryDirectory(dir=Path(__file__).parent) as directory:
            path = Path(directory) / 'empty.csv'
            write_csv(path, [])
            self.assertEqual(path.read_text(encoding='utf-8-sig'), '')


if __name__ == '__main__':
    unittest.main()
