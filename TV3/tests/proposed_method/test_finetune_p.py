"""Kiểm entry point train thật; chỉ Development, không phải thí nghiệm E1–E4.

Pretrained integration requires TV3/weights/pretrained/yolov8s-v8.4.0.pt.
Development training smoke tests also require TV3/derived/p02_development_v1
and its unchanged source Development files referenced by the manifest.
"""

import importlib
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tempfile

import cv2
import numpy as np
import pytest
import torch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
os.environ['YOLO_CONFIG_DIR'] = str(ROOT / 'TV3/.cache/ultralytics')
os.environ['MPLCONFIGDIR'] = str(ROOT / 'TV3/.cache/matplotlib')
os.environ['YOLO_OFFLINE'] = 'True'
os.environ['YOLO_AUTOINSTALL'] = 'False'
torch.set_num_threads(4)


@pytest.fixture
def runner():
    return importlib.import_module('TV3.scripts.proposed_method.finetune_p')


@pytest.fixture
def relocated_data(tmp_path, monkeypatch, runner):
    """63 synthetic files with unchanged provenance naming an absent old checkout."""
    tv3 = tmp_path / 'clone/TV3'
    recorded = tmp_path / 'absent_original/TV3'
    monkeypatch.setattr(runner, 'TV3', tv3)
    monkeypatch.setattr(runner, 'REPO', tv3.parent)
    data = tv3 / 'derived/raw'
    data.mkdir(parents=True)
    split = {'train_ids': [], 'val_ids': []}
    audited, samples, source_hashes, derived_hashes = [], [], {}, {}
    ok, encoded = cv2.imencode('.png', np.full((24, 40, 3), 72, np.uint8))
    assert ok
    image_bytes = encoded.tobytes()
    for tier in ('Tuong_phan_thap', 'Tuong_phan_trung_binh', 'Tuong_phan_cao'):
        for index in range(21):
            name = f'{tier}_{index:02}'
            part = 'train' if index < 15 else 'val'
            split[f'{part}_ids'].append(name)
            image_rel = Path(f'Chia_tap_du_lieu/Development/{tier}/{name}.png')
            xml_rel = Path(f'Chia_tap_du_lieu/Development/XML_tuong_ung/{tier}/{name}.xml')
            xml_bytes = (f'<annotation><filename>{name}.png</filename><size><width>40</width>'
                         '<height>24</height></size></annotation>').encode()
            for relative, content in ((image_rel, image_bytes), (xml_rel, xml_bytes)):
                path = tv3 / 'Du_lieu_thu_nghiem' / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(content)
                source_hashes[str(recorded / 'Du_lieu_thu_nghiem' / relative)] = sha256(content).hexdigest()
            audited.append({'image_id': name, 'stratum': tier, 'image_path': image_rel.as_posix(),
                            'annotation_path': xml_rel.as_posix(), 'width': 40, 'height': 24,
                            'image_sha256': sha256(image_bytes).hexdigest(),
                            'annotation_sha256': sha256(xml_bytes).hexdigest()})
            row = {'image_id': name, 'stratum': tier, 'partition': part,
                   'image_path': str(recorded / 'Du_lieu_thu_nghiem' / image_rel),
                   'annotation_path': str(recorded / 'Du_lieu_thu_nghiem' / xml_rel),
                   'derived_image': f'images/{part}/{name}.png', 'derived_label': f'labels/{part}/{name}.txt'}
            samples.append(row)
            for relative, content in ((row['derived_image'], image_bytes), (row['derived_label'], b'')):
                path = data / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(content)
                derived_hashes[relative] = sha256(content).hexdigest()
    split_path = tv3.parent / 'TV2/reports/tv2_development/split.json'
    split_path.parent.mkdir(parents=True)
    split_path.write_text(json.dumps(split))
    audit_path = tv3 / 'results/dataset_audit/audit.json'
    audit_path.parent.mkdir(parents=True)
    audit_path.write_text(json.dumps({'data_root': str(recorded / 'Du_lieu_thu_nghiem'),
                                     'error_count': 0, 'development_manifest': audited}))
    yaml_bytes = f'path: {recorded}/derived/raw\ntrain: images/train\nval: images/val\n'.encode()
    (data / 'data.yaml').write_bytes(yaml_bytes)
    derived_hashes['data.yaml'] = sha256(yaml_bytes).hexdigest()
    manifest = {'split': 'Development', 'status': 'ready_data_only', 'p_input_stage': 'raw',
                'source_inputs_unchanged': True, 'classes': ['D00', 'D10', 'D20'],
                'class_mapping': {'D00': 0, 'D10': 1, 'D20': 2}, 'split_ids': split,
                'split_source': str(recorded.parent / 'TV2/reports/tv2_development/split.json'),
                'split_sha256': sha256(split_path.read_bytes()).hexdigest(),
                'audit_source': str(recorded / 'results/dataset_audit/audit.json'),
                'audit_sha256': sha256(audit_path.read_bytes()).hexdigest(),
                'source_sha256': source_hashes, 'derived_sha256': derived_hashes, 'samples': samples}
    (data / 'manifest.json').write_text(json.dumps(manifest))
    return data, tv3, recorded, manifest, audit_path, split_path


def test_verify_relocated_development_preserves_provenance_bytes_without_old_root_io(
        runner, relocated_data, monkeypatch):
    data, tv3, recorded, manifest, audit, split = relocated_data
    original_bytes = {path: path.read_bytes() for path in (data / 'manifest.json', audit, split, data / 'data.yaml')}
    original_stat, original_lstat, original_open = os.stat, os.lstat, Path.open

    def check(value):
        if isinstance(value, (str, os.PathLike)):
            path = Path(value)
            assert not path.is_relative_to(recorded), f'Touched recorded old root: {path}'
            assert not any(part.casefold() == 'evaluation' for part in path.parts)

    def metadata(original, path, *args, **kwargs):
        check(path)
        return original(path, *args, **kwargs)

    def opened(path, *args, **kwargs):
        check(path)
        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(os, 'stat', lambda p, *a, **k: metadata(original_stat, p, *a, **k))
    monkeypatch.setattr(os, 'lstat', lambda p, *a, **k: metadata(original_lstat, p, *a, **k))
    monkeypatch.setattr(Path, 'open', opened)
    verified, samples = runner.verify_data(data)
    assert verified == manifest
    assert len(samples) == 63
    assert all(sample.image_path.is_relative_to(tv3 / 'Du_lieu_thu_nghiem') for sample in samples)
    assert {path: path.read_bytes() for path in original_bytes} == original_bytes


def test_relocated_training_requires_fresh_yaml_before_model_or_output(runner, relocated_data, monkeypatch):
    """Không dùng native trainer mở YAML còn chỉ vào root cũ hoặc sửa artifact cũ."""
    data, tv3, _, _, _, _ = relocated_data
    before = (data / 'data.yaml').read_bytes()
    output = tv3 / '.cache/new_training'

    def forbidden(*args, **kwargs):
        raise AssertionError('Model/training started before checking stale YAML')

    monkeypatch.setattr(runner, 'PModel', forbidden)
    with pytest.raises(ValueError, match='Data YAML records another root'):
        runner.run_training(data, tv3 / 'missing_pretrained.pt', output, epochs=1)
    assert not output.exists()
    assert (data / 'data.yaml').read_bytes() == before


@pytest.mark.parametrize('entry', ['verify_data', 'training_output'])
@pytest.mark.parametrize('kind', ['lexical', 'alias'])
def test_training_entry_rejects_evaluation_before_metadata(runner, tmp_path, monkeypatch, entry, kind,
                                                         symlink_or_skip):
    """Các đường vào CLI trainer cũng preflight trước metadata; chỉ dùng fixture."""
    sealed = tmp_path / 'Evaluation'
    sealed.mkdir()
    alias = tmp_path / 'alias'
    if kind == 'alias':
        symlink_or_skip(alias, sealed, target_is_directory=True)
    protected = sealed if kind == 'lexical' else alias
    touched = []
    original = os.stat

    def observe(path, *args, **kwargs):
        if isinstance(path, (str, os.PathLike)):
            p = Path(path)
            if ('Evaluation' in p.parts or p == alias) and kwargs.get('follow_symlinks', True):
                touched.append(str(path))
        return original(path, *args, **kwargs)

    monkeypatch.setattr(os, 'stat', observe)
    with pytest.raises(ValueError):
        if entry == 'verify_data':
            runner.verify_data(protected)
        else:
            runner.run_training(tmp_path / 'missing', tmp_path / 'missing.pt', protected / 'run', epochs=1)
    assert touched == []


@pytest.mark.parametrize('change', ['audit', 'split', 'source', 'derived', 'source_escape', 'source_missing',
                                   'audit_escape', 'wrong_classes'])
def test_relocated_development_rejects_tampering(runner, relocated_data, change):
    data, tv3, recorded, manifest, audit, split = relocated_data
    if change in ('audit', 'split'):
        path = audit if change == 'audit' else split
        path.write_bytes(path.read_bytes() + b'\n')
    elif change in ('source', 'derived'):
        row = manifest['samples'][0]
        path = (tv3 / Path(row['image_path']).relative_to(recorded) if change == 'source'
                else data / row['derived_image'])
        path.write_bytes(path.read_bytes() + b'tampered')
    else:
        if change == 'source_escape':
            key = next(iter(manifest['source_sha256']))
            manifest['source_sha256'][str(recorded / 'Du_lieu_thu_nghiem/Chia_tap_du_lieu/Development/../escape.png')] = manifest['source_sha256'].pop(key)
        elif change == 'source_missing':
            manifest['source_sha256'].pop(next(iter(manifest['source_sha256'])))
        elif change == 'audit_escape':
            manifest['audit_source'] = str(recorded / 'results/dataset_audit/../elsewhere.json')
        else:
            manifest['classes'] = ['D10', 'D00', 'D20']
        (data / 'manifest.json').write_text(json.dumps(manifest))
    with pytest.raises(ValueError):
        runner.verify_data(data)


# Chọn AP50 hữu hạn lớn nhất, hòa chọn sớm; không tự đổi tiêu chí theo kết quả.
def test_checkpoint_selection_keeps_earliest_tie_and_rejects_nan(runner):
    assert runner.is_better(.2, None)
    assert runner.is_better(.3, .2)
    assert not runner.is_better(.2, .2)
    assert not runner.is_better(.1, .2)
    with pytest.raises(ValueError):
        runner.is_better(float('nan'), .2)


# Config phải bị từ chối trước khi kiểm output đã tồn tại hoặc đọc data chưa có.
@pytest.mark.parametrize('values, imgsz, error, message', [
    ({}, 64, TypeError, 'PConfig'),
    ({'imgsz': 32}, 64, ValueError, 'imgsz'),
    ({'imgsz': 64, 'enable_c_block': False}, 64, ValueError, 'enable'),
    ({'imgsz': 64, 'enable_clahe': False}, 64, ValueError, 'enable'),
    ({'imgsz': 64, 'enable_ca': False}, 64, ValueError, 'enable'),
])
def test_invalid_training_config_is_rejected_before_output_or_data(runner, values, imgsz, error, message):
    from TV3.src.proposed_method.preprocessing import PConfig
    config = PConfig(**values) if values else values
    with pytest.raises(error, match=message):
        runner.run_training(ROOT / 'TV3/.cache/missing_development',
                            ROOT / 'TV3/.cache/missing_weights.pt', ROOT / 'TV3/.cache',
                            epochs=1, imgsz=imgsz, p_config=config)


# --p-config cũng phải chặn đường Evaluation trước khi mở nội dung JSON.
def test_cli_rejects_unsafe_config_before_reading(runner, monkeypatch):
    with tempfile.TemporaryDirectory(prefix='p_train_config_guard_', dir=ROOT / 'TV3/.cache') as directory:
        config = Path(directory) / 'Evaluation/config.json'
        config.parent.mkdir()
        config.write_text('{}')  # fixture tổng hợp; không đọc dữ liệu Evaluation của dự án
        real_open = Path.open

        def guarded_open(path, *args, **kwargs):
            assert path != config, 'Opened an unsafe training config'
            return real_open(path, *args, **kwargs)

        monkeypatch.setattr(Path, 'open', guarded_open)
        monkeypatch.setattr(sys, 'argv', ['finetune_p.py', '--data', str(Path(directory) / 'missing_data'),
                                         '--pretrained', str(Path(directory) / 'missing_weights.pt'),
                                         '--output', str(Path(directory) / 'run'), '--p-config', str(config)])
        with pytest.raises(ValueError, match='Unsafe'):
            runner.main()


# Bắt nạp nhầm n/weights sửa sau tải; đây là pretrained thật, không fixture random.
@pytest.mark.integration
@pytest.mark.pretrained
def test_official_pretrained_mapping_is_exact_and_ca_is_separate(runner):
    from TV3.src.proposed_method.detector import PModel
    from TV3.src.proposed_method.preprocessing import PConfig
    path = ROOT / 'TV3/weights/pretrained/yolov8s-v8.4.0.pt'
    model = PModel(PConfig(imgsz=64))
    ca_before = {k: v.clone() for k, v in model.model[22].state_dict().items()}
    report = runner.initialize_pretrained(model, path)
    assert report['transferred_tensors'] == 349
    assert report['transferred_exact'] and report['ca_unchanged']
    assert len(report['skipped_classifier_keys']) == 6
    for key, value in model.model[22].state_dict().items():
        torch.testing.assert_close(value, ca_before[key], rtol=0, atol=0)


def _local_derived_data(directory: Path) -> Path:
    """Use p02_development_v1 if its YAML matches ROOT, else prepare a fresh derived dataset."""
    import yaml
    from TV3.scripts.proposed_method.prepare_p_data import DEFAULT_AUDIT, DEFAULT_SPLIT, prepare_dataset
    default_data = ROOT / 'TV3/derived/p02_development_v1'
    data_yaml = yaml.safe_load((default_data / 'data.yaml').read_text(encoding='utf-8'))
    if Path(data_yaml['path']).absolute() == default_data:
        return default_data
    relocated = ROOT / 'TV3/derived' / f'_smoke_{directory.name}'
    prepare_dataset(ROOT / 'TV3/Du_lieu_thu_nghiem', DEFAULT_SPLIT, DEFAULT_AUDIT, relocated, verify=True, imgsz=640)
    return relocated


# Một epoch thật đi qua constructor, train loop, loss/backward/optimizer/EMA/selector/export.
@pytest.mark.integration
@pytest.mark.development
@pytest.mark.pretrained
@pytest.mark.smoke
def test_real_development_one_epoch_finetune_roundtrip(runner, monkeypatch):
    import shutil
    from TV3.src.proposed_method.detector import load_checkpoint
    threads = []
    real_step = runner.DevelopmentTrainer.optimizer_step

    def observed_step(trainer):
        threads.append(torch.get_num_threads())
        return real_step(trainer)

    monkeypatch.setattr(runner.DevelopmentTrainer, 'optimizer_step', observed_step)
    with tempfile.TemporaryDirectory(prefix='p_train_test_', dir=ROOT / 'TV3/.cache') as directory:
        output = Path(directory) / 'run'
        data_dir = _local_derived_data(Path(directory))
        try:
            result = runner.run_training(data_dir,
                                         ROOT / 'TV3/weights/pretrained/yolov8s-v8.4.0.pt',
                                         output, epochs=1, imgsz=64, batch=4)
            assert result['status'] == 'trained_development'
            assert result['epochs_completed'] == 1 and result['optimizer_steps'] > 0
            assert result['ca_updated'] and result['source_inputs_unchanged']
            assert result['best_epoch'] == 1 and result['checkpoint_reload_predict_equal']
            assert threads and set(threads) == {4}, 'Native constructor changed the declared CPU threads'
            assert result['effective_threads'] == 4 and any(result['ca_parameter_updates'].values())
            loaded = load_checkpoint(result['best_checkpoint'])
            assert loaded.status == 'trained'
            assert loaded.model.model[22].f == 15 and loaded.model.model[23].f == [22,18,21]
            config = json.loads((output / 'training_config.json').read_text(encoding='utf-8'))
            assert config['selection']['tie_break'] == 'earliest epoch'
            assert config['train_options']['augmentations'] == [] and config['effective_threads'] == 4
            assert (output / 'last.pt').is_file() and (output / 'history.jsonl').is_file()
            with pytest.raises(FileExistsError):
                runner.run_training(data_dir,
                                    ROOT / 'TV3/weights/pretrained/yolov8s-v8.4.0.pt', output, epochs=1, imgsz=64)
        finally:
            if data_dir != ROOT / 'TV3/derived/p02_development_v1' and data_dir.exists():
                shutil.rmtree(data_dir)


# Một biến thể Development nhỏ qua CLI, không sweep/không thay ngân sách train chính.
@pytest.mark.integration
@pytest.mark.development
@pytest.mark.pretrained
@pytest.mark.smoke
def test_cli_real_one_epoch_variant_preserves_config_and_strict_reload(runner, monkeypatch):
    import shutil
    from TV3.src.proposed_method.detector import load_checkpoint
    from TV3.src.proposed_method.preprocessing import PConfig
    values = {'clip_limit': 1.0, 'tile_grid_size': [8, 8], 'reduction': 4, 'imgsz': 64,
              'enable_c_block': True, 'enable_clahe': True, 'enable_ca': True}
    expected = PConfig(clip_limit=1.0, reduction=4, imgsz=64)
    real_step = runner.DevelopmentTrainer.optimizer_step

    def checked_step(trainer):
        assert trainer.p_config == expected
        return real_step(trainer)

    monkeypatch.setattr(runner.DevelopmentTrainer, 'optimizer_step', checked_step)
    with tempfile.TemporaryDirectory(prefix='p_train_variant_test_', dir=ROOT / 'TV3/.cache') as directory:
        config_path, output = Path(directory) / 'p_config.json', Path(directory) / 'run'
        config_path.write_text(json.dumps(values))
        data_dir = _local_derived_data(Path(directory))
        try:
            monkeypatch.setattr(sys, 'argv', ['finetune_p.py', '--data', str(data_dir),
                                             '--pretrained', str(ROOT / 'TV3/weights/pretrained/yolov8s-v8.4.0.pt'),
                                             '--output', str(output), '--epochs', '1', '--imgsz', '64', '--batch', '4',
                                             '--p-config', str(config_path)])
            runner.main()
            record = json.loads((output / 'training_config.json').read_text(encoding='utf-8'))
            result = json.loads((output / 'training_result.json').read_text(encoding='utf-8'))
            assert record['p_config'] == values
            assert result['status'] == 'trained_development' and result['epochs_completed'] == 1
            assert result['ca_updated'] and result['checkpoint_reload_predict_equal']
            for filename in ('best.pt', 'last.pt'):
                loaded = load_checkpoint(output / filename)
                assert loaded.status == 'trained' and loaded.config == expected
                assert loaded.model.model[22].conv1.out_channels == 32
                payload = torch.load(output / filename, map_location='cpu', weights_only=True)
                saved_config = json.loads(json.dumps(payload['config']))
                training_config = json.loads(json.dumps(payload['training_metadata']['p_config']))
                assert saved_config == training_config == values
        finally:
            if data_dir != ROOT / 'TV3/derived/p02_development_v1' and data_dir.exists():
                shutil.rmtree(data_dir)


def test_verify_freshly_prepared_derived_on_relocated_checkout(runner, relocated_data):
    """When prepare_p_data runs on a relocated clone using a historical audit JSON, verify_data accepts it."""
    from TV3.scripts.proposed_method.prepare_p_data import prepare_dataset
    _, tv3, _, _, audit_path, split_path = relocated_data
    fresh = tv3 / 'derived/fresh_local'
    prepare_dataset(tv3 / 'Du_lieu_thu_nghiem', split_path, audit_path, fresh, verify=True, imgsz=64)
    verified, samples = runner.verify_data(fresh)
    assert verified['status'] == 'ready_data_only'
    assert len(samples) == 63


def test_verify_freshly_prepared_derived_on_relocated_checkout_rejects_tampered_source_hash(runner, relocated_data):
    """Even when current_root is allowed on a relocated checkout, any source hash mismatch must still fail."""
    from TV3.scripts.proposed_method.prepare_p_data import prepare_dataset
    _, tv3, _, _, audit_path, split_path = relocated_data
    fresh = tv3 / 'derived/fresh_local_tampered'
    prepare_dataset(tv3 / 'Du_lieu_thu_nghiem', split_path, audit_path, fresh, verify=True, imgsz=64)
    manifest = json.loads((fresh / 'manifest.json').read_text(encoding='utf-8'))
    first_source = Path(manifest['samples'][0]['image_path'])
    first_source.write_bytes(first_source.read_bytes() + b'tampered')
    with pytest.raises(ValueError):
        runner.verify_data(fresh)


def test_wrong_pretrained_hash_is_rejected_before_load(runner):
    from TV3.src.proposed_method.detector import PModel
    from TV3.src.proposed_method.preprocessing import PConfig
    with tempfile.TemporaryDirectory(prefix='p_weights_test_', dir=ROOT / 'TV3/.cache') as directory:
        fake = Path(directory) / 'fake.pt'
        fake.write_bytes(b'not official weights')
        with pytest.raises(ValueError, match='SHA256'):
            runner.initialize_pretrained(PModel(PConfig(imgsz=64)), fake)
