from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import torch

import build_detector_report as report
from run_detectors import load_config
from src.detector_metrics import evaluate_detections


class PReportTests(unittest.TestCase):
    def setUp(self):
        self.temp=TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name).resolve()
        self.run=self.root/'results/P_run'
        self.training=self.root/'results/training'
        self.run.mkdir(parents=True)
        self.training.mkdir()
        self.split={'train_ids':['train'],'val_ids':['val']}
        self.samples=[SimpleNamespace(image_id='train',stratum='low',width=40,height=40,boxes=(),labels=()),
                      SimpleNamespace(image_id='val',stratum='low',width=40,height=40,
                                      boxes=((1,1,20,20),),labels=('D10',))]
        self.predictions=[{'image_id':'train','boxes':[],'class_ids':[],'scores':[]},
                          {'image_id':'val','boxes':[[1,1,20,20]],'class_ids':[1],'scores':[.9]}]
        self.config=load_config(Path(__file__).resolve().parents[1]/'configs/detector_experiment.json')
        self.config['metrics']['confidence_threshold']=.3
        self.config['p_confidence_status']='proposed_pending_Tien_confirmation'
        self.p_config={'clip_limit':2.,'tile_grid_size':[8,8],'reduction':8,'imgsz':640,
                       'enable_c_block':True,'enable_clahe':True,'enable_ca':True}
        self.checkpoint=self.training/'best.pt'
        self.payload={'format':'tv3-yolov8s-ca-p3-v1','status':'trained',
                      'classes':['D00','D10','D20'],'config':self.p_config,
                      'training_metadata':{'split':'Development','split_ids':self.split,
                                           'evaluation_content_read':False,'test_fixture':True},
                      'state_dict':{'synthetic_fixture':torch.zeros(1)}}
        self.sources={}
        for name in ('detector.py','preprocessing.py','attention.py','clahe.py'):
            source=self.root/'TV3/src/proposed_method'/name
            source.parent.mkdir(parents=True,exist_ok=True)
            source.write_text('# synthetic fixture\n',encoding='utf-8')
            self.sources[name]=sha256(source.read_bytes()).hexdigest()
        (self.run/'predictions.json').write_text(json.dumps(self.predictions),encoding='utf-8')
        self.metadata={'status':'complete','split':'Development','model_id':'P',
                       'source_inputs_unchanged':True,'checkpoint':str(self.checkpoint),
                       'prediction_sha256':sha256((self.run/'predictions.json').read_bytes()).hexdigest(),
                       'inner_split':self.split,'config':self.config,
                       'method':{'provider':'TV3','config':self.p_config,'source_sha256':self.sources,
                                 'training_provenance_verified':False}}
        self.training_config={'architecture':'YOLOv8-s+CLAHE+CA','p_config':self.p_config,
                              'train_options':{'epochs':2},'split':'Development','split_ids':self.split}
        self.result={'status':'trained_development','epochs_completed':2,'best_epoch':2,
                     'source_inputs_unchanged':True,'best_validation_ap50_diagnostic':1.}
        self.write_checkpoint()
        self.write_json(self.training/'training_config.json',self.training_config)
        (self.training/'history.jsonl').write_text(
            '\n'.join(json.dumps(row) for row in [
                {'epoch':1,'validation_ap50_diagnostic':.5},
                {'epoch':2,'validation_ap50_diagnostic':1.}])+'\n',encoding='utf-8')
        for partition,ids in [('all_development',{'train','val'}),('inner_train',{'train'}),('inner_validation',{'val'})]:
            folder=self.run/partition
            folder.mkdir()
            metrics=evaluate_detections([s for s in self.samples if s.image_id in ids],
                                        [p for p in self.predictions if p['image_id'] in ids],**self.config['metrics'])
            self.write_json(folder/'metrics.json',metrics)

    @staticmethod
    def write_json(path,value):
        path.write_text(json.dumps(value),encoding='utf-8')

    def write_checkpoint(self):
        torch.save(self.payload,self.checkpoint)
        self.metadata['checkpoint_sha256']=self.result['best_sha256']=sha256(self.checkpoint.read_bytes()).hexdigest()
        self.write_json(self.run/'run_config.json',self.metadata)
        self.write_json(self.training/'training_result.json',self.result)

    def load(self):
        with patch.object(report,'PROJECT',self.root):
            return report.load_p_report(self.run,self.samples,self.split,lambda path:path)

    def test_valid_cache_preserves_proposal_and_derives_fixed_confidence_metrics(self):
        for training in ({'split':'Development','split_ids':self.split,'evaluation_content_read':False},
                         {'inner_split':self.split,'evaluation_used':False}):
            with self.subTest(training=training):
                self.payload['training_metadata']=training
                self.write_checkpoint()
                loaded=self.load()
                self.assertEqual(loaded['summary']['model'],'P')
                self.assertEqual(loaded['summary']['confidence_status'],'proposed_pending_Tien_confirmation')
                self.assertEqual(loaded['summary']['best_epoch'],2)
                self.assertAlmostEqual(loaded['summary']['map50'],1.)
                self.assertEqual(loaded['summary']['fixed_f1'],1.)
                self.assertEqual([row['val_map50'] for row in loaded['history']],[.5,1.])
                self.assertEqual(loaded['metrics']['inner_validation']['overall']['tp'],1)

    def test_rejects_technical_or_wrong_class_checkpoint(self):
        original=deepcopy(self.payload)
        for change in ({'status':'technical_only'},{'classes':['D10','D00','D20']}):
            with self.subTest(change=change):
                self.payload=original|change
                self.write_checkpoint()
                with self.assertRaises(ValueError):self.load()

    def test_rejects_checkpoint_without_a_mapping_header(self):
        self.payload=[]
        self.write_checkpoint()
        with self.assertRaises(ValueError):self.load()

    def test_rejects_checkpoint_training_metadata_refused_by_the_loader(self):
        for training in (None,
                         {'split_ids':{'train_ids':['val'],'val_ids':['train']},'evaluation_content_read':False},
                         {'split_ids':self.split,'evaluation_content_read':True}):
            with self.subTest(training=training):
                self.payload['training_metadata']=training
                self.write_checkpoint()
                with self.assertRaises(ValueError):self.load()

    def test_rejects_stored_metrics_that_do_not_match_predictions(self):
        path=self.run/'inner_validation/metrics.json'
        metrics=json.loads(path.read_text(encoding='utf-8'))
        metrics['overall']['f1']=.25
        self.write_json(path,metrics)
        with self.assertRaisesRegex(ValueError,'metrics'):self.load()

    def test_rejects_training_history_that_does_not_select_recorded_checkpoint(self):
        self.result['best_epoch']=1
        self.write_json(self.training/'training_result.json',self.result)
        with self.assertRaisesRegex(ValueError,'history|epoch'):self.load()

    def test_rejects_changed_active_inference_dependency(self):
        (self.root/'TV3/src/proposed_method/clahe.py').write_text('# changed\n',encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'source'):self.load()

    def test_evaluation_input_is_blocked_before_report_reads(self):
        with patch.object(Path,'read_bytes',side_effect=AssertionError('Must reject before read')):
            with self.assertRaisesRegex(ValueError,'Evaluation'):
                report.build_report(report.PROJECT/'results/new_report',p_run=self.root/'Evaluation/no_read')


if __name__=='__main__':
    unittest.main()
