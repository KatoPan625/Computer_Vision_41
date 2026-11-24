"""Tests for TV3 E4 locked-P inference helper used by TV5."""

import importlib
import json
from pathlib import Path

import cv2
import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture
def e4_helper():
    return importlib.import_module('TV3.scripts.proposed_method.run_p_inference_e4')


def test_e4_helper_exposes_locked_constants(e4_helper):
    assert e4_helper.LOCKED_SHA256 == '972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e'
    assert e4_helper.LOCKED_CUTOFF == 0.30
    assert e4_helper.LOCKED_CONFIG.clip_limit == 2.0
    assert e4_helper.LOCKED_CONFIG.tile_grid_size == (8, 8)
    assert e4_helper.LOCKED_CONFIG.reduction == 8
    assert e4_helper.LOCKED_CONFIG.enable_clahe is True
    assert e4_helper.LOCKED_CONFIG.enable_ca is True


def test_e4_helper_rejects_evaluation_directory(e4_helper, tmp_path):
    eval_dir = tmp_path / 'Evaluation'
    eval_dir.mkdir()
    with pytest.raises(ValueError, match='Evaluation'):
        e4_helper.run_e4_inference(eval_dir, tmp_path / 'out.json')


def test_e4_helper_rejects_wrong_checkpoint_sha256(e4_helper, tmp_path):
    img_dir = tmp_path / 'stressed_alpha_050'
    img_dir.mkdir()
    ok, encoded = cv2.imencode('.png', np.full((64, 64, 3), 120, dtype=np.uint8))
    assert ok
    (img_dir / 'Japan_000070.png').write_bytes(encoded.tobytes())
    fake_ckpt = tmp_path / 'fake.pt'
    fake_ckpt.write_bytes(b'not-the-locked-checkpoint')
    with pytest.raises(ValueError, match='SHA256'):
        e4_helper.run_e4_inference(img_dir, tmp_path / 'out.json', checkpoint=fake_ckpt)


def test_e4_helper_predicts_from_directory_and_memory_batch(e4_helper, tmp_path):
    from TV3.src.proposed_method.detector import PModel, save_checkpoint
    from TV3.src.proposed_method.preprocessing import PConfig

    img_dir = tmp_path / 'stressed_alpha_050'
    img_dir.mkdir()
    sample_bgr = np.full((64, 64, 3), 90, dtype=np.uint8)
    ok, encoded = cv2.imencode('.png', sample_bgr)
    assert ok
    (img_dir / 'Japan_000070.png').write_bytes(encoded.tobytes())
    (img_dir / 'Japan_999999.png').write_bytes(encoded.tobytes())

    ckpt = tmp_path / 'tech.pt'
    save_checkpoint(ckpt, PModel(PConfig(imgsz=64)))

    out_json = tmp_path / 'e4_preds.json'
    record = e4_helper.run_e4_inference(
        img_dir,
        out_json,
        checkpoint=ckpt,
        allowed_ids=['Japan_000070'],
        verify_locked_sha=False,
        allow_technical=True,
    )
    assert out_json.is_file()
    saved = json.loads(out_json.read_text(encoding='utf-8'))
    assert saved == record
    assert record['cutoff'] == 0.30
    assert record['image_count'] == 1
    assert [p['image_id'] for p in record['predictions']] == ['Japan_000070']
    pred = record['predictions'][0]
    assert set(pred.keys()) == {'image_id', 'boxes', 'class_ids', 'scores'}
    assert len(pred['boxes']) == len(pred['class_ids']) == len(pred['scores'])

    batch = e4_helper.predict_bgr_batch(
        {'Japan_000070': sample_bgr},
        checkpoint=ckpt,
        verify_locked_sha=False,
        allow_technical=True,
    )
    assert batch == record['predictions']
