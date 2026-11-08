"""Xuất YOLO raw Development theo split đã công bố; không tạo split hoặc đọc Evaluation."""

import argparse
from collections import Counter
from datetime import datetime
from hashlib import sha256
import importlib.metadata
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
from zoneinfo import ZoneInfo

import cv2
import numpy as np
import yaml

TV3 = Path(__file__).resolve().parents[2]
REPO = TV3.parent
sys.path.insert(0, str(REPO / 'TV2'))
sys.path.insert(0, str(REPO))
# Tái sử dụng code nhóm; không gọi prepare_development vì nó tạo lại split và nhánh CLAHE.
from src.dataset import load_samples
from src.detector_data import CLASSES, to_yolo_labels
from TV3.scripts.proposed_method.audit_dataset import inspect_annotation

TIERS = ('Tuong_phan_thap', 'Tuong_phan_trung_binh', 'Tuong_phan_cao')
DEFAULT_SPLIT = REPO / 'TV2/reports/tv2_development/split.json'
DEFAULT_AUDIT = TV3 / 'results/dataset_audit/20261104T172603+0700.json'


class PreparationError(ValueError):
    # Giữ danh sách lỗi đầy đủ cho CLI/test; không sửa box hoặc bỏ ảnh để xuất cho đủ số.
    def __init__(self, report):
        self.report = report
        super().__init__(json.dumps({'errors': report['errors']}, ensure_ascii=False))


def safe_input_path(path: Path, *, must_exist: bool = True) -> Path:
    """Chặn Evaluation và symlink từng component trước khi stat/resolve đích.

    Converter được đọc raw Development, nên không cấm tên thư mục dữ liệu gốc
    như loader derived. Output mới được phép có suffix đường dẫn chưa tồn tại.
    """
    path = Path(path).absolute()
    if '..' in path.parts or any(part.casefold() == 'evaluation' for part in path.parts):
        raise ValueError(f'Unsafe Development source path/alias: {path}')
    current = Path(path.anchor)
    for component in path.parts[1:]:
        current /= component
        try:
            metadata = current.lstat()
        except FileNotFoundError:
            if must_exist:
                raise
            break
        if stat.S_ISLNK(metadata.st_mode):
            raise ValueError(f'Unsafe Development source path/alias: {current}')
    return path


def allowed_source(path: Path, development: Path) -> Path:
    """Chỉ nhận file Development không symlink/hardlink, không stat đích alias."""
    development = safe_input_path(development)
    path = Path(path).absolute()
    if not path.is_relative_to(development):
        raise ValueError(f'Unsafe Development source path/alias: {path}')
    path = safe_input_path(path)
    metadata = path.lstat()
    if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1:
        raise ValueError(f'Unsafe Development source path/alias: {path}')
    return path


# Đối chiếu 63ID audit với split45/18, mỗi tầng15/6; chỉ đọc metadata đã công bố.
# Không gọi hàm random split, không dùng nhãn hay điểm detector để chuyển ảnh giữa hai tập.
def frozen_split(split, audited):
    train, val = split.get('train_ids'), split.get('val_ids')
    if not isinstance(train, list) or not isinstance(val, list) or len(train) != 45 or len(val) != 18:
        raise ValueError('Published split must contain exactly 45 train and 18 val IDs')
    ids = train + val
    if any(not isinstance(x, str) or not x for x in ids) or len({x.casefold() for x in ids}) != 63:
        raise ValueError('Published split IDs must be unique and disjoint, including case-folding')
    if len(audited) != 63 or set(ids) != {r['image_id'] for r in audited}:
        raise ValueError('Published split does not match the 63 audited Development IDs')
    for part, expected in [(train, 15), (val, 6)]:
        counts = Counter(r['stratum'] for r in audited if r['image_id'] in part)
        if counts != {tier: expected for tier in TIERS}:
            raise ValueError('Published per-tier counts do not match 15 train / 6 val')
    return {'train_ids': train, 'val_ids': val}


# Đọc lại audit manifest và tất cả file Development trước khi tạo output; giữ lỗi target là blocker.
# inspect_annotation đã có được tái sử dụng để ghi cả nhãn ngoài phạm vi và cảnh báo của chúng.
def inspect_development(data_root, split_file, audit_file):
    data_root, split_file, audit_file = [safe_input_path(Path(p)) for p in (data_root, split_file, audit_file)]
    dev = data_root / 'Chia_tap_du_lieu/Development'
    safe_input_path(dev)
    split_bytes, audit_bytes = split_file.read_bytes(), audit_file.read_bytes()
    audit = json.loads(audit_bytes)
    recorded_root = Path(audit['data_root'])
    if (audit.get('error_count') != 0 or not recorded_root.is_absolute()
            or '..' in recorded_root.parts
            or any(part.casefold() == 'evaluation' for part in recorded_root.parts)):
        raise ValueError('Audit manifest must be error-free with safe recorded provenance')
    audited = audit['development_manifest']
    split_ids = frozen_split(json.loads(split_bytes), audited)
    expected = {r['image_id']: r for r in audited}
    report = {'errors': [], 'warnings': [], 'out_of_scope_labels': {}, 'source_sha256': {},
              'source_stats_before': {}, 'split_ids': split_ids,
              'split_source': str(split_file), 'split_sha256': sha256(split_bytes).hexdigest(),
              'audit_source': str(audit_file), 'audit_sha256': sha256(audit_bytes).hexdigest()}
    # Không đọc root cũ. 63 ID và 126 checksum phía dưới quyết định identity dữ liệu.
    report['source_binding'] = {'recorded_root': str(recorded_root), 'current_root': str(data_root)}
    discovered, annotations = [], []
    for tier in TIERS:
        for directory in (dev / tier, dev / 'XML_tuong_ung' / tier):
            safe_input_path(directory)
            if not directory.is_dir():
                raise ValueError(f'Missing/unsafe Development directory: {directory}')
        discovered += [(p, tier) for p in sorted((dev / tier).iterdir())
                       if p.suffix.lower() in {'.jpg', '.jpeg', '.png'}]
        annotations += [p for p in (dev / 'XML_tuong_ung' / tier).iterdir() if p.suffix.lower() == '.xml']
    actual_ids = [p.stem for p, _ in discovered]
    if len(actual_ids) != 63 or len({x.casefold() for x in actual_ids}) != 63 or set(actual_ids) != set(expected):
        raise ValueError('Development image population differs from frozen audit/split')
    out_of_scope = Counter()
    paired = set()
    for image, tier in discovered:
        row = expected[image.stem]
        xml = dev / 'XML_tuong_ung' / tier / (image.stem + '.xml')
        paired.add(xml)
        if (row['stratum'] != tier or (data_root / row['image_path']) != image
                or (data_root / row['annotation_path']) != xml):
            report['errors'].append({'code': 'audit_path_mismatch', 'image_id': image.stem})
            continue
        payloads = []
        for path, hash_key in [(image, 'image_sha256'), (xml, 'annotation_sha256')]:
            try:
                allowed_source(path, dev)
            except FileNotFoundError:
                report['errors'].append({'code': 'missing_xml' if path == xml else 'missing_image', 'path': str(path)})
                break
            except ValueError as error:
                report['errors'].append({'code': 'unsafe_source_alias', 'path': str(path), 'detail': str(error)})
                break
            stat = path.stat()
            report['source_stats_before'][str(path)] = [stat.st_size, stat.st_mtime_ns]
            content = path.read_bytes()
            digest = sha256(content).hexdigest()
            report['source_sha256'][str(path)] = digest
            if digest != row[hash_key]:
                report['errors'].append({'code': 'source_changed_since_audit', 'path': str(path)})
            payloads.append(content)
        if len(payloads) != 2:
            continue
        decoded = cv2.imdecode(np.frombuffer(payloads[0], np.uint8), cv2.IMREAD_UNCHANGED)
        if decoded is None:
            report['errors'].append({'code': 'image_decode_error', 'path': str(image)})
            continue
        if decoded.dtype != np.uint8 or decoded.ndim != 3 or decoded.shape[2] != 3:
            report['errors'].append({'code': 'invalid_image_format', 'path': str(image)})
            continue
        h, w = decoded.shape[:2]
        if (w, h) != (row['width'], row['height']):
            report['errors'].append({'code': 'audit_image_size_mismatch', 'path': str(image)})
        info = inspect_annotation(payloads[1], image.name, w, h)
        for finding in info['issues']:
            report['errors' if finding['severity'] == 'error' else 'warnings'].append(finding | {'path': str(xml)})
        out_of_scope.update({k: v for k, v in info['labels'].items() if k not in CLASSES})
    for orphan in set(annotations) - paired:
        report['errors'].append({'code': 'unpaired_development_xml', 'path': str(orphan)})
    report['out_of_scope_labels'] = dict(out_of_scope)
    if report['errors']:
        raise PreparationError(report)
    # Loader chung là nơi duy nhất đọc GT/đổi VOC 1-based inclusive →0-based half-open.
    samples = load_samples(data_root, 'Development', CLASSES)
    for sample in samples:
        to_yolo_labels(sample)  # Kiểm box/class/biên bằng chính validator của nhóm.
    return samples, report


# Kiểm hình học trên PTrainer/PDataset thật, không tạo trainer hoặc phép augmentation song song.
# QA chỉ bật identity và horizontal flip xác định; đây chưa phải cấu hình augmentation train P cuối.
def verify_training_geometry(output, manifest, imgsz=640):
    os.environ.setdefault('YOLO_CONFIG_DIR', str(TV3 / '.cache/ultralytics'))
    os.environ['YOLO_OFFLINE'], os.environ['YOLO_AUTOINSTALL'] = 'True', 'False'
    from ultralytics.cfg import get_cfg
    from TV3.src.proposed_method.training import PTrainer
    from TV3.src.proposed_method.preprocessing import PConfig, preprocess
    rows = {r['image_id']: r for r in manifest['samples']}
    options = {'imgsz': imgsz, 'cache': False, 'task': 'detect', 'mosaic': 0., 'mixup': 0.,
               'cutmix': 0., 'copy_paste': 0., 'degrees': 0., 'translate': 0., 'scale': 0.,
               'shear': 0., 'perspective': 0., 'flipud': 0., 'fliplr': 0.,
               'hsv_h': 0., 'hsv_s': 0., 'hsv_v': 0., 'bgr': 0., 'workers': 0}
    checks = {'status': 'running', 'images_checked': 0, 'flip_images_checked': 0,
              'clahe_before_resize_images_checked': 0, 'non_square_images_checked': 0,
              'max_box_error_normalized': 0., 'imgsz': imgsz, 'qa_augmentation': options,
              'final_training_augmentation_selected': False,
              'p_dataset_source_sha256': sha256((TV3 / 'src/proposed_method/training.py').read_bytes()).hexdigest(),
              'p_preprocessing_source_sha256': sha256((TV3 / 'src/proposed_method/preprocessing.py').read_bytes()).hexdigest(),
              'geometry_policy': 'train: identity affine/forced horizontal flip; val: native LetterBox',
              'tolerance_normalized': 2e-6}
    for mode, partition, flip in [('train', 'train', False), ('val', 'val', False), ('train', 'train', True)]:
        trainer = object.__new__(PTrainer)
        trainer.p_config = PConfig(imgsz=imgsz)
        trainer.args = get_cfg(overrides=options | {'fliplr': 1. if flip else 0.})
        trainer.data = {'nc': 3, 'channels': 3, 'names': dict(enumerate(CLASSES)), 'p_input_stage': 'raw'}
        # QA chuẩn bị dữ liệu chạy trước ready_data_only; fixture chỉ có quyền tại root cache riêng.
        if output.is_relative_to(TV3 / '.cache'):
            trainer.data['p_synthetic_fixture_root'] = output
        else:
            trainer.data['p_preparation_manifest'] = manifest
        dataset = trainer.build_dataset(str(output / 'images' / partition), mode=mode, batch=1)
        expected_ids = {r['image_id'] for r in rows.values() if r['partition'] == partition}
        if {Path(p).stem for p in dataset.im_files} != expected_ids:
            raise ValueError('Ultralytics dropped or changed exported image IDs')
        for index, path in enumerate(dataset.im_files):
            row = rows[Path(path).stem]
            loaded, original_hw, resized_hw = dataset.load_image(index)
            raw = cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_COLOR)
            once = preprocess(raw, trainer.p_config)
            oracle = cv2.resize(once, (resized_hw[1], resized_hw[0]), interpolation=cv2.INTER_LINEAR)
            np.testing.assert_array_equal(loaded, oracle, err_msg='CLAHE must be once on raw L before resize')
            np.testing.assert_array_equal(dataset.load_image(index)[0], oracle)
            item = dataset[index]
            oh, ow = item['img'].shape[1:]
            rh, rw = resized_hw
            # 8.4.201: train dùng affine identity vào canvas vuông (offset có thể nửa pixel);
            # val dùng LetterBox với border nguyên. Không giả định hai nhánh giống hệt nhau.
            if mode == 'train':
                ratio = 1.
                left, top = (ow - rw) / 2, (oh - rh) / 2
            else:
                ratio = min(oh / rh, ow / rw, 1.)
                left = round((ow - round(rw * ratio)) / 2 - .1)
                top = round((oh - round(rh * ratio)) / 2 - .1)
            box = np.array(row['boxes'], dtype=np.float64).reshape(-1, 4)
            box[:, [0, 2]] = box[:, [0, 2]] * rw / row['width'] * ratio + left
            box[:, [1, 3]] = box[:, [1, 3]] * rh / row['height'] * ratio + top
            expected = np.empty_like(box)
            expected[:, 0] = (box[:, 0] + box[:, 2]) / (2 * ow)
            expected[:, 1] = (box[:, 1] + box[:, 3]) / (2 * oh)
            expected[:, 2] = (box[:, 2] - box[:, 0]) / ow
            expected[:, 3] = (box[:, 3] - box[:, 1]) / oh
            if flip:
                expected[:, 0] = 1 - expected[:, 0]
            actual = item['bboxes'].numpy()
            np.testing.assert_allclose(actual, expected, rtol=0, atol=2e-6,
                                       err_msg=f'Box resize/letterbox/flip mismatch: {path}')
            if item['cls'].flatten().tolist() != row['class_ids']:
                raise ValueError(f'Class IDs changed during augmentation: {path}')
            if not (np.isfinite(actual).all() and ((actual >= 0) & (actual <= 1)).all()):
                raise ValueError(f'Invalid augmented bounding boxes: {path}')
            if actual.size:
                checks['max_box_error_normalized'] = max(checks['max_box_error_normalized'], float(np.max(abs(actual - expected))))
            if flip:
                checks['flip_images_checked'] += 1
            else:
                checks['images_checked'] += 1
                checks['clahe_before_resize_images_checked'] += 1
                checks['non_square_images_checked'] += int(row['width'] != row['height'])
    checks['status'] = 'passed'
    return checks


# Chỉ xuất raw trong TV3 sau preflight sạch; giữ nguyên file ảnh và split ID, tạo nhãn rỗng cho ảnh âm.
# Không gọi CLAHE khi xuất; manifest ghi hashes, cảnh báo và trạng thái kiểm hình học thật.
def prepare_dataset(data_root, split_file, audit_file, output, *, verify=True, imgsz=640):
    data_root, split_file, audit_file = [safe_input_path(Path(p)) for p in (data_root, split_file, audit_file)]
    output = safe_input_path(Path(output), must_exist=False)
    if not output.is_relative_to(TV3) or output == TV3 or output.is_relative_to(data_root):
        raise ValueError('Output must be a new directory inside TV3 and outside source data')
    if output.exists():
        raise FileExistsError(output)
    samples, report = inspect_development(data_root, split_file, audit_file)
    val_ids = set(report['split_ids']['val_ids'])
    output.mkdir(parents=True, exist_ok=False)
    for kind in ('images', 'labels'):
        for partition in ('train', 'val'):
            (output / kind / partition).mkdir(parents=True, exist_ok=True)
    records = []
    for sample in samples:
        part = 'val' if sample.image_id in val_ids else 'train'
        image_out = output / 'images' / part / sample.image_path.name
        label_out = output / 'labels' / part / (sample.image_id + '.txt')
        shutil.copyfile(sample.image_path, image_out)
        label_out.write_text(to_yolo_labels(sample), encoding='utf-8')
        if sha256(image_out.read_bytes()).hexdigest() != report['source_sha256'][str(sample.image_path)]:
            raise ValueError('Raw export is not byte-identical to audited Development input')
        records.append({'image_id': sample.image_id, 'stratum': sample.stratum, 'partition': part,
                        'width': sample.width, 'height': sample.height, 'boxes': sample.boxes,
                        'class_ids': [CLASSES.index(label) for label in sample.labels],
                        'image_path': str(sample.image_path), 'annotation_path': str(sample.annotation_path),
                        'derived_image': str(image_out.relative_to(output)),
                        'derived_label': str(label_out.relative_to(output))})
    data = {'path': output.as_posix(), 'train': 'images/train', 'val': 'images/val',
            'names': dict(enumerate(CLASSES)), 'nc': 3, 'p_input_stage': 'raw'}
    (output / 'data.yaml').write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding='utf-8')
    report |= {'status': 'exported_geometry_not_verified', 'created_at': datetime.now(ZoneInfo('Asia/Ho_Chi_Minh')).isoformat(),
               'split': 'Development', 'classes': list(CLASSES), 'p_input_stage': 'raw',
               'class_mapping': {name: index for index, name in enumerate(CLASSES)},
               'validation_counts': {'source_images': len(samples), 'source_xml': len(samples),
                                     'missing_xml': 0, 'malformed_xml': 0, 'invalid_target_boxes': 0,
                                     'invalid_out_of_scope_boxes': sum(w['code'] == 'invalid_out_of_scope_box'
                                                                       for w in report['warnings'])},
               'coordinate_assumption': 'Shared loader: VOC 1-based inclusive -> 0-based half-open -> normalized xywh',
               'samples': records, 'summary': {}, 'evaluation_content_read': False,
               'data_yaml': str(output / 'data.yaml'), 'git_head': subprocess.check_output(
                   ['git', 'rev-parse', 'HEAD'], cwd=REPO, text=True).strip(),
               'script_sha256': sha256(Path(__file__).read_bytes()).hexdigest(),
               'shared_loader_sha256': sha256((REPO / 'TV2/src/dataset.py').read_bytes()).hexdigest(),
               'shared_converter_sha256': sha256((REPO / 'TV2/src/detector_data.py').read_bytes()).hexdigest(),
               'execution_argv': sys.argv, 'python': sys.version,
               'packages': {name: importlib.metadata.version(name) for name in ('numpy', 'opencv-python', 'ultralytics')}}
    for part in ('train', 'val'):
        selected = [r for r in records if r['partition'] == part]
        counts = Counter(c for r in selected for c in r['class_ids'])
        report['summary'][part] = {'images': len(selected), 'zero_target': sum(not r['class_ids'] for r in selected),
                                  'boxes_by_class': {c: counts[i] for i, c in enumerate(CLASSES)},
                                  'by_stratum': dict(Counter(r['stratum'] for r in selected))}
    manifest_path = output / 'manifest.json'
    manifest_path.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    try:
        if verify:
            report['training_validation'] = verify_training_geometry(output, report, imgsz)
        # Upstream có thể repair/recompress JPEG dẫn xuất khi scan; raw phải vẫn khớp nguồn.
        report['derived_sha256'] = {}
        for row in records:
            image_path = output / row['derived_image']
            digest = sha256(image_path.read_bytes()).hexdigest()
            if digest != report['source_sha256'][row['image_path']]:
                raise ValueError(f'Derived raw image changed during verification: {image_path}')
            report['derived_sha256'][row['derived_image']] = digest
            label_path = output / row['derived_label']
            report['derived_sha256'][row['derived_label']] = sha256(label_path.read_bytes()).hexdigest()
        report['derived_sha256']['data.yaml'] = sha256((output / 'data.yaml').read_bytes()).hexdigest()
        for name, expected in report['source_sha256'].items():
            path = Path(name)
            if sha256(path.read_bytes()).hexdigest() != expected:
                raise ValueError(f'Source changed during verification: {path}')
            stat = path.stat()
            if [stat.st_size, stat.st_mtime_ns] != report['source_stats_before'][name]:
                raise ValueError(f'Source metadata changed during verification: {path}')
        if sha256(split_file.read_bytes()).hexdigest() != report['split_sha256']:
            raise ValueError('Published split changed during verification')
        if sha256(audit_file.read_bytes()).hexdigest() != report['audit_sha256']:
            raise ValueError('Audit manifest changed during verification')
        report['source_inputs_unchanged'] = True
        report['status'] = 'ready_data_only' if verify else 'exported_geometry_not_verified'
    except Exception as error:
        report['status'], report['verification_error'] = 'verification_failed', str(error)
        raise
    finally:
        manifest_path.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    return report


# CLI dùng nguồn hiện có và output mới; không có option chia lại split, Evaluation hoặc export CLAHE.
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-root', type=Path, default=TV3 / 'Du_lieu_thu_nghiem')
    parser.add_argument('--split-file', type=Path, default=DEFAULT_SPLIT)
    parser.add_argument('--audit-manifest', type=Path, default=DEFAULT_AUDIT)
    parser.add_argument('--output', type=Path, default=TV3 / 'derived/p02_development_v1')
    parser.add_argument('--imgsz', type=int, default=640)
    args = parser.parse_args()
    try:
        result = prepare_dataset(args.data_root, args.split_file, args.audit_manifest, args.output, imgsz=args.imgsz)
        print(json.dumps({k: result[k] for k in ('status', 'summary', 'out_of_scope_labels', 'training_validation')},
                         ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, AssertionError) as error:
        parser.exit(2, f'{error}\n')


if __name__ == '__main__':
    raise SystemExit(main())
