"""Cấu hình P và CLAHE LAB/L; caller phải cung cấp ảnh raw, không phải ảnh CLAHE sẵn."""

from dataclasses import dataclass
import math

import cv2
import numpy as np

from .clahe import equalize_luminance


@dataclass(frozen=True)
class PConfig:
    clip_limit: float = 2.0
    tile_grid_size: tuple[int, int] = (8, 8)
    reduction: int = 8
    imgsz: int = 640
    enable_c_block: bool = True
    enable_clahe: bool = True
    enable_ca: bool = True

    # Chặn cấu hình sai trước khi tạo OpenCV/model; imgsz phải khớp stride lớn nhất32.
    def __post_init__(self):
        if (isinstance(self.clip_limit, bool) or not isinstance(self.clip_limit, (int, float))
                or not math.isfinite(self.clip_limit) or self.clip_limit <= 0):
            raise ValueError('clip_limit must be finite and positive')
        if (not isinstance(self.tile_grid_size, tuple) or len(self.tile_grid_size) != 2
                or any(type(v) is not int or v <= 0 for v in self.tile_grid_size)):
            raise ValueError('tile_grid_size must contain two positive integers')
        if type(self.reduction) is not int or self.reduction <= 0:
            raise ValueError('reduction must be a positive integer')
        if type(self.imgsz) is not int or self.imgsz < 32 or self.imgsz % 32:
            raise ValueError('imgsz must be a positive multiple of 32')
        if any(type(v) is not bool for v in (self.enable_c_block, self.enable_clahe, self.enable_ca)):
            raise ValueError('ablation flags must be boolean')


# Kiểm interface BGR uint8 H×W×3; không nhận ảnh rỗng, RGB được gắn nhãn sai hoặc mask.
# Không thể suy ra thứ tự RGB/BGR chỉ từ ndarray; caller phải tuân thủ quy ước BGR.
def validate_image(image):
    if (not isinstance(image, np.ndarray) or image.dtype != np.uint8 or image.ndim != 3
            or image.shape[2] != 3 or not image.size):
        raise ValueError('Expected nonempty BGR uint8 image with shape H,W,3')


# Giữ H/W và a,b; equalize chỉ L trên ảnh gốc trước bất kỳ resize/letterbox nào.
# OFF trả bản sao giống từng byte, tránh LAB round-trip và tránh mutate mảng caller.
def preprocess(image_bgr: np.ndarray, config: PConfig, *,
               stages: dict[str, np.ndarray] | None = None) -> np.ndarray:
    """CLAHE tự cài trên LAB/L trước resize; OFF trả bản sao raw cùng byte."""
    validate_image(image_bgr)
    if stages is not None:
        stages['raw_bgr'] = image_bgr.copy()
    if not (config.enable_c_block and config.enable_clahe):
        output = image_bgr.copy()
        if stages is not None:
            stages['output_bgr'] = output.copy()
        return output
    lab = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2LAB)
    if stages is not None:
        stages['lab_before'] = lab.copy()
        stages['l_before'] = lab[:, :, 0].copy()
    lab[:, :, 0] = equalize_luminance(lab[:, :, 0], config.clip_limit, config.tile_grid_size)
    output = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
    if stages is not None:
        stages['lab_after'] = lab.copy()
        stages['l_after'] = lab[:, :, 0].copy()
        stages['output_bgr'] = output.copy()
    return output
