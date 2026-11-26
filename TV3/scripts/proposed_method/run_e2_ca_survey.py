"""Khảo sát đầy đủ 3 giá trị tham số E2 cho cả CLAHE (clip 1/2/4) và CA (r=4/8/16) trên Development.

- Không sửa checkpoint khóa best.pt (r=8, SHA256 972fb4ac...) và không đọc Evaluation.
- Trọng số phụ (r=4, r=16) chỉ lưu trong TV3/results/ (gitignored); chỉ xuất CSV/JSON và
  hình trung gian song song vào TV3/deliverables/e2_parameter_survey/.
"""

import argparse
import csv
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
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import torch

from TV4.src.metrics import evaluate_detections
from TV3.scripts.proposed_method.finetune_p import run_training, verify_data
from TV3.scripts.proposed_method.prepare_p_data import allowed_source
from TV3.src.proposed_method.detector import CLASSES, load_checkpoint
from TV3.src.proposed_method.inspection import capture_model_stages, preprocessing_stages
from TV3.src.proposed_method.preprocessing import PConfig

CLIP_VALUES = (1.0, 2.0, 4.0)
REDUCTION_VALUES = (4, 8, 16)
LOCKED_CUTOFF = 0.30
LOCKED_SHA256 = '972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e'
DEFAULT_LOCKED_CHECKPOINT = TV3 / 'results/p02_finetune/20261107T184550+0700/training/best.pt'
DEFAULT_PRETRAINED = TV3 / 'weights/pretrained/yolov8s-v8.4.0.pt'
DEFAULT_DATA = TV3 / 'derived/p02_development_local'
DEFAULT_WORK_DIR = TV3 / 'results/e2_ca_survey'
DEFAULT_DELIVERABLE_DIR = TV3 / 'deliverables/e2_parameter_survey'
REPRESENTATIVE_IDS = ('Japan_000070', 'Japan_000091', 'Japan_001180')


def _digest(path: Path) -> str:
    return sha256(Path(path).read_bytes()).hexdigest()


def score_predictions(samples, predictions, *, cutoff: float = LOCKED_CUTOFF) -> dict:
    """Evaluate predictions using TV4's official shared COCO pycocotools evaluator."""
    return evaluate_detections(samples, predictions, confidence_threshold=cutoff, iou_threshold=0.5, max_dets=100)


def _draw_boxes_rgb(image_bgr: np.ndarray, prediction: dict, *, cutoff: float, gt_boxes=None) -> np.ndarray:
    canvas = image_bgr.copy()
    if gt_boxes:
        for box in gt_boxes:
            x1, y1, x2, y2 = [int(round(v)) for v in box]
            cv2.rectangle(canvas, (x1, y1), (x2, y2), (40, 200, 40), 2)
    for box, cls_id, score in zip(prediction['boxes'], prediction['class_ids'], prediction['scores']):
        if float(score) < cutoff:
            continue
        x1, y1, x2, y2 = [int(round(v)) for v in box]
        cv2.rectangle(canvas, (x1, y1), (x2, y2), (30, 30, 230), 2)
        label = f'{CLASSES[int(cls_id)]} {float(score):.2f}'
        cv2.putText(canvas, label, (x1, max(14, y1 - 4)), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (30, 30, 230), 1, cv2.LINE_AA)
    return cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB)


def compose_clahe_sweep_figure(
    image_bgr: np.ndarray,
    predictions_by_clip: dict[float, dict],
    output_path: str | Path,
    *,
    image_id: str,
    cutoff: float = LOCKED_CUTOFF,
    gt_boxes=None,
) -> Path:
    """Create side-by-side figure for CLAHE clip_limit ∈ {1.0, 2.0, 4.0} across pipeline stages."""
    stages = {c: preprocessing_stages(image_bgr, PConfig(clip_limit=c)) for c in CLIP_VALUES}
    fig, axes = plt.subplots(3, 4, figsize=(13.5, 9.8), dpi=150)
    fig.suptitle(
        f'Khảo sát E2 — CLAHE clip_limit (1.0 / 2.0 / 4.0) qua từng bước pipeline ({image_id}, cutoff={cutoff:.2f})',
        fontsize=12,
        fontweight='bold',
    )
    col_titles = ['Ảnh gốc / Kênh L gốc', 'clip_limit = 1.0', 'clip_limit = 2.0 (khóa)', 'clip_limit = 4.0']
    for j, title in enumerate(col_titles):
        axes[0, j].set_title(title, fontsize=10, fontweight='bold')

    raw_rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
    l_before = stages[2.0]['l_before']

    # Row 0: L channel (before vs after CLAHE)
    axes[0, 0].imshow(l_before, cmap='gray', vmin=0, vmax=255)
    axes[0, 0].set_ylabel('Kênh L (LAB)', fontsize=10, fontweight='bold')
    for idx, c in enumerate(CLIP_VALUES, start=1):
        axes[0, idx].imshow(stages[c]['l_after'], cmap='gray', vmin=0, vmax=255)

    # Row 1: Reconstructed BGR after CLAHE
    axes[1, 0].imshow(raw_rgb)
    axes[1, 0].set_ylabel('Ảnh BGR sau CLAHE', fontsize=10, fontweight='bold')
    for idx, c in enumerate(CLIP_VALUES, start=1):
        axes[1, idx].imshow(cv2.cvtColor(stages[c]['output_bgr'], cv2.COLOR_BGR2RGB))

    # Row 2: Final detections (GT green, Pred red)
    axes[2, 0].imshow(_draw_boxes_rgb(image_bgr, {'boxes': [], 'class_ids': [], 'scores': []}, cutoff=cutoff, gt_boxes=gt_boxes))
    axes[2, 0].set_ylabel('Đầu ra phát hiện\n(Xanh: GT, Đỏ: Pred)', fontsize=9, fontweight='bold')
    for idx, c in enumerate(CLIP_VALUES, start=1):
        axes[2, idx].imshow(_draw_boxes_rgb(image_bgr, predictions_by_clip[c], cutoff=cutoff, gt_boxes=gt_boxes))

    for ax in axes.flat:
        ax.set_xticks([])
        ax.set_yticks([])
    plt.tight_layout(rect=(0, 0, 1, 0.95))
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def compose_ca_reduction_figure(
    image_bgr: np.ndarray,
    stages_by_r: dict[int, dict[str, np.ndarray]],
    predictions_by_r: dict[int, dict],
    output_path: str | Path,
    *,
    image_id: str,
    cutoff: float = LOCKED_CUTOFF,
    gt_boxes=None,
) -> Path:
    """Create side-by-side figure for CA reduction r ∈ {4, 8, 16} across P3/gate/output stages."""
    fig, axes = plt.subplots(4, 3, figsize=(11.0, 13.0), dpi=150)
    fig.suptitle(
        f'Khảo sát E2 — Coordinate Attention reduction r ∈ {{4, 8, 16}} ({image_id}, clip=2.0, cutoff={cutoff:.2f})',
        fontsize=12,
        fontweight='bold',
    )
    titles = {
        4: 'r = 4 (bottleneck m = 32)',
        8: 'r = 8 (bottleneck m = 16, khóa)',
        16: 'r = 16 (bottleneck m = 8)',
    }
    p3_maps = {}
    vmax = 1e-12
    for r in REDUCTION_VALUES:
        before = np.abs(stages_by_r[r]['p3_before_ca'][0]).mean(axis=0)
        after = np.abs(stages_by_r[r]['p3_after_ca'][0]).mean(axis=0)
        p3_maps[r] = (before, after)
        vmax = max(vmax, float(before.max()), float(after.max()))

    row_labels = [
        'P3 trước CA\nmean(|X|)',
        'Bản đồ cổng chú ý\nmean(a^h × a^w)',
        'P3 sau CA\nmean(|Y|)',
        'Đầu ra phát hiện\n(Xanh: GT, Đỏ: Pred)',
    ]
    for col, r in enumerate(REDUCTION_VALUES):
        axes[0, col].set_title(titles[r], fontsize=10, fontweight='bold')
        before, after = p3_maps[r]
        gh = stages_by_r[r]['gate_h'][0].mean(axis=0)  # (H, 1)
        gw = stages_by_r[r]['gate_w'][0].mean(axis=0)  # (1, W)
        gate_2d = gh * gw  # (H, W) in [0, 1]

        axes[0, col].imshow(before, cmap='inferno', vmin=0.0, vmax=vmax)
        axes[1, col].imshow(gate_2d, cmap='viridis', vmin=0.0, vmax=1.0)
        axes[2, col].imshow(after, cmap='inferno', vmin=0.0, vmax=vmax)
        axes[3, col].imshow(_draw_boxes_rgb(image_bgr, predictions_by_r[r], cutoff=cutoff, gt_boxes=gt_boxes))

    for row, label in enumerate(row_labels):
        axes[row, 0].set_ylabel(label, fontsize=9, fontweight='bold')
    for ax in axes.flat:
        ax.set_xticks([])
        ax.set_yticks([])
    plt.tight_layout(rect=(0, 0, 1, 0.96))
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def _evaluate_checkpoint_on_val(checkpoint_path: Path, val_samples, *, dev_root: Path) -> tuple[list[dict], dict]:
    detector = load_checkpoint(checkpoint_path)
    detector.set_ablation(enable_c_block=True, enable_clahe=True, enable_ca=True)
    torch.set_num_threads(4)
    predictions = []
    for sample in val_samples:
        img_path = allowed_source(sample.image_path, dev_root)
        bgr = cv2.imdecode(np.fromfile(img_path, dtype=np.uint8), cv2.IMREAD_COLOR)
        if bgr is None:
            raise ValueError(f'Cannot decode {img_path}')
        predictions.append({'image_id': sample.image_id, **detector.predict(bgr)})
    metrics = score_predictions(val_samples, predictions, cutoff=LOCKED_CUTOFF)
    return predictions, metrics


def run_ca_reduction_survey(
    data_dir: Path = DEFAULT_DATA,
    pretrained: Path = DEFAULT_PRETRAINED,
    work_dir: Path = DEFAULT_WORK_DIR,
    deliverable_dir: Path = DEFAULT_DELIVERABLE_DIR,
    *,
    epochs: int = 20,
    imgsz: int = 640,
    batch: int = 4,
    seed: int = 42,
    locked_r8_checkpoint: Path = DEFAULT_LOCKED_CHECKPOINT,
) -> dict:
    """Train r=4 and r=16 (reusing locked r=8), score all 3 via TV4Evaluator, and export E2 artifacts."""
    if _digest(locked_r8_checkpoint) != LOCKED_SHA256:
        raise ValueError('Locked r=8 checkpoint SHA256 mismatch')
    manifest, all_samples = verify_data(data_dir)
    val_ids = set(manifest['split_ids']['val_ids'])
    val_samples = [s for s in all_samples if s.image_id in val_ids]
    dev_root = TV3 / 'Du_lieu_thu_nghiem/Chia_tap_du_lieu/Development'

    work_dir.mkdir(parents=True, exist_ok=True)
    deliverable_dir.mkdir(parents=True, exist_ok=True)
    checkpoints: dict[int, Path] = {8: locked_r8_checkpoint}
    train_summaries: dict[int, dict] = {
        8: {
            'source': 'locked_production_p02_20261107',
            'checkpoint_sha256': LOCKED_SHA256,
            'bottleneck_channels': 16,
        }
    }

    for r in (4, 16):
        run_out = work_dir / f'train_r{r}'
        best_pt = run_out / 'best.pt'
        if not best_pt.is_file():
            cfg = PConfig(clip_limit=2.0, tile_grid_size=(8, 8), reduction=r, imgsz=imgsz)
            result = run_training(
                data_dir,
                pretrained,
                run_out,
                epochs=epochs,
                imgsz=imgsz,
                batch=batch,
                seed=seed,
                p_config=cfg,
            )
            train_summaries[r] = {
                'source': str(run_out.relative_to(REPO)),
                'best_epoch': result['best_epoch'],
                'checkpoint_sha256': result['best_sha256'],
                'bottleneck_channels': max(8, 128 // r),
            }
        else:
            res_json = json.loads((run_out / 'training_result.json').read_text(encoding='utf-8'))
            train_summaries[r] = {
                'source': str(run_out.relative_to(REPO)),
                'best_epoch': res_json['best_epoch'],
                'checkpoint_sha256': res_json['best_sha256'],
                'bottleneck_channels': max(8, 128 // r),
            }
        checkpoints[r] = best_pt

    preds_by_r: dict[int, list[dict]] = {}
    metrics_by_r: dict[int, dict] = {}
    summary_rows = []
    stratum_rows = []
    class_rows = []

    for r in REDUCTION_VALUES:
        preds, metrics = _evaluate_checkpoint_on_val(checkpoints[r], val_samples, dev_root=dev_root)
        preds_by_r[r] = preds
        metrics_by_r[r] = metrics
        ov = metrics['overall']
        summary_rows.append({
            'reduction': r,
            'bottleneck_m': max(8, 128 // r),
            'clip_limit': 2.0,
            'cutoff': LOCKED_CUTOFF,
            'map50': round(float(ov['map50']), 6),
            'map50_95': round(float(ov['map50_95']), 6),
            'precision': round(float(ov['precision']), 6),
            'recall': round(float(ov['recall']), 6),
            'f1': round(float(ov['f1']), 6),
            'tp': int(ov['tp']),
            'fp': int(ov['fp']),
            'fn': int(ov['fn']),
            'fp_negative': int(ov.get('fp_negative', 0)),
            'checkpoint_sha256': train_summaries[r]['checkpoint_sha256'],
        })
        for row in metrics['by_stratum']:
            stratum_rows.append({'reduction': r, **row})
        for row in metrics['by_class']:
            if row.get('stratum') == 'ALL':
                class_rows.append({'reduction': r, **row})

    # Write CSV summaries
    for fname, rows in (
        ('ca_reduction_summary.csv', summary_rows),
        ('ca_reduction_by_stratum.csv', stratum_rows),
        ('ca_reduction_by_class.csv', class_rows),
    ):
        if rows:
            with (deliverable_dir / fname).open('w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
                writer.writeheader()
                writer.writerows(rows)

    # Load TV3's existing 3-value CLAHE predictions (clip 1.0, 2.0, 4.0 with CA ON)
    e2_dir = TV3 / 'deliverables/e2_development_20261114'
    clahe_preds_all = {
        1.0: {p['image_id']: p for p in json.loads((e2_dir / 'clip1_ca_on.json').read_text(encoding='utf-8'))['predictions']},
        2.0: {p['image_id']: p for p in json.loads((e2_dir / 'clip2_ca_on.json').read_text(encoding='utf-8'))['predictions']},
        4.0: {p['image_id']: p for p in json.loads((e2_dir / 'clip4_ca_on.json').read_text(encoding='utf-8'))['predictions']},
    }
    ca_preds_map = {r: {p['image_id']: p for p in preds_by_r[r]} for r in REDUCTION_VALUES}
    detectors = {r: load_checkpoint(checkpoints[r]) for r in REDUCTION_VALUES}

    figures_dir = deliverable_dir / 'figures'
    figures_dir.mkdir(parents=True, exist_ok=True)
    generated_figures = []
    sample_by_id = {s.image_id: s for s in val_samples}

    for image_id in REPRESENTATIVE_IDS:
        sample = sample_by_id[image_id]
        img_path = allowed_source(sample.image_path, dev_root)
        bgr = cv2.imdecode(np.fromfile(img_path, dtype=np.uint8), cv2.IMREAD_COLOR)
        clahe_fig = compose_clahe_sweep_figure(
            bgr,
            {c: clahe_preds_all[c][image_id] for c in CLIP_VALUES},
            figures_dir / f'{image_id}_clahe_3levels_pipeline.png',
            image_id=image_id,
            cutoff=LOCKED_CUTOFF,
            gt_boxes=sample.boxes,
        )
        stages_by_r = {r: capture_model_stages(detectors[r], bgr) for r in REDUCTION_VALUES}
        ca_fig = compose_ca_reduction_figure(
            bgr,
            stages_by_r,
            {r: ca_preds_map[r][image_id] for r in REDUCTION_VALUES},
            figures_dir / f'{image_id}_ca_r4_r8_r16_pipeline.png',
            image_id=image_id,
            cutoff=LOCKED_CUTOFF,
            gt_boxes=sample.boxes,
        )
        generated_figures.extend([str(clahe_fig.relative_to(REPO)), str(ca_fig.relative_to(REPO))])

    # Summary bar chart comparing r=4, 8, 16 on Development inner-val
    fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=150)
    xs = np.arange(len(REDUCTION_VALUES))
    width = 0.25
    map50_vals = [row['map50'] for row in summary_rows]
    f1_vals = [row['f1'] for row in summary_rows]
    prec_vals = [row['precision'] for row in summary_rows]
    ax.bar(xs - width, map50_vals, width, label='mAP@0.5', color='#15384D')
    ax.bar(xs, f1_vals, width, label='F1 (cutoff 0.30)', color='#007E87')
    ax.bar(xs + width, prec_vals, width, label='Precision (cutoff 0.30)', color='#7F969F')
    ax.set_xticks(xs)
    ax.set_xticklabels([f'r = {r}\n(m = {max(8, 128 // r)})' for r in REDUCTION_VALUES])
    ax.set_ylim(0, max(max(map50_vals + f1_vals + prec_vals) * 1.25, 0.35))
    ax.set_ylabel('Giá trị chỉ số')
    ax.set_title('Khảo sát E2 — Ảnh hưởng của CA reduction r ∈ {4, 8, 16} (18 ảnh Dev val)')
    ax.legend()
    ax.grid(axis='y', linestyle='--', alpha=0.35)
    for bars in ax.containers:
        ax.bar_label(bars, fmt='%.3f', fontsize=8, padding=2)
    plt.tight_layout()
    chart_path = figures_dir / 'ca_reduction_metrics_comparison.png'
    fig.savefig(chart_path, dpi=150)
    plt.close(fig)
    generated_figures.append(str(chart_path.relative_to(REPO)))

    report = {
        'experiment': 'e2_ca_reduction_3value_survey',
        'created_at': datetime.now(ZoneInfo('Asia/Ho_Chi_Minh')).isoformat(),
        'split': 'Development inner-validation (18 images, 16 GT, seed=42)',
        'note': (
            'Supplementary 3-value CA reduction sensitivity survey (r=4, 8, 16) on 18 Development inner-val images. '
            'Limitation: r=8 reuses the locked production checkpoint best.pt (trained 07/11/2026 with OpenCV CLAHE per P_LOCK.md), '
            'whereas r=4 and r=16 were trained in run_e2_ca_survey.py with the current NumPy CLAHE pipeline and environment. '
            'Differences across r=4/8/16 may therefore reflect both reduction r and CLAHE/runtime differences; '
            'interpret as sensitivity analysis only, not proof that r=8 is optimal.'
        ),
        'cutoff': LOCKED_CUTOFF,
        'clip_limit': 2.0,
        'train_summaries': train_summaries,
        'summary_rows': summary_rows,
        'figures': generated_figures,
        'predictions_by_r': {str(r): preds_by_r[r] for r in REDUCTION_VALUES},
    }
    (deliverable_dir / 'ca_reduction_survey.json').write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8',
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=DEFAULT_DATA)
    parser.add_argument('--pretrained', type=Path, default=DEFAULT_PRETRAINED)
    parser.add_argument('--work-dir', type=Path, default=DEFAULT_WORK_DIR)
    parser.add_argument('--deliverable-dir', type=Path, default=DEFAULT_DELIVERABLE_DIR)
    parser.add_argument('--epochs', type=int, default=20)
    parser.add_argument('--imgsz', type=int, default=640)
    parser.add_argument('--batch', type=int, default=4)
    parser.add_argument('--seed', type=int, default=42)
    args = parser.parse_args()
    report = run_ca_reduction_survey(
        data_dir=args.data,
        pretrained=args.pretrained,
        work_dir=args.work_dir,
        deliverable_dir=args.deliverable_dir,
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        seed=args.seed,
    )
    print(json.dumps({'summary_rows': report['summary_rows'], 'figures': report['figures']}, ensure_ascii=True, indent=2))


if __name__ == '__main__':
    main()
