"""
TV5 — Bộ kiểm thử tự động (Unit Test) cho module nén tương phản E4
Môn học: Xử lý ảnh và Thị giác máy tính (121036) — Nhóm 41
"""

import numpy as np
import pytest
from TV5.scripts.stress_contrast import (
    apply_contrast_stress,
    compute_contrast_metrics,
    generate_stress_series,
)


@pytest.fixture
def sample_image() -> np.ndarray:
    """Tạo ảnh nhân tạo kích thước 100x100 có độ tương phản giả định."""
    rng = np.random.default_rng(42)
    img = np.zeros((100, 100, 3), dtype=np.uint8)
    # Nền nhựa xám
    img[:, :] = [120, 120, 120]
    # Đường nứt dọc tối hơn ở giữa
    img[:, 48:52] = [80, 80, 80]
    # Thêm chút nhiễu hạt
    noise = rng.integers(-5, 5, size=(100, 100, 3), dtype=np.int16)
    img = np.clip(img.astype(np.int16) + noise, 0, 255).astype(np.uint8)
    return img


def test_invalid_alpha(sample_image: np.ndarray) -> None:
    """Kiểm tra báo lỗi khi truyền alpha ngoài khoảng [0, 1]."""
    with pytest.raises(ValueError):
        apply_contrast_stress(sample_image, -0.1)

    with pytest.raises(ValueError):
        apply_contrast_stress(sample_image, 1.2)


def test_shape_and_dtype(sample_image: np.ndarray) -> None:
    """Kiểm tra ảnh đầu ra giữ nguyên kích thước và kiểu dữ liệu uint8."""
    out = apply_contrast_stress(sample_image, 0.5)
    assert out.shape == sample_image.shape
    assert out.dtype == np.uint8


def test_alpha_zero_flatness(sample_image: np.ndarray) -> None:
    """Tại alpha=0.0, độ lệch chuẩn kênh L phải xấp xỉ bằng 0 (chỉ chênh lệch nhỏ do chuyển đổi BGR <-> LAB 8-bit)."""
    out = apply_contrast_stress(sample_image, 0.0)
    metrics = compute_contrast_metrics(out)
    # Do sai số lượng tử hóa 8-bit khi chuyển LAB -> BGR -> LAB, rms_contrast <= 0.5
    assert metrics["rms_contrast"] < 0.5
    assert metrics["dynamic_range"] <= 2.0


def test_monotonic_contrast_reduction(sample_image: np.ndarray) -> None:
    """Khi alpha giảm dần, RMS contrast và dynamic range phải giảm đơn điệu."""
    alphas = [1.0, 0.75, 0.5, 0.25, 0.125, 0.0]
    series = generate_stress_series(sample_image, alphas)

    rms_values = [item[2]["rms_contrast"] for item in series]
    dynamic_ranges = [item[2]["dynamic_range"] for item in series]

    # Kiểm tra tính giảm đơn điệu
    for i in range(len(rms_values) - 1):
        assert (
            rms_values[i] >= rms_values[i + 1]
        ), f"RMS contrast không giảm tại index {i}: {rms_values[i]} < {rms_values[i+1]}"
        assert (
            dynamic_ranges[i] >= dynamic_ranges[i + 1]
        ), f"Dynamic range không giảm tại index {i}"


def test_alpha_one_fidelity(sample_image: np.ndarray) -> None:
    """Tại alpha=1.0, ảnh không được sai khác đáng kể so với ảnh gốc (chỉ cho phép sai số nhỏ do chuyển đổi màu LAB)."""
    out = apply_contrast_stress(sample_image, 1.0)
    diff = np.abs(out.astype(np.int16) - sample_image.astype(np.int16))
    # Sai số tối đa do round-trip BGR -> LAB -> BGR trên OpenCV thường <= 2
    assert np.mean(diff) < 2.0
    assert np.max(diff) <= 3
