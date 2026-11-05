"""Một optimizer step thật bằng random weights; chỉ technical_only, không tính metric."""

import argparse
from collections import Counter
from dataclasses import asdict
from datetime import datetime
from hashlib import sha256
import importlib.metadata
import json
import os
from pathlib import Path
import random
import subprocess
import sys
from unittest.mock import patch

TV3 = Path(__file__).resolve().parents[2]
REPO = TV3.parent
sys.path.insert(0, str(REPO))
os.environ['YOLO_CONFIG_DIR'] = str(TV3 / '.cache/ultralytics')
os.environ['MPLCONFIGDIR'] = str(TV3 / '.cache/matplotlib')
os.environ['YOLO_OFFLINE'] = 'True'
os.environ['YOLO_AUTOINSTALL'] = 'False'

import cv2
import numpy as np
import torch
import yaml
from ultralytics.cfg import get_cfg
from TV3.src.proposed_method import training, detector
from TV3.src.proposed_method.preprocessing import PConfig

IDS = ('Japan_000006', 'Japan_000009')


# Kiểm invariant bằng exception để CLI vẫn kiểm tra khi Python chạy với -O.
def require(condition, message):
    if not condition:
        raise ValueError(message)


# Hash file local để đối chiếu dữ liệu dẫn xuất và provenance; không mở ảnh Evaluation.
def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


# Chạy một batch qua đúng các method PTrainer, không khởi động epoch/validation/checkpoint selector.
# Bỏ constructor vòng đời train để giới hạn smoke; scaler/optimizer/preprocess vẫn là code thật.
def run_smoke(data_dir, output, imgsz=640, seed=42):
    data_dir, output = Path(data_dir).resolve(), Path(output).resolve()
    require(data_dir.is_relative_to(TV3 / 'derived'), 'Use audited TV3 derived Development only')
    require(output.is_relative_to(TV3) and not output.is_relative_to(data_dir), 'Output must be separate in TV3')
    require(not output.exists(), 'Refusing to overwrite an existing run')
    manifest = json.loads((data_dir / 'manifest.json').read_text())
    require(manifest['status'] == 'ready_data_only' and manifest['source_inputs_unchanged'], 'Data audit not ready')
    require(manifest['classes'] == list(detector.CLASSES), 'Wrong class mapping')
    require(len(manifest['split_ids']['train_ids']) == 45 and len(manifest['split_ids']['val_ids']) == 18,
            'Expected frozen 45/18 split')
    for relative, expected in manifest['derived_sha256'].items():
        path = data_dir / relative
        require(path.resolve().is_relative_to(data_dir) and not path.is_symlink(), 'Unsafe derived path')
        require(digest(path) == expected, f'Derived file changed: {relative}')
    data = yaml.safe_load((data_dir / 'data.yaml').read_text())
    require(data['names'] == dict(enumerate(detector.CLASSES)) and data['nc'] == 3
            and data['p_input_stage'] == 'raw' and data['train'] == 'images/train', 'Unexpected data YAML')
    rows = {r['image_id']: r for r in manifest['samples']}
    require(all(i in manifest['split_ids']['train_ids'] and rows[i]['partition'] == 'train' for i in IDS),
            'Smoke batch must belong to published inner-train')
    torch.set_num_threads(4)
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.use_deterministic_algorithms(True)
    options = {'imgsz': imgsz, 'task': 'detect', 'device': 'cpu', 'cache': False, 'workers': 0,
               'amp': False, 'multi_scale': 0., 'mosaic': 0., 'mixup': 0., 'cutmix': 0.,
               'copy_paste': 0., 'degrees': 0., 'translate': 0., 'scale': 0., 'shear': 0.,
               'perspective': 0., 'flipud': 0., 'fliplr': 0., 'hsv_h': 0., 'hsv_s': 0.,
               'hsv_v': 0., 'bgr': 0.}
    trainer = object.__new__(training.PTrainer)
    trainer.p_config = PConfig(imgsz=imgsz)
    trainer.args = get_cfg(overrides=options)
    trainer.data, trainer.device = data, torch.device('cpu')
    trainer.model = trainer.get_model(verbose=False)
    trainer.set_model_attributes()
    trainer.model.train()
    dataset = trainer.build_dataset(str(data_dir / 'images/train'), mode='train', batch=2)
    require({Path(p).stem for p in dataset.im_files} == set(manifest['split_ids']['train_ids']),
            'Training loader dropped/changed image IDs')
    raw_shapes, items, raw_images = [], [], []
    original_preprocess = training.preprocess

    # Đếm lời gọi thật và giữ nguyên thuật toán P; oracle pixel độc lập nằm bên dưới.
    def traced_preprocess(image, config):
        raw_shapes.append(list(image.shape))
        return original_preprocess(image, config)

    with patch.object(training, 'preprocess', traced_preprocess):
        for image_id in IDS:
            index = next(i for i, p in enumerate(dataset.im_files) if Path(p).stem == image_id)
            path = Path(dataset.im_files[index])
            raw = cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_COLOR)
            require(raw is not None, 'Cannot decode Development image')
            raw_images.append(raw)
            loaded, _, hw = dataset.load_image(index)
            lab = cv2.cvtColor(raw, cv2.COLOR_BGR2LAB)
            lab[:, :, 0] = cv2.createCLAHE(2., (8, 8)).apply(lab[:, :, 0])
            once = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
            oracle = cv2.resize(once, hw[::-1], interpolation=cv2.INTER_LINEAR)
            np.testing.assert_array_equal(loaded, oracle)
            item = dataset[index]
            require(Counter(item['cls'].flatten().int().tolist()) == Counter(rows[image_id]['class_ids']),
                    'Augmentation dropped or changed real GT classes')
            items.append(item)
    require(len(raw_shapes) == 2, 'Expected CLAHE exactly once per raw training image')
    batch = trainer.preprocess_batch(dataset.collate_fn(items))
    require(list(batch['img'].shape) == [2, 3, imgsz, imgsz], 'Invalid input tensor shape')
    require(batch['bboxes'].ndim == 2 and batch['bboxes'].shape[1] == 4
            and torch.isfinite(batch['bboxes']).all() and (batch['bboxes'] >= 0).all()
            and (batch['bboxes'] <= 1).all(), 'Invalid normalized bounding boxes')
    require(batch['cls'].shape == (len(batch['bboxes']), 1)
            and set(batch['cls'].flatten().tolist()) == {0., 1., 2.}
            and batch['batch_idx'].shape == (len(batch['bboxes']),)
            and set(batch['batch_idx'].tolist()) == {0., 1.}, 'Invalid class/batch tensors')
    ca = trainer.model.model[22]
    shapes = []

    # Hook chỉ ghi shape, không sửa tensor hay đường forward/loss.
    def record_shape(module, inputs, result):
        shapes.append({'input': list(inputs[0].shape), 'output': list(result.shape)})

    handle = ca.register_forward_hook(record_shape)
    trainer.optimizer = trainer.build_optimizer(trainer.model, name='SGD', lr=.001, momentum=.9, decay=0.)
    trainer.scaler = torch.amp.GradScaler('cpu', enabled=False)
    trainer.ema = None
    before = {n: p.detach().clone() for n, p in ca.named_parameters()}
    loss, components = trainer.model(batch)
    handle.remove()
    require(torch.isfinite(loss).all(), 'Nonfinite detection loss')
    require(all(torch.isfinite(v).all() for v in components.values()), 'Nonfinite loss components')
    trainer.scaler.scale(loss.sum()).backward()
    params = []
    for name, param in ca.named_parameters():
        gradient = param.grad
        require(gradient is not None and torch.isfinite(gradient).all(), f'Invalid CA gradient: {name}')
        params.append({'name': name, 'gradient_finite': True,
                       'gradient_abs_max': float(gradient.abs().max()),
                       'gradient_nonzero_elements': int(torch.count_nonzero(gradient))})
    require(all(p.grad is None or torch.isfinite(p.grad).all() for p in trainer.model.parameters()),
            'Nonfinite detector gradient')
    trainer.optimizer_step()
    require(all(torch.isfinite(p).all() for p in trainer.model.parameters()), 'Nonfinite updated weights')
    after = dict(ca.named_parameters())
    for record in params:
        delta = after[record['name']].detach() - before[record['name']]
        record.update(update_abs_max=float(delta.abs().max()), updated_elements=int(torch.count_nonzero(delta)))
    require(any(p['updated_elements'] for p in params), 'Optimizer did not change CA')
    require(shapes == [{'input': [2,128,imgsz//8,imgsz//8], 'output': [2,128,imgsz//8,imgsz//8]}],
            'Unexpected CA/P3 shape')
    output.mkdir(parents=True)
    checkpoint = output / 'p_random_one_step_technical.pt'
    detector.save_checkpoint(checkpoint, trainer.model)
    rejected = False
    try:
        detector.load_checkpoint(checkpoint)
    except ValueError as exc:
        require('technical_only' in str(exc), 'Unexpected checkpoint load error')
        rejected = True
    require(rejected, 'Technical checkpoint should require explicit opt-in')
    reloaded = detector.load_checkpoint(checkpoint, allow_technical=True)
    require(all(torch.equal(v, reloaded.model.state_dict()[k]) for k,v in trainer.model.state_dict().items()),
            'Reload changed model state')
    with patch.object(detector, 'preprocess', wraps=detector.preprocess) as inference_preprocess:
        expected_predict = detector.PDetector(trainer.model, allow_technical=True).predict(raw_images[0])
        actual_predict = reloaded.predict(raw_images[0])
        require(inference_preprocess.call_count == 2, 'Inference must preprocess once per API call')
    require(expected_predict == actual_predict, 'Predict differs after strict reload')
    require(all(digest(data_dir / r) == h for r,h in manifest['derived_sha256'].items()),
            'Derived data changed during smoke')
    counts = Counter(int(c) for c in batch['cls'].flatten().tolist())
    report = {'status': 'technical_only', 'created_at': datetime.now().astimezone().isoformat(),
              'initialization': 'random YOLOv8-s + CA; no pretrained checkpoint',
              'optimizer_steps': 1, 'seed': seed, 'device': 'cpu', 'threads': 4,
              'scope': 'PTrainer methods; not full trainer.train lifecycle, resume, EMA or validation',
              'config': asdict(trainer.p_config), 'training_options': options,
              'optimizer': {'name': 'SGD', 'lr': .001, 'momentum': .9, 'decay': 0., 'clip_grad_norm': 10.},
              'batch': {'ids': list(IDS), 'partition': 'inner-train Development',
                        'shape': list(batch['img'].shape), 'boxes_shape': list(batch['bboxes'].shape),
                        'class_mapping': dict(enumerate(detector.CLASSES)),
                        'class_counts': {name: counts[i] for i,name in enumerate(detector.CLASSES)}},
              'loss': {'finite': True, 'total': float(loss.detach().sum()),
                       'components': {k: float(v.detach().sum()) for k,v in components.items()}},
              'ca': {'shapes': shapes, 'parameters': params,
                     'gradient_nonzero_parameters': sum(p['gradient_nonzero_elements'] > 0 for p in params),
                     'updated_parameters': sum(p['updated_elements'] > 0 for p in params)},
              'clahe': {'training_calls': len(raw_shapes), 'raw_shapes': raw_shapes,
                        'pixel_oracle_before_resize_equal': True, 'inference_calls': 2,
                        'inference_api_calls': 2},
              'checkpoint': {'path': str(checkpoint), 'sha256': digest(checkpoint),
                             'status': 'technical_only', 'strict_state_equal': True,
                             'default_load_rejected': rejected, 'predict_equal_after_reload': True,
                             'predict_output_counts': {k: len(v) for k,v in actual_predict.items()}},
              'accuracy_metrics_computed': False, 'evaluation_content_read': False,
              'manifest': str(data_dir / 'manifest.json'), 'manifest_sha256': digest(data_dir / 'manifest.json'),
              'derived_inputs_unchanged': True, 'argv': sys.argv,
              'git_head': subprocess.check_output(['git','rev-parse','HEAD'], cwd=REPO, text=True).strip(),
              'source_sha256': {str(p.relative_to(REPO)): digest(p) for p in
                                [Path(__file__), *sorted((TV3/'src/proposed_method').glob('*.py'))]},
              'packages': {n: importlib.metadata.version(n) for n in ['torch','ultralytics','opencv-python','numpy']}}
    (output / 'smoke.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    return report


# CLI yêu cầu output mới để giữ bằng chứng run trước, mặc định chạy ở kích thước P640.
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=TV3/'derived/p02_development_v1')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--imgsz', type=int, default=640)
    parser.add_argument('--seed', type=int, default=42)
    args = parser.parse_args()
    report = run_smoke(args.data, args.output, args.imgsz, args.seed)
    print(json.dumps({k: report[k] for k in ['status','batch','loss','ca','checkpoint']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
