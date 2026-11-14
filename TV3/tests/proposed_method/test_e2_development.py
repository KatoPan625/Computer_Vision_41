"""E2 inference-only experiments must preserve P and exclude Evaluation."""

from dataclasses import asdict
from hashlib import sha256
import importlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
from types import SimpleNamespace

import cv2
import numpy as np
import pytest
import torch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
torch.set_num_threads(4)


@pytest.fixture
def experiment():
    return importlib.import_module('TV3.scripts.proposed_method.run_e2_development')


@pytest.fixture
def development(tmp_path):
    """One raw image, with membership in the real published Development split."""
    data = tmp_path / 'derived'
    image_id = 'Japan_000070'
    split = json.loads((ROOT / 'TV2/reports/tv2_development/split.json').read_text(encoding='utf-8'))
    split = {k: split[k] for k in ('train_ids', 'val_ids')}
    partition = 'train' if image_id in split['train_ids'] else 'val'
    relative = f'images/{partition}/{image_id}.png'
    path = data / relative
    path.parent.mkdir(parents=True)
    raw = np.random.default_rng(6).integers(0, 256, (27, 43, 3), dtype=np.uint8)
    ok, encoded = cv2.imencode('.png', raw)
    assert ok
    path.write_bytes(encoded.tobytes())
    manifest = {
        'split': 'Development', 'status': 'ready_data_only', 'p_input_stage': 'raw',
        'source_inputs_unchanged': True, 'classes': ['D00', 'D10', 'D20'],
        'split_ids': split, 'samples': [{'image_id': image_id, 'partition': partition,
                                        'derived_image': relative}],
        'derived_sha256': {relative: sha256(path.read_bytes()).hexdigest()},
    }
    (data / 'manifest.json').write_text(json.dumps(manifest), encoding='utf-8')
    return data, image_id, raw, manifest


@pytest.fixture
def checkpoint(experiment, tmp_path, monkeypatch):
    """Synthetic trained-format bundle; unit tests never require real weights."""
    from TV3.src.proposed_method.detector import PModel, save_checkpoint
    path = tmp_path / 'fixture.pt'
    save_checkpoint(path, PModel(), training_metadata={'synthetic_unit_fixture': True})
    monkeypatch.setattr(experiment, 'LOCKED_SHA256', sha256(path.read_bytes()).hexdigest())
    return path


@pytest.mark.parametrize('clip,ca', [(1.0, True), (4.0, False)])
def test_experiment_changes_only_requested_preprocessing_and_ca(
        experiment, development, checkpoint, tmp_path, clip, ca, monkeypatch):
    from TV3.src.proposed_method.detector import load_checkpoint
    from TV3.src.proposed_method.preprocessing import preprocess
    data, image_id, raw, _ = development
    before = checkpoint.read_bytes()
    detector = load_checkpoint(checkpoint)
    production_config = asdict(detector.config)
    weights = {k: v.clone() for k, v in detector.model.state_dict().items()}
    seen_pixels = []
    real_preprocess = importlib.import_module('TV3.src.proposed_method.detector').preprocess

    def observe(image, config):
        np.testing.assert_array_equal(image, raw)
        processed = real_preprocess(image, config)
        seen_pixels.append(processed)
        return processed

    # Use the real model, forward and preprocessing; observe their input boundary.
    monkeypatch.setattr(experiment, 'load_checkpoint', lambda path: detector)
    monkeypatch.setattr('TV3.src.proposed_method.detector.preprocess', observe)
    output = tmp_path / 'e2'
    record = experiment.run_ablation(data, checkpoint, output, clip_limit=clip,
                                     enable_ca=ca, image_ids=[image_id])
    assert record['split'] == 'Development'
    assert record['experiment'] == 'inference_only_ablation'
    assert record['production_config'] == json.loads(json.dumps(production_config))
    assert record['config'] == dict(record['production_config'], clip_limit=clip, enable_ca=ca)
    assert record['cutoff'] == 0.30
    assert record['production_configuration_changed'] is False
    assert record['evaluation_content_read'] is False
    assert record['parameter_selection_performed'] is False
    assert record['predictions'][0]['image_id'] == image_id
    assert set(record['predictions'][0]) == {'image_id', 'boxes', 'class_ids', 'scores'}
    assert len(seen_pixels) == 1
    np.testing.assert_array_equal(seen_pixels[0], preprocess(raw, detector.config))
    assert detector.model.model[22].enabled is ca
    for key, value in detector.model.state_dict().items():
        torch.testing.assert_close(value, weights[key], rtol=0, atol=0)
    assert checkpoint.read_bytes() == before
    assert json.loads((output / 'experiment.json').read_text(encoding='utf-8')) == record
    with pytest.raises(FileExistsError):
        experiment.run_ablation(data, checkpoint, output, image_ids=[image_id])


@pytest.mark.parametrize('kind,message', [
    ('evaluation', 'raw Development manifest'), ('unknown_id', 'Unknown Development image ID'),
    ('bad_image_hash', 'Development image changed'), ('wrong_split', 'published Development split'),
    ('unsafe_image', 'Unsafe Development image path'), ('production_output', 'e2_development'),
    ('checkpoint_hash', 'checkpoint SHA256 mismatch'),
])
def test_experiment_rejects_unsafe_inputs_before_output(experiment, development, tmp_path, kind, message):
    data, image_id, _, manifest = development
    checkpoint = tmp_path / 'not_locked.pt'
    checkpoint.write_bytes(b'not the locked checkpoint')
    output = tmp_path / 'e2'
    ids = [image_id]
    if kind == 'evaluation':
        manifest['split'] = 'Evaluation'
    elif kind == 'unknown_id':
        ids = ['evaluation_id']
    elif kind == 'bad_image_hash':
        manifest['derived_sha256'] = {k: '0' * 64 for k in manifest['derived_sha256']}
    elif kind == 'wrong_split':
        manifest['split_ids']['val_ids'] = []
    elif kind == 'unsafe_image':
        manifest['samples'][0]['derived_image'] = '../Evaluation/secret.png'
    elif kind == 'production_output':
        output = ROOT / 'TV3/results/p02_finetune/forbidden_e2'
    (data / 'manifest.json').write_text(json.dumps(manifest), encoding='utf-8')
    with pytest.raises(ValueError, match=message):
        experiment.run_ablation(data, checkpoint, output, image_ids=ids)
    assert not output.exists()


@pytest.mark.parametrize('argument', ['data', 'checkpoint', 'output'])
def test_lexical_evaluation_is_blocked_before_metadata(experiment, tmp_path, monkeypatch, argument):
    import os
    values = {'data': tmp_path / 'data', 'checkpoint': tmp_path / 'checkpoint.pt',
              'output': tmp_path / 'e2'}
    values[argument] = tmp_path / 'Evaluation' / 'never_open'
    original_lstat = os.lstat

    def observe(path, *args, **kwargs):
        assert 'Evaluation' not in Path(path).parts
        return original_lstat(path, *args, **kwargs)

    monkeypatch.setattr(os, 'lstat', observe)
    with pytest.raises(ValueError, match='Unsafe Development'):
        experiment.run_ablation(values['data'], values['checkpoint'], values['output'])
    assert not (tmp_path / 'e2').exists()


def test_evaluation_alias_is_rejected(experiment, tmp_path, symlink_or_skip):
    evaluation = tmp_path / 'Evaluation'
    evaluation.mkdir()
    alias = tmp_path / 'alias'
    symlink_or_skip(alias, evaluation, target_is_directory=True)
    with pytest.raises(ValueError, match='Unsafe Development'):
        experiment.run_ablation(alias, tmp_path / 'unused.pt', tmp_path / 'e2')
    assert not (tmp_path / 'e2').exists()


def test_checkpoint_config_drift_is_rejected(experiment, development, checkpoint, tmp_path, monkeypatch):
    from dataclasses import replace
    from TV3.src.proposed_method.detector import load_checkpoint
    detector = load_checkpoint(checkpoint)
    detector.model.p_config = replace(detector.config, clip_limit=4.0)
    monkeypatch.setattr(experiment, 'load_checkpoint', lambda path: detector)
    data, image_id, _, _ = development
    with pytest.raises(ValueError, match='production config'):
        experiment.run_ablation(data, checkpoint, tmp_path / 'e2', image_ids=[image_id])
    assert not (tmp_path / 'e2').exists()


def test_default_population_is_only_published_inner_validation(
        experiment, development, checkpoint, tmp_path, monkeypatch):
    from TV3.src.proposed_method.detector import load_checkpoint
    data, _, _, manifest = development
    payload = next((data / 'images').rglob('*.png')).read_bytes()
    manifest['samples'], manifest['derived_sha256'] = [], {}
    for image_id in manifest['split_ids']['val_ids']:
        relative = f'images/val/{image_id}.png'
        path = data / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)
        manifest['samples'].append({'image_id': image_id, 'partition': 'val', 'derived_image': relative})
        manifest['derived_sha256'][relative] = sha256(payload).hexdigest()
    (data / 'manifest.json').write_text(json.dumps(manifest), encoding='utf-8')
    detector = load_checkpoint(checkpoint)
    # Real inference is covered above; isolate selection from repeated model forwards.
    monkeypatch.setattr(detector, 'predict', lambda raw: {'boxes': [], 'class_ids': [], 'scores': []})
    monkeypatch.setattr(experiment, 'load_checkpoint', lambda path: detector)
    record = experiment.run_ablation(data, checkpoint, tmp_path / 'default_e2')
    assert len(record['predictions']) == 18
    assert [row['image_id'] for row in record['predictions']] == manifest['split_ids']['val_ids']


@pytest.mark.parametrize('clip', [0, -1, float('nan'), float('inf')])
def test_invalid_clip_fails_before_any_output(experiment, tmp_path, clip):
    with pytest.raises(ValueError, match='clip_limit'):
        experiment.run_ablation(tmp_path / 'unused', tmp_path / 'unused.pt', tmp_path / 'e2', clip_limit=clip)
    assert not (tmp_path / 'e2').exists()


@pytest.mark.parametrize('encoding', ['utf-8', 'cp1252'])
def test_cli_exposes_only_development_experiments(encoding):
    result = subprocess.run([sys.executable, '-B', str(ROOT / 'TV3/scripts/proposed_method/run_e2_development.py'),
                             '--help'], cwd=ROOT, env=dict(os.environ, PYTHONIOENCODING=encoding),
                            text=True, encoding=encoding, capture_output=True)
    assert result.returncode == 0, result.stderr
    assert '--clip-limit' in result.stdout and '--ca' in result.stdout
    assert '--cutoff' not in result.stdout and '--allow-evaluation' not in result.stdout


def test_cli_summary_supports_unicode_output_with_cp1252(tmp_path):
    output = tmp_path / 'thử_nghiệm'
    # Exercise the real CLI parser/summary without historical weights or inference.
    code = '''
import importlib
module = importlib.import_module('TV3.scripts.proposed_method.run_e2_development')
module.run_ablation = lambda *args, **kwargs: {
    'experiment': 'inference_only_ablation', 'split': 'Development',
    'predictions': [], 'cutoff': 0.30}
module.main()
'''
    result = subprocess.run([sys.executable, '-B', '-c', code, '--output', str(output)],
                            cwd=ROOT, env=dict(os.environ, PYTHONIOENCODING='cp1252'),
                            text=True, encoding='cp1252', capture_output=True)
    assert result.returncode == 0, result.stderr
    assert result.stdout.isascii()
    assert json.loads(result.stdout)['output'] == str(output)


@pytest.mark.parametrize('argument', ['data', 'checkpoint', 'output', 'image'])
def test_reparse_directory_is_blocked_before_children(
        experiment, development, tmp_path, monkeypatch, argument):
    data, image_id, _, manifest = development
    values = {'data': data, 'checkpoint': tmp_path / 'unused.pt', 'output': tmp_path / 'e2'}
    if argument == 'data':
        alias = data
    elif argument == 'image':
        alias = data / Path(manifest['samples'][0]['derived_image']).parent
    else:
        alias = tmp_path / f'{argument}_alias'
        alias.mkdir()
        values[argument] = alias / ('locked.pt' if argument == 'checkpoint' else 'new_run')
    # Output redirects to a production-like directory; inputs redirect to Evaluation.
    target = tmp_path / ('production' if argument == 'output' else 'Evaluation')
    alias.rename(target)
    (target / 'sentinel').write_bytes(b'keep unchanged')
    before = {p.relative_to(target): p.read_bytes() for p in target.rglob('*') if p.is_file()}
    if os.name == 'nt':
        # Junctions do not require Windows symlink privilege. Fail on unrelated errors.
        result = subprocess.run(['cmd', '/c', 'mklink', '/J', str(alias), str(target)],
                                capture_output=True)
        assert result.returncode == 0, repr(result.stderr)
    else:
        alias.mkdir()

    original_lstat, original_stat = Path.lstat, os.stat
    seen_alias = []

    def check_path(path):
        candidate = Path(path)
        assert candidate != target and not candidate.is_relative_to(target)
        assert candidate == alias or not candidate.is_relative_to(alias)
        return candidate

    def observe_lstat(path, *args, **kwargs):
        candidate = check_path(path)
        metadata = original_lstat(path, *args, **kwargs)
        if candidate == alias:
            seen_alias.append(candidate)
            if os.name != 'nt':
                return SimpleNamespace(st_mode=metadata.st_mode,
                                       st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT)
        return metadata

    def observe_stat(path, *args, **kwargs):
        candidate = check_path(path)
        assert candidate != alias or kwargs.get('follow_symlinks') is False, (
            'must reject the junction before following stat')
        return original_stat(path, *args, **kwargs)

    with monkeypatch.context() as guard:
        guard.setattr(Path, 'lstat', observe_lstat)
        guard.setattr(os, 'stat', observe_stat)
        with pytest.raises(ValueError, match='Unsafe Development'):
            experiment.run_ablation(**values, image_ids=[image_id])
    assert seen_alias
    assert {p.relative_to(target): p.read_bytes() for p in target.rglob('*') if p.is_file()} == before
    assert not (target / 'new_run').exists()


def test_manifest_reparse_file_is_blocked_before_read(
        experiment, development, tmp_path, monkeypatch):
    data, image_id, _, _ = development
    manifest = data / 'manifest.json'
    original_lstat, original_open = Path.lstat, Path.open

    def observe_lstat(path, *args, **kwargs):
        metadata = original_lstat(path, *args, **kwargs)
        if Path(path) == manifest:
            return SimpleNamespace(st_mode=metadata.st_mode,
                                   st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT)
        return metadata

    def observe_open(path, *args, **kwargs):
        assert path != manifest, 'must reject the reparse file before reading it'
        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(Path, 'lstat', observe_lstat)
    monkeypatch.setattr(Path, 'open', observe_open)
    with pytest.raises(ValueError, match='Unsafe Development'):
        experiment.run_ablation(data, tmp_path / 'unused.pt', tmp_path / 'e2', image_ids=[image_id])


@pytest.mark.parametrize('error', [PermissionError('denied'), OSError(5, 'I/O error')])
def test_path_guard_propagates_unrelated_os_errors(experiment, tmp_path, monkeypatch, error):
    alias = tmp_path / 'data'
    original_lstat = Path.lstat

    def observe(path, *args, **kwargs):
        if Path(path) == alias:
            raise error
        return original_lstat(path, *args, **kwargs)

    monkeypatch.setattr(Path, 'lstat', observe)
    with pytest.raises(type(error)) as caught:
        experiment.run_ablation(alias, tmp_path / 'unused.pt', tmp_path / 'e2')
    assert caught.value is error
