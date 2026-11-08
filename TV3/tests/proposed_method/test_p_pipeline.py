"""Kiểm tra kỹ thuật P với weights ngẫu nhiên; không phải thí nghiệm accuracy.

Only the optimizer smoke integration requires TV3/derived/p02_development_v1
and its unchanged source Development files referenced by the manifest. Models
and checkpoints in the remaining tests are built from temporary fixtures.
"""

import importlib
import os
from pathlib import Path
import sys
from types import SimpleNamespace

import cv2
import numpy as np
import pytest
import torch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
os.environ['YOLO_CONFIG_DIR'] = str(ROOT / 'TV3/.cache/ultralytics')
os.environ['YOLO_OFFLINE'] = 'True'
os.environ['YOLO_AUTOINSTALL'] = 'False'
torch.set_num_threads(4)


# Test RED đầu tiên: implementation phải tồn tại và import được từ namespace TV3.
def test_source_module_is_importable():
    assert (ROOT / 'TV3/src/proposed_method/detector.py').is_file(), 'P source chưa được triển khai'
    importlib.import_module('TV3.src.proposed_method.detector')


# Nạp source thật một lần; không thay thuật toán bằng mock trong các test sau.
@pytest.fixture(scope='module')
def api():
    pre = importlib.import_module('TV3.src.proposed_method.preprocessing')
    ca = importlib.import_module('TV3.src.proposed_method.attention')
    det = importlib.import_module('TV3.src.proposed_method.detector')
    train = importlib.import_module('TV3.src.proposed_method.training')
    return SimpleNamespace(pre=pre, ca=ca, det=det, train=train)


# Tạo ảnh có biến thiên sáng/màu đủ để phát hiện xử lý sai kênh hoặc CLAHE lặp.
@pytest.fixture
def image():
    return np.random.default_rng(42).integers(30, 170, (48, 80, 3), dtype=np.uint8)


# Đối chiếu trực tiếp công thức LAB/L với OpenCV, giữ nguyên shape/dtype và ảnh caller.
def test_clahe_matches_opencv_and_does_not_mutate_input(api, image):
    original = image.copy()
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
    lab[:, :, 0] = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(lab[:, :, 0])
    expected = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
    actual = api.pre.preprocess(image, api.pre.PConfig())
    np.testing.assert_array_equal(actual, expected)
    np.testing.assert_array_equal(image, original)
    assert actual.shape == (48, 80, 3) and actual.dtype == np.uint8


# OFF phải giữ nguyên byte ảnh, kể cả khi master OFF nhưng hai cờ con vẫn ON.
@pytest.mark.parametrize('flags', [dict(enable_clahe=False), dict(enable_c_block=False)])
def test_clahe_bypass_is_exact(api, image, flags):
    np.testing.assert_array_equal(api.pre.preprocess(image, api.pre.PConfig(**flags)), image)


# Không nhận grayscale/float/ảnh rỗng tại interface BGR uint8.
@pytest.mark.parametrize('bad', [np.zeros((3, 4), np.uint8), np.zeros((3, 4, 3), np.float32),
                                 np.zeros((0, 4, 3), np.uint8)])
def test_invalid_image_is_rejected(api, bad):
    with pytest.raises(ValueError):
        api.pre.preprocess(bad, api.pre.PConfig())


# Các tham số không hợp lệ phải bị chặn trước khi tạo OpenCV hoặc model.
@pytest.mark.parametrize('kwargs', [dict(clip_limit=float('nan')), dict(reduction=0),
                                    dict(tile_grid_size=(8, 0)), dict(imgsz=63)])
def test_invalid_configuration_is_rejected(api, kwargs):
    with pytest.raises(ValueError):
        api.pre.PConfig(**kwargs)


# Khi logits gate bằng0, hai sigmoid đều0.5 nên output phải bằng input/4.
def test_ca_gates_and_identity_are_mathematically_correct(api):
    block = api.ca.CoordinateAttention(128, reduction=8).eval()
    for param in block.parameters():
        torch.nn.init.zeros_(param)
    x = torch.ones(2, 128, 7, 11)
    torch.testing.assert_close(block(x), x * 0.25)
    block.enabled = False
    assert block(x) is x


# CA phải truyền gradient trên tensor không vuông, không detach feature hoặc mất shape.
def test_ca_backpropagates_on_rectangular_tensor(api):
    block = api.ca.CoordinateAttention(128, reduction=4)
    x = torch.randn(2, 128, 7, 11, requires_grad=True)
    y = block(x)
    y.square().mean().backward()
    assert y.shape == x.shape and torch.isfinite(y).all()
    assert x.grad is not None and x.grad.abs().sum() > 0
    assert block.conv_h.weight.grad.abs().sum() > 0


# Kiểm graph thật ở640: CA chỉ biến đổi đầu vào P3 Detect, không thay đường PAN/P4/P5.
def test_real_yolov8s_graph_has_expected_feature_shapes(api):
    model = api.det.PModel(api.pre.PConfig()).eval()
    shapes = {}
    handles = []
    for index in (15, 18, 21, 22):
        # Hook chỉ ghi shape đầu ra thực của layer; không thay forward bằng kết quả giả.
        def capture(module, inputs, output, index=index):
            shapes[index] = tuple(output.shape)
        handles.append(model.model[index].register_forward_hook(capture))
    try:
        with torch.inference_mode():
            result = model(torch.zeros(1, 3, 640, 640))
    finally:
        for handle in handles:
            handle.remove()
    assert shapes == {15: (1, 128, 80, 80), 18: (1, 256, 40, 40),
                      21: (1, 512, 20, 20), 22: (1, 128, 80, 80)}
    assert model.model[22].f == 15 and model.model[23].f == [22, 18, 21]
    assert model.model[16].f == -1
    assert result[0].shape == (1, 7, 8400)
    assert model.stride.tolist() == [8., 16., 32.]


# Nạp base s rồi OFF CA phải tái tạo output base; bắt lỗi lệch index head22→23.
def test_yolov8s_weight_transfer_and_ca_off_match_base(api):
    from ultralytics.nn.tasks import DetectionModel, yaml_model_load
    from ultralytics.utils import ROOT as ULTRA_ROOT
    base = DetectionModel(yaml_model_load(ULTRA_ROOT / 'cfg/models/v8/yolov8s.yaml'), nc=3, verbose=False).eval()
    proposed = api.det.PModel(api.pre.PConfig(enable_ca=False)).eval()
    report = proposed.initialize_from_model(base)
    assert report['skipped_classifier_keys'] == []
    x = torch.randn(1, 3, 64, 96)
    with torch.inference_mode():
        expected, actual = base(x)[0], proposed(x)[0]
    torch.testing.assert_close(actual, expected, rtol=0, atol=0)
    assert report['transferred_tensors'] == len(base.state_dict())


# Weights COCO80 chỉ được bỏ tensor classifier không khớp, không bỏ backbone im lặng.
def test_coco_initialization_reports_classifier_mismatch(api):
    from ultralytics.nn.tasks import DetectionModel, yaml_model_load
    from ultralytics.utils import ROOT as ULTRA_ROOT
    base = DetectionModel(yaml_model_load(ULTRA_ROOT / 'cfg/models/v8/yolov8s.yaml'), verbose=False)
    proposed = api.det.PModel(api.pre.PConfig())
    report = proposed.initialize_from_model(base)
    assert report['skipped_classifier_keys']
    assert all(k.startswith('model.23.cv3.') for k in report['skipped_classifier_keys'])
    torch.testing.assert_close(proposed.model[0].conv.weight, base.model[0].conv.weight)


# Weights n có kênh khác s: phải từ chối thay vì load partial rồi báo tương thích.
def test_yolov8n_initialization_is_rejected(api):
    from ultralytics.nn.tasks import DetectionModel, yaml_model_load
    from ultralytics.utils import ROOT as ULTRA_ROOT
    base = DetectionModel(yaml_model_load(ULTRA_ROOT / 'cfg/models/v8/yolov8n.yaml'), nc=3, verbose=False)
    with pytest.raises(ValueError):
        api.det.PModel(api.pre.PConfig()).initialize_from_model(base)


# Lưu/nạp strict checkpoint kỹ thuật phải giữ output và không được coi là P đã train.
def test_checkpoint_roundtrip_and_technical_prediction_guard(api, tmp_path, image):
    model = api.det.PModel(api.pre.PConfig(imgsz=64)).eval()
    path = tmp_path / 'technical.pt'
    api.det.save_checkpoint(path, model)
    with pytest.raises(ValueError, match='technical'):
        api.det.load_checkpoint(path)
    loaded = api.det.load_checkpoint(path, allow_technical=True)
    x = torch.randn(1, 3, 64, 64)
    with torch.inference_mode():
        torch.testing.assert_close(loaded.model(x)[0], model(x)[0], rtol=0, atol=0)
    before = {k: v.clone() for k, v in loaded.model.state_dict().items()}
    predictions = loaded.predict(image)
    assert set(predictions) == {'boxes', 'class_ids', 'scores'}
    assert len(predictions['boxes']) == len(predictions['class_ids']) == len(predictions['scores'])
    for box, label, score in zip(predictions['boxes'], predictions['class_ids'], predictions['scores']):
        assert 0 <= box[0] < box[2] <= 80 and 0 <= box[1] < box[3] <= 48
        assert type(label) is int and 0 <= label <= 2 and .001 <= score <= 1
    loaded.set_ablation(enable_c_block=False)
    assert loaded.model.model[22].enabled is False
    loaded.predict(image)
    for key, value in loaded.model.state_dict().items():
        torch.testing.assert_close(value, before[key], rtol=0, atol=0)
    payload = torch.load(path, weights_only=True)
    payload['state_dict'].pop(next(iter(payload['state_dict'])))
    bad = tmp_path / 'incomplete.pt'
    torch.save(payload, bad)
    with pytest.raises(RuntimeError):
        api.det.load_checkpoint(bad, allow_technical=True)


# Không tự tải weights khi file không tồn tại hoặc ghi đè checkpoint đã có.
def test_checkpoint_missing_or_overwrite_is_rejected(api, tmp_path):
    with pytest.raises(FileNotFoundError):
        api.det.load_checkpoint(tmp_path / 'missing.pt')
    path = tmp_path / 'existing.pt'
    path.write_bytes(b'existing')
    with pytest.raises(FileExistsError):
        api.det.save_checkpoint(path, api.det.PModel(api.pre.PConfig()))
    assert path.read_bytes() == b'existing'


# Tạo YOLO fixture raw riêng để dataset/trainer thật chỉ ghi cache vào vùng tạm của TV3.
@pytest.fixture
def yolo_data(tmp_path, image):
    images, labels = tmp_path / 'images/train', tmp_path / 'labels/train'
    images.mkdir(parents=True)
    labels.mkdir(parents=True)
    cv2.imwrite(str(images / 'sample.png'), image)
    (labels / 'sample.txt').write_text('0 0.5 0.5 0.2 0.2\n')
    return images


# Nạp dataset training/validation phải CLAHE trên ảnh48×80 trước resize; buffer không áp lần hai.
@pytest.mark.parametrize('augment', [False, True])
def test_training_image_preprocessing_matches_inference_before_resize(api, yolo_data, image, augment):
    from ultralytics.cfg import get_cfg
    config = api.pre.PConfig(imgsz=64)
    dataset = api.train.PDataset(img_path=str(yolo_data), imgsz=64, batch_size=1,
                                synthetic_fixture_root=yolo_data.parents[1],
                                augment=augment, hyp=get_cfg(), data={'names': {0: 'D00', 1: 'D10', 2: 'D20'},
                                'nc': 3, 'channels': 3}, p_config=config)
    # Cache npy cố ý sai: đường P phải đọc raw, không nhận ảnh đã preprocessing từ disk cache.
    np.save(yolo_data / 'sample.npy', np.zeros_like(image))
    actual, original_hw, resized_hw = dataset.load_image(0)
    expected = cv2.resize(api.pre.preprocess(image, config), (64, 39), interpolation=cv2.INTER_LINEAR)
    np.testing.assert_array_equal(actual, expected)
    np.testing.assert_array_equal(dataset.load_image(0)[0], expected)
    assert original_hw == (48, 80) and resized_hw == (39, 64)
    batch = dataset[0]
    assert batch['img'].ndim == 3 and batch['img'].dtype == torch.uint8


# Trainer không được tái tạo YOLO chuẩn và làm mất CA khi dựng model từ cfg/weights.
def test_trainer_retains_ca_when_rebuilding_model(api):
    trainer = object.__new__(api.train.PTrainer)
    trainer.p_config = api.pre.PConfig(reduction=4)
    trainer.data = {'nc': 3, 'channels': 3, 'names': {0: 'D00', 1: 'D10', 2: 'D20'}}
    model = trainer.get_model(verbose=False)
    assert isinstance(model.model[22], api.ca.CoordinateAttention)
    assert model.model[22].conv1.out_channels == 32
    assert model.names == {0: 'D00', 1: 'D10', 2: 'D20'}


# Loss detector thực phải backward tới CA; forward tensor đơn thuần không chứng minh train được.
def test_full_detection_loss_backpropagates_into_ca(api):
    from ultralytics.cfg import get_cfg
    model = api.det.PModel(api.pre.PConfig(imgsz=64)).train()
    model.args = get_cfg()
    batch = {'img': torch.rand(2, 3, 64, 96), 'batch_idx': torch.tensor([0, 1]),
             'cls': torch.tensor([[0.], [2.]]),
             'bboxes': torch.tensor([[.5, .5, .2, .2], [.3, .4, .1, .3]])}
    loss, items = model(batch)
    loss.sum().backward()
    assert torch.isfinite(loss).all()
    assert set(items) == {'box_loss', 'cls_loss', 'dfl_loss'}
    assert all(torch.isfinite(value).all() for value in items.values())
    assert model.model[22].conv_h.weight.grad.abs().sum() > 0


# Chạy build_dataset thật cho cả hai mode để bắt việc trainer quay về YOLODataset không có CLAHE.
@pytest.mark.parametrize('mode', ['train', 'val'])
def test_trainer_builds_preprocessed_dataset_for_both_modes(api, yolo_data, mode):
    from ultralytics.cfg import get_cfg
    trainer = object.__new__(api.train.PTrainer)
    trainer.p_config = api.pre.PConfig(imgsz=64)
    trainer.args = get_cfg(overrides={'imgsz': 64, 'cache': False, 'task': 'detect'})
    trainer.data = {'nc': 3, 'channels': 3, 'names': {0: 'D00', 1: 'D10', 2: 'D20'}, 'p_input_stage': 'raw',
                    'p_synthetic_fixture_root': yolo_data.parents[1]}
    dataset = trainer.build_dataset(str(yolo_data), mode=mode, batch=1)
    assert isinstance(dataset, api.train.PDataset)
    assert dataset[0]['img'].shape[0] == 3
    trainer.data['p_input_stage'] = 'clahe'
    with pytest.raises(ValueError):
        trainer.build_dataset(str(yolo_data), mode=mode, batch=1)


# Constructor mặc định không được cho model ngẫu nhiên đi qua predict mà không opt-in.
def test_random_model_predict_requires_explicit_opt_in(api, image):
    detector = api.det.PDetector(api.det.PModel(api.pre.PConfig(imgsz=64)))
    with pytest.raises(ValueError, match='technical'):
        detector.predict(image)


# Dữ liệu buffer sau augmentation phải vẫn là ảnh đã CLAHE đúng một lần, không bị HSV sửa lại.
def test_augmentation_does_not_mutate_preprocessed_buffer(api, yolo_data, image):
    from ultralytics.cfg import get_cfg
    config = api.pre.PConfig(imgsz=64)
    dataset = api.train.PDataset(img_path=str(yolo_data), imgsz=64, batch_size=1, augment=True,
                                synthetic_fixture_root=yolo_data.parents[1],
                                hyp=get_cfg(), data={'names': {0: 'D00', 1: 'D10', 2: 'D20'},
                                'nc': 3, 'channels': 3}, p_config=config)
    expected = dataset.load_image(0)[0].copy()
    dataset[0]
    np.testing.assert_array_equal(dataset.load_image(0)[0], expected)


# RED cho công cụ optimizer smoke: phải có lệnh tái lập dùng source/trainer hiện hữu.
def test_optimizer_smoke_tool_exists():
    assert (ROOT / 'TV3/scripts/proposed_method/smoke_optimizer.py').is_file()


# Chạy đúng một step trên GT Development thật; bắt lỗi quên optimizer.step hoặc gắn nhãn trained.
@pytest.mark.integration
@pytest.mark.development
@pytest.mark.smoke
def test_optimizer_smoke_updates_ca_and_reloads_real_development():
    import tempfile
    tool = importlib.import_module('TV3.scripts.proposed_method.smoke_optimizer')
    with tempfile.TemporaryDirectory(prefix='optimizer_smoke_test_', dir=ROOT/'TV3/.cache') as temp:
        output = Path(temp)/'run'
        record = tool.run_smoke(ROOT/'TV3/derived/p02_development_v1', output, imgsz=64)
        assert record['status'] == 'technical_only'
        assert record['optimizer_steps'] == 1 and record['loss']['finite']
        assert record['batch']['shape'] == [2,3,64,64]
        assert set(record['batch']['class_counts']) == {'D00','D10','D20'}
        assert record['ca']['gradient_nonzero_parameters'] > 0
        assert record['ca']['updated_parameters'] > 0
        assert all(p['gradient_finite'] for p in record['ca']['parameters'])
        assert record['clahe']['training_calls'] == 2
        assert record['clahe']['raw_shapes'] == [[600,600,3],[600,600,3]]
        assert record['checkpoint']['strict_state_equal']
        assert record['checkpoint']['default_load_rejected']
        assert record['checkpoint']['predict_equal_after_reload']
        assert Path(record['checkpoint']['path']).is_file()
        assert record['accuracy_metrics_computed'] is False
        assert (output/'smoke.json').is_file()
