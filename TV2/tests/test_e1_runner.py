import csv
import importlib.metadata
import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from freeze_tv2 import file_hash, PACKAGES
from src.image_io import write_image


SPEC = importlib.util.find_spec('run_e1')
if SPEC is not None:
    import run_e1 as e1


class E1AvailabilityTests(unittest.TestCase):
    def test_isolated_executor_is_available(self):
        self.assertIsNotNone(SPEC, 'A separate, permission-gated E1 executor is required')


@unittest.skipIf(SPEC is None, 'Executor not implemented yet')
class E1RunnerTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory(dir=Path(__file__).resolve().parent)
        self.addCleanup(self.temp.cleanup)
        self.project = Path(self.temp.name).resolve()
        self.protocol_path = self.project/'protocol.json'
        self.output = self.project/'results'/'e1'
        files = {}
        for name in e1.REQUIRED_SOURCES:
            path = self.project/name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('synthetic source fixture', encoding='utf-8')
            files[name] = file_hash(path)
        split = {'train_ids': ['train_fixture'], 'val_ids': ['val_fixture']}
        self.write_json('split.json', split)
        self.write_json('manifest.json', {'split': 'Development', 'classes': ['D00','D10','D20'],
                                         'split_ids': split, 'samples': [
                                             {'image_id': name, 'image_sha256': '0'*64}
                                             for name in ['train_fixture','val_fixture']]})
        models = []
        for model, cutoff in zip('ABCP', [.15,.05,.1,.3]):
            config = json.loads((e1.WORKSPACE/'TV2/configs/detector_A.json').read_text(encoding='utf-8'))
            config['metrics']['confidence_threshold'] = cutoff
            name = f'configs/{model}.json'
            self.write_json(name, config)
            checkpoint = self.project/f'weights/{model}.pt'
            checkpoint.parent.mkdir(exist_ok=True)
            checkpoint.write_bytes(f'{model} synthetic weights'.encode())
            models.append({'model_id': model, 'config': name,
                           'checkpoint': f'weights/{model}.pt',
                           'checkpoint_sha256': file_hash(checkpoint),
                           'confidence_threshold': cutoff})
            files[name] = file_hash(self.project/name)
            files[f'weights/{model}.pt'] = file_hash(checkpoint)
        for name in ('split.json','manifest.json'):
            files[name] = file_hash(self.project/name)
        self.protocol = {'schema': 1, 'status': 'ready_for_e1', 'final_freeze': True,
                         'evaluation_authorized': True, 'authorization_evidence': 'Synthetic test only',
                         'classes': ['D00','D10','D20'],
                         'inference': {'score_floor': .001, 'nms_iou': .5, 'max_detections': 100},
                         'metrics': {'backend': 'pycocotools', 'version': '2.0.11',
                                     'fallback_allowed': False, 'iou_threshold': .5, 'max_dets': 100},
                         'development': {'canonical_split': 'split.json', 'manifest': 'manifest.json'},
                         'future_e1': {'expected_images_declared': 3}, 'models': models,
                         'input_sha256': files,
                         'environment_versions': {name: importlib.metadata.version(name) for name in PACKAGES}}
        self.image_paths = []
        tiers = ('Tuong_phan_cao','Tuong_phan_thap','Tuong_phan_trung_binh')
        for index, tier in enumerate(tiers):
            base = self.project/'Du_lieu_thu_nghiem/Chia_tap_du_lieu/Evaluation'
            image = base/tier/f'fixture_{index}.png'
            xml = base/'XML_tuong_ung'/tier/f'fixture_{index}.xml'
            image.parent.mkdir(parents=True)
            xml.parent.mkdir(parents=True)
            write_image(image, np.full((8,10,3), index, np.uint8))
            obj = (f'<object><name>D10</name><bndbox><xmin>2</xmin><ymin>3</ymin>'
                   '<xmax>7</xmax><ymax>8</ymax></bndbox></object>') if index < 2 else ''
            xml.write_text(f'<annotation><filename>{image.name}</filename><size><width>10</width>'
                           f'<height>8</height></size>{obj}</annotation>', encoding='utf-8')
            self.image_paths.append(image)
        self.save()

    def write_json(self, name, value):
        path = self.project/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value), encoding='utf-8')

    def save(self):
        self.protocol_path.write_text(json.dumps(self.protocol), encoding='utf-8')

    def predictor(self, *args):
        def predict(image):
            self.assertEqual(image.shape, (8,10,3))
            return {'boxes': [[1,2,7,8]], 'class_ids': [1], 'scores': [.9]} if image[0,0,0] < 2 else {
                'boxes': [], 'class_ids': [], 'scores': []}
        return predict, {'synthetic_predictor': True}

    def run_fixture(self, predictor=None):
        with patch.object(e1, 'load_predictor', side_effect=predictor or self.predictor):
            return e1.run_e1(self.protocol_path, self.output,
                             authorize_evaluation=True, project=self.project)

    def test_missing_authorization_rejects_before_any_path_io(self):
        with patch.object(Path, 'read_bytes', side_effect=AssertionError('No input I/O')), \
                patch.object(Path, 'resolve', side_effect=AssertionError('No path discovery')):
            for authorization in (False, None, 1):
                with self.subTest(authorization=authorization), self.assertRaisesRegex(ValueError, 'authoriz'):
                    e1.run_e1(self.protocol_path, self.output,
                              authorize_evaluation=authorization, project=self.project)

    def test_preflight_rejects_protocol_hash_and_versions_before_dataset(self):
        for change in ('locked','authorized','evidence','source','version','missing_source'):
            with self.subTest(change=change):
                original = json.loads(json.dumps(self.protocol))
                if change == 'locked': self.protocol['final_freeze'] = False
                if change == 'authorized': self.protocol['evaluation_authorized'] = False
                if change == 'evidence': self.protocol['authorization_evidence'] = ''
                if change == 'source': self.protocol['input_sha256']['split.json'] = 'f'*64
                if change == 'version': self.protocol['environment_versions']['numpy'] = 'wrong'
                if change == 'missing_source': self.protocol['input_sha256'].pop(e1.REQUIRED_SOURCES[0])
                self.save()
                with patch.object(e1, 'load_samples', side_effect=AssertionError('Must reject before dataset I/O')), \
                        self.assertRaises(ValueError):
                    self.run_fixture()
                self.protocol = original
                self.save()

    def test_synthetic_all_models_keep_negative_and_export_real_metrics(self):
        result = self.run_fixture()
        self.assertEqual(result['status'], 'complete')
        self.assertEqual(result['split'], 'Evaluation')
        self.assertEqual(set(result['models']), set('ABCP'))
        for model in 'ABCP':
            summary = result['models'][model]
            self.assertEqual((summary['images'],summary['negative_images'],summary['tp'],summary['fp'],summary['fn']),
                             (3,1,2,0,0))
            self.assertAlmostEqual(summary['map50'],1)
            predictions = json.loads((self.output/model/'predictions.json').read_text(encoding='utf-8'))
            self.assertEqual(len(predictions),3)
            self.assertEqual(predictions[-1]['scores'],[])
            self.assertEqual(len(list((self.output/model/'overlays').glob('*.png'))),3)
        with (self.output/'e1_results.csv').open(encoding='utf-8-sig',newline='') as stream:
            self.assertEqual(len(list(csv.DictReader(stream))),16)
        for name in ('e1_by_class.csv','e1_per_image.csv','failure_candidates.csv','run_config.json'):
            self.assertTrue((self.output/name).is_file())
        with (self.output/'failure_candidates.csv').open(encoding='utf-8-sig', newline='') as stream:
            reader = csv.DictReader(stream)
            self.assertIn('image_id', reader.fieldnames)
            self.assertEqual(list(reader), [])

    def test_malformed_model_or_boolean_confidence_rejected_before_dataset(self):
        original = json.loads(json.dumps(self.protocol))
        original_config = json.loads((self.project/'configs/A.json').read_text(encoding='utf-8'))
        for condition in ('duplicate_model','boolean_confidence','not_object','evaluation_input_path'):
            with self.subTest(condition=condition):
                self.protocol = json.loads(json.dumps(original))
                self.write_json('configs/A.json',original_config)
                if condition == 'duplicate_model':
                    self.protocol['models'][1]['model_id'] = 'A'
                if condition == 'boolean_confidence':
                    self.protocol['models'][0]['confidence_threshold'] = True
                    config = json.loads((self.project/'configs/A.json').read_text(encoding='utf-8'))
                    config['metrics']['confidence_threshold'] = True
                    self.write_json('configs/A.json',config)
                    self.protocol['input_sha256']['configs/A.json'] = file_hash(self.project/'configs/A.json')
                if condition == 'not_object': self.protocol = []
                if condition == 'evaluation_input_path':
                    self.protocol['input_sha256']['Du_lieu_thu_nghiem/Chia_tap_du_lieu/Evaluation/never_open'] = '0'*64
                self.save()
                with patch.object(e1, 'load_samples',side_effect=AssertionError('Reject before dataset I/O')), \
                        self.assertRaises(ValueError):
                    self.run_fixture()

    def test_dataset_count_collision_and_dimensions_are_rejected(self):
        for condition in ('count','id_collision','pixel_collision','dimensions'):
            with self.subTest(condition=condition):
                original = json.loads(json.dumps(self.protocol))
                if condition == 'count': self.protocol['future_e1']['expected_images_declared'] = 4
                if condition in ('id_collision','pixel_collision'):
                    manifest = json.loads((self.project/'manifest.json').read_text(encoding='utf-8'))
                    if condition == 'id_collision':
                        manifest['samples'][0]['image_id'] = 'fixture_0'
                    else:
                        manifest['samples'][0]['image_sha256'] = file_hash(self.image_paths[0])
                    self.write_json('manifest.json',manifest)
                    self.protocol['input_sha256']['manifest.json'] = file_hash(self.project/'manifest.json')
                if condition == 'dimensions':
                    write_image(self.image_paths[0], np.zeros((7,10,3),np.uint8))
                self.save()
                with self.assertRaises(ValueError):
                    self.run_fixture()
                self.assertFalse((self.output/'run_config.json').exists())
                # Each failure happens before reserving output; restore fixture for the next condition.
                self.protocol = original
                manifest = {'split':'Development','classes':['D00','D10','D20'],
                            'split_ids': {'train_ids':['train_fixture'],'val_ids':['val_fixture']},
                            'samples':[{'image_id':name,'image_sha256':'0'*64}
                                       for name in ('train_fixture','val_fixture')]}
                self.write_json('manifest.json',manifest)
                self.protocol['input_sha256']['manifest.json'] = file_hash(self.project/'manifest.json')
                write_image(self.image_paths[0],np.zeros((8,10,3),np.uint8))
                self.save()

    def test_mutated_inputs_during_prediction_leave_no_complete_receipt(self):
        for condition in ('checkpoint','source','image','xml','protocol'):
            with self.subTest(condition=condition), TemporaryDirectory(dir=self.project) as folder:
                self.output = self.project/'results'/Path(folder).name
                target = {'checkpoint':self.project/'weights/A.pt',
                          'source':self.project/e1.REQUIRED_SOURCES[0],
                          'image':self.image_paths[0],
                          'xml':self.image_paths[0].parent.parent/'XML_tuong_ung'/self.image_paths[0].parent.name/'fixture_0.xml',
                          'protocol':self.protocol_path}[condition]
                before = target.read_bytes()
                def factory(*args):
                    predict, metadata = self.predictor(*args)
                    changed = False
                    def mutate(image):
                        nonlocal changed
                        result = predict(image)
                        if not changed:
                            target.write_bytes(before+b'changed')
                            changed = True
                        return result
                    return mutate,metadata
                with self.assertRaises((ValueError, OSError)):
                    self.run_fixture(factory)
                self.assertFalse((self.output/'run_config.json').exists())
                target.write_bytes(before)

    def test_added_evaluation_sample_during_prediction_prevents_completion(self):
        added = False
        def factory(*args):
            predict, metadata = self.predictor(*args)
            def mutate(image):
                nonlocal added
                result = predict(image)
                if not added:
                    original = self.image_paths[0]
                    new_image = original.with_name('new_fixture.png')
                    new_image.write_bytes(original.read_bytes())
                    xml = original.parent.parent/'XML_tuong_ung'/original.parent.name/'fixture_0.xml'
                    xml.with_name('new_fixture.xml').write_text(
                        xml.read_text(encoding='utf-8').replace(original.name,new_image.name), encoding='utf-8')
                    added = True
                return result
            return mutate, metadata
        with self.assertRaisesRegex(ValueError, 'Evaluation'):
            self.run_fixture(factory)
        self.assertFalse((self.output/'run_config.json').exists())

    def test_output_must_be_new_results_child(self):
        for output in (self.project/'results',self.project/'Du_lieu_thu_nghiem'/'new',self.project/'outside'):
            with self.subTest(output=output), self.assertRaises(ValueError):
                e1.run_e1(self.protocol_path,output,authorize_evaluation=True,project=self.project)
        self.output.mkdir(parents=True)
        with self.assertRaises(FileExistsError):
            self.run_fixture()


if __name__ == '__main__':
    unittest.main()
