"""P03: ảnh thật của pipeline và công tắc; không tính metric/E3.

Development integrations require TV3/derived/p02_development_v1, its manifest
and the selected raw Development images. Technical checkpoints are temporary
fixtures, so these tests require no downloaded or trained checkpoint.
"""

from dataclasses import asdict, replace
import importlib
import json
import os
from pathlib import Path
import sys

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

from TV3.src.proposed_method.preprocessing import PConfig, preprocess
from TV3.src.proposed_method.detector import PDetector, PModel, load_checkpoint, save_checkpoint


@pytest.fixture
def inspection():
    return importlib.import_module('TV3.src.proposed_method.inspection')


@pytest.fixture
def raw():
    return np.random.default_rng(31).integers(25, 190, (45, 79, 3), dtype=np.uint8)


# Sai kênh, sửa a/b, normalize preview hoặc CLAHE hai lần đều phải làm test này đỏ.
def test_clahe_stages_are_actual_pixels_and_off_has_no_lab_roundtrip(inspection, raw):
    config = PConfig()
    original = raw.copy()
    stages = inspection.preprocessing_stages(raw, config)
    lab = cv2.cvtColor(raw, cv2.COLOR_BGR2LAB)
    np.testing.assert_array_equal(stages['lab_before'], lab)
    np.testing.assert_array_equal(stages['l_before'], lab[:, :, 0])
    np.testing.assert_array_equal(stages['l_after'], cv2.createCLAHE(2., (8, 8)).apply(lab[:, :, 0]))
    np.testing.assert_array_equal(stages['lab_after'][:, :, 1:], lab[:, :, 1:])
    np.testing.assert_array_equal(stages['output_bgr'], preprocess(raw, config))
    np.testing.assert_array_equal(raw, original)
    for config in (replace(config, enable_clahe=False), replace(config, enable_c_block=False)):
        off = inspection.preprocessing_stages(raw, config)
        assert set(off) == {'raw_bgr', 'output_bgr'}
        np.testing.assert_array_equal(off['output_bgr'], raw)


# Hook phải lấy gate thực, không sửa graph; model tensor/letterbox phải là tensor predict dùng.
def test_capture_real_gates_features_and_remove_hooks(inspection, raw):
    detector = PDetector(PModel(PConfig(imgsz=64)), allow_technical=True)
    block = detector.model.model[22]
    for param in block.parameters():
        torch.nn.init.zeros_(param)
    state = {k: v.clone() for k, v in detector.model.state_dict().items()}
    captured = inspection.capture_model_stages(detector, raw)
    assert captured['input_tensor'].shape == (1, 3, 64, 64)
    assert captured['gate_h'].shape == (1, 128, 8, 1)
    assert captured['gate_w'].shape == (1, 128, 1, 8)
    np.testing.assert_array_equal(captured['gate_h'], .5)
    np.testing.assert_array_equal(captured['gate_w'], .5)
    np.testing.assert_allclose(captured['p3_after_ca'], captured['p3_before_ca'] * .25, rtol=0, atol=0)
    for module in detector.model.modules():
        assert not module._forward_hooks and not module._forward_pre_hooks
    for key, value in detector.model.state_dict().items():
        torch.testing.assert_close(value, state[key], rtol=0, atol=0)
    detector.set_ablation(enable_ca=False)
    off = inspection.capture_model_stages(detector, raw)
    assert 'gate_h' not in off and 'gate_w' not in off
    np.testing.assert_array_equal(off['p3_before_ca'], off['p3_after_ca'])


# Cùng checkpoint ở mọi mode: bắt thay backbone/weights/BN, resize/NMS hoặc nhầm master OFF.
def test_four_toggles_use_same_checkpoint_and_only_target_component_changes(inspection, raw, tmp_path, monkeypatch):
    import TV3.src.proposed_method.detector as module
    path = tmp_path / 'technical.pt'
    save_checkpoint(path, PModel(PConfig(imgsz=64)))
    detector = load_checkpoint(path, allow_technical=True)
    initial = {k: v.clone() for k, v in detector.model.state_dict().items()}
    base = asdict(detector.config)
    calls = []
    real_nms = module.non_max_suppression

    def observe_nms(*args, **kwargs):
        calls.append(kwargs)
        return real_nms(*args, **kwargs)

    monkeypatch.setattr(module, 'non_max_suppression', observe_nms)
    modes = {}
    for clahe, ca in ((True, True), (True, False), (False, True), (False, False)):
        detector.set_ablation(enable_c_block=True, enable_clahe=clahe, enable_ca=ca)
        modes[clahe, ca] = inspection.capture_model_stages(detector, raw)
        assert detector.model.model[22].f == 15
        assert detector.model.model[23].f == [22, 18, 21]
        assert detector.model.model[16].f == -1
        assert detector.config.imgsz == base['imgsz']
        assert detector.config.reduction == base['reduction']
        assert detector.config.clip_limit == base['clip_limit']
        assert detector.config.tile_grid_size == base['tile_grid_size']
    for clahe in (True, False):
        on, off = modes[clahe, True], modes[clahe, False]
        for key in ('input_tensor', 'p3_before_ca', 'p4', 'p5'):
            np.testing.assert_array_equal(on[key], off[key])
        np.testing.assert_array_equal(off['p3_after_ca'], off['p3_before_ca'])
    assert not np.array_equal(modes[True, True]['input_tensor'], modes[False, True]['input_tensor'])
    detector.set_ablation(enable_c_block=False, enable_clahe=True, enable_ca=True)
    master = inspection.capture_model_stages(detector, raw)
    for key in ('input_tensor', 'p3_before_ca', 'p3_after_ca', 'p4', 'p5'):
        np.testing.assert_array_equal(master[key], modes[False, False][key])
    assert all(call == calls[0] for call in calls)
    assert calls[0] == dict(conf_thres=.001, iou_thres=.5, nc=3, max_det=100, agnostic=False)
    for key, value in detector.model.state_dict().items():
        torch.testing.assert_close(value, initial[key], rtol=0, atol=0)
    detector.set_ablation(enable_c_block=True, enable_clahe=True, enable_ca=True)
    np.testing.assert_array_equal(inspection.capture_model_stages(detector, raw)['p3_after_ca'],
                                  modes[True, True]['p3_after_ca'])


# reduction4 và8 khác shape: strict loader không được chấp nhận cùng weights.
def test_checkpoint_with_incompatible_reduction_is_rejected(tmp_path):
    path = tmp_path / 'technical.pt'
    save_checkpoint(path, PModel(PConfig(imgsz=64)))
    payload = torch.load(path, weights_only=True)
    payload['config']['reduction'] = 4
    bad = tmp_path / 'wrong_reduction.pt'
    torch.save(payload, bad)
    with pytest.raises(RuntimeError, match='size mismatch'):
        load_checkpoint(bad, allow_technical=True)


@pytest.fixture
def exporter():
    return importlib.import_module('TV3.scripts.proposed_method.export_p03')


# Integration trên Development thật: ảnh600,1024 và ảnh âm; không cần checkpoint.
@pytest.mark.integration
@pytest.mark.development
def test_export_real_development_steps_hashes_and_no_overwrite(exporter, tmp_path):
    from hashlib import sha256
    data = ROOT / 'TV3/derived/p02_development_v1'
    output = tmp_path / 'preview'
    record = exporter.export_preview(data, output, image_ids=['Japan_000070', 'Japan_000087', 'Japan_000345'])
    assert record['split'] == 'Development'
    assert record['preprocessing_implementation'] == 'tv3-numpy-clahe-v1'
    assert record['model_stages_status'] == 'BLOCKED_NO_CHECKPOINT'
    assert record['accuracy_metrics_computed'] is False
    assert record['parameter_reference']['reduction']['survey'] == [4, 8, 16]
    assert not list(output.rglob('predictions.json'))
    for image_id, hw in (('Japan_000070', (600, 600)), ('Japan_000087', (1024, 1024)),
                         ('Japan_000345', (600, 600))):
        row = next(r for r in record['images'] if r['image_id'] == image_id)
        assert tuple(row['shape'][:2]) == hw
        pixels = cv2.imdecode(np.fromfile(output / row['files']['raw_bgr'], np.uint8), cv2.IMREAD_COLOR)
        final = cv2.imdecode(np.fromfile(output / row['files']['output_bgr'], np.uint8), cv2.IMREAD_COLOR)
        np.testing.assert_array_equal(final, preprocess(pixels, PConfig()))
        for relative, expected in row['sha256'].items():
            assert sha256((output / relative).read_bytes()).hexdigest() == expected
    assert json.loads((output / 'metadata.json').read_text(encoding='utf-8')) == record
    with pytest.raises(FileExistsError):
        exporter.export_preview(data, output, image_ids=['Japan_000070'])


# Trước đọc pixel/khởi tạo output phải chặn split/ID/hash và đường output nguy hiểm.
@pytest.mark.parametrize('kind', ['unknown_id', 'wrong_split', 'bad_hash', 'unsafe_output', 'evaluation_alias'])
def test_export_rejects_unsafe_or_changed_data_before_output(exporter, tmp_path, kind, symlink_or_skip):
    from hashlib import sha256
    data = tmp_path / 'derived'
    data.mkdir()
    image_id = 'Japan_000070'
    image = data / f'images/val/{image_id}.png'
    image.parent.mkdir(parents=True)
    cv2.imwrite(str(image), np.zeros((16, 16, 3), np.uint8))
    manifest = {'split': 'Development', 'status': 'ready_data_only', 'p_input_stage': 'raw',
                'source_inputs_unchanged': True, 'classes': ['D00', 'D10', 'D20'],
                'split_ids': json.loads((ROOT / 'TV2/reports/tv2_development/split.json').read_text(encoding='utf-8')),
                'samples': [{'image_id': image_id, 'partition': 'val', 'derived_image': f'images/val/{image_id}.png'}],
                'derived_sha256': {f'images/val/{image_id}.png': sha256(image.read_bytes()).hexdigest()}}
    manifest['split_ids'] = {k: manifest['split_ids'][k] for k in ('train_ids', 'val_ids')}
    ids, output = [image_id], tmp_path / 'output'
    if kind == 'unknown_id':
        ids = ['not_development']
    elif kind == 'wrong_split':
        manifest['split'] = 'Evaluation'
    elif kind == 'bad_hash':
        manifest['derived_sha256'][f'images/val/{image_id}.png'] = '0' * 64
    elif kind == 'unsafe_output':
        output = ROOT / 'TV3/src/proposed_method/forbidden_preview'
    elif kind == 'evaluation_alias':
        image.unlink()
        evaluation = tmp_path / 'Evaluation'
        evaluation.mkdir()
        target = evaluation / 'sample.png'
        target.write_bytes(b'never open this')
        symlink_or_skip(image, target)
    (data / 'manifest.json').write_text(json.dumps(manifest))
    messages = {'unknown_id': 'Unknown Development', 'wrong_split': 'Expected audited',
                'bad_hash': 'Derived raw image changed', 'unsafe_output': 'Output must',
                'evaluation_alias': 'Unsafe Development'}
    with pytest.raises(ValueError, match=messages[kind]):
        exporter.export_preview(data, output, image_ids=ids)
    assert not output.exists()


@pytest.mark.integration
@pytest.mark.development
def test_export_technical_real_development_is_opt_in_and_keeps_config_and_checkpoint(exporter, tmp_path):
    from hashlib import sha256
    data = ROOT / 'TV3/derived/p02_development_v1'
    checkpoint = tmp_path / 'technical.pt'
    save_checkpoint(checkpoint, PModel(PConfig(imgsz=64)))
    before = sha256(checkpoint.read_bytes()).hexdigest()
    with pytest.raises(ValueError, match='technical'):
        exporter.export_preview(data, tmp_path / 'rejected', image_ids=['Japan_000070'], checkpoint=checkpoint)
    assert not (tmp_path / 'rejected').exists()
    with pytest.raises(ValueError, match='config mismatch'):
        exporter.export_preview(data, tmp_path / 'mismatch', image_ids=['Japan_000070'], checkpoint=checkpoint,
                                allow_technical=True, config=PConfig(imgsz=96))
    assert not (tmp_path / 'mismatch').exists()
    record = exporter.export_preview(data, tmp_path / 'technical', image_ids=['Japan_000070'],
                                     checkpoint=checkpoint, allow_technical=True)
    assert record['status'] == 'technical_only'
    assert record['checkpoint']['quality_verified'] is False
    assert record['checkpoint']['sha256'] == before == sha256(checkpoint.read_bytes()).hexdigest()
    arrays = np.load(tmp_path / 'technical' / record['images'][0]['files']['tensors'], allow_pickle=False)
    np.testing.assert_allclose(arrays['p3_after_ca'], arrays['p3_before_ca'] * arrays['gate_h'] * arrays['gate_w'],
                               rtol=0, atol=0)
    assert not record['predictions_exported'] and not record['accuracy_metrics_computed']


def test_hook_cleanup_when_prediction_guard_rejects(inspection, raw):
    detector = PDetector(PModel(PConfig(imgsz=64)))
    with pytest.raises(ValueError, match='technical'):
        inspection.capture_model_stages(detector, raw)
    for module in detector.model.modules():
        assert not module._forward_hooks and not module._forward_pre_hooks


# Config là đầu vào CLI: cũng phải chặn Evaluation trước khi đọc bất kỳ nội dung nào.
def test_cli_rejects_evaluation_config_before_read(exporter, tmp_path, monkeypatch):
    config = tmp_path / 'Evaluation/config.json'
    config.parent.mkdir()
    config.write_text('{}')  # fixture tổng hợp, không phải dữ liệu Evaluation của dự án
    original = Path.read_text
    opened = []

    def observe_read(path, *args, **kwargs):
        if path == config:
            opened.append(path)
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, 'read_text', observe_read)
    monkeypatch.setattr(sys, 'argv', ['export_p03.py', '--data', str(ROOT / 'TV3/derived/p02_development_v1'),
                                     '--output', str(tmp_path / 'run'), '--image-ids', 'Japan_000070',
                                     '--config', str(config)])
    with pytest.raises(ValueError, match='Unsafe Development'):
        exporter.main()
    assert opened == [] and not (tmp_path / 'run').exists()


@pytest.mark.parametrize('kind', ['evaluation_target', 'ancestor_alias', 'lexical_evaluation'])
def test_safe_artifact_path_rejects_aliases_before_target_metadata(exporter, tmp_path, monkeypatch, kind,
                                                                symlink_or_skip):
    """Resolve trước guard hoặc chỉ kiểm symlink ở leaf sẽ làm ca này đỏ."""
    target = tmp_path / ('Evaluation' if kind == 'evaluation_target' else 'Development')
    target.mkdir()
    (target / 'config.json').write_text('{}')
    alias = tmp_path / ('eVaLuAtIoN' if kind == 'lexical_evaluation' else 'alias')
    if kind != 'lexical_evaluation':
        symlink_or_skip(alias, target, target_is_directory=True)
    real_lstat, real_stat = os.lstat, os.stat

    def guard_metadata(operation):
        def guarded(path, *args, **kwargs):
            if isinstance(path, (str, os.PathLike)):
                assert not any(part.casefold() == 'evaluation' for part in Path(path).parts), \
                    'Touched Evaluation metadata before rejecting the input'
            return operation(path, *args, **kwargs)
        return guarded

    monkeypatch.setattr(os, 'lstat', guard_metadata(real_lstat))
    monkeypatch.setattr(os, 'stat', guard_metadata(real_stat))
    with pytest.raises(ValueError, match='Unsafe Development'):
        exporter.safe_path(alias / 'config.json', tmp_path)


@pytest.mark.parametrize('argument, alias_target', [
    ('data', False), ('data', True), ('output', False), ('output', True),
])
def test_export_rejects_evaluation_entry_paths_before_metadata(exporter, tmp_path, monkeypatch,
                                                              argument, alias_target, symlink_or_skip):
    """Preflight phải chạy trước resolve/existence, kể cả output chưa tồn tại."""
    evaluation = tmp_path / 'Evaluation'
    evaluation.mkdir()
    unsafe = evaluation
    if alias_target:
        unsafe = tmp_path / 'alias'
        symlink_or_skip(unsafe, evaluation, target_is_directory=True)
    data, output = tmp_path / 'unused_data', tmp_path / 'output'
    if argument == 'data':
        data = unsafe
    else:
        output = unsafe / 'new_output'
    real_lstat, real_stat = os.lstat, os.stat

    def guard_metadata(operation):
        def guarded(path, *args, **kwargs):
            if isinstance(path, (str, os.PathLike)):
                assert not any(part.casefold() == 'evaluation' for part in Path(path).parts), \
                    'Touched Evaluation metadata before rejecting the export path'
            return operation(path, *args, **kwargs)
        return guarded

    monkeypatch.setattr(os, 'lstat', guard_metadata(real_lstat))
    monkeypatch.setattr(os, 'stat', guard_metadata(real_stat))
    with pytest.raises(ValueError, match='Unsafe Development'):
        exporter.export_preview(data, output, image_ids=['Japan_000070'])
