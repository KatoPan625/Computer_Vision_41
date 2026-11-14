import contextlib
from dataclasses import replace
import io
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import run_detectors as runner


class PHandoffTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(runner.WORKSPACE))
        import torch
        from TV3.src.proposed_method.detector import PModel
        from TV3.src.proposed_method.preprocessing import PConfig
        torch.set_num_threads(2)
        cls.model = PModel(PConfig(imgsz=64))

    def setUp(self):
        self.temp = TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.checkpoint = self.root / 'fixture.pt'
        self.split = {'train_ids': ['train'], 'val_ids': ['val']}
        # Random test fixture: a declaration never proves that weights were trained.
        self.metadata = {'inner_split': self.split, 'evaluation_used': False,
                         'test_fixture': True}

    def save(self, metadata=None):
        from TV3.src.proposed_method.detector import save_checkpoint
        save_checkpoint(self.checkpoint, self.model, training_metadata=metadata)

    def test_quality_cli_refuses_technical_bundle_without_writing_metrics(self):
        self.save()
        stderr = io.StringIO()
        with patch('sys.argv', ['run_detectors.py', 'evaluate', '--model', 'P',
                                '--checkpoint', str(self.checkpoint),
                                '--output', str(self.root / 'output')]), \
                patch.object(runner, 'ensure_data', return_value=([], {'split_ids': self.split})), \
                contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as error:
            runner.main()
        self.assertEqual(error.exception.code, 1)
        self.assertIn('technical_only', stderr.getvalue())
        self.assertFalse((self.root / 'output').exists())

    def test_trained_declaration_needs_locked_split_and_no_evaluation(self):
        for index, metadata in enumerate([
                {'unverified': True},
                self.metadata | {'evaluation_used': 0},
                self.metadata | {'evaluation_used': True},
                self.metadata | {'inner_split': {'train_ids': ['val'], 'val_ids': ['train']}}]):
            with self.subTest(metadata=metadata):
                self.checkpoint = self.root / f'fixture{index}.pt'
                self.save(metadata)
                with self.assertRaises(ValueError):
                    runner.load_p(self.checkpoint, self.split)

    def test_full_p_refuses_disabled_clahe_or_attention(self):
        original = self.model.p_config
        self.addCleanup(setattr, self.model, 'p_config', original)
        for flag in ('enable_c_block', 'enable_clahe', 'enable_ca'):
            with self.subTest(flag=flag):
                self.model.p_config = replace(original, **{flag: False})
                self.checkpoint = self.root / f'{flag}.pt'
                self.save(self.metadata)
                with self.assertRaisesRegex(ValueError, 'ablation'):
                    runner.load_p(self.checkpoint, self.split)

    def test_non_json_training_metadata_is_rejected_before_export(self):
        import torch
        self.save(self.metadata | {'unsupported_extra': torch.tensor([1])})
        with self.assertRaisesRegex(ValueError, 'JSON'):
            runner.load_p(self.checkpoint, self.split)

    def test_loader_records_actual_p_config_without_claiming_provenance_verified(self):
        self.save(self.metadata)
        detector, method = runner.load_p(self.checkpoint, self.split)
        self.assertEqual(detector.status, 'trained')
        self.assertEqual(method['config']['imgsz'], 64)
        self.assertEqual(method['config']['tile_grid_size'], (8, 8))
        self.assertEqual(method['training_metadata'], self.metadata)
        self.assertFalse(method['training_provenance_verified'])
        self.assertEqual(set(method['source_sha256']),
                         {'detector.py', 'preprocessing.py', 'attention.py', 'clahe.py'})
        self.assertTrue(all(len(value) == 64 for value in method['source_sha256'].values()))

    def test_accepts_tv3_launcher_metadata_without_rewriting_checkpoint(self):
        from hashlib import sha256
        metadata = {'split': 'Development', 'split_ids': self.split,
                    'evaluation_content_read': False, 'test_fixture': True}
        self.save(metadata)
        before = sha256(self.checkpoint.read_bytes()).hexdigest()
        detector, method = runner.load_p(self.checkpoint, self.split)
        self.assertEqual(detector.status, 'trained')
        self.assertEqual(method['training_metadata'], metadata)
        self.assertEqual(sha256(self.checkpoint.read_bytes()).hexdigest(), before)
        self.assertFalse(method['training_provenance_verified'])

    def test_rejects_conflicting_or_invalid_launcher_declarations(self):
        consistent = self.metadata | {'split_ids': self.split, 'evaluation_content_read': False}
        variants = [
            consistent | {'split_ids': {'train_ids': ['val'], 'val_ids': ['train']}},
            consistent | {'evaluation_content_read': True},
            consistent | {'evaluation_content_read': 0},
            consistent | {'split': 'Evaluation'},
        ]
        for index, metadata in enumerate(variants):
            with self.subTest(metadata=metadata):
                self.checkpoint = self.root / f'conflict{index}.pt'
                self.save(metadata)
                with self.assertRaises(ValueError):
                    runner.load_p(self.checkpoint, self.split)

    def test_loader_rejects_evaluation_path_before_reading(self):
        with self.assertRaisesRegex(ValueError, 'Evaluation'):
            runner.load_p(self.root / 'Evaluation' / 'do_not_open.pt', self.split)


if __name__ == '__main__':
    unittest.main()
