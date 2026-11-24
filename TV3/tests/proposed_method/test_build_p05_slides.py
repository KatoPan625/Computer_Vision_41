"""Tests for portable Python P05 slide generator (no Codex runtime cache dependency)."""

import importlib
from pathlib import Path
import zipfile

import pytest

ROOT = Path(__file__).resolve().parents[3]


def test_build_p05_slides_source_has_no_codex_hardcoded_paths():
    script = ROOT / 'TV3/scripts/proposed_method/build_p05_slides.py'
    assert script.is_file(), 'Missing portable build_p05_slides.py'
    text = script.read_text(encoding='utf-8')
    assert 'codex-runtimes' not in text
    assert '@oai/artifact-tool' not in text
    assert '/home/khoi/' not in text


def test_build_p05_slides_generates_valid_widescreen_pptx(tmp_path):
    pptx = pytest.importorskip('pptx')
    mod = importlib.import_module('TV3.scripts.proposed_method.build_p05_slides')
    out_pptx = tmp_path / 'TV3_P05_slides_test.pptx'
    info = mod.build_slides(output=out_pptx)
    assert out_pptx.is_file()
    assert info['slide_count'] >= 7
    with zipfile.ZipFile(out_pptx) as zf:
        assert zf.testzip() is None
    prs = pptx.Presentation(str(out_pptx))
    assert len(prs.slides) == info['slide_count']
    assert prs.slide_width > prs.slide_height
    all_text = '\n'.join(
        shape.text for slide in prs.slides for shape in slide.shapes if getattr(shape, 'has_text_frame', False)
    )
    assert 'CLAHE' in all_text
    assert 'Coordinate Attention' in all_text
    assert 'chưa có metric chất lượng' not in all_text
