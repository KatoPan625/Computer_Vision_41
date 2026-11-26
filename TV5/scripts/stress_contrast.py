"""
TV5 — Module tạo biến thể giảm tương phản có kiểm soát cho Thí nghiệm E4 (Stress Test)
Môn học: Xử lý ảnh và Thị giác máy tính (121036) — Nhóm 41
Người thực hiện: TV5 (Trần Gia Huy)

Quy tắc:
- Chỉ tác động lên kênh L trong không gian màu CIE LAB, giữ nguyên kênh a, b.
- Tham số alpha in [0.0, 1.0] điều khiển mức độ co hẹp phương sai mức sáng quanh mu_L.
- Làm tròn (round) và kẹp miền (clip uint8 [0, 255]) mô phỏng hiện tượng lượng tử hóa dẫn đến điểm gãy (H3).
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Sequence, Tuple

import cv2
import numpy as np


def apply_contrast_stress(image_bgr: np.ndarray, alpha: float) -> np.ndarray:
    """
    Áp dụng phép co nén tương phản affine trên kênh độ sáng L (không gian màu LAB).

    Công thức:
        L_alpha = clip_[0, 255](round(mu_L + alpha * (L - mu_L)))

    Args:
        image_bgr: Ảnh đầu vào định dạng BGR uint8 (H x W x 3).
        alpha: Hệ số co nén tương phản trong đoạn [0.0, 1.0].
               1.0: Giữ nguyên tương phản gốc.
               0.0: Kênh L phẳng hoàn toàn thành hằng số mu_L.

    Returns:
        Ảnh BGR uint8 sau khi nén tương phản.
    """
    if not (0.0 <= alpha <= 1.0):
        raise ValueError(f"Hệ số alpha phải nằm trong đoạn [0.0, 1.0], nhận được: {alpha}")

    if image_bgr.dtype != np.uint8 or image_bgr.ndim != 3:
        raise ValueError("Ảnh đầu vào phải là mảng numpy uint8 kích thước H x W x 3.")

    # alpha=1.0 là mức chuẩn M(1.0): trả ảnh gốc, vì round-trip BGR->LAB->BGR tự nó đã đổi ~80% pixel.
    if alpha == 1.0:
        return image_bgr.copy()

    # 1. Chuyển đổi sang không gian LAB
    lab = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2LAB)
    l_channel = lab[:, :, 0].astype(np.float64)

    # 2. Tính mức sáng trung bình mu_L
    mu_l = np.mean(l_channel)

    # 3. Phép co nén affine và lượng tử hóa 8-bit
    l_stressed = mu_l + alpha * (l_channel - mu_l)
    l_stressed = np.clip(np.round(l_stressed), 0, 255).astype(np.uint8)

    # 4. Ghép lại kênh L đã nén với kênh a, b nguyên bản
    lab_stressed = lab.copy()
    lab_stressed[:, :, 0] = l_stressed

    # 5. Chuyển ngược về BGR
    bgr_stressed = cv2.cvtColor(lab_stressed, cv2.COLOR_LAB2BGR)
    return bgr_stressed


def compute_contrast_metrics(image_bgr: np.ndarray) -> dict[str, float]:
    """
    Tính các chỉ số đo độ tương phản khách quan trên kênh L của ảnh.

    - RMS Contrast (Độ lệch chuẩn mức xám trên kênh L)
    - Michelson Contrast: (max - min) / (max + min + eps)
    - Dynamic Range: max - min
    """
    lab = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2LAB)
    l_channel = lab[:, :, 0].astype(np.float64)

    mu = np.mean(l_channel)
    rms_contrast = float(np.std(l_channel))
    min_val = float(np.min(l_channel))
    max_val = float(np.max(l_channel))
    michelson = float((max_val - min_val) / (max_val + min_val + 1e-6))
    dynamic_range = float(max_val - min_val)

    return {
        "mu_L": float(mu),
        "rms_contrast": rms_contrast,
        "michelson_contrast": michelson,
        "dynamic_range": dynamic_range,
    }


def generate_stress_series(
    image_bgr: np.ndarray, alphas: Sequence[float] = (1.0, 0.75, 0.5, 0.25, 0.125, 0.0)
) -> list[Tuple[float, np.ndarray, dict[str, float]]]:
    """
    Tạo chuỗi ảnh stress test tương ứng với các giá trị alpha quy định trong R02.
    """
    results = []
    for a in alphas:
        stressed = apply_contrast_stress(image_bgr, a)
        metrics = compute_contrast_metrics(stressed)
        results.append((a, stressed, metrics))
    return results


def main() -> None:
    parser = argparse.ArgumentParser(
        description="TV5: Công cụ tạo biến thể nén tương phản cho thí nghiệm E4 (CV41)"
    )
    parser.add_argument("--input", type=str, required=True, help="Đường dẫn ảnh hoặc thư mục ảnh gốc")
    parser.add_argument(
        "--output-dir",
        type=str,
        default="results/e4_stress_samples",
        help="Thư mục lưu ảnh biến thể",
    )
    parser.add_argument(
        "--alphas",
        nargs="+",
        type=float,
        default=[1.0, 0.75, 0.5, 0.25, 0.125, 0.0],
        help="Danh sách các hệ số alpha",
    )
    args = parser.parse_args()

    input_path = Path(args.input)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    if input_path.is_file():
        image_files = [input_path]
    elif input_path.is_dir():
        image_files = [
            p
            for p in input_path.iterdir()
            if p.suffix.lower() in [".jpg", ".jpeg", ".png", ".bmp"]
        ]
    else:
        raise FileNotFoundError(f"Không tìm thấy: {input_path}")

    print(f"Bắt đầu xử lý {len(image_files)} ảnh với các mức alpha: {args.alphas}")
    for img_file in image_files:
        img = cv2.imread(str(img_file))
        if img is None:
            raise RuntimeError(f"Không thể đọc file ảnh: {img_file}. Vui lòng kiểm tra định dạng hoặc tính toàn vẹn của tệp.")
        stem = img_file.stem
        out_ext = img_file.suffix.lower()
        for a in args.alphas:
            stressed = apply_contrast_stress(img, a)
            out_name = f"{stem}_alpha_{a:.3f}{out_ext}"
            out_path = output_dir / out_name

            # Lưu ảnh bảo toàn chất lượng tối đa theo định dạng gốc
            if out_ext == ".png":
                cv2.imwrite(str(out_path), stressed, [int(cv2.IMWRITE_PNG_COMPRESSION), 0])
            elif out_ext in [".jpg", ".jpeg"]:
                cv2.imwrite(str(out_path), stressed, [int(cv2.IMWRITE_JPEG_QUALITY), 100])
            else:
                cv2.imwrite(str(out_path), stressed)

            # Đo đạc metric trực tiếp từ ảnh lưu trên đĩa để phản ánh đúng dữ liệu runner nạp vào
            reloaded = cv2.imread(str(out_path))
            if reloaded is None:
                raise RuntimeError(f"Lỗi đọc lại tệp ảnh sau khi ghi: {out_path}")
            metrics = compute_contrast_metrics(reloaded)
            print(f" -> {out_name} | RMS={metrics['rms_contrast']:.2f} | DynamicRange={metrics['dynamic_range']:.1f}")

    print("Hoàn tất!")


if __name__ == "__main__":
    main()
