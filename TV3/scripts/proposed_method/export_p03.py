"""Xuất minh chứng P03 trên derived raw Development; không chạy E2/E3 hoặc chấm điểm."""

import argparse
from dataclasses import asdict
from datetime import datetime
from hashlib import sha256
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import sys
from zoneinfo import ZoneInfo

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

from TV3.src.proposed_method.detector import CLASSES, load_checkpoint
from TV3.src.proposed_method.inspection import PARAMETER_REFERENCE, capture_model_stages, preprocessing_stages
from TV3.src.proposed_method.preprocessing import PConfig
from TV3.src.proposed_method.clahe import IMPLEMENTATION
from TV3.scripts.proposed_method.prepare_p_data import safe_input_path


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def safe_path(path, parent):
    path = safe_input_path(path)
    parent = safe_input_path(parent)
    if (not path.is_relative_to(parent) or not path.is_file()
            or path.stat().st_nlink != 1):
        raise ValueError(f'Unsafe Development/artifact path: {path}')
    return path


def write_png(path, pixels):
    ok, encoded = cv2.imencode('.png', pixels)
    if not ok:
        raise ValueError(f'Cannot encode {path}')
    with path.open('xb') as stream:
        stream.write(encoded.tobytes())


def export_preview(data_dir, output, *, image_ids, config=None, checkpoint=None, allow_technical=False):
    """Một config, danh sách ID Development tường minh, output mới trong results/.cache TV3.

    Không nhận XML/GT cho predict. Không đổi kiến trúc/clip/imgsz của checkpoint;
    config chỉ có thể thay cờ boolean khi kèm checkpoint. Không ghi predictions.
    """
    output = safe_input_path(output, must_exist=False)
    data_dir = safe_input_path(data_dir)
    if not any(output.is_relative_to(TV3 / p) for p in ('results', '.cache')) or output.is_relative_to(data_dir):
        raise ValueError('Output must be a separate TV3 results/.cache directory')
    if output.exists():
        raise FileExistsError(output)
    if not any(data_dir.is_relative_to(TV3 / p) for p in ('derived', '.cache')):
        raise ValueError('Use TV3 derived raw Development only')
    manifest_path = safe_path(data_dir / 'manifest.json', data_dir)
    manifest_hash = digest(manifest_path)
    manifest = json.loads(manifest_path.read_text())
    if (manifest.get('split') != 'Development' or manifest.get('status') != 'ready_data_only'
            or manifest.get('p_input_stage') != 'raw' or manifest.get('source_inputs_unchanged') is not True
            or manifest.get('classes') != list(CLASSES)):
        raise ValueError('Expected audited raw Development manifest')
    split = manifest['split_ids']
    common_split = json.loads((REPO / 'TV2/reports/tv2_development/split.json').read_text())
    if split != {k: common_split[k] for k in ('train_ids', 'val_ids')}:
        raise ValueError('Manifest does not match the published Development split')
    if not image_ids or len(set(image_ids)) != len(image_ids):
        raise ValueError('Provide unique Development image IDs')
    rows = {r['image_id']: r for r in manifest['samples']}
    selected = []
    for image_id in image_ids:
        if image_id not in rows or image_id not in split['train_ids'] + split['val_ids']:
            raise ValueError(f'Unknown Development image ID: {image_id}')
        row = rows[image_id]
        partition = 'train' if image_id in split['train_ids'] else 'val'
        relative = row['derived_image']
        if (row['partition'] != partition or Path(relative).parent != Path('images') / partition
                or Path(relative).stem != image_id):
            raise ValueError('Image path/partition does not match its Development ID')
        path = safe_path(data_dir / relative, data_dir)
        expected = manifest['derived_sha256'][relative]
        if digest(path) != expected:
            raise ValueError(f'Derived raw image changed: {relative}')
        selected.append((row, path, expected))
    detector, checkpoint_info = None, None
    if checkpoint is not None:
        checkpoint = safe_path(Path(checkpoint).absolute(), TV3)
        detector = load_checkpoint(checkpoint, allow_technical=allow_technical)
        if config is not None:
            flags = ('enable_c_block', 'enable_clahe', 'enable_ca')
            if any(v != asdict(detector.config)[k] for k, v in asdict(config).items() if k not in flags):
                raise ValueError('Checkpoint architecture/preprocessing config mismatch; only toggles may change')
            detector.set_ablation(**{k: getattr(config, k) for k in flags})
        config = detector.config
        checkpoint_info = {'path': str(checkpoint), 'sha256': digest(checkpoint), 'status': detector.status,
                           'strict_load': True, 'quality_verified': False}
    config = config or PConfig()
    torch.set_num_threads(4)
    output.mkdir(parents=True, exist_ok=False)
    record = {'status': 'preprocessing_only' if detector is None else detector.status,
              'split': 'Development', 'created_at': datetime.now(ZoneInfo('Asia/Ho_Chi_Minh')).isoformat(),
              'model_stages_status': 'BLOCKED_NO_CHECKPOINT' if detector is None else 'PASS_TECHNICAL',
              'accuracy_metrics_computed': False, 'predictions_exported': False,
              'evaluation_content_read': False, 'config': json.loads(json.dumps(asdict(config))),
              'preprocessing_implementation': IMPLEMENTATION,
              'effective_flags': {'clahe': config.enable_c_block and config.enable_clahe,
                                  'ca': config.enable_c_block and config.enable_ca},
              'parameter_reference': PARAMETER_REFERENCE, 'checkpoint': checkpoint_info,
              'manifest': {'path': str(manifest_path), 'sha256': manifest_hash},
              'integrity_scope': 'selected derived raw images and manifest; no new full source audit',
              'inference': {'score_floor': .001, 'nms_iou': .5, 'max_dets': 100},
              'git_head': subprocess.check_output(['git', '-C', str(REPO), 'rev-parse', 'HEAD'], text=True).strip(),
              'execution_argv': sys.argv, 'threads': 4,
              'packages': {k: importlib.metadata.version(k) for k in ('torch', 'ultralytics', 'opencv-python', 'numpy')},
              'source_sha256': {str(p.relative_to(REPO)): digest(p) for p in
                  [Path(__file__), *sorted((TV3 / 'src/proposed_method').glob('*.py'))]}, 'images': []}
    for row, path, expected in selected:
        raw = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)
        if raw is None:
            raise ValueError(f'Cannot decode {path}')
        arrays = preprocessing_stages(raw, config)
        if detector is not None:
            arrays.update(capture_model_stages(detector, raw))
        directory = output / row['image_id']
        directory.mkdir()
        with (directory / 'tensors.npz').open('xb') as stream:
            np.savez_compressed(stream, **arrays)
        files = {'tensors': str((directory / 'tensors.npz').relative_to(output))}
        previews = {k: v for k, v in arrays.items() if k in ('raw_bgr', 'l_before', 'l_after', 'output_bgr')}
        display = {'lab': 'Lab arrays in NPZ, not RGB images; L PNG uses original uint8 values'}
        if detector is not None:
            previews['letterbox_bgr'] = np.rint(arrays['input_tensor'][0].transpose(1, 2, 0)[:, :, ::-1] * 255).astype(np.uint8)
            before, after = (np.abs(arrays[k][0]).mean(axis=0) for k in ('p3_before_ca', 'p3_after_ca'))
            scale = max(float(before.max()), float(after.max()), 1e-12)
            display['feature'] = {'operation': 'mean(abs(feature), channel); shared linear scale for pre/post',
                                  'min': 0., 'max': scale, 'meaning': 'feature preview, not restored road image'}
            previews.update(p3_before_ca=np.rint(before / scale * 255).astype(np.uint8),
                            p3_after_ca=np.rint(after / scale * 255).astype(np.uint8))
            for key in ('gate_h', 'gate_w'):
                if key in arrays:
                    previews[key] = np.rint(arrays[key][0].mean(axis=0) * 255).astype(np.uint8)
            display['gate'] = 'channel mean; fixed [0,1] -> [0,255]; OFF has no gate'
        for name, pixels in previews.items():
            path_out = directory / f'{name}.png'
            write_png(path_out, pixels)
            files[name] = str(path_out.relative_to(output))
        record['images'].append({'image_id': row['image_id'], 'partition': row['partition'],
                                 'shape': list(raw.shape), 'source_path': str(path), 'source_sha256': expected,
                                 'files': files, 'sha256': {p: digest(output / p) for p in files.values()},
                                 'display': display,
                                 'tensor_stats': {k: {'shape': list(v.shape), 'dtype': str(v.dtype),
                                     'min': float(v.min()), 'max': float(v.max()), 'mean': float(v.mean())}
                                     for k, v in arrays.items()}})
    if digest(manifest_path) != manifest_hash or any(digest(path) != expected for _, path, expected in selected):
        raise ValueError('Development inputs changed during export')
    if checkpoint_info and digest(checkpoint) != checkpoint_info['sha256']:
        raise ValueError('Checkpoint changed during export')
    with (output / 'metadata.json').open('x') as stream:
        json.dump(record, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--image-ids', nargs='+', required=True)
    parser.add_argument('--config', type=Path, help='JSON PConfig; no parameter sweep')
    parser.add_argument('--checkpoint', type=Path)
    parser.add_argument('--allow-technical', action='store_true', help='opt in to technical feature preview only')
    args = parser.parse_args()
    config = None
    if args.config:
        config_path = safe_path(args.config.absolute(), TV3)
        values = json.loads(config_path.read_text())
        if 'tile_grid_size' in values:
            values['tile_grid_size'] = tuple(values['tile_grid_size'])
        config = PConfig(**values)
    record = export_preview(args.data, args.output, image_ids=args.image_ids, config=config,
                            checkpoint=args.checkpoint, allow_technical=args.allow_technical)
    print(json.dumps({'status': record['status'], 'images': len(record['images']),
                      'model_stages_status': record['model_stages_status'],
                      'accuracy_metrics_computed': False}, ensure_ascii=False))


if __name__ == '__main__':
    main()
