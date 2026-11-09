"""Reproduce current TV4 fallback differences using synthetic boxes only."""
import argparse
import json
from math import isclose
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--repo',type=Path,required=True)
args=parser.parse_args()
sys.path.insert(0,str(args.repo.resolve()))
from TV4.src.metrics import evaluate_detections

def check(name,sample,prediction,cap,expected_coco,expected_fallback):
    primary=evaluate_detections([sample],[prediction],max_dets=cap)['overall']['map50']
    with patch('TV4.src.evaluator.importlib.util.find_spec',return_value=None):
        fallback=evaluate_detections([sample],[prediction],max_dets=cap)['overall']['map50']
    assert isclose(primary,expected_coco,abs_tol=1e-12),(name,primary)
    assert isclose(fallback,expected_fallback,abs_tol=1e-12),(name,fallback)
    return {'name':name,'max_dets':cap,'coco_ap50':primary,'fallback_ap50':fallback}

overlap=SimpleNamespace(image_id='overlap',stratum='synthetic',width=100,height=100,
                        boxes=((0,0,10,10),(3,0,13,10)),labels=('D00','D00'))
overlap_prediction={'image_id':'overlap','boxes':[[0,0,6,10],[1,0,11,10]],
                    'class_ids':[0,0],'scores':[.9,.8]}
cap_sample=SimpleNamespace(image_id='cap',stratum='synthetic',width=200,height=100,
                           boxes=((0,0,10,10),),labels=('D00',))
cap_prediction={'image_id':'cap','boxes':[[20+12*i,20,30+12*i,30] for i in range(10)]+[[0,0,10,10]],
                'class_ids':[0]*11,'scores':[.99-.01*i for i in range(10)]+[.1]}
rows=[check('overlapping_unmatched_gt',overlap,overlap_prediction,100,1.,.504950495049505),
      check('max_dets_ignored',cap_sample,cap_prediction,10,0.,.09090909090909097)]
print(json.dumps({'current_defects_reproduced':rows,'synthetic_only':True,
                  'note':'Characterizes the old defect; after repair regression tests should require parity.'},indent=2))
