import math
import unittest

from src.box_utils import box_iou


class BoxIoUTests(unittest.TestCase):
    def test_manual_overlap_has_iou_one_third(self):
        self.assertAlmostEqual(box_iou([0, 0, 10, 10], [5, 0, 15, 10]), 1 / 3)

    def test_identical_and_edge_touching_boxes(self):
        self.assertEqual(box_iou([0, 0, 10, 10], [0, 0, 10, 10]), 1.0)
        self.assertEqual(box_iou([0, 0, 10, 10], [10, 0, 20, 10]), 0.0)

    def test_rejects_malformed_boxes_on_either_side(self):
        valid = [0, 0, 10, 10]
        invalid = [None, '0011', [0, 0, 1], [0, 0, 1, 1, 2],
                   [0, 0, 0, 1], [0, 2, 1, 1], [-1, 0, 1, 1],
                   [0, 0, math.inf, 1], [0, math.nan, 1, 1],
                   [0, 0, '1', 1], [False, 0, 1, 1]]
        for box in invalid:
            with self.subTest(box=box):
                with self.assertRaises(ValueError):
                    box_iou(box, valid)
                with self.assertRaises(ValueError):
                    box_iou(valid, box)


if __name__ == '__main__':
    unittest.main()
