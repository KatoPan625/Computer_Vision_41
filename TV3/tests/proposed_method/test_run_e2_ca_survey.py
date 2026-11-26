"""Tests for full 3-value E2 CLAHE & Coordinate Attention reduction survey script."""

import importlib
from pathlib import Path

import numpy as np
import pytest


@pytest.fixture
def survey():
    return importlib.import_module('TV3.scripts.proposed_method.run_e2_ca_survey')


def test_survey_constants_match_p01_three_value_domains(survey):
    assert survey.CLIP_VALUES == (1.0, 2.0, 4.0)
    assert survey.REDUCTION_VALUES == (4, 8, 16)
    assert survey.LOCKED_CUTOFF == 0.30


def test_compose_clahe_and_ca_side_by_side_figures(survey, tmp_path):
    bgr = np.full((64, 64, 3), 110, dtype=np.uint8)
    bgr[20:24, 10:50] = 40
    preds_clip = {
        c: {'boxes': [[10.0, 18.0, 50.0, 26.0]], 'class_ids': [1], 'scores': [0.55]}
        for c in (1.0, 2.0, 4.0)
    }
    out_clahe = tmp_path / 'clahe_sweep.png'
    survey.compose_clahe_sweep_figure(
        bgr, preds_clip, out_clahe, image_id='Japan_test', cutoff=0.30, gt_boxes=[[10.0, 18.0, 50.0, 26.0]]
    )
    assert out_clahe.is_file() and out_clahe.stat().st_size > 1000

    stages_by_r = {
        r: {
            'p3_before_ca': np.random.default_rng(r).random((1, 8, 16, 16), dtype=np.float32),
            'p3_after_ca': np.random.default_rng(r + 1).random((1, 8, 16, 16), dtype=np.float32),
            'gate_h': np.full((1, 8, 16, 1), 0.6, dtype=np.float32),
            'gate_w': np.full((1, 8, 1, 16), 0.7, dtype=np.float32),
        }
        for r in (4, 8, 16)
    }
    preds_r = {
        r: {'boxes': [[10.0, 18.0, 50.0, 26.0]], 'class_ids': [1], 'scores': [0.45]}
        for r in (4, 8, 16)
    }
    out_ca = tmp_path / 'ca_sweep.png'
    survey.compose_ca_reduction_figure(
        bgr, stages_by_r, preds_r, out_ca, image_id='Japan_test', cutoff=0.30, gt_boxes=[[10.0, 18.0, 50.0, 26.0]]
    )
    assert out_ca.is_file() and out_ca.stat().st_size > 1000


def test_score_predictions_uses_shared_tv4_evaluator(survey):
    class FakeSample:
        def __init__(self, image_id, stratum, boxes, labels):
            self.image_id = image_id
            self.stratum = stratum
            self.width = 64
            self.height = 64
            self.boxes = boxes
            self.labels = labels

    samples = [
        FakeSample('img1', 'Tuong_phan_thap', [[10.0, 10.0, 50.0, 50.0]], ['D10']),
        FakeSample('img2', 'Tuong_phan_cao', [], []),
    ]
    preds = [
        {'image_id': 'img1', 'boxes': [[10.0, 10.0, 50.0, 50.0]], 'class_ids': [1], 'scores': [0.85]},
        {'image_id': 'img2', 'boxes': [], 'class_ids': [], 'scores': []},
    ]
    metrics = survey.score_predictions(samples, preds, cutoff=0.30)
    assert metrics['overall']['tp'] == 1
    assert metrics['overall']['fp'] == 0
    assert metrics['overall']['fn'] == 0
    assert metrics['overall']['map50'] > 0.99
