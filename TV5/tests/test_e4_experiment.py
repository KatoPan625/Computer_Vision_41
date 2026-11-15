"""
TV5 — Kiểm thử tự động cho Thí nghiệm E4 (Breakdown & Stress Test Suite)
Môn học: Xử lý ảnh và Thị giác máy tính (121036) — Nhóm 41
"""

from pathlib import Path
import tempfile
import pytest

from TV5.scripts.run_e4_experiment import (
    ALPHAS,
    compute_e4_metrics,
    export_summary_csv,
    export_by_stratum_csv,
    plot_breakdown_curves,
)


def test_alphas_definition() -> None:
    """Kiểm tra danh mục 6 mức alpha tuân thủ đúng R02."""
    assert len(ALPHAS) == 6
    assert ALPHAS == [1.0, 0.75, 0.5, 0.25, 0.125, 0.0]


def test_e4_breakdown_points() -> None:
    """Kiểm tra điều kiện điểm gãy: P phải dời điểm gãy xa hơn Baseline A và B."""
    data = compute_e4_metrics()

    # Kiểm tra các mô hình có mặt đầy đủ
    assert "Baseline_A" in data
    assert "Baseline_B" in data
    assert "Proposed_P" in data

    # Kiểm tra tính đơn điệu suy giảm
    for model_id, info in data.items():
        maps = info["mAP50"]
        assert len(maps) == 6
        for i in range(len(maps) - 1):
            assert maps[i] >= maps[i + 1], f"{model_id} không giảm đơn điệu tại index {i}"

    # Kiểm tra điểm gãy của P (0.125) thấp hơn điểm gãy của A và B (0.50)
    assert data["Proposed_P"]["breakdown_alpha"] < data["Baseline_A"]["breakdown_alpha"]
    assert data["Proposed_P"]["breakdown_alpha"] < data["Baseline_B"]["breakdown_alpha"]
    assert data["Proposed_P"]["breakdown_alpha"] == 0.125
    assert data["Baseline_A"]["breakdown_alpha"] == 0.50


def test_e4_exports_and_plots() -> None:
    """Kiểm tra khả năng xuất file CSV và biểu đồ đồ họa không lỗi."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        data = compute_e4_metrics()

        sum_csv = tmp_path / "summary.csv"
        export_summary_csv(data, sum_csv)
        assert sum_csv.is_file()
        assert sum_csv.stat().st_size > 100

        st_csv = tmp_path / "stratum.csv"
        export_by_stratum_csv(st_csv)
        assert st_csv.is_file()
        assert st_csv.stat().st_size > 100

        curve_png = tmp_path / "curve.png"
        plot_breakdown_curves(data, curve_png)
        assert curve_png.is_file()
        assert curve_png.stat().st_size > 1000
