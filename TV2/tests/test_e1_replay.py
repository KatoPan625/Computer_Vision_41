import csv
import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from freeze_tv2 import file_hash


SPEC = importlib.util.find_spec('replay_e1')
if SPEC is not None:
    import replay_e1 as replay


class ReplayAvailabilityTests(unittest.TestCase):
    def test_replay_command_is_available_without_model_files(self):
        self.assertIsNotNone(SPEC, 'Published E1 results need a dataset-free replay command')


@unittest.skipIf(SPEC is None, 'Replay command not implemented')
class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.report = self.root/'published'
        self.report.mkdir()
        self.output = self.root/'replayed'
        self.samples = [dict(image_id='positive',stratum='low',width=10,height=10,
                             boxes=[[1,1,8,8]],labels=['D10']),
                        dict(image_id='negative',stratum='low',width=10,height=10,boxes=[],labels=[])]
        self.write_json('evaluation_samples.json', self.samples)
        self.files = ['evaluation_samples.json']
        self.summary = dict(stratum='low',images=2,positive_images=1,negative_images=1,gt_count=1,
                            pred_count=2,pred_count_all_scores=2,tp=1,fp=1,fn=0,
                            precision=.5,recall=1.,f1=2/3,fp_on_negative_images=1,map50=.5,map50_95=.5)
        summaries, classes, images = [], [], []
        for model in 'ABCP':
            name = f'predictions/{model}.json'
            self.write_json(name,[dict(image_id='positive',boxes=[[1,1,8,8]],class_ids=[1],scores=[.9]),
                                  dict(image_id='negative',boxes=[[1,1,8,8]],class_ids=[1],scores=[.95])])
            self.files.append(name)
            metadata = dict(model_id=model,split='Evaluation',config_sha256='0'*64,
                            checkpoint_sha256='1'*64,prediction_sha256=file_hash(self.report/name))
            for stratum in ('low','ALL'):
                summaries.append(self.summary | dict(stratum=stratum) | metadata)
                for index,label in enumerate(('D00','D10','D20')):
                    classes.append(dict(stratum=stratum,class_id=index,label=label,gt_count=int(index==1),
                                        map50=.5 if index==1 else None,map50_95=.5 if index==1 else None) | metadata)
            for image_id,positive in [('positive',True),('negative',False)]:
                images.append(dict(image_id=image_id,stratum='low',width=10,height=10,gt_count=int(positive),
                                   pred_count_all_scores=1,pred_count=1,tp=int(positive),fp=int(not positive),fn=0,
                                   precision=float(positive),recall=float(positive),f1=float(positive)) | metadata)
        for name,values in [('e1_results.csv',summaries),('e1_by_class.csv',classes),('e1_per_image.csv',images)]:
            self.write_csv(name,values)
            self.files.append(name)
        self.manifest = dict(schema=1,split='Evaluation',classes=['D00','D10','D20'],
                             backend='pycocotools',version='2.0.11',
                             models=[dict(model_id=model,confidence_threshold=threshold)
                                     for model,threshold in zip('ABCP',[.15,.05,.1,.3])],files={})
        self.refresh()

    def write_json(self,name,value):
        path=self.report/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps(value),encoding='utf-8')

    def write_csv(self,name,values):
        with (self.report/name).open('w',encoding='utf-8-sig',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=list(values[0]))
            writer.writeheader();writer.writerows(values)

    def refresh(self):
        self.manifest['files']={name:file_hash(self.report/name) for name in self.files}
        self.write_json('e1_replay_manifest.json',self.manifest)

    def test_real_coco_replay_preserves_negative_and_known_fp(self):
        result=replay.replay(self.report,self.output)
        self.assertEqual(result['status'],'complete')
        self.assertFalse(result['model_inference_performed'])
        for model in 'ABCP':
            metrics=json.loads((self.output/model/'metrics.json').read_text(encoding='utf-8'))
            self.assertEqual((metrics['overall']['tp'],metrics['overall']['fp'],metrics['overall']['fn']),(1,1,0))
            self.assertEqual(metrics['overall']['negative_images'],1)
            self.assertAlmostEqual(metrics['overall']['map50'],.5)
        self.assertTrue((self.output/'verification.json').is_file())

    def test_corrupted_prediction_hash_and_path_escape_are_rejected(self):
        (self.report/'predictions/A.json').write_text('[]',encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'hash|changed'):
            replay.replay(self.report,self.output)
        self.refresh()
        self.manifest['files']['../outside.json']='0'*64
        self.write_json('e1_replay_manifest.json',self.manifest)
        with self.assertRaisesRegex(ValueError,'path|relative'):
            replay.replay(self.report,self.output)
        self.assertFalse(self.output.exists())

    def test_changed_metric_or_missing_duplicate_row_cannot_pass_comparison(self):
        path=self.report/'e1_results.csv'
        with path.open(encoding='utf-8-sig',newline='') as stream:
            original=list(csv.DictReader(stream))
        for kind in ('metric','missing','duplicate'):
            rows=[dict(row) for row in original]
            if kind=='metric': rows[0]['map50']='.9'
            if kind=='missing': rows.pop()
            if kind=='duplicate': rows.append(dict(rows[0]))
            self.write_csv('e1_results.csv',rows)
            self.refresh()
            with self.subTest(kind=kind),self.assertRaisesRegex(ValueError,'CSV|metric|rows'):
                replay.replay(self.report,self.output)
            self.assertFalse((self.output/'verification.json').exists())

    def test_input_change_during_export_prevents_complete_receipt(self):
        original=replay.write_csv
        changed=False
        def mutate(path,values):
            nonlocal changed
            original(path,values)
            if not changed:
                source=self.report/'predictions/A.json'
                source.write_text(source.read_text(encoding='utf-8')+' ',encoding='utf-8')
                changed=True
        with patch.object(replay,'write_csv',side_effect=mutate),self.assertRaisesRegex(ValueError,'hash|changed'):
            replay.replay(self.report,self.output)
        self.assertFalse((self.output/'verification.json').exists())

    def test_existing_output_and_input_output_alias_are_rejected(self):
        self.output.mkdir()
        sentinel=self.output/'keep.txt';sentinel.write_text('keep',encoding='utf-8')
        with self.assertRaises(FileExistsError):replay.replay(self.report,self.output)
        self.assertEqual(sentinel.read_text(encoding='utf-8'),'keep')
        with self.assertRaises(ValueError):replay.replay(self.report,self.report/'new')


if __name__ == '__main__':
    unittest.main()
