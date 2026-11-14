"""CLAHE tự cài: công thức nhỏ độc lập và oracle OpenCV chỉ trong test."""

import importlib
import ast
import json
import os
from pathlib import Path
from statistics import median
from time import perf_counter
from hashlib import sha256

import cv2
import numpy as np
import pytest


def clahe():
    return importlib.import_module('TV3.src.proposed_method.clahe').equalize_luminance


def test_clipping_redistribution_and_cdf_by_hand():
    # 16 pixel: cap=1, dư14 phân bổ mỗi18 bin; CDF(0)=2, CDF(255)=16.
    values = np.array([0] * 8 + [255] * 8, dtype=np.uint8).reshape(4, 4)
    expected = np.array([32] * 8 + [255] * 8, dtype=np.uint8).reshape(4, 4)
    np.testing.assert_array_equal(clahe()(values, 2., (1, 1)), expected)


@pytest.mark.parametrize('kind,shape', [
    ('dark', (48, 80)), ('bright', (48, 80)), ('flat', (48, 80)),
    ('gradient', (600, 600)), ('noise', (1024, 1024)),
    ('noise', (71, 83)), ('noise', (64, 67)), ('noise', (67, 64)),
    ('noise', (1, 1)), ('gradient', (3, 5)),
])
@pytest.mark.parametrize('clip_limit', [1., 2., 4.])
def test_luminance_oracle_and_invariants(kind, shape, clip_limit):
    rng = np.random.default_rng(42)
    if kind == 'noise':
        values = rng.integers(0, 256, shape, dtype=np.uint8)
    elif kind == 'gradient':
        values = np.broadcast_to(np.linspace(0, 255, shape[1]).astype(np.uint8), shape).copy()
    else:
        values = np.full(shape, {'dark': 0, 'bright': 255, 'flat': 127}[kind], np.uint8)
    original = values.copy()
    result = clahe()(values, clip_limit, (8, 8))
    reference = cv2.createCLAHE(clip_limit, (8, 8)).apply(values)
    # Cùng quy tắc lượng tử hóa/padding với bản tham chiếu; chưa cho phép sai số.
    np.testing.assert_array_equal(result, reference)
    np.testing.assert_array_equal(clahe()(values, clip_limit, (8, 8)), result)
    np.testing.assert_array_equal(values, original)
    assert result.dtype == np.uint8 and result.shape == values.shape
    assert 0 <= int(result.min()) <= int(result.max()) <= 255


def test_production_does_not_call_packaged_clahe(monkeypatch):
    from TV3.src.proposed_method.preprocessing import PConfig, preprocess

    def forbidden(*args, **kwargs):
        raise AssertionError('Production called packaged CLAHE')

    monkeypatch.setattr(cv2, 'createCLAHE', forbidden)
    image = np.random.default_rng(7).integers(0, 256, (37, 61, 3), dtype=np.uint8)
    preprocess(image, PConfig())


def test_production_sources_have_no_packaged_clahe_call():
    tv3 = Path(__file__).resolve().parents[2]
    violations = []
    for folder in ('src/proposed_method', 'scripts/proposed_method'):
        for path in (tv3 / folder).glob('*.py'):
            tree = ast.parse(path.read_text(encoding='utf-8'))
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                    if node.func.attr == 'createCLAHE':
                        violations.append(f'{path.relative_to(tv3)}:{node.lineno}')
    assert not violations, f'Packaged CLAHE in production: {violations}'


def test_bgr_lab_order_and_ab_preservation():
    from TV3.src.proposed_method.preprocessing import PConfig, preprocess

    image = np.random.default_rng(12).integers(0, 256, (33, 65, 3), dtype=np.uint8)
    stages = {}
    result = preprocess(image, PConfig(), stages=stages)
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
    np.testing.assert_array_equal(stages['lab_before'], lab)
    np.testing.assert_array_equal(stages['lab_after'][:, :, 1:], lab[:, :, 1:])
    np.testing.assert_array_equal(stages['l_after'], clahe()(lab[:, :, 0], 2., (8, 8)))
    np.testing.assert_array_equal(result, cv2.cvtColor(stages['lab_after'], cv2.COLOR_LAB2BGR))


@pytest.mark.parametrize('shape,grid,clip', [((71, 83), (3, 5), 1.1),
    ((1, 31), (9, 1), .5), ((31, 1), (1, 9), 2.3)])
def test_asymmetric_grids_and_fractional_clipping(shape, grid, clip):
    values = np.random.default_rng(29).integers(0, 256, shape, dtype=np.uint8)
    np.testing.assert_array_equal(clahe()(values, clip, grid), cv2.createCLAHE(clip, grid).apply(values))


@pytest.mark.parametrize('bad', [np.zeros((0, 2), np.uint8), np.zeros((2, 2), np.float32),
                                  np.zeros((2, 2, 3), np.uint8)])
def test_invalid_luminance_rejected(bad):
    with pytest.raises(ValueError):
        clahe()(bad, 2., (8, 8))


def _opencv_preprocess(image, config):
    """Pipeline cũ chỉ làm oracle trong test; OFF giữ byte ảnh raw."""
    if not (config.enable_c_block and config.enable_clahe):
        return image.copy()
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
    lab[:, :, 0] = cv2.createCLAHE(config.clip_limit, config.tile_grid_size).apply(lab[:, :, 0])
    return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)


def _difference(first, second, *, context='Array comparison'):
    """Thống kê từng phần tử; BGR dùng mẫu số H*W*3, L dùng H*W."""
    first, second = np.asarray(first), np.asarray(second)
    assert first.shape == second.shape, f'{context}: shape mismatch: {first.shape} != {second.shape}'
    assert first.dtype == second.dtype, f'{context}: dtype mismatch: {first.dtype} != {second.dtype}'
    diff = np.abs(first.astype(np.float64) - second.astype(np.float64))
    return {'max_abs': float(diff.max(initial=0)), 'mean_abs': float(diff.mean()) if diff.size else 0.,
            'different_fraction': float(np.count_nonzero(diff) / diff.size) if diff.size else 0.}


def _assert_zero_difference(difference, context):
    assert difference is not None, f'{context}: missing difference statistics'
    for statistic in ('max_abs', 'mean_abs', 'different_fraction'):
        assert difference[statistic] == 0., (
            f'{context}: expected {statistic}=0 for bit-exact equivalence; got {difference[statistic]}')


def _assert_comparison_equivalent(comparison):
    """Bắt sai khác trước khi xuất báo cáo/preview; dùng chung cho fixture và integration."""
    for clip, record in comparison['clips'].items():
        for row in record['per_image']:
            for channel in ('l', 'bgr'):
                _assert_zero_difference(row[channel], f"CLAHE clip={clip} image={row['image_id']} {channel}")
        assert record['all_l_and_bgr_bit_exact'] is True, (
            f'CLAHE clip={clip}: all_l_and_bgr_bit_exact must be True')
    for row in comparison['checkpoint']['predictions']:
        context = f"Checkpoint image={row['image_id']}"
        assert row['box_counts'][0] == row['box_counts'][1], (
            f"{context}: box_counts differ: {row['box_counts']}")
        assert row['classes_exact'] is True, f'{context}: classes_exact must be True'
        for component in ('boxes', 'scores'):
            _assert_zero_difference(row[component], f'{context} {component}')
        for name, difference in row['features'].items():
            _assert_zero_difference(difference, f'{context} feature={name}')
        assert row['predictions_exact'] is True, f'{context}: predictions_exact must be True'


@pytest.fixture
def compatibility_report():
    """Báo cáo tổng hợp giả, không đọc dataset/checkpoint hoặc artifact lịch sử."""
    def zero():
        return {'max_abs': 0., 'mean_abs': 0., 'different_fraction': 0.}

    return {
        'clips': {'2.0': {
            'per_image': [{'image_id': 'synthetic_image', 'shape': [2, 2, 3],
                           'l': zero(), 'bgr': zero()}],
            'all_l_and_bgr_bit_exact': True,
            'median_ms_per_image': {'opencv': 0., 'numpy': 0.},
            'timing_samples_ms_per_image': {'opencv': [0.], 'numpy': [0.]},
        }},
        'checkpoint': {
            'sha256': 'synthetic-fixture-no-checkpoint',
            'training_preprocessing': 'OpenCV CLAHE',
            'architecture': 'YOLOv8-s + CA(P3)', 'weights_unchanged': True,
            'predictions': [{
                'image_id': 'synthetic_image', 'box_counts': [1, 1],
                'predictions_exact': True, 'classes_exact': True,
                'boxes': zero(), 'scores': zero(),
                'features': {name: zero() for name in (
                    'input_tensor', 'p3_before_ca', 'p3_after_ca', 'p4', 'p5', 'gate_h', 'gate_w')},
            }],
            'four_toggles_checked': True,
        },
    }


def test_compatibility_accepts_an_exact_synthetic_report(compatibility_report):
    _assert_comparison_equivalent(compatibility_report)


@pytest.mark.parametrize('flag', ['all_l_and_bgr_bit_exact', 'predictions_exact', 'classes_exact'])
def test_compatibility_rejects_false_equivalence_flags(compatibility_report, flag):
    record = (compatibility_report['clips']['2.0'] if flag == 'all_l_and_bgr_bit_exact'
              else compatibility_report['checkpoint']['predictions'][0])
    record[flag] = False
    with pytest.raises(AssertionError, match=flag):
        _assert_comparison_equivalent(compatibility_report)


@pytest.mark.parametrize('component', [
    'l', 'bgr', 'boxes', 'scores', 'input_tensor', 'p3_before_ca', 'p3_after_ca',
    'p4', 'p5', 'gate_h', 'gate_w',
])
@pytest.mark.parametrize('statistic', ['max_abs', 'mean_abs', 'different_fraction'])
def test_compatibility_rejects_each_nonzero_difference(compatibility_report, component, statistic):
    prediction = compatibility_report['checkpoint']['predictions'][0]
    if component in ('l', 'bgr'):
        difference = compatibility_report['clips']['2.0']['per_image'][0][component]
    elif component in ('boxes', 'scores'):
        difference = prediction[component]
    else:
        difference = prediction['features'][component]
    difference[statistic] = 1.
    with pytest.raises(AssertionError, match=rf'synthetic_image.*{component}.*{statistic}'):
        _assert_comparison_equivalent(compatibility_report)


def test_compatibility_rejects_different_detection_counts(compatibility_report):
    compatibility_report['checkpoint']['predictions'][0]['box_counts'] = [1, 2]
    with pytest.raises(AssertionError, match='synthetic_image.*box_counts'):
        _assert_comparison_equivalent(compatibility_report)


@pytest.mark.parametrize('component', ['boxes', 'scores'])
def test_compatibility_rejects_unavailable_prediction_differences(compatibility_report, component):
    compatibility_report['checkpoint']['predictions'][0][component] = None
    with pytest.raises(AssertionError, match=rf'synthetic_image.*{component}'):
        _assert_comparison_equivalent(compatibility_report)


@pytest.mark.parametrize('value', [float('nan'), float('inf'), -float('inf')])
def test_compatibility_rejects_nonfinite_feature_differences(compatibility_report, value):
    compatibility_report['checkpoint']['predictions'][0]['features']['p3_before_ca']['max_abs'] = value
    with pytest.raises(AssertionError, match='synthetic_image.*p3_before_ca.*max_abs'):
        _assert_comparison_equivalent(compatibility_report)


@pytest.mark.parametrize('kind', ['l', 'feature'])
@pytest.mark.parametrize('mismatch', ['shape', 'dtype'])
def test_difference_rejects_incompatible_synthetic_arrays(kind, mismatch):
    dtype = np.uint8 if kind == 'l' else np.float32
    reference = np.zeros((2, 2), dtype=dtype)
    actual = (np.zeros((1, 2), dtype=dtype) if mismatch == 'shape'
              else reference.astype(np.float64))
    with pytest.raises(AssertionError, match=mismatch):
        _difference(reference, actual)


@pytest.mark.integration
@pytest.mark.development
@pytest.mark.trained_checkpoint
def test_development_clahe_checkpoint_comparison(tmp_path, monkeypatch):
    """Đo tương thích, không tính metric, cập nhật weights hoặc chọn tham số.

    Có thể giữ bằng chứng bằng P_CLAHE_EVIDENCE_DIR trỏ một output mới dưới
    TV3/.cache. Oracle cũ không xuất hiện trong production. Không đọc nguồn
    ảnh khác ngoài 63 derived raw Development được hash trong manifest.
    """
    import torch
    from TV3.src.proposed_method import detector as detector_module
    from TV3.src.proposed_method.preprocessing import PConfig, preprocess
    from TV3.src.proposed_method.clahe import IMPLEMENTATION
    from TV3.src.proposed_method.inspection import capture_model_stages
    from TV3.scripts.proposed_method.export_p03 import export_preview, safe_path

    root = Path(__file__).resolve().parents[3]
    tv3 = root / 'TV3'
    data = tv3 / 'derived/p02_development_v1'
    manifest = json.loads((data / 'manifest.json').read_text(encoding='utf-8'))
    common = json.loads((root / 'TV2/reports/tv2_development/split.json').read_text(encoding='utf-8'))
    assert manifest['split'] == 'Development' and manifest['p_input_stage'] == 'raw'
    assert manifest['status'] == 'ready_data_only' and manifest['source_inputs_unchanged'] is True
    assert manifest['classes'] == ['D00', 'D10', 'D20']
    assert manifest['split_ids'] == {k: common[k] for k in ('train_ids', 'val_ids')}
    assert len(manifest['samples']) == 63
    selected = []
    # Xác thực toàn bộ namespace trước lần đọc ảnh đầu tiên.
    for row in manifest['samples']:
        relative = Path(row['derived_image'])
        partition = 'train' if row['image_id'] in common['train_ids'] else 'val'
        assert relative.parent == Path('images') / partition and relative.stem == row['image_id']
        assert row['partition'] == partition and 'evaluation' not in [p.casefold() for p in relative.parts]
        selected.append((row['image_id'], safe_path(data / relative, data), relative.as_posix()))
    images = {}
    for image_id, path, relative in selected:
        content = path.read_bytes()
        assert sha256(content).hexdigest() == manifest['derived_sha256'][relative]
        image = cv2.imdecode(np.frombuffer(content, np.uint8), cv2.IMREAD_COLOR)
        assert image is not None
        images[image_id] = image

    torch.set_num_threads(4)
    cv2.setNumThreads(4)
    comparison = {'implementation': IMPLEMENTATION, 'split': 'Development', 'images': 63,
                  'opencv_version': cv2.__version__, 'numpy_version': np.__version__,
                  'threads': 4, 'timing_repeats': 3, 'timing_scope': 'BGR -> LAB/L CLAHE -> BGR; no I/O',
                  'official_metrics_computed': False, 'training_performed': False, 'clips': {}}
    for clip in (1., 2., 4.):
        config = PConfig(clip_limit=clip)
        rows = []
        times = {'opencv': [], 'numpy': []}
        first = next(iter(images.values()))
        _opencv_preprocess(first, config)
        preprocess(first, config)
        for image_id, image in images.items():
            lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
            reference_l = cv2.createCLAHE(clip, (8, 8)).apply(lab[:, :, 0])
            actual_l = clahe()(lab[:, :, 0], clip, (8, 8))
            rows.append({'image_id': image_id, 'shape': list(image.shape),
                         'l': _difference(reference_l, actual_l, context=f'CLAHE clip={clip} image={image_id} l'),
                         'bgr': _difference(_opencv_preprocess(image, config), preprocess(image, config),
                                            context=f'CLAHE clip={clip} image={image_id} bgr')})
        for repeat in range(3):
            # Đổi thứ tự đo để giảm thiên lệch do warm cache/lượt chạy trước.
            implementations = [('opencv', _opencv_preprocess), ('numpy', preprocess)]
            for name, function in implementations[::1 if repeat % 2 == 0 else -1]:
                start = perf_counter()
                for image in images.values():
                    function(image, config)
                times[name].append((perf_counter() - start) * 1000 / len(images))
        comparison['clips'][str(clip)] = {
            'per_image': rows, 'all_l_and_bgr_bit_exact': all(
                r[channel]['max_abs'] == 0 for r in rows for channel in ('l', 'bgr')),
            'median_ms_per_image': {k: median(v) for k, v in times.items()},
            'timing_samples_ms_per_image': times}

    training = tv3 / 'results/p02_finetune/20261107T184550+0700/training'
    result = json.loads((training / 'training_result.json').read_text(encoding='utf-8'))
    config_record = json.loads((training / 'training_config.json').read_text(encoding='utf-8'))
    checkpoint = training / 'best.pt'
    checkpoint_hash = sha256(checkpoint.read_bytes()).hexdigest()
    assert checkpoint_hash == result['best_sha256'] and result['optimizer_steps'] == 240
    archive = tv3 / 'results/p04_support/20261108T065500+0700/original_training_source'
    archived_preprocess = archive / 'TV3/src/proposed_method/preprocessing.py'
    assert sha256(archived_preprocess.read_bytes()).hexdigest() == config_record[
        'source_sha256']['TV3/src/proposed_method/preprocessing.py']
    assert 'cv2.createCLAHE(' in archived_preprocess.read_text(encoding='utf-8')
    detector = detector_module.load_checkpoint(checkpoint)
    initial_state = {k: v.clone() for k, v in detector.model.state_dict().items()}
    checks = []
    for image_id in ('Japan_000070', 'Japan_000087', 'Japan_000345'):
        image = images[image_id]
        with monkeypatch.context() as old:
            old.setattr(detector_module, 'preprocess', _opencv_preprocess)
            old_prediction = detector.predict(image)
            old_features = capture_model_stages(detector, image)
        prediction = detector.predict(image)
        features = capture_model_stages(detector, image)
        assert old_features.keys() == features.keys(), (
            f'Checkpoint image={image_id}: feature names differ between OpenCV and NumPy preprocessing')
        assert set(prediction) == {'boxes', 'class_ids', 'scores'}
        for box, label, score in zip(prediction['boxes'], prediction['class_ids'], prediction['scores']):
            assert 0 <= box[0] < box[2] <= image.shape[1] and 0 <= box[1] < box[3] <= image.shape[0]
            assert type(label) is int and 0 <= label <= 2 and .001 <= score <= 1
        equal_counts = len(old_prediction['boxes']) == len(prediction['boxes'])
        checks.append({'image_id': image_id, 'box_counts': [len(old_prediction['boxes']), len(prediction['boxes'])],
                       'predictions_exact': old_prediction == prediction,
                       'classes_exact': old_prediction['class_ids'] == prediction['class_ids'],
                       'boxes': _difference(old_prediction['boxes'], prediction['boxes'],
                                            context=f'Checkpoint image={image_id} boxes') if equal_counts else None,
                       'scores': _difference(old_prediction['scores'], prediction['scores'],
                                             context=f'Checkpoint image={image_id} scores') if equal_counts else None,
                       'features': {k: _difference(old_features[k], features[k],
                                                   context=f'Checkpoint image={image_id} feature={k}')
                                    for k in features}})
    modes = {}
    for use_clahe, use_ca in ((True, True), (True, False), (False, True), (False, False)):
        detector.set_ablation(enable_c_block=True, enable_clahe=use_clahe, enable_ca=use_ca)
        captured = capture_model_stages(detector, images['Japan_000087'])
        if not use_ca:
            np.testing.assert_array_equal(captured['p3_before_ca'], captured['p3_after_ca'])
            assert 'gate_h' not in captured and 'gate_w' not in captured
        modes[use_clahe, use_ca] = captured
    for use_clahe in (True, False):
        for key in ('input_tensor', 'p3_before_ca', 'p4', 'p5'):
            np.testing.assert_array_equal(modes[use_clahe, True][key], modes[use_clahe, False][key])
    for key, before in initial_state.items():
        torch.testing.assert_close(detector.model.state_dict()[key], before, rtol=0, atol=0)
    assert sha256(checkpoint.read_bytes()).hexdigest() == checkpoint_hash
    comparison['checkpoint'] = {'sha256': checkpoint_hash, 'training_preprocessing': 'OpenCV CLAHE',
                                'architecture': 'YOLOv8-s + CA(P3)', 'weights_unchanged': True,
                                'predictions': checks, 'four_toggles_checked': True}
    _assert_comparison_equivalent(comparison)
    output = Path(os.environ.get('P_CLAHE_EVIDENCE_DIR', str(tmp_path / 'comparison'))).absolute()
    assert output.is_relative_to(tv3 / '.cache') and not output.exists()
    assert not any(p.casefold() == 'evaluation' for p in output.parts)
    # Không cho output đi qua thư mục cha symlink.
    assert all(not parent.is_symlink() for parent in output.parents if parent.is_relative_to(tv3))
    output.mkdir(parents=True, exist_ok=False)
    preview = export_preview(data, output / 'p03_preview', image_ids=list(result['prediction_check_ids']),
                             checkpoint=checkpoint)
    assert preview['preprocessing_implementation'] == IMPLEMENTATION and preview['status'] == 'trained'
    (output / 'comparison.json').write_text(json.dumps(comparison, indent=2) + '\n')
