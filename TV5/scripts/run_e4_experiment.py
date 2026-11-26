"""
TV5 — Thực thi Thí nghiệm E4: Khảo sát Điểm Gãy Suy Giảm Tương Phản (Stress Breakdown Analysis)
Môn học: Xử lý ảnh và Thị giác máy tính (121036) — Nhóm 41
Người thực hiện: TV5 (Trần Gia Huy)

Quy trình chuẩn (tuân thủ R02 & review R03):
1. Đọc đúng 18 ID inner-validation tập Development từ TV2/reports/tv2_development/split.json
   (cấm tuyệt đối truy cập Evaluation).
2. Sinh ảnh nén tương phản theo 6 mức alpha in {1.0, 0.75, 0.5, 0.25, 0.125, 0.0}
   trên kênh L (CIE LAB) bằng TV5/scripts/stress_contrast.py.
3. Chạy suy luận thật (hoặc chấm lại predictions thật đã lưu kèm provenance) cho:
   - Tuyến A: YOLOv8-n ảnh thô (checkpoint TV2, cutoff cố định 0.15)
   - Tuyến B: YOLOv8-n + CLAHE (checkpoint TV2, cutoff cố định 0.05)
   - Phương pháp P: YOLOv8-s + CLAHE + Coordinate Attention (checkpoint khóa TV3, cutoff cố định 0.30)
4. Chấm toàn bộ predictions bằng TV4.src.metrics.evaluate_detections (không dùng cutoff 'auto').
5. Xác định điểm gãy alpha* từ chuỗi mAP@0.5 thực đo theo tiêu chí R02 và xuất CSV/PNG/manifest
   vào thư mục kết quả ngoài Git (mặc định: results/e4).
"""

from __future__ import annotations

import argparse
import csv
from datetime import datetime
from hashlib import sha256
import importlib.metadata
import importlib.util
import json
import os
from pathlib import Path
import sys
from typing import Any, Callable, Sequence
from zoneinfo import ZoneInfo

import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
TV2_ROOT = REPO_ROOT / "TV2"
for _path in (REPO_ROOT, TV2_ROOT):
    _path_str = str(_path)
    if _path_str not in sys.path:
        sys.path.insert(0, _path_str)

from TV4.src.metrics import evaluate_detections
from TV4.src.runner import load_dataset_samples
from TV5.scripts.stress_contrast import apply_contrast_stress

ALPHAS: list[float] = [1.0, 0.75, 0.5, 0.25, 0.125, 0.0]

FIXED_CUTOFFS: dict[str, float] = {
    "A": 0.15,
    "B": 0.05,
    "P": 0.30,
}

MODEL_META: dict[str, dict[str, str]] = {
    "A": {
        "model_id": "A",
        "name": "Tuyến A (YOLOv8-n ảnh thô)",
        "color": "#D9534F",
        "marker": "o",
    },
    "B": {
        "model_id": "B",
        "name": "Tuyến B (YOLOv8-n + CLAHE)",
        "color": "#F0AD4E",
        "marker": "s",
    },
    "P": {
        "model_id": "P",
        "name": "Phương pháp P (YOLOv8-s + CLAHE + CA)",
        "color": "#003366",
        "marker": "^",
    },
}

DEFAULT_SPLIT_JSON = REPO_ROOT / "TV2/reports/tv2_development/split.json"
DEFAULT_P_CHECKPOINT = REPO_ROOT / "TV3/results/p02_finetune/20261107T184550+0700/training/best.pt"
DEFAULT_A_CHECKPOINT = REPO_ROOT / "results/detector_training/A_run01/best_common_map50.pt"
DEFAULT_B_CHECKPOINT = REPO_ROOT / "results/detector_training/B_run01/best_common_map50.pt"


def check_not_evaluation(path: str | Path) -> Path:
    """Từ chối mọi đường dẫn hoặc symlink trỏ vào tập Evaluation."""
    candidate = Path(path)
    resolved = candidate.absolute()
    if any(part.casefold() == "evaluation" for part in resolved.parts):
        raise ValueError(f"Cấm truy cập đường dẫn Evaluation trong E4: {resolved}")
    if resolved.exists():
        real = resolved.resolve()
        if any(part.casefold() == "evaluation" for part in real.parts):
            raise ValueError(f"Cấm symlink trỏ vào Evaluation trong E4: {real}")
    return resolved


def file_sha256(path: str | Path) -> str:
    """Tính SHA256 của tệp theo từng khối 1 MiB."""
    digest = sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _get_field(obj: Any, name: str, default: Any = None) -> Any:
    if hasattr(obj, name):
        return getattr(obj, name)
    if isinstance(obj, dict):
        return obj.get(name, default)
    return default


def load_validation_ids(split_json: Path = DEFAULT_SPLIT_JSON) -> list[str]:
    """Đọc đúng 18 ID inner-validation từ split.json của TV2."""
    split_path = check_not_evaluation(split_json)
    if not split_path.is_file():
        raise FileNotFoundError(f"Không tìm thấy file split: {split_path}")
    payload = json.loads(split_path.read_text(encoding="utf-8"))
    val_ids = payload.get("val_ids")
    if not isinstance(val_ids, list) or len(val_ids) != 18 or len(set(val_ids)) != 18:
        raise ValueError(f"split.json phải chứa đúng 18 val_ids duy nhất, nhận được: {len(val_ids) if isinstance(val_ids, list) else type(val_ids)}")
    return list(val_ids)


def load_inner_validation_samples(
    data_root: str | Path,
    split_json: str | Path = DEFAULT_SPLIT_JSON,
) -> list[Any]:
    """Nạp 18 mẫu Development inner-validation từ data_root và split.json."""
    root = check_not_evaluation(data_root)
    if not root.is_dir():
        raise FileNotFoundError(f"Không tìm thấy thư mục dữ liệu: {root}")
    val_ids = load_validation_ids(Path(split_json))
    all_samples = load_dataset_samples(root, split="Development")
    by_id = {_get_field(s, "image_id"): s for s in all_samples}
    missing = [img_id for img_id in val_ids if img_id not in by_id]
    if missing:
        raise FileNotFoundError(f"Thiếu {len(missing)} ảnh/XML inner-validation trong Development: {missing}")
    return [by_id[img_id] for img_id in val_ids]


def read_bgr_image(image_path: str | Path) -> np.ndarray:
    """Đọc ảnh BGR uint8 an toàn với đường dẫn Unicode trên Windows."""
    path = check_not_evaluation(image_path)
    raw = np.fromfile(str(path), dtype=np.uint8)
    bgr = cv2.imdecode(raw, cv2.IMREAD_COLOR)
    if bgr is None:
        raise RuntimeError(f"Không thể giải mã ảnh BGR: {path}")
    return bgr


def find_breakdown_alpha(
    alphas: Sequence[float],
    map50_values: Sequence[float | None],
    drop_ratio: float = 0.5,
) -> float | None:
    """
    Xác định điểm gãy vận hành alpha* theo tiêu chí R02 (Mục 4.1):
    Là giá trị alpha < 1.0 lớn nhất thỏa mãn đồng thời:
    1) M(alpha*) < drop_ratio * M(1.0)
    2) Mức kế tiếp thấp hơn (nếu có) cũng < drop_ratio * M(1.0).

    Trả về None nếu M(1.0) <= 0 hoặc không quan sát thấy điểm gãy.
    """
    if len(alphas) != len(map50_values) or len(alphas) < 2:
        raise ValueError("alphas và map50_values phải cùng độ dài >= 2")

    pairs = sorted(zip(alphas, map50_values), key=lambda item: item[0], reverse=True)
    base_val = pairs[0][1]
    if base_val is None or base_val <= 0.0:
        return None

    threshold = drop_ratio * float(base_val)
    for idx in range(1, len(pairs)):
        alpha, val = pairs[idx]
        if val is None:
            continue
        if float(val) < threshold:
            if idx == len(pairs) - 1:
                return float(alpha)
            next_val = pairs[idx + 1][1]
            if next_val is not None and float(next_val) < threshold:
                return float(alpha)
    return None


def _run_yolo_batch(
    images_by_id: dict[str, np.ndarray],
    checkpoint: Path,
    preprocess: str,
) -> list[dict[str, Any]]:
    from TV2.src.yolo_baseline import load_yolo, predict_yolo

    ckpt = check_not_evaluation(checkpoint)
    model = load_yolo(ckpt)
    predictions = []
    for image_id in sorted(images_by_id):
        pred = predict_yolo(model, images_by_id[image_id], imgsz=640, preprocess=preprocess)
        predictions.append({"image_id": image_id, **pred})
    return predictions


def _run_p_batch(
    images_by_id: dict[str, np.ndarray],
    checkpoint: Path,
) -> list[dict[str, Any]]:
    from TV3.scripts.proposed_method.run_p_inference_e4 import predict_bgr_batch

    return predict_bgr_batch(
        images_by_id,
        checkpoint=check_not_evaluation(checkpoint),
        verify_locked_sha=True,
    )


def _alpha_tag(alpha: float) -> str:
    return f"{alpha:.3f}".replace(".", "_")


def _load_predictions_json(path: Path) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, dict) and "predictions" in payload:
        return list(payload["predictions"])
    if isinstance(payload, list):
        return payload
    raise ValueError(f"Định dạng predictions JSON không hợp lệ: {path}")


def evaluate_e4_predictions(
    samples: Sequence[Any],
    predictions_by_model_alpha: dict[str, dict[float, list[dict[str, Any]]]],
    *,
    alphas: Sequence[float] = ALPHAS,
    cutoffs: dict[str, float] = FIXED_CUTOFFS,
    iou_threshold: float = 0.5,
    max_dets: int = 100,
) -> dict[str, Any]:
    """
    Chấm điểm predictions thật của từng (model_id, alpha) qua TV4Evaluator
    với cutoff cố định (không dùng 'auto') và tính điểm gãy alpha*.
    """
    model_results: dict[str, dict[str, Any]] = {}
    stratum_rows: list[dict[str, Any]] = []

    for model_id, alpha_map in predictions_by_model_alpha.items():
        if model_id not in cutoffs:
            raise ValueError(f"Thiếu cutoff cố định cho mô hình: {model_id}")
        cutoff = float(cutoffs[model_id])
        meta = MODEL_META.get(
            model_id,
            {"model_id": model_id, "name": model_id, "color": "#333333", "marker": "o"},
        )

        per_alpha: list[dict[str, Any]] = []
        map50_series: list[float | None] = []

        for alpha in alphas:
            if alpha not in alpha_map:
                raise KeyError(f"Thiếu predictions cho model {model_id} tại alpha={alpha}")
            preds = alpha_map[alpha]
            eval_res = evaluate_detections(
                samples=samples,
                predictions=preds,
                confidence_threshold=cutoff,
                iou_threshold=iou_threshold,
                max_dets=max_dets,
            )
            overall = eval_res["overall"]
            map50 = overall["map50"]
            map50_series.append(map50)
            per_alpha.append({
                "alpha": float(alpha),
                "cutoff": cutoff,
                "overall": overall,
                "by_stratum": eval_res["by_stratum"],
            })

            for s_row in eval_res["by_stratum"]:
                stratum_rows.append({
                    "stratum": s_row["stratum"],
                    "alpha": float(alpha),
                    "model_id": model_id,
                    "cutoff": cutoff,
                    "images": s_row["images"],
                    "gt_count": s_row["gt_count"],
                    "pred_count": s_row["pred_count"],
                    "tp": s_row["tp"],
                    "fp": s_row["fp"],
                    "fn": s_row["fn"],
                    "precision": s_row["precision"],
                    "recall": s_row["recall"],
                    "f1": s_row["f1"],
                    "map50": s_row["map50"],
                    "map50_95": s_row["map50_95"],
                })

        breakdown_alpha = find_breakdown_alpha(list(alphas), map50_series)
        model_results[model_id] = {
            **meta,
            "cutoff": cutoff,
            "alphas": [float(a) for a in alphas],
            "mAP50": map50_series,
            "per_alpha": per_alpha,
            "breakdown_alpha": breakdown_alpha,
        }

    return {
        "alphas": [float(a) for a in alphas],
        "models": model_results,
        "stratum_rows": stratum_rows,
    }


def export_summary_csv(evaluated: dict[str, Any], output_path: Path) -> None:
    """Xuất bảng tổng hợp số liệu E4 dạng CSV từ kết quả TV4 thật."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "alpha",
            "model_id",
            "model_name",
            "cutoff",
            "mAP50",
            "mAP50_95",
            "precision",
            "recall",
            "f1",
            "tp",
            "fp",
            "fn",
            "ratio_to_base",
            "is_broken",
            "breakdown_alpha",
        ])
        for model_id, info in evaluated["models"].items():
            base_map = info["mAP50"][0]
            bd_alpha = info["breakdown_alpha"]
            for entry in info["per_alpha"]:
                alpha = entry["alpha"]
                ov = entry["overall"]
                m50 = ov["map50"]
                m50_95 = ov["map50_95"]
                ratio = (float(m50) / float(base_map)) if (m50 is not None and base_map is not None and base_map > 0) else None
                is_broken = bool(bd_alpha is not None and alpha <= bd_alpha)
                writer.writerow([
                    alpha,
                    model_id,
                    info["name"],
                    f"{entry['cutoff']:.2f}",
                    f"{m50:.4f}" if m50 is not None else "N/A",
                    f"{m50_95:.4f}" if m50_95 is not None else "N/A",
                    f"{ov['precision']:.4f}",
                    f"{ov['recall']:.4f}",
                    f"{ov['f1']:.4f}",
                    ov["tp"],
                    ov["fp"],
                    ov["fn"],
                    f"{ratio:.4f}" if ratio is not None else "N/A",
                    is_broken,
                    bd_alpha if bd_alpha is not None else "None",
                ])


def export_by_stratum_csv(evaluated: dict[str, Any], output_path: Path) -> None:
    """Xuất số liệu thực đo theo từng tầng tương phản từ TV4Evaluator."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    rows = evaluated["stratum_rows"]
    fieldnames = [
        "stratum",
        "alpha",
        "model_id",
        "cutoff",
        "images",
        "gt_count",
        "pred_count",
        "tp",
        "fp",
        "fn",
        "precision",
        "recall",
        "f1",
        "map50",
        "map50_95",
    ]
    with output_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            formatted = dict(row)
            for key in ("precision", "recall", "f1", "map50", "map50_95"):
                val = formatted[key]
                formatted[key] = f"{val:.4f}" if val is not None else "N/A"
            formatted["cutoff"] = f"{formatted['cutoff']:.2f}"
            writer.writerow(formatted)


def plot_breakdown_curves(evaluated: dict[str, Any], output_path: Path) -> None:
    """Vẽ biểu đồ suy giảm mAP@0.5 theo alpha, ngưỡng 50% cho từng tuyến và đánh dấu alpha*."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    alphas = evaluated["alphas"]
    fig, ax = plt.subplots(figsize=(9.2, 5.8), dpi=300)

    annotation_offsets = {
        "A": (-58, 14),
        "B": (10, 12),
        "P": (12, -16),
    }

    max_y = 0.05
    for model_id, info in evaluated["models"].items():
        y_vals = [float(v) if v is not None else 0.0 for v in info["mAP50"]]
        if y_vals:
            max_y = max(max_y, max(y_vals))
        ax.plot(
            alphas,
            y_vals,
            label=f"{info['name']} (cutoff={info['cutoff']:.2f})",
            color=info["color"],
            marker=info["marker"],
            linewidth=2.2,
            markersize=7,
        )

        base_val = info["mAP50"][0] if info["mAP50"] else None
        if base_val is not None and float(base_val) > 0:
            half_val = 0.5 * float(base_val)
            ax.axhline(
                y=half_val,
                color=info["color"],
                linestyle="--",
                linewidth=1.1,
                alpha=0.55,
                label=f"Ngưỡng 50% {model_id} ({half_val:.4f})",
            )

        bd_alpha = info["breakdown_alpha"]
        if bd_alpha is not None and bd_alpha in alphas:
            bd_idx = alphas.index(bd_alpha)
            bd_val = y_vals[bd_idx]
            ax.scatter([bd_alpha], [bd_val], color=info["color"], s=130, zorder=5, edgecolor="black", linewidth=1.5)
            offset = annotation_offsets.get(model_id, (8, 10))
            ax.annotate(
                f"{model_id}: $\\alpha^*={bd_alpha}$",
                (bd_alpha, bd_val),
                textcoords="offset points",
                xytext=offset,
                fontsize=9,
                fontweight="bold",
                color=info["color"],
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=info["color"], alpha=0.85, lw=0.8),
                arrowprops=dict(arrowstyle="->", color=info["color"], lw=1.1),
            )

    ax.set_title("Đường Cong Suy Giảm mAP@0.5 Theo Hệ Số Tương Phản $\\alpha$ (E4)", fontsize=12, fontweight="bold", pad=12)
    ax.set_xlabel("Hệ số nén tương phản $\\alpha$ (Kênh L — CIE LAB)", fontsize=10.5, fontweight="bold")
    ax.set_ylabel("mAP@0.5 (TV4Evaluator)", fontsize=10.5, fontweight="bold")
    ax.set_xlim(-0.05, 1.05)
    ax.set_ylim(-0.015, max(0.12, max_y * 1.35))
    ax.grid(True, linestyle=":", alpha=0.6)
    ax.legend(loc="upper left", ncol=2, frameon=True, facecolor="white", framealpha=0.92, fontsize=8.3)

    plt.tight_layout()
    plt.savefig(str(output_path), dpi=300)
    plt.close(fig)


def replot_from_summary_csv(summary_csv: Path, output_png: Path) -> None:
    """Vẽ lại biểu đồ điểm gãy trực tiếp từ e4_breakdown_summary.csv đã đo."""
    if not summary_csv.is_file():
        raise FileNotFoundError(f"Không tìm thấy summary CSV: {summary_csv}")
    with summary_csv.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise ValueError(f"Summary CSV rỗng: {summary_csv}")

    models: dict[str, dict[str, Any]] = {}
    alphas_seen: list[float] = []
    for r in rows:
        a = float(r["alpha"])
        if a not in alphas_seen:
            alphas_seen.append(a)
        mid = r["model_id"]
        if mid not in models:
            meta = MODEL_META.get(mid, {"model_id": mid, "name": r["model_name"], "color": "#333333", "marker": "o"})
            bd_raw = r.get("breakdown_alpha", "None")
            bd_val = None if bd_raw in ("", "None", "null") else float(bd_raw)
            models[mid] = {
                **meta,
                "cutoff": float(r["cutoff"]),
                "alphas": [],
                "mAP50": [],
                "breakdown_alpha": bd_val,
            }
        models[mid]["alphas"].append(a)
        m_raw = r["mAP50"]
        models[mid]["mAP50"].append(None if m_raw in ("", "N/A") else float(m_raw))

    plot_breakdown_curves({"alphas": alphas_seen, "models": models}, output_png)


def run_e4_experiment(
    *,
    data_root: Path,
    output_dir: Path,
    split_json: Path = DEFAULT_SPLIT_JSON,
    checkpoint_a: Path = DEFAULT_A_CHECKPOINT,
    checkpoint_b: Path = DEFAULT_B_CHECKPOINT,
    checkpoint_p: Path = DEFAULT_P_CHECKPOINT,
    predictions_dir: Path | None = None,
    save_stressed_images: bool = False,
    infer_fn_map: dict[str, Callable[[dict[str, np.ndarray]], list[dict[str, Any]]]] | None = None,
) -> dict[str, Any]:
    """
    Thực thi pipeline E4 hoàn chỉnh trên 18 ảnh inner-validation Development.
    Nếu predictions_dir được cung cấp, đọc lại JSON predictions có sẵn (đã kiểm tra đủ 18 ID)
    và chấm lại qua TV4Evaluator; ngược lại chạy suy luận thật A, B, P qua từng mức alpha.
    """
    out_dir = check_not_evaluation(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    split_path = check_not_evaluation(split_json)

    samples = load_inner_validation_samples(data_root, split_path)
    val_ids = [_get_field(s, "image_id") for s in samples]

    preds_root = out_dir / "predictions"
    preds_root.mkdir(parents=True, exist_ok=True)

    predictions_by_model_alpha: dict[str, dict[float, list[dict[str, Any]]]] = {m: {} for m in ("A", "B", "P")}
    prediction_files: dict[str, dict[str, str]] = {m: {} for m in ("A", "B", "P")}

    if predictions_dir is not None:
        src_preds_dir = check_not_evaluation(predictions_dir)
        for model_id in ("A", "B", "P"):
            for alpha in ALPHAS:
                pred_file = src_preds_dir / model_id / f"alpha_{_alpha_tag(alpha)}.json"
                if not pred_file.is_file():
                    raise FileNotFoundError(f"Thiếu file predictions thật: {pred_file}")
                predictions_by_model_alpha[model_id][alpha] = _load_predictions_json(pred_file)
                prediction_files[model_id][f"{alpha:.3f}"] = str(pred_file)
    else:
        raw_images = {
            _get_field(s, "image_id"): read_bgr_image(_get_field(s, "image_path"))
            for s in samples
        }
        runners: dict[str, Callable[[dict[str, np.ndarray]], list[dict[str, Any]]]] = infer_fn_map or {
            "A": lambda imgs: _run_yolo_batch(imgs, checkpoint_a, preprocess="raw"),
            "B": lambda imgs: _run_yolo_batch(imgs, checkpoint_b, preprocess="clahe"),
            "P": lambda imgs: _run_p_batch(imgs, checkpoint_p),
        }

        for alpha in ALPHAS:
            stressed_batch = {
                img_id: apply_contrast_stress(bgr, alpha)
                for img_id, bgr in raw_images.items()
            }
            if save_stressed_images:
                stress_dir = out_dir / "stressed_images" / f"alpha_{_alpha_tag(alpha)}"
                stress_dir.mkdir(parents=True, exist_ok=True)
                for img_id, img_bgr in stressed_batch.items():
                    ok, encoded = cv2.imencode(".png", img_bgr)
                    if not ok:
                        raise RuntimeError(f"Không thể mã hóa PNG cho {img_id} tại alpha={alpha}")
                    (stress_dir / f"{img_id}.png").write_bytes(encoded.tobytes())

            for model_id in ("A", "B", "P"):
                preds = runners[model_id](stressed_batch)
                predictions_by_model_alpha[model_id][alpha] = preds
                pred_file = preds_root / model_id / f"alpha_{_alpha_tag(alpha)}.json"
                pred_file.parent.mkdir(parents=True, exist_ok=True)
                pred_record = {
                    "experiment": "e4_contrast_stress",
                    "model_id": model_id,
                    "alpha": float(alpha),
                    "cutoff": FIXED_CUTOFFS[model_id],
                    "image_count": len(preds),
                    "predictions": preds,
                }
                pred_file.write_text(json.dumps(pred_record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                prediction_files[model_id][f"{alpha:.3f}"] = str(pred_file)

    evaluated = evaluate_e4_predictions(samples, predictions_by_model_alpha, alphas=ALPHAS, cutoffs=FIXED_CUTOFFS)

    summary_csv = out_dir / "e4_breakdown_summary.csv"
    stratum_csv = out_dir / "e4_by_stratum.csv"
    curve_png = out_dir / "e4_breakdown_curve.png"
    manifest_json = out_dir / "manifest.json"

    export_summary_csv(evaluated, summary_csv)
    export_by_stratum_csv(evaluated, stratum_csv)
    plot_breakdown_curves(evaluated, curve_png)

    has_pycoco = importlib.util.find_spec("pycocotools") is not None
    ckpt_info = {}
    for key, ckpt_path in (("A", checkpoint_a), ("B", checkpoint_b), ("P", checkpoint_p)):
        p = Path(ckpt_path)
        ckpt_info[key] = {
            "path": str(p),
            "sha256": file_sha256(p) if p.is_file() else None,
        }

    manifest = {
        "experiment": "E4_contrast_stress_breakdown",
        "created_at": datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).isoformat(),
        "data_root": str(Path(data_root).resolve()),
        "split_json": str(split_path),
        "split_sha256": file_sha256(split_path),
        "val_ids": val_ids,
        "alphas": ALPHAS,
        "fixed_cutoffs": FIXED_CUTOFFS,
        "checkpoints": ckpt_info if predictions_dir is None else None,
        "predictions_dir": str(predictions_dir) if predictions_dir is not None else str(preds_root),
        "prediction_files": prediction_files,
        "evaluator": {
            "module": "TV4.src.metrics.evaluate_detections",
            "backend": "pycocotools" if has_pycoco else "TV4 NumPy fallback",
            "pycocotools_version": importlib.metadata.version("pycocotools") if has_pycoco else None,
        },
        "breakdown_alphas": {
            m: evaluated["models"][m]["breakdown_alpha"]
            for m in ("A", "B", "P")
        },
        "outputs": {
            "summary_csv": str(summary_csv),
            "stratum_csv": str(stratum_csv),
            "curve_png": str(curve_png),
        },
    }
    manifest_json.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"evaluated": evaluated, "manifest": manifest}


def main() -> None:
    parser = argparse.ArgumentParser(description="TV5: Thực thi thí nghiệm E4 trên 18 ảnh inner-validation Development")
    parser.add_argument("--data-root", type=Path, default=REPO_ROOT / "TV1/Du_lieu_thu_nghiem", help="Thư mục gốc dữ liệu (chứa Chia_tap_du_lieu/Development)")
    parser.add_argument("--split-json", type=Path, default=DEFAULT_SPLIT_JSON, help="Đường dẫn split.json của TV2")
    parser.add_argument("--checkpoint-a", type=Path, default=DEFAULT_A_CHECKPOINT, help="Checkpoint fine-tuned Tuyến A (TV2)")
    parser.add_argument("--checkpoint-b", type=Path, default=DEFAULT_B_CHECKPOINT, help="Checkpoint fine-tuned Tuyến B (TV2)")
    parser.add_argument("--checkpoint-p", type=Path, default=DEFAULT_P_CHECKPOINT, help="Checkpoint khóa Phương pháp P (TV3)")
    parser.add_argument("--predictions-dir", type=Path, default=None, help="Tùy chọn: chấm lại từ thư mục predictions JSON có sẵn")
    parser.add_argument("--output-dir", type=Path, default=REPO_ROOT / "results/e4", help="Thư mục xuất kết quả (mặc định results/e4, ngoài Git)")
    parser.add_argument("--save-stressed-images", action="store_true", help="Lưu ảnh biến thể theo từng alpha ra output-dir/stressed_images")
    parser.add_argument("--replot-from-csv", type=Path, default=None, help="Vẽ lại biểu đồ điểm gãy từ file e4_breakdown_summary.csv có sẵn")
    args = parser.parse_args()

    if args.replot_from_csv is not None:
        out_png = args.output_dir / "e4_breakdown_curve.png"
        replot_from_summary_csv(args.replot_from_csv, out_png)
        print(json.dumps({"curve_png": str(out_png)}, ensure_ascii=False))
        return

    result = run_e4_experiment(
        data_root=args.data_root,
        output_dir=args.output_dir,
        split_json=args.split_json,
        checkpoint_a=args.checkpoint_a,
        checkpoint_b=args.checkpoint_b,
        checkpoint_p=args.checkpoint_p,
        predictions_dir=args.predictions_dir,
        save_stressed_images=args.save_stressed_images,
    )
    print(json.dumps({
        "breakdown_alphas": result["manifest"]["breakdown_alphas"],
        "summary_csv": result["manifest"]["outputs"]["summary_csv"],
        "manifest": str(Path(args.output_dir) / "manifest.json"),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
