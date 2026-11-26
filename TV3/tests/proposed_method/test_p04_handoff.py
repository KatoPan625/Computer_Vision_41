"""P04 hỗ trợ cấu hình/bàn giao; không chạy E2–E4 hoặc chọn protocol.

The provenance integration requires the complete dated TRAINING run and ARCHIVE
below, plus TV3/derived/p02_development_v1 and its unchanged source Development
files. It preserves their historical hashes and proves changed core source blocks
creation of a new candidate; registry and inventory tests need no local artifacts.
"""

from dataclasses import asdict
from hashlib import sha256
import importlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
TRAINING = ROOT / 'TV3/results/p02_finetune/20261107T184550+0700/training'
ARCHIVE = ROOT / 'TV3/results/p04_support/20261108T065500+0700/original_training_source'


@pytest.fixture
def support():
    return importlib.import_module('TV3.scripts.proposed_method.p04_handoff')


def test_registry_expands_one_factor_surveys_and_same_checkpoint_toggles(support):
    registry = json.loads((ROOT / 'TV3/configs/p04_variants.json').read_text(encoding='utf-8'))
    configs = support.expand_variants(registry)
    assert len(configs) == 8
    base = asdict(configs['full'])
    for field, expected in [('clip_limit', [1., 2., 4.]), ('reduction', [4, 8, 16])]:
        survey = [asdict(configs[name]) for name in registry['surveys'][field]]
        assert [c[field] for c in survey] == expected
        assert all({k: v for k, v in c.items() if k != field} ==
                   {k: v for k, v in base.items() if k != field} for c in survey)
    for name in ('full', 'clahe_off', 'ca_off', 'both_off'):
        assert support.checkpoint_reuse(configs[name], configs['full']) is True
    for name in ('clip_1', 'clip_4', 'reduction_4', 'reduction_16'):
        assert support.checkpoint_reuse(configs[name], configs['full']) is False
    assert asdict(configs['both_off']) == {**base, 'enable_clahe': False, 'enable_ca': False}


def test_registry_rejects_confounded_survey(support):
    registry = json.loads((ROOT / 'TV3/configs/p04_variants.json').read_text(encoding='utf-8'))
    registry['variants']['clip_1']['reduction'] = 4
    with pytest.raises(ValueError, match='one factor'):
        support.expand_variants(registry)


def test_source_inventory_covers_dependency_chain_and_verification_environment(support):
    """Missing local imports or the test/requirements environment breaks reproduction."""
    inventory = {path.relative_to(ROOT).as_posix() for path in support.source_files()}
    assert {
        'TV3/requirements.txt',
        'TV3/requirements-lock-linux-cpu.txt',
        'TV3/tests/conftest.py',
        'TV2/requirements-detectors.txt',
        'TV2/requirements.txt',
        'TV2/src/dataset.py',
        'TV2/src/detector_data.py',
        'TV2/src/image_io.py',
        'TV2/src/detector_metrics.py',
        'TV2/src/box_utils.py',
    } <= inventory


def test_source_inventory_automatically_includes_new_pipeline_modules(support, tmp_path, monkeypatch):
    """New CLAHE/guard implementation files must not need a hand-maintained file list."""
    # Build a synthetic checkout with empty placeholders, never a source snapshot.
    for path in support.source_files():
        placeholder = tmp_path / path.relative_to(ROOT)
        placeholder.parent.mkdir(parents=True, exist_ok=True)
        placeholder.write_text('')
    additions = ('TV3/src/proposed_method/clahe.py',
                 'TV3/src/proposed_method/dataset_guard.py')
    for relative in additions:
        (tmp_path / relative).write_text('"""Synthetic pipeline dependency."""\n')
    monkeypatch.setattr(support, 'REPO', tmp_path)
    monkeypatch.setattr(support, 'TV3', tmp_path / 'TV3')
    inventory = {path.relative_to(tmp_path).as_posix() for path in support.source_files()}
    assert set(additions) <= inventory


@pytest.mark.parametrize('target', ['source_folder', 'optional_handoff'])
def test_inventory_rejects_alias_before_listing_target(
        support, tmp_path, monkeypatch, target, symlink_or_skip):
    """Chỉ tạo checkout/Evaluation giả; inventory không đi xuyên alias."""
    import os
    for path in support.source_files():
        item = tmp_path / path.relative_to(ROOT)
        item.parent.mkdir(parents=True, exist_ok=True)
        item.write_text('')
    sealed = tmp_path / 'Evaluation'
    sealed.mkdir()
    if target == 'source_folder':
        (sealed / 'module.py').write_text('')
        folder = tmp_path / 'TV3/src/proposed_method'
        for item in folder.iterdir():
            item.unlink()  # Chỉ xóa placeholder fixture vừa tạo.
        folder.rmdir()
        symlink_or_skip(folder, sealed, target_is_directory=True)
    else:
        (sealed / 'handoff.md').write_text('')
        alias = tmp_path / 'TV3/docs/proposed_method/P04_handoff.md'
        alias.unlink()
        symlink_or_skip(alias, sealed / 'handoff.md')
    monkeypatch.setattr(support, 'REPO', tmp_path)
    monkeypatch.setattr(support, 'TV3', tmp_path / 'TV3')
    link = (tmp_path / 'TV3/src/proposed_method' if target == 'source_folder'
            else tmp_path / 'TV3/docs/proposed_method/P04_handoff.md')
    original_scandir, original_stat = os.scandir, os.stat
    touched = []

    def observe(original, path, *args, **kwargs):
        if isinstance(path, (str, os.PathLike)):
            value = Path(path)
            if value == link or 'Evaluation' in value.parts:
                if kwargs.get('follow_symlinks', True):
                    touched.append(str(path))
        return original(path, *args, **kwargs)

    monkeypatch.setattr(os, 'scandir', lambda p: observe(original_scandir, p))
    monkeypatch.setattr(os, 'stat', lambda p, *a, **k: observe(original_stat, p, *a, **k))
    with pytest.raises(ValueError):
        support.source_files()
    assert touched == []


@pytest.mark.integration
@pytest.mark.development
@pytest.mark.trained_checkpoint
def test_historical_training_cannot_create_candidate_for_changed_core_source(support, tmp_path):
    """The old OpenCV checkpoint is evidence of its original source, not the new pipeline."""
    output = tmp_path / 'candidate'
    config = json.loads((TRAINING / 'training_config.json').read_text(encoding='utf-8'))
    result = json.loads((TRAINING / 'training_result.json').read_text(encoding='utf-8'))
    assert result['status'] == 'trained_development'
    assert result['best_sha256'] == support.digest(TRAINING / 'best.pt') == \
        '972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e'
    assert config['source_sha256']['TV3/scripts/proposed_method/finetune_p.py'] == \
        '458d2be51a6ccacec83cbc2b9248c0aa44d4cc78ede0de38150a368c2f9a67d3'
    p01 = (ROOT / 'TV3/docs/proposed_method/P01_theory.md').read_bytes()
    preregistration = p01.split(b'<!-- BEGIN PREREGISTRATION P01-v1.0 -->')[1].split(
        b'<!-- END PREREGISTRATION P01-v1.0 -->')[0]
    assert sha256(preregistration).hexdigest() == \
        '3bb333040e5cee4e9316f424fe8b31d59af90f52ff4a31b7a3fa48f56af29b1a'
    for relative, expected in config['source_sha256'].items():
        assert support.digest(ARCHIVE / relative) == expected
    for relative in ('TV3/src/proposed_method/preprocessing.py',
                     'TV3/src/proposed_method/training.py'):
        assert support.digest(ROOT / relative) != config['source_sha256'][relative]
    external = json.loads((ROOT / 'TV3/configs/p04_integration_contract.json').read_text(encoding='utf-8'))
    assert external['m04']['p_confidence'] == 0.30
    assert external['m04']['selected_variant'] == 'full'
    assert external['e4']['protocol_reference'] == 'TV5/docs/e4_failure_stress/R02_e4_design.md'
    assert external['e4']['result_reference'] == 'TV5/reports/e4_failure_stress/R03_e4_report.md'
    assert external['e4']['levels'] == [1.0, 0.75, 0.5, 0.25, 0.125, 0.0]
    with pytest.raises(ValueError, match='Trained core source changed:'):
        support.create_candidate(TRAINING, ARCHIVE, output)
    assert not output.exists()


def test_p04_integration_contract_matches_r02_and_r03_e4_levels():
    """Unit check ensuring p04_integration_contract.json matches R02/R03 E4 levels."""
    external = json.loads((ROOT / 'TV3/configs/p04_integration_contract.json').read_text(encoding='utf-8'))
    assert external['m04']['p_confidence'] == 0.30
    assert external['e4']['levels'] == [1.0, 0.75, 0.5, 0.25, 0.125, 0.0]
    assert external['e4']['result_reference'] == 'TV5/reports/e4_failure_stress/R03_e4_report.md'


@pytest.mark.integration
@pytest.mark.trained_checkpoint
def test_verify_locked_production_accepts_portable_training_archive(support):
    """Post-lock verification validates best.pt, P01, portable 07/11 source archive, and locked contract."""
    report = support.verify_locked_production()
    assert report['integrity'] == 'PASS'
    assert report['checkpoint_sha256'] == '972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e'
    assert report['locked_cutoff'] == 0.30
    assert report['training_source_verified_count'] == 8


def test_candidate_rejects_technical_and_unsafe_input_before_writing(support, tmp_path):
    output = tmp_path / 'candidate'
    archive = tmp_path / 'training_source'
    archive.mkdir()
    fake_training = tmp_path / 'technical_training'
    fake_training.mkdir()
    with pytest.raises(ValueError):
        support.create_candidate(ROOT / 'TV2', archive, output)
    assert not output.exists()
    with pytest.raises(ValueError):
        support.create_candidate(fake_training, archive, ROOT / 'TV3/docs/forbidden_output')
    assert not (ROOT / 'TV3/docs/forbidden_output').exists()
    from TV3.src.proposed_method.detector import PModel, save_checkpoint
    from TV3.src.proposed_method.preprocessing import PConfig
    save_checkpoint(fake_training / 'best.pt', PModel(PConfig(imgsz=64)))
    (fake_training / 'training_config.json').write_text('{}')
    (fake_training / 'training_result.json').write_text(json.dumps({
        'status': 'trained_development', 'best_sha256': support.digest(fake_training / 'best.pt')}))
    with pytest.raises(ValueError, match='technical_only'):
        support.create_candidate(fake_training, archive, output)
    assert not output.exists()


@pytest.mark.parametrize('argument', ['training', 'training_source', 'output'])
@pytest.mark.parametrize('kind', ['lexical', 'alias'])
def test_candidate_inputs_reject_evaluation_before_metadata(
        support, tmp_path, monkeypatch, argument, kind, symlink_or_skip):
    """Entry point P04 không resolve trước guard; chỉ dùng Evaluation giả."""
    import os
    sealed = tmp_path / 'Evaluation'
    sealed.mkdir()
    alias = tmp_path / 'alias'
    if kind == 'alias':
        symlink_or_skip(alias, sealed, target_is_directory=True)
    protected = sealed if kind == 'lexical' else alias
    values = {'training': tmp_path / 'training', 'training_source': tmp_path / 'archive',
              'output': tmp_path / 'candidate'}
    values['training'].mkdir()
    values['training_source'].mkdir()
    values[argument] = protected / 'new' if argument == 'output' else protected
    touched = []
    original_stat, original_lstat = os.stat, os.lstat

    def observe(original, path, *args, **kwargs):
        if isinstance(path, (str, os.PathLike)) and 'Evaluation' in Path(path).parts:
            touched.append(str(path))
        return original(path, *args, **kwargs)

    monkeypatch.setattr(os, 'stat', lambda p, *a, **k: observe(original_stat, p, *a, **k))
    monkeypatch.setattr(os, 'lstat', lambda p, *a, **k: observe(original_lstat, p, *a, **k))
    with pytest.raises((ValueError, FileNotFoundError)):
        support.create_candidate(**values)
    assert touched == []
