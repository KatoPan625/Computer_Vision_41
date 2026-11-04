import contextlib
import io
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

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


if __name__ == '__main__':
    unittest.main()
