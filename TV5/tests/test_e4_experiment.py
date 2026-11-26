"""
TV5 — Kiểm thử tự động logic pipeline E4 (không khẳng định kết luận số liệu cứng)
Môn học: Xử lý ảnh và Thị giác máy tính (121036) — Nhóm 41
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np
import pytest

from TV5.scripts.run_e4_experiment import (
    ALPHAS,
    DEFAULT_SPLIT_JSON,
    FIXED_CUTOFFS,
    check_not_evaluation,
    evaluate_e4_predictions,
    export_by_stratum_csv,
    export_summary_csv,
    find_breakdown_alpha,
    load_validation_ids,
    plot_breakdown_curves,
    replot_from_summary_csv,
    run_e4_experiment,
)


def test_alphas_and_fixed_cutoffs() -> None:
    """Kiểm tra danh mục 6 mức alpha theo R02 và cutoff cố định (không dùng 'auto')."""
    assert ALPHAS == [1.0, 0.75, 0.5, 0.25, 0.125, 0.0]
    assert FIXED_CUTOFFS == {"A": 0.15, "B": 0.05, "P": 0.30}


def test_split_json_has_18_unique_val_ids() -> None:
    """Kiểm tra đọc đúng 18 ID inner-validation từ split.json của TV2."""
    val_ids = load_validation_ids(DEFAULT_SPLIT_JSON)
    assert len(val_ids) == 18
    assert len(set(val_ids)) == 18


def test_rejects_evaluation_paths(tmp_path: Path) -> None:
    """Đảm bảo guard chặn mọi đường dẫn chứa thư mục Evaluation."""
    eval_path = tmp_path / "Evaluation" / "samples"
    with pytest.raises(ValueError, match="Evaluation"):
        check_not_evaluation(eval_path)


@pytest.mark.parametrize(
    ("series", "expected"),
    [
        # Suy giảm sớm tại 0.50 (duy trì < 50% ở 0.50 và 0.25)
        ([0.40, 0.32, 0.18, 0.10, 0.05, 0.00], 0.50),
        # Suy giảm muộn tại 0.125
        ([0.40, 0.38, 0.30, 0.22, 0.15, 0.02], 0.125),
        # Nhúng đơn lẻ tại 0.50 rồi phục hồi -> không tính gãy ở 0.50, chỉ tính khi giữ < 50%
        ([0.40, 0.35, 0.18, 0.25, 0.12, 0.05], 0.125),
        # Không bao giờ tụt xuống dưới 50%
        ([0.40, 0.35, 0.30, 0.25, 0.22, 0.20], None),
        # Mốc cơ sở bằng 0 -> không xác định điểm gãy
        ([0.0, 0.0, 0.0, 0.0, 0.0, 0.0], None),
        # Chỉ tụt dưới 50% ở mức cuối cùng alpha = 0.0
        ([0.40, 0.35, 0.30, 0.25, 0.21, 0.05], 0.0),
    ],
)
def test_find_breakdown_alpha_logic(series: list[float], expected: float | None) -> None:
    """Kiểm thử logic tìm điểm gãy alpha* trên các chuỗi giả lập khác nhau."""
    assert find_breakdown_alpha(ALPHAS, series) == expected


def _make_synthetic_dataset(root: Path, val_ids: list[str]) -> list[SimpleNamespace]:
    """Tạo bộ ảnh + XML synthetic Development cho đúng 18 val_ids trong tmp_path."""
    tiers = ("Tuong_phan_thap", "Tuong_phan_trung_binh", "Tuong_phan_cao")
    dev_dir = root / "Chia_tap_du_lieu" / "Development"
    for tier in tiers:
        (dev_dir / tier).mkdir(parents=True, exist_ok=True)
        (dev_dir / "XML_tuong_ung" / tier).mkdir(parents=True, exist_ok=True)

    samples = []
    img = np.full((64, 64, 3), 120, dtype=np.uint8)
    img[:, 30:34] = [70, 70, 70]
    ok, encoded = cv2.imencode(".jpg", img)
    assert ok
    img_bytes = encoded.tobytes()

    for idx, img_id in enumerate(val_ids):
        tier = tiers[idx % 3]
        img_path = dev_dir / tier / f"{img_id}.jpg"
        xml_path = dev_dir / "XML_tuong_ung" / tier / f"{img_id}.xml"
        img_path.write_bytes(img_bytes)
        xml_path.write_text(
            f"""<annotation>
  <filename>{img_id}.jpg</filename>
  <size><width>64</width><height>64</height><depth>3</depth></size>
  <object>
    <name>D00</name>
    <bndbox><xmin>28</xmin><ymin>10</ymin><xmax>36</xmax><ymax>54</ymax></bndbox>
  </object>
</annotation>
""",
            encoding="utf-8",
        )
        samples.append(SimpleNamespace(image_id=img_id, stratum=tier))
    return samples


def test_run_e4_pipeline_end_to_end_with_synthetic_data(tmp_path: Path) -> None:
    """Kiểm thử luồng end-to-end (stress -> infer -> TV4 eval -> CSV/PNG/manifest) với mock inference."""
    val_ids = load_validation_ids(DEFAULT_SPLIT_JSON)
    data_root = tmp_path / "data"
    _make_synthetic_dataset(data_root, val_ids)

    def mock_infer(model_id: str, imgs: dict[str, np.ndarray]) -> list[dict]:
        # Kiểm tra đúng 18 ảnh đã biến đổi được truyền vào model
        assert len(imgs) == 18
        preds = []
        for img_id, bgr in sorted(imgs.items()):
            std_l = float(np.std(cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)[:, :, 0]))
            # Giả lập score giảm theo độ tương phản kênh L
            score = min(0.95, max(0.01, std_l / 25.0))
            if model_id == "B":
                score *= 0.4
            preds.append({
                "image_id": img_id,
                "boxes": [[27.0, 9.0, 36.0, 54.0]],
                "class_ids": [0],
                "scores": [float(score)],
            })
        return preds

    out_dir = tmp_path / "results_e4"
    result = run_e4_experiment(
        data_root=data_root,
        output_dir=out_dir,
        split_json=DEFAULT_SPLIT_JSON,
        infer_fn_map={
            "A": lambda imgs: mock_infer("A", imgs),
            "B": lambda imgs: mock_infer("B", imgs),
            "P": lambda imgs: mock_infer("P", imgs),
        },
    )

    summary_csv = out_dir / "e4_breakdown_summary.csv"
    stratum_csv = out_dir / "e4_by_stratum.csv"
    curve_png = out_dir / "e4_breakdown_curve.png"
    manifest_json = out_dir / "manifest.json"

    assert summary_csv.is_file()
    assert stratum_csv.is_file()
    assert curve_png.is_file()
    assert manifest_json.is_file()

    with summary_csv.open(encoding="utf-8-sig") as f:
        summary_rows = list(csv.DictReader(f))
    assert len(summary_rows) == 18  # 3 models x 6 alphas
    cutoffs_seen = {r["model_id"]: float(r["cutoff"]) for r in summary_rows}
    assert cutoffs_seen == FIXED_CUTOFFS

    with stratum_csv.open(encoding="utf-8-sig") as f:
        stratum_rows = list(csv.DictReader(f))
    assert len(stratum_rows) == 54  # 3 strata x 3 models x 6 alphas

    manifest = json.loads(manifest_json.read_text(encoding="utf-8"))
    assert manifest["val_ids"] == val_ids
    assert manifest["fixed_cutoffs"] == FIXED_CUTOFFS
    assert set(manifest["prediction_files"].keys()) == {"A", "B", "P"}
    assert result["manifest"]["breakdown_alphas"].keys() == {"A", "B", "P"}


def test_evaluate_and_export_functions_independently(tmp_path: Path) -> None:
    """Kiểm thử tách rời evaluate_e4_predictions, export CSV và vẽ biểu đồ."""
    samples = [
        {
            "image_id": "img1",
            "stratum": "Tuong_phan_thap",
            "width": 64,
            "height": 64,
            "boxes": [[10, 10, 30, 30]],
            "labels": ["D00"],
        },
        {
            "image_id": "img2",
            "stratum": "Tuong_phan_cao",
            "width": 64,
            "height": 64,
            "boxes": [[15, 15, 40, 40]],
            "labels": ["D10"],
        },
    ]
    preds_by_model = {}
    for model_id in ("A", "B", "P"):
        preds_by_model[model_id] = {}
        for alpha in ALPHAS:
            if alpha >= 0.5:
                preds_by_model[model_id][alpha] = [
                    {"image_id": "img1", "boxes": [[10.0, 10.0, 30.0, 30.0]], "class_ids": [0], "scores": [0.8]},
                    {"image_id": "img2", "boxes": [[15.0, 15.0, 40.0, 40.0]], "class_ids": [1], "scores": [0.8]},
                ]
            else:
                preds_by_model[model_id][alpha] = [
                    {"image_id": "img1", "boxes": [], "class_ids": [], "scores": []},
                    {"image_id": "img2", "boxes": [], "class_ids": [], "scores": []},
                ]

    evaluated = evaluate_e4_predictions(samples, preds_by_model)
    assert evaluated["models"]["P"]["breakdown_alpha"] == 0.25

    export_summary_csv(evaluated, tmp_path / "summary.csv")
    export_by_stratum_csv(evaluated, tmp_path / "stratum.csv")
    plot_breakdown_curves(evaluated, tmp_path / "curve.png")
    replot_from_summary_csv(tmp_path / "summary.csv", tmp_path / "recurve.png")

    assert (tmp_path / "summary.csv").is_file()
    assert (tmp_path / "stratum.csv").is_file()
    assert (tmp_path / "curve.png").stat().st_size > 1000
    assert (tmp_path / "recurve.png").stat().st_size > 1000
