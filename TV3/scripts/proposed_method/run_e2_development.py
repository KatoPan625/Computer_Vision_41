"""Khảo sát inference-only CLAHE/CA trên Development; giữ nguyên bản P đã khóa."""

import argparse
from dataclasses import asdict, replace
from datetime import datetime
import importlib.metadata
import json
import os
from pathlib import Path
import stat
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

from TV3.scripts.proposed_method.export_p03 import digest
from TV3.src.proposed_method.clahe import IMPLEMENTATION
from TV3.src.proposed_method.detector import CLASSES, load_checkpoint
from TV3.src.proposed_method.preprocessing import PConfig

LOCKED_SHA256 = '972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e'
LOCKED_CUTOFF = 0.30
LOCKED_CONFIG = PConfig(clip_limit=2.0, tile_grid_size=(8, 8), reduction=8, imgsz=640,
                       enable_c_block=True, enable_clahe=True, enable_ca=True)
CHECKPOINT = TV3 / 'results/p02_finetune/20261107T184550+0700/training/best.pt'


def safe_input_path(path, *, must_exist=True):
    """E2 containment: reject aliases before inspecting any of their children.

    Windows junctions have directory mode rather than symlink mode. Reject all
    reparse points as well as symlinks; never resolve/stat their destinations.
    Keep this stricter experiment boundary local to E2.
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
        if (stat.S_ISLNK(metadata.st_mode)
                or getattr(metadata, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
            raise ValueError(f'Unsafe Development source path/alias: {current}')
    return path


def safe_path(path, parent):
    path, parent = safe_input_path(path), safe_input_path(parent)
    if (not path.is_relative_to(parent) or not path.is_file()
            or path.stat().st_nlink != 1):
        raise ValueError(f'Unsafe Development/artifact path: {path}')
    return path


def run_ablation(data, checkpoint, output, *, clip_limit=2.0, enable_ca=True, image_ids=None):
    """One experimental config, raw Development inputs, new output, no metric selection.

    Only this command overrides inference clip_limit on a newly loaded detector.
    The production exporter/checkpoint/API remain unchanged. Predictions retain
    scores down to .001; the locked .30 cutoff is metadata for downstream scoring.
    """
    config = replace(LOCKED_CONFIG, clip_limit=clip_limit, enable_ca=enable_ca)
    # Check every lexical entry point before requiring any input to exist.
    paths = [safe_input_path(p, must_exist=False) for p in (data, checkpoint, output)]
    data, checkpoint, output = paths
    allowed_output = (output.is_relative_to(TV3 / 'results/e2_development')
                      and output != TV3 / 'results/e2_development') or (
                          output.is_relative_to(TV3 / '.cache') and output != TV3 / '.cache')
    if not allowed_output or output.is_relative_to(data) or data.is_relative_to(output):
        raise ValueError('Use a separate new TV3/results/e2_development run directory')
    if output.exists():
        raise FileExistsError(output)
    data = safe_input_path(data)
    if not any(data.is_relative_to(TV3 / folder) for folder in ('derived', '.cache')):
        raise ValueError('Use TV3 derived raw Development only')
    manifest_path = safe_path(data / 'manifest.json', data)
    manifest_hash = digest(manifest_path)
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    if (manifest.get('split') != 'Development' or manifest.get('status') != 'ready_data_only'
            or manifest.get('p_input_stage') != 'raw' or manifest.get('source_inputs_unchanged') is not True
            or manifest.get('classes') != list(CLASSES)):
        raise ValueError('Expected audited raw Development manifest')
    split_path = safe_path(REPO / 'TV2/reports/tv2_development/split.json', REPO / 'TV2')
    published = json.loads(split_path.read_text(encoding='utf-8'))
    split = {k: published[k] for k in ('train_ids', 'val_ids')}
    if manifest.get('split_ids') != split:
        raise ValueError('Manifest differs from the published Development split')
    ids = list(split['val_ids'] if image_ids is None else image_ids)
    if not ids or len(set(ids)) != len(ids):
        raise ValueError('Provide unique Development image IDs')
    rows = {row['image_id']: row for row in manifest['samples']}
    if len(rows) != len(manifest['samples']):
        raise ValueError('Duplicate Development sample IDs')
    selected = []
    for image_id in ids:
        if image_id not in rows or image_id not in split['train_ids'] + split['val_ids']:
            raise ValueError(f'Unknown Development image ID: {image_id}')
        row = rows[image_id]
        partition = 'train' if image_id in split['train_ids'] else 'val'
        relative = Path(row['derived_image'])
        if row['partition'] != partition or relative.parent != Path('images') / partition or relative.stem != image_id:
            raise ValueError('Unsafe Development image path/partition')
        path = safe_path(data / relative, data)
        expected = manifest['derived_sha256'][row['derived_image']]
        if digest(path) != expected:
            raise ValueError(f'Derived raw Development image changed: {image_id}')
        selected.append((image_id, path, expected))
    checkpoint = safe_path(checkpoint, TV3)
    if digest(checkpoint) != LOCKED_SHA256:
        raise ValueError('Locked P checkpoint SHA256 mismatch')
    detector = load_checkpoint(checkpoint)
    if detector.config != LOCKED_CONFIG:
        raise ValueError('Locked P production config mismatch')
    # Local inference instance only: neither checkpoint bytes nor production defaults change.
    detector.model.p_config = config
    detector.set_ablation(enable_c_block=True, enable_clahe=True, enable_ca=enable_ca)
    torch.set_num_threads(4)
    predictions = []
    for image_id, path, expected in selected:
        if digest(path) != expected:
            raise ValueError(f'Development input changed before inference: {image_id}')
        raw = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)
        if raw is None:
            raise ValueError(f'Cannot decode raw Development image: {image_id}')
        predictions.append({'image_id': image_id, **detector.predict(raw)})
    if digest(manifest_path) != manifest_hash or any(digest(p) != h for _, p, h in selected):
        raise ValueError('Development inputs changed during inference')
    if digest(checkpoint) != LOCKED_SHA256:
        raise ValueError('Checkpoint changed during inference')
    record = {
        'experiment': 'inference_only_ablation', 'split': 'Development',
        'created_at': datetime.now(ZoneInfo('Asia/Ho_Chi_Minh')).isoformat(),
        'note': 'Inference-only preprocessing/CA ablation; not a new locked production P or retrained E2 model.',
        'checkpoint': {'path': str(checkpoint), 'sha256': LOCKED_SHA256},
        'production_config': asdict(LOCKED_CONFIG), 'config': asdict(config), 'cutoff': LOCKED_CUTOFF,
        'production_configuration_changed': False, 'checkpoint_modified': False,
        'evaluation_content_read': False, 'parameter_selection_performed': False,
        'accuracy_metrics_computed': False, 'preprocessing_implementation': IMPLEMENTATION,
        'inference': {'score_floor': .001, 'nms_iou': .5, 'max_dets': 100},
        'input_scope': 'Selected derived raw Development images checked against published split and hashes; no full source re-audit.',
        'manifest': {'path': str(manifest_path), 'sha256': manifest_hash},
        'image_sha256': {image_id: expected for image_id, _, expected in selected},
        'source_sha256': {str(p.relative_to(REPO)): digest(p) for p in
                          [Path(__file__), *sorted((TV3 / 'src/proposed_method').glob('*.py'))]},
        'packages': {p: importlib.metadata.version(p) for p in ('torch', 'ultralytics', 'opencv-python', 'numpy')},
        'predictions': predictions,
    }
    # Normalize tuples before returning the same structure that is stored in JSON.
    record = json.loads(json.dumps(record))
    output.mkdir(parents=True, exist_ok=False)
    with (output / 'experiment.json').open('x', encoding='utf-8') as stream:
        json.dump(record, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    return record


def main():
    parser = argparse.ArgumentParser(
        description='Inference-only CLAHE/CA ablation on Development; preserve locked production P.')
    parser.add_argument('--data', type=Path, default=TV3 / 'derived/p02_development_v1')
    parser.add_argument('--checkpoint', type=Path, default=CHECKPOINT)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--clip-limit', type=float, default=2.0)
    parser.add_argument('--ca', choices=('on', 'off'), default='on')
    parser.add_argument('--image-ids', nargs='+', help='Explicit Development IDs; default: all 18 inner-validation IDs')
    args = parser.parse_args()
    record = run_ablation(args.data, args.checkpoint, args.output, clip_limit=args.clip_limit,
                          enable_ca=args.ca == 'on', image_ids=args.image_ids)
    print(json.dumps({'experiment': record['experiment'], 'split': record['split'],
                      'images': len(record['predictions']), 'cutoff': record['cutoff'],
                      'output': str(args.output)}, ensure_ascii=True))


if __name__ == '__main__':
    main()
