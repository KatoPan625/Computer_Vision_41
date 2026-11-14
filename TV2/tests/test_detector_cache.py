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

    def test_score_rejects_checkpoint_changed_during_export(self):
        self.args.output, self.args.data_root, self.args.derived = (
            self.root/'scored', self.root/'data', self.root/'derived')
        def mutate_checkpoint(*_):
            self.args.output.mkdir()
            self.checkpoint.write_bytes(b'replacement weights')
            return {}
        with patch.object(runner, 'export_predictions', side_effect=mutate_checkpoint):
            with self.assertRaisesRegex(ValueError, 'changed'):
                runner.score_cache(self.args, self.config, self.samples, self.manifest)
        self.assertFalse((self.args.output/'run_config.json').exists())

    def calibration_args(self):
        runs = self.root/'runs'
        for model in ('A', 'B', 'C'):
            folder = runs/(model+'_run01')
            folder.mkdir(parents=True)
            (folder/'run_config.json').write_text(json.dumps(self.metadata | {'model_id': model}), encoding='utf-8')
            (folder/'predictions.json').write_text(json.dumps(self.predictions), encoding='utf-8')
        return SimpleNamespace(runs_root=runs, output=self.root/'calibration',
                               data_root=self.root/'data', derived=self.root/'derived')

    def test_calibration_retains_valid_legacy_caches_without_prediction_hash(self):
        args = self.calibration_args()
        selected = runner.calibrate(args, self.config, self.samples, self.manifest)
        self.assertEqual([row['model_id'] for row in selected], ['A', 'B', 'C'])
        self.assertEqual([row['confidence_threshold'] for row in selected], [.5, .5, .5])
        self.assertTrue((args.output/'selection.json').is_file())

    def test_calibration_rejects_invalid_source_provenance(self):
        args = self.calibration_args()
        for index, change in enumerate([
                {'model_id': 'P'}, {'status': 'incomplete'}, {'source_inputs_unchanged': False},
                {'checkpoint_sha256': '0'*64}, {'config': self.config | {'classes': ['wrong']}}]):
            with self.subTest(change=change):
                args.output = self.root/f'calibration{index}'
                (args.runs_root/'A_run01/run_config.json').write_text(
                    json.dumps(self.metadata | change), encoding='utf-8')
                with self.assertRaises(ValueError):
                    runner.calibrate(args, self.config, self.samples, self.manifest)
                self.assertFalse((args.output/'selection.json').exists())

    def test_calibration_rejects_checkpoint_changed_during_selection(self):
        args = self.calibration_args()
        select = runner.select_confidence
        def mutate_checkpoint(*values):
            result = select(*values)
            self.checkpoint.write_bytes(b'changed during calibration')
            return result
        with patch.object(runner, 'select_confidence', side_effect=mutate_checkpoint):
            with self.assertRaisesRegex(ValueError, 'changed'):
                runner.calibrate(args, self.config, self.samples, self.manifest)
        self.assertFalse((args.output/'selection.json').exists())

    def test_calibration_rejects_evaluation_source_before_reading(self):
        args = self.calibration_args()
        args.runs_root = self.root/'Evaluation'/'never_open'
        with self.assertRaisesRegex(ValueError, 'Evaluation'):
            runner.calibrate(args, self.config, self.samples, self.manifest)
        self.assertFalse(args.output.exists())


if __name__ == '__main__':
    unittest.main()
