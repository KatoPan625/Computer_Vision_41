import copy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import run_detectors as runner


class DetectorCacheTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.checkpoint = self.root / 'weights.pt'
        self.checkpoint.write_bytes(b'contract fixture, not a trained model')
        self.config = runner.load_config(runner.PROJECT / 'configs/detector_A.json')
        self.manifest = {'split_ids': {'train_ids': ['train'], 'val_ids': ['val']}}
        self.metadata = {
            'status': 'complete', 'split': 'Development', 'model_id': 'A',
            'config': copy.deepcopy(self.config), 'inner_split': self.manifest['split_ids'],
            'checkpoint': str(self.checkpoint),
            'checkpoint_sha256': sha256(self.checkpoint.read_bytes()).hexdigest(),
            'source_inputs_unchanged': True,
        }
        self.predictions = [{'image_id': 'train', 'boxes': [], 'class_ids': [], 'scores': []},
                            {'image_id': 'val', 'boxes': [[1, 1, 6, 6]], 'class_ids': [1], 'scores': [.8]}]
        self.samples = [SimpleNamespace(image_id=name, stratum='low', width=10, height=10,
                                       boxes=() if name == 'train' else ((1, 1, 6, 6),),
                                       labels=() if name == 'train' else ('D10',))
                        for name in ('train', 'val')]
        self.args = SimpleNamespace(model='A', predictions=self.root / 'predictions.json',
                                    provenance=self.root / 'run_config.json')
        self.write_inputs()

    def write_inputs(self):
        self.args.predictions.write_text(json.dumps(self.predictions), encoding='utf-8')
        self.args.provenance.write_text(json.dumps(self.metadata), encoding='utf-8')

    def test_accepts_complete_cache_and_keeps_negative_images(self):
        predictions, metadata = runner.load_prediction_cache(self.args, self.config, self.samples, self.manifest)
        self.assertEqual(predictions, self.predictions)
        self.assertEqual(metadata['checkpoint_sha256'], self.metadata['checkpoint_sha256'])

    def test_rejects_mislabeled_model_split_threshold_or_checkpoint(self):
        original = copy.deepcopy(self.metadata)
        for key, value in [('model_id', 'P'), ('split', 'Evaluation'),
                           ('checkpoint_sha256', '0' * 64), ('source_inputs_unchanged', False)]:
            with self.subTest(key=key):
                self.metadata = original | {key: value}
                self.write_inputs()
                with self.assertRaises(ValueError):
                    runner.load_prediction_cache(self.args, self.config, self.samples, self.manifest)
        self.metadata = copy.deepcopy(original)
        self.metadata['config']['metrics']['confidence_threshold'] = .9
        self.write_inputs()
        with self.assertRaises(ValueError):
            runner.load_prediction_cache(self.args, self.config, self.samples, self.manifest)

    def test_rejects_missing_duplicate_or_invalid_prediction_records(self):
        original = copy.deepcopy(self.predictions)
        variants = [original[:1], original + [original[0]],
                    [original[0], original[1] | {'class_ids': [3]}],
                    [original[0], original[1] | {'scores': [0.0001]}]]
        for variant in variants:
            with self.subTest(predictions=variant):
                self.predictions = variant
                self.write_inputs()
                with self.assertRaises(ValueError):
                    runner.load_prediction_cache(self.args, self.config, self.samples, self.manifest)

    def test_rejects_evaluation_path_before_read(self):
        self.args.predictions = self.root / 'Evaluation' / 'do_not_open.json'
        with self.assertRaisesRegex(ValueError, 'Evaluation'):
            runner.load_prediction_cache(self.args, self.config, self.samples, self.manifest)

    def test_p_handoff_requires_prediction_hash_and_accepts_bound_cache(self):
        self.args.model = self.metadata['model_id'] = 'P'
        self.write_inputs()
        with self.assertRaisesRegex(ValueError, 'prediction SHA256'):
            runner.load_prediction_cache(self.args, self.config, self.samples, self.manifest)
        self.metadata['prediction_sha256'] = sha256(self.args.predictions.read_bytes()).hexdigest()
        self.write_inputs()
        predictions, _ = runner.load_prediction_cache(self.args, self.config, self.samples, self.manifest)
        self.assertEqual(predictions, self.predictions)

    def test_baseline_cache_rejects_preprocessing_and_resize_mismatch(self):
        original = copy.deepcopy(self.metadata)
        for model, section, key, value in [('A', 'yolo', 'imgsz', 1280),
                                            ('B', 'clahe', 'clip_limit', 4.0),
                                            ('C', 'faster', 'max_size', 2048)]:
            with self.subTest(model=model):
                self.args.model = model
                self.metadata = copy.deepcopy(original)
                self.metadata['model_id'] = model
                self.metadata['config'][section][key] = value
                self.write_inputs()
                with self.assertRaises(ValueError):
                    runner.load_prediction_cache(self.args, self.config, self.samples, self.manifest)

    def test_score_rejects_input_changed_during_export(self):
        self.args.output = self.root / 'scored'
        self.args.data_root = self.root / 'data'
        self.args.derived = self.root / 'derived'

        def mutate_input(*_):
            self.args.output.mkdir()
            self.predictions[1]['scores'] = [.9]
            self.write_inputs()
            return {'inner_validation': {'f1': 1.0}}

        with patch.object(runner, 'export_predictions', side_effect=mutate_input):
            with self.assertRaisesRegex(ValueError, 'changed'):
                runner.score_cache(self.args, self.config, self.samples, self.manifest)
        self.assertFalse((self.args.output / 'run_config.json').exists())


if __name__ == '__main__':
    unittest.main()
