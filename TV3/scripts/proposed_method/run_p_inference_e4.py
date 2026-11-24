"""Suy luận phương pháp P đã khóa cho thực nghiệm E4 (TV5) trên ảnh suy giảm tương phản.

Gọi trực tiếp PDetector(best.pt) theo đúng cấu hình khóa 13/11/2026:
- Checkpoint: TV3/results/p02_finetune/20261107T184550+0700/training/best.pt
- SHA256: 972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e
- Config: clip_limit=2.0, tile_grid_size=(8, 8), reduction=8, imgsz=640, CLAHE=ON, CA=ON
- Cutoff vận hành khóa: 0.30 (đầu ra giữ score floor 0.001 để TV4/TV5 tính mAP chuẩn).
"""

import argparse
from dataclasses import asdict
from datetime import datetime
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

TV3 = Path(__file__).resolve().parents[2]
REPO = TV3.parent
sys.path.insert(0, str(REPO))
os.environ.setdefault('YOLO_CONFIG_DIR', str(TV3 / '.cache/ultralytics'))
os.environ.setdefault('MPLCONFIGDIR', str(TV3 / '.cache/matplotlib'))
os.environ.setdefault('YOLO_OFFLINE', 'True')
os.environ.setdefault('YOLO_AUTOINSTALL', 'False')

import cv2
import numpy as np
import torch

from TV3.src.proposed_method.clahe import IMPLEMENTATION
from TV3.src.proposed_method.detector import load_checkpoint
from TV3.src.proposed_method.preprocessing import PConfig

LOCKED_SHA256 = '972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e'
LOCKED_CUTOFF = 0.30
LOCKED_CONFIG = PConfig(
    clip_limit=2.0,
    tile_grid_size=(8, 8),
    reduction=8,
    imgsz=640,
    enable_c_block=True,
    enable_clahe=True,
    enable_ca=True,
)
DEFAULT_CHECKPOINT = TV3 / 'results/p02_finetune/20261107T184550+0700/training/best.pt'
IMAGE_SUFFIXES = {'.jpg', '.jpeg', '.png', '.bmp'}


def _check_not_evaluation(path: Path) -> Path:
    resolved = Path(path).absolute()
    if any(part.casefold() == 'evaluation' for part in resolved.parts):
        raise ValueError(f'Refusing Evaluation path in E4 Development helper: {resolved}')
    if resolved.exists():
        real = resolved.resolve()
        if any(part.casefold() == 'evaluation' for part in real.parts):
            raise ValueError(f'Refusing Evaluation symlink target in E4 Development helper: {real}')
    return resolved


def _file_sha256(path: Path) -> str:
    return sha256(Path(path).read_bytes()).hexdigest()


def _load_locked_detector(checkpoint: Path, *, verify_locked_sha: bool = True, allow_technical: bool = False):
    ckpt = _check_not_evaluation(Path(checkpoint))
    actual_sha = _file_sha256(ckpt)
    if verify_locked_sha and actual_sha != LOCKED_SHA256:
        raise ValueError(f'Locked P checkpoint SHA256 mismatch: expected {LOCKED_SHA256}, got {actual_sha}')
    detector = load_checkpoint(ckpt, allow_technical=allow_technical)
    if verify_locked_sha and detector.config != LOCKED_CONFIG:
        raise ValueError(f'Locked P config mismatch: {detector.config}')
    detector.set_ablation(enable_c_block=True, enable_clahe=True, enable_ca=True)
    return detector, actual_sha


def predict_bgr_batch(
    images_by_id: dict[str, np.ndarray],
    *,
    checkpoint: str | Path = DEFAULT_CHECKPOINT,
    verify_locked_sha: bool = True,
    allow_technical: bool = False,
) -> list[dict]:
    """Run locked P inference on an in-memory dict {image_id: bgr_uint8} for TV5 E4."""
    detector, _ = _load_locked_detector(
        Path(checkpoint),
        verify_locked_sha=verify_locked_sha,
        allow_technical=allow_technical,
    )
    torch.set_num_threads(4)
    predictions = []
    for image_id in sorted(images_by_id):
        bgr = images_by_id[image_id]
        if not isinstance(bgr, np.ndarray) or bgr.dtype != np.uint8 or bgr.ndim != 3 or bgr.shape[2] != 3:
            raise ValueError(f'Expected BGR uint8 (H,W,3) for {image_id}')
        predictions.append({'image_id': image_id, **detector.predict(bgr)})
    return predictions


def run_e4_inference(
    image_dir: str | Path,
    output_json: str | Path,
    *,
    checkpoint: str | Path = DEFAULT_CHECKPOINT,
    allowed_ids: list[str] | None = None,
    verify_locked_sha: bool = True,
    allow_technical: bool = False,
) -> dict:
    """Run locked P on stressed BGR images in image_dir and write TV4-compatible predictions JSON."""
    src_dir = _check_not_evaluation(Path(image_dir))
    out_path = _check_not_evaluation(Path(output_json))
    if not src_dir.is_dir():
        raise FileNotFoundError(f'Image directory not found: {src_dir}')
    detector, actual_sha = _load_locked_detector(
        Path(checkpoint),
        verify_locked_sha=verify_locked_sha,
        allow_technical=allow_technical,
    )
    allow_set = set(allowed_ids) if allowed_ids is not None else None
    image_paths = sorted(
        p for p in src_dir.iterdir()
        if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES and (allow_set is None or p.stem in allow_set)
    )
    if not image_paths:
        raise ValueError(f'No matching images found in {src_dir}')
    torch.set_num_threads(4)
    predictions = []
    for path in image_paths:
        bgr = cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_COLOR)
        if bgr is None:
            raise ValueError(f'Failed to decode BGR image: {path}')
        predictions.append({'image_id': path.stem, **detector.predict(bgr)})
    record = {
        'experiment': 'e4_locked_p_inference',
        'created_at': datetime.now(ZoneInfo('Asia/Ho_Chi_Minh')).isoformat(),
        'checkpoint': str(Path(checkpoint)),
        'checkpoint_sha256': actual_sha,
        'cutoff': LOCKED_CUTOFF,
        'preprocessing_implementation': IMPLEMENTATION,
        'config': json.loads(json.dumps(asdict(detector.config))),
        'inference': {'score_floor': 0.001, 'nms_iou': 0.5, 'max_dets': 100},
        'image_count': len(predictions),
        'predictions': predictions,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return record


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image-dir', type=Path, required=True, help='Folder of stressed BGR images for one alpha level')
    parser.add_argument('--output', type=Path, required=True, help='Output JSON path for predictions')
    parser.add_argument('--checkpoint', type=Path, default=DEFAULT_CHECKPOINT)
    parser.add_argument('--split-val-only', action='store_true', help='Restrict to the 18 published Development val_ids')
    args = parser.parse_args()
    allowed = None
    if args.split_val_only:
        split = json.loads((REPO / 'TV2/reports/tv2_development/split.json').read_text(encoding='utf-8'))
        allowed = split['val_ids']
    record = run_e4_inference(args.image_dir, args.output, checkpoint=args.checkpoint, allowed_ids=allowed)
    print(json.dumps({'image_count': record['image_count'], 'cutoff': record['cutoff'], 'output': str(args.output)}))


if __name__ == '__main__':
    main()
