import contextlib
import io
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

import run_detectors as runner


class DetectorRunnerTests(unittest.TestCase):
    def test_cli_rejects_evaluation_without_discovering_it(self):
        with patch('sys.argv', ['run_detectors.py', 'evaluate', '--model', 'A',
                                '--split', 'Evaluation', '--checkpoint', 'x.pt', '--output', 'x']):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                runner.main()

    def test_output_protects_original_and_derived_data(self):
        with TemporaryDirectory(dir=Path(__file__).parent) as directory:
            root = Path(directory)
            for output in [root/'data'/'new', root/'derived'/'new']:
                with self.assertRaises(ValueError):
                    runner.check_output(output, root/'data', root/'derived')
            (root/'exists').mkdir()
            with self.assertRaises(FileExistsError):
                runner.check_output(root/'exists', root/'data', root/'derived')

    def test_exported_metrics_use_one_backend_and_keep_empty_images(self):
        samples = [SimpleNamespace(image_id='p',stratum='low',width=100,height=80,
                                   boxes=((10,20,50,60),),labels=('D10',)),
                   SimpleNamespace(image_id='n',stratum='low',width=100,height=80,boxes=(),labels=())]
        predictions = [{'image_id':'p','boxes':[[10,20,50,60]],'class_ids':[1],'scores':[0.9]},
                       {'image_id':'n','boxes':[],'class_ids':[],'scores':[]}]
        with TemporaryDirectory(dir=Path(__file__).parent) as directory:
            result = runner.write_metrics(Path(directory)/'metrics',samples,predictions,
                                          {'confidence_threshold':0.25,'iou_threshold':0.5,'max_dets':100})
            self.assertEqual((result['overall']['images'],result['overall']['negative_images']), (2,1))
            self.assertAlmostEqual(result['overall']['map50'],1)
            self.assertTrue((Path(directory)/'metrics'/'by_class.csv').is_file())

    def test_confidence_selection_uses_score_cutoff_and_highest_tie(self):
        samples = [SimpleNamespace(image_id='p',stratum='low',width=100,height=80,
                                   boxes=((10,20,50,60),),labels=('D10',)),
                   SimpleNamespace(image_id='n',stratum='low',width=100,height=80,boxes=(),labels=())]
        predictions = [{'image_id':'p','boxes':[[10,20,50,60]],'class_ids':[1],'scores':[0.9]},
                       {'image_id':'n','boxes':[[0,0,5,5]],'class_ids':[0],'scores':[0.1]}]
        selected, trials = runner.select_confidence(samples,predictions,[0.05,0.2,0.4])
        self.assertEqual(selected,0.4)
        self.assertEqual([row['fp'] for row in trials],[1,0,0])
        self.assertTrue(all(abs(row['map50']-1)<1e-12 for row in trials))

    def test_cli_rejects_evaluation_paths_before_loading_any_data(self):
        with TemporaryDirectory(dir=Path(__file__).parent) as directory:
            root = Path(directory).resolve()
            blocked, output = str(root/'Evaluation'/'never_open'), str(root/'output')
            commands = [
                ['--config', blocked, 'prepare'],
                ['--data-root', blocked, 'prepare'],
                ['--derived', blocked, 'prepare'],
                ['calibrate', '--runs-root', blocked, '--output', output],
                ['calibrate', '--output', blocked],
                ['score', '--model', 'A', '--predictions', blocked,
                 '--provenance', str(root/'metadata.json'), '--output', output],
                *[['evaluate', '--model', model, '--checkpoint', blocked, '--output', output]
                  for model in ('A', 'C', 'P')],
            ]
            for command in commands:
                with self.subTest(command=command):
                    with patch('sys.argv', ['run_detectors.py', *command]), \
                            patch.object(runner, 'load_config', side_effect=AssertionError('Must reject before input I/O')), \
                            contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
                        runner.main()
                    self.assertEqual(error.exception.code, 1)

    def test_assess_rejects_checkpoint_changed_during_inference_or_export(self):
        for stage in ('inference', 'export'):
            with self.subTest(stage=stage), TemporaryDirectory(dir=Path(__file__).parent) as directory:
                root = Path(directory).resolve()
                checkpoint = root/'weights.pt'
                checkpoint.write_bytes(b'original test weights')
                args = SimpleNamespace(model='A', checkpoint=checkpoint, output=root/'output',
                                       data_root=root/'data', derived=root/'derived')
                config = runner.load_config(runner.PROJECT/'configs/detector_experiment.json')
                def predict(*_, **__):
                    if stage == 'inference':
                        checkpoint.write_bytes(b'replacement test weights')
                    return {'boxes': [], 'class_ids': [], 'scores': []}
                def export(*_):
                    args.output.mkdir()
                    (args.output/'predictions.json').write_text('[]', encoding='utf-8')
                    if stage == 'export':
                        checkpoint.write_bytes(b'replacement test weights')
                    return {}
                with patch('src.yolo_baseline.load_yolo', return_value=SimpleNamespace()), \
                        patch('src.yolo_baseline.predict_yolo', side_effect=predict), \
                        patch.object(runner, 'read_image', return_value=np.zeros((8,8,3), np.uint8)), \
                        patch.object(runner, 'export_predictions', side_effect=export), \
                        self.assertRaisesRegex(ValueError, 'Checkpoint changed'):
                    runner.assess(args, config, [SimpleNamespace(image_id='fixture', image_path=root/'image.png')],
                                  {'split_ids': {'train_ids': ['fixture'], 'val_ids': []}})
                self.assertFalse((args.output/'run_config.json').exists())

    def test_assess_stable_checkpoint_records_its_verified_hash(self):
        from hashlib import sha256
        import json
        with TemporaryDirectory(dir=Path(__file__).parent) as directory:
            root = Path(directory).resolve()
            checkpoint = root/'weights.pt'
            checkpoint.write_bytes(b'stable test weights')
            args = SimpleNamespace(model='A', checkpoint=checkpoint, output=root/'output',
                                   data_root=root/'data', derived=root/'derived')
            config = runner.load_config(runner.PROJECT/'configs/detector_experiment.json')
            def export(*_):
                args.output.mkdir()
                (args.output/'predictions.json').write_text('[]', encoding='utf-8')
                return {}
            with patch('src.yolo_baseline.load_yolo', return_value=SimpleNamespace()), \
                    patch.object(runner, 'export_predictions', side_effect=export):
                runner.assess(args, config, [], {'split_ids': {'train_ids': [], 'val_ids': []}})
            metadata = json.loads((args.output/'run_config.json').read_text(encoding='utf-8'))
            self.assertEqual(metadata['status'], 'complete')
            self.assertEqual(metadata['checkpoint_sha256'], sha256(b'stable test weights').hexdigest())


if __name__ == '__main__':
    unittest.main()
