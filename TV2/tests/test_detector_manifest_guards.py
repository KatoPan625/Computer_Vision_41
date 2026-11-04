import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from run_detectors import ensure_data, load_config
from src.image_io import write_image
from src.detector_data import prepare_development


class DetectorManifestGuardTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.data = self.root / 'data'
        self.derived = self.root / 'derived'
        for tier in ('Tuong_phan_thap', 'Tuong_phan_trung_binh', 'Tuong_phan_cao'):
            images = self.data / 'Chia_tap_du_lieu' / 'Development' / tier
            annotations = images.parent / 'XML_tuong_ung' / tier
            images.mkdir(parents=True)
            annotations.mkdir(parents=True)
            for index in range(4):
                name = f'{tier}_{index}'
                write_image(images / f'{name}.png', np.full((20, 20, 3), 120, np.uint8))
                objects = '' if index == 0 else ''.join(
                    f'<object><name>{label}</name><bndbox><xmin>2</xmin><ymin>2</ymin>'
                    '<xmax>8</xmax><ymax>8</ymax></bndbox></object>'
                    for label in ('D00', 'D10', 'D20'))
                (annotations / f'{name}.xml').write_text(
                    f'<annotation><filename>{name}.png</filename>'
                    '<size><width>20</width><height>20</height></size>'
                    f'{objects}</annotation>', encoding='utf-8')
        self.manifest = prepare_development(self.data, self.derived, val_per_tier=2)
        self.config = {'seed': 42, 'validation_per_tier': 2,
                       'clahe': {'clip_limit': 2.0, 'tile_grid_size': 8}}
        ensure_data(self.data, self.derived, self.config)

    def write_manifest(self):
        (self.derived / 'manifest.json').write_text(json.dumps(self.manifest), encoding='utf-8')

    def test_rejects_overlapping_manifest_ids_with_unchanged_sources(self):
        self.manifest['split_ids']['val_ids'] = self.manifest['split_ids']['train_ids'][:]
        self.write_manifest()
        with self.assertRaises(ValueError):
            ensure_data(self.data, self.derived, self.config)

    def test_rejects_split_file_that_disagrees_with_locked_ids(self):
        path = self.derived / 'split.json'
        split = json.loads(path.read_text(encoding='utf-8'))
        split['train_ids'], split['val_ids'] = split['val_ids'], split['train_ids']
        path.write_text(json.dumps(split), encoding='utf-8')
        with self.assertRaises(ValueError):
            ensure_data(self.data, self.derived, self.config)

    def test_rejects_record_partition_that_disagrees_with_locked_ids(self):
        row = self.manifest['samples'][0]
        row['partition'] = 'val' if row['partition'] == 'train' else 'train'
        self.write_manifest()
        with self.assertRaises(ValueError):
            ensure_data(self.data, self.derived, self.config)

    def test_rejects_changed_derived_labels_without_source_changes(self):
        row = next(row for row in self.manifest['samples'] if row['class_ids'])
        path = self.derived / 'raw' / 'labels' / row['partition'] / (row['image_id'] + '.txt')
        path.write_text('0 0.5 0.5 0.5 0.5\n', encoding='utf-8')
        with self.assertRaises(ValueError):
            ensure_data(self.data, self.derived, self.config)

    def test_rejects_changed_yolo_dataset_class_order(self):
        path = self.derived / 'raw' / 'data.yaml'
        text = path.read_text(encoding='utf-8')
        altered = text.replace('["D00", "D10", "D20"]', '["D20", "D10", "D00"]')
        self.assertNotEqual(text, altered)
        path.write_text(altered, encoding='utf-8')
        with self.assertRaises(ValueError):
            ensure_data(self.data, self.derived, self.config)

    def test_rejects_clahe_config_not_supported_by_inference(self):
        project = Path(__file__).resolve().parents[1]
        config = json.loads((project / 'configs/detector_experiment.json').read_text(encoding='utf-8'))
        config['clahe'] = {'clip_limit': 4.0, 'tile_grid_size': 8}
        path = self.root / 'config.json'
        path.write_text(json.dumps(config), encoding='utf-8')
        with self.assertRaises(ValueError):
            load_config(path)


if __name__ == '__main__':
    unittest.main()
