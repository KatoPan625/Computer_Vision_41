"""CLAHE uint8 tự cài bằng NumPy; không gọi hàm equalization đóng gói.

Thuật toán CLAHE là kỹ thuật kế thừa, không phải phát minh của TV3. Quy ước
padding phản xạ, clipping chuẩn hóa và lượng tử hóa được chọn để đối chiếu với
pipeline OpenCV lịch sử. BGR/LAB và toggle nằm ở preprocessing.py.
"""

import math

import numpy as np


IMPLEMENTATION = 'tv3-numpy-clahe-v1'
HISTOGRAM_BINS = 256


def _tile_lut(tile: np.ndarray, clip_limit: float) -> np.ndarray:
    """Tính histogram giới hạn, phân phối phần dư rồi CDF → LUT uint8."""
    histogram = np.bincount(tile.ravel(), minlength=HISTOGRAM_BINS)
    # clipLimit là hệ số so với số pixel trung bình mỗi mức sáng, tối thiểu1.
    threshold = max(1, int(clip_limit * tile.size / HISTOGRAM_BINS))
    clipped = np.minimum(histogram, threshold)
    excess = int((histogram - clipped).sum())
    uniform, residual = divmod(excess, HISTOGRAM_BINS)
    clipped += uniform
    # Rải phần dư dọc miền mức sáng, không dồn hết vào các bin liên tiếp đầu.
    if residual:
        step = max(HISTOGRAM_BINS // residual, 1)
        clipped[np.arange(residual) * step] += 1
    cdf = np.cumsum(clipped)
    scale = np.float32(255. / tile.size)
    return np.clip(np.rint(cdf.astype(np.float32) * scale), 0, 255).astype(np.uint8)


def _axis_weights(length: int, tile_size: int, tiles: int) -> tuple[np.ndarray, ...]:
    """Tâm ô tại (i+0.5)*size; ngoài hai tâm biên dùng LUT gần nhất."""
    coordinates = np.arange(length, dtype=np.float32) * np.float32(1. / tile_size) - np.float32(.5)
    lower = np.floor(coordinates).astype(np.intp)
    upper_weight = coordinates - lower.astype(np.float32)
    return (np.clip(lower, 0, tiles - 1), np.clip(lower + 1, 0, tiles - 1),
            np.float32(1.) - upper_weight, upper_weight)


def equalize_luminance(luminance: np.ndarray, clip_limit: float = 2.,
                       tile_grid_size: tuple[int, int] = (8, 8)) -> np.ndarray:
    """Nhận L uint8 H×W không rỗng, trả L mới cùng shape, không sửa input.

    Grid là số ô (X,Y), không phải kích thước ô. Nếu cần padding, phản xạ
    không lặp pixel biên (reflect101). Khi một chiều chia hết còn chiều kia
    không chia hết, vẫn đệm thêm một nhóm ô ở chiều chia hết để giữ quy ước
    của pipeline cũ. Chỉ nội suy trên miền ảnh gốc, không trả phần đệm.
    """
    if (not isinstance(luminance, np.ndarray) or luminance.dtype != np.uint8
            or luminance.ndim != 2 or not luminance.size):
        raise ValueError('Expected nonempty uint8 luminance with shape H,W')
    if (isinstance(clip_limit, bool) or not isinstance(clip_limit, (int, float))
            or not math.isfinite(clip_limit) or clip_limit <= 0):
        raise ValueError('clip_limit must be finite and positive')
    if (not isinstance(tile_grid_size, tuple) or len(tile_grid_size) != 2
            or any(type(n) is not int or n <= 0 for n in tile_grid_size)):
        raise ValueError('tile_grid_size must contain two positive integers')
    height, width = luminance.shape
    tiles_x, tiles_y = tile_grid_size
    pad_y = pad_x = 0
    if height % tiles_y or width % tiles_x:
        pad_y, pad_x = tiles_y - height % tiles_y, tiles_x - width % tiles_x
    padded = np.pad(luminance, ((0, pad_y), (0, pad_x)), mode='reflect')
    tile_height, tile_width = padded.shape[0] // tiles_y, padded.shape[1] // tiles_x
    lookup = np.empty((tiles_y, tiles_x, HISTOGRAM_BINS), dtype=np.uint8)
    for row in range(tiles_y):
        for col in range(tiles_x):
            tile = padded[row * tile_height:(row + 1) * tile_height,
                          col * tile_width:(col + 1) * tile_width]
            lookup[row, col] = _tile_lut(tile, clip_limit)

    left, right, weight_left, weight_right = _axis_weights(width, tile_width, tiles_x)
    top, bottom, weight_top, weight_bottom = _axis_weights(height, tile_height, tiles_y)
    result = np.empty_like(luminance)
    # Nội suy song tuyến tính 4 LUT tại cùng giá trị L; tính từng hàng để
    # không tạo bốn tensor float kích thước toàn ảnh cùng lúc.
    for row in range(height):
        values = luminance[row]
        above = (lookup[top[row], left, values] * weight_left
                 + lookup[top[row], right, values] * weight_right)
        below = (lookup[bottom[row], left, values] * weight_left
                 + lookup[bottom[row], right, values] * weight_right)
        interpolated = above * weight_top[row] + below * weight_bottom[row]
        result[row] = np.clip(np.rint(interpolated), 0, 255).astype(np.uint8)
    return result
