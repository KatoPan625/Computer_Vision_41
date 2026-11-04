import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from freeze_tv2 import collect_source_paths, freeze_files, source_file, verify_freeze


class FreezeTV2Tests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        (self.root / 'src').mkdir()
        (self.root / 'src' / 'model.py').write_text('VALUE = 1\n', encoding='utf-8')
        (self.root / 'weights').mkdir()
        (self.root / 'weights' / 'best.pt').write_bytes(b'checkpoint fixture')
        self.output = self.root / 'results' / 'freeze01'

    def freeze(self):
        return freeze_files(self.root, self.output, ['src/model.py', 'weights/best.pt'])

    def test_freeze_copies_small_source_but_only_hashes_checkpoint(self):
        manifest = self.freeze()
        self.assertTrue((self.output / 'snapshot' / 'src' / 'model.py').is_file())
        self.assertFalse((self.output / 'snapshot' / 'weights' / 'best.pt').exists())
        self.assertIn('as-of', manifest['scope'])
        self.assertEqual(verify_freeze(self.output / 'manifest.json', self.root), [])

    def test_verification_reports_changed_code_and_checkpoint(self):
        self.freeze()
        (self.root / 'src' / 'model.py').write_text('VALUE = 2\n', encoding='utf-8')
        (self.root / 'weights' / 'best.pt').write_bytes(b'changed checkpoint')
        issues = verify_freeze(self.output / 'manifest.json', self.root)
        self.assertEqual({item['path'] for item in issues}, {'src/model.py', 'weights/best.pt'})
        self.assertTrue(all(item['location'] == 'project' for item in issues))

    def test_verification_checks_copied_source_integrity(self):
        self.freeze()
        (self.output / 'snapshot' / 'src' / 'model.py').write_text('broken', encoding='utf-8')
        issues = verify_freeze(self.output / 'manifest.json', self.root)
        self.assertEqual([(item['location'], item['path']) for item in issues], [('snapshot', 'src/model.py')])

    def test_output_cannot_overwrite_or_enter_input_data(self):
        self.freeze()
        for output, error in [(self.output, FileExistsError),
                              (self.root / 'Du_lieu_thu_nghiem' / 'new', ValueError),
                              (self.root / 'derived' / 'new', ValueError),
                              (self.root / 'Evaluation' / 'new', ValueError)]:
            with self.subTest(output=output), self.assertRaises(error):
                freeze_files(self.root, output, ['src/model.py'])

    def test_forbidden_paths_are_rejected_before_reading_or_creating_output(self):
        for path in ['../outside.pt', 'Evaluation/never-opened.xml', 'data/eVaLuAtIoN/x.jpg']:
            with self.subTest(path=path), self.assertRaises(ValueError):
                freeze_files(self.root, self.output, [path])
            self.assertFalse(self.output.exists())

    def test_verifier_rejects_untrusted_paths_in_manifest(self):
        self.freeze()
        path = self.output / 'manifest.json'
        manifest = json.loads(path.read_text(encoding='utf-8'))
        manifest['files']['Evaluation/never-opened.xml'] = '0' * 64
        path.write_text(json.dumps(manifest), encoding='utf-8')
        with self.assertRaises(ValueError):
            verify_freeze(path, self.root)

    def test_tv2_source_prefix_is_copied_without_other_member_code(self):
        for name in ('TV2/src/model.py', 'TV2/configs/detector_A.json',
                     'TV2/requirements-detectors.txt', 'TV2/.python-version'):
            with self.subTest(name=name):
                self.assertTrue(source_file(name))
        self.assertFalse(source_file('TV3/src/model.py'))

    def test_source_inventory_keeps_tv2_and_shared_guides_only(self):
        names = ['README.md', 'CONTRIBUTING.md', '.gitignore', 'TV2/run_detectors.py',
                 'TV2/src/model.py', 'TV2/configs/detector_A.json', 'TV2/docs/protocol.md',
                 'TV3/src/model.py', 'TV4/run_metrics.py']
        for name in names:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('fixture\n', encoding='utf-8')
        paths = collect_source_paths(self.root)
        manifest = freeze_files(self.root, self.output, paths)
        self.assertEqual(set(manifest['files']), set(names[:7]))
        self.assertTrue((self.output/'snapshot/TV2/src/model.py').is_file())
        self.assertFalse((self.output/'snapshot/TV3').exists())


if __name__ == '__main__':
    unittest.main()
