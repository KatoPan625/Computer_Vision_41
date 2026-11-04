import contextlib
import io
from pathlib import Path
import unittest
from unittest.mock import patch

import run_detectors as runner


class WorkspaceLayoutTests(unittest.TestCase):
    def test_prepare_uses_shared_workspace_assets_after_module_move(self):
        workspace = Path(__file__).resolve().parents[2]
        manifest = {'split_ids': {'train_ids': [], 'val_ids': []}, 'source_unchanged': True}
        with patch('sys.argv', ['run_detectors.py', 'prepare']), \
                patch.object(runner, 'ensure_data', return_value=([], manifest)) as prepare, \
                contextlib.redirect_stdout(io.StringIO()):
            runner.main()
        self.assertEqual(prepare.call_args.args[0], workspace / 'Du_lieu_thu_nghiem')
        self.assertEqual(prepare.call_args.args[1], workspace / 'derived/detection/development_v1')


if __name__ == '__main__':
    unittest.main()
