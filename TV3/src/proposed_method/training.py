"""Dataset/trainer P: CLAHE một lần trên raw trước resize ở cả train và validation.

Chỉ dùng ảnh YOLO derived raw có thể ghi cache trong khu vực TV3; không dùng thư mục
ảnh gốc/XML hoặc nhánh CLAHE sẵn. Đây chưa phải runner train/E1–E4 của nhóm.
"""

from collections import Counter
from dataclasses import asdict
import math
from pathlib import Path

import cv2
import numpy as np
from ultralytics.data.dataset import YOLODataset
from ultralytics.models.yolo.detect import DetectionTrainer

from .detector import CLASSES, PModel
from .preprocessing import PConfig, preprocess
from . import dataset_guard


class PDataset(YOLODataset):
    # Khóa input_stage=raw và cấm cache disk/RAM bên ngoài để không tái dùng ảnh CLAHE sẵn.
    # Buffer augmentation riêng bên dưới chỉ giữ ảnh đã xử lý đúng một lần.
    def __init__(self, *args, p_config: PConfig | None = None, input_stage: str = 'raw',
                 synthetic_fixture_root: str | Path | None = None,
                 preparation_manifest: dict | None = None, **kwargs):
        """Nạp raw derived Development; fixture/pending QA cần scope khai báo riêng."""
        if input_stage != 'raw' or kwargs.get('cache') not in (None, False):
            raise ValueError('P dataset requires raw images and cache=False')
        self.p_config = p_config or PConfig()
        self.synthetic_fixture_root = synthetic_fixture_root
        self._image_guard = dataset_guard.ImagePathGuard(synthetic_fixture_root, preparation_manifest)
        kwargs['cache'] = False
        super().__init__(*args, **kwargs)

    def _guard(self) -> dataset_guard.ImagePathGuard:
        """Lấy guard cả khi dataset được dựng trực tiếp để kiểm interface loader."""
        if not hasattr(self, '_image_guard'):
            self._image_guard = dataset_guard.ImagePathGuard(getattr(self, 'synthetic_fixture_root', None))
        return self._image_guard

    def get_img_files(self, img_path: str | Path | list[str]) -> list[str]:
        """Kiểm toàn bộ namespace/manifest trước speed probe hoặc label scan upstream."""
        files = self._guard().discover(img_path)
        count = self.fraction if isinstance(self.fraction, int) else max(1, round(len(files) * self.fraction))
        return files[:count] if count < len(files) else files

    def get_labels(self) -> list[dict]:
        """Giữ namespace/population và đối chiếu GT cache với nhãn YOLO nguồn."""
        guard = self._guard()
        guard.companions(self.im_files)
        original_files = Counter(str(dataset_guard.lexical_path(path)) for path in self.im_files)
        labels = super().get_labels()
        # Upstream thay im_files bằng nội dung pickle; kiểm trước khi BaseDataset dùng lại.
        cached_paths = [dataset_guard.lexical_path(filename) for filename in self.im_files]
        if Counter(str(path) for path in cached_paths) != original_files:
            raise ValueError('Label cache changed the preflighted Development image population')
        guard.companions(cached_paths)
        for label, path in zip(labels, cached_paths):
            source = path.parents[2] / 'labels' / path.parent.name / f'{path.stem}.txt'
            try:
                text = source.read_text(encoding='utf-8')
            except FileNotFoundError:
                text = ''  # Native YOLO: nhãn thiếu hoặc rỗng đều là ảnh âm.
            try:
                rows = [line.split() for line in text.splitlines() if line.strip()]
                expected = np.array(rows, dtype=np.float32) if rows else np.zeros((0, 5), np.float32)
                if expected.ndim != 2 or expected.shape[1] != 5 or not np.isfinite(expected).all():
                    raise ValueError('Expected finite five-column YOLO box labels')
                # Native verifier chỉ dùng thứ tự np.unique khi thật sự có hàng trùng.
                _, indices = np.unique(expected, axis=0, return_index=True)
                if len(indices) < len(expected):
                    expected = expected[indices]
                valid = (label['normalized'] is True and label['bbox_format'] == 'xywh'
                         and not len(label['segments']) and label['keypoints'] is None
                         and np.array_equal(label['cls'], expected[:, :1])
                         and np.array_equal(label['bboxes'], expected[:, 1:]))
            except (KeyError, TypeError, ValueError) as error:
                raise ValueError(f'Label cache ground truth is invalid: {source}') from error
            if not valid:
                raise ValueError(f'Label cache ground truth differs from raw YOLO labels: {source}')
        return labels

    # Đọc raw bằng imdecode để hỗ trợ Unicode, CLAHE trước resize và bỏ qua .npy cache có sẵn.
    # Trả (ảnh, H/W gốc, H/W resized) như BaseDataset8.4.201, giữ đúng buffer cho mosaic.
    # Copy khi trả ảnh để augmentation in-place không sửa bản đã lưu trong buffer.
    def load_image(self, i: int, rect_mode: bool = True, resize_short: bool = False
                   ) -> tuple[np.ndarray, tuple[int, int], tuple[int, int]]:
        path = self._guard().image(self.im_files[i])
        if self.ims[i] is not None:
            return self.ims[i].copy(), self.im_hw0[i], self.im_hw[i]
        self._guard().verify_content([path])
        image = cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError(f'Cannot decode raw image: {path}')
        image = preprocess(image, self.p_config)
        h0, w0 = image.shape[:2]
        shape = tuple(self.imgsz) if isinstance(self.imgsz, (tuple, list)) else (self.imgsz, self.imgsz)
        size = max(shape)
        if rect_mode:
            ratio = size / (min(h0, w0) if resize_short else max(h0, w0))
            if ratio != 1:
                if resize_short:
                    w, h = (math.ceil(w0 * ratio), size) if h0 < w0 else (size, math.ceil(h0 * ratio))
                else:
                    w, h = min(math.ceil(w0 * ratio), size), min(math.ceil(h0 * ratio), size)
                image = cv2.resize(image, (w, h), interpolation=cv2.INTER_LINEAR)
        elif (h0, w0) != shape:
            image = cv2.resize(image, shape[::-1], interpolation=cv2.INTER_LINEAR)
        if self.augment:
            self.ims[i], self.im_hw0[i], self.im_hw[i] = image.copy(), (h0, w0), image.shape[:2]
            self.buffer.append(i)
            if 1 < len(self.buffer) >= self.max_buffer_length:
                j = self.buffer.pop(0)
                self.ims[j], self.im_hw0[j], self.im_hw[j] = None, None, None
        return image, (h0, w0), image.shape[:2]


class PTrainer(DetectionTrainer):
    # Dùng trainer Ultralytics nhưng khóa config P riêng; chưa chạy train chính thức ở P02 này.
    def __init__(self, *args, p_config=None, **kwargs):
        self.p_config = p_config or PConfig()
        super().__init__(*args, **kwargs)

    # Rebuild đúng graph P thay vì DetectionModel mặc định; warm-start báo lỗi nếu sai kiến trúc.
    # Lấy lại p_method từ YAML khi trainer dựng lại từ checkpoint native của chính P.
    def get_model(self, cfg=None, weights=None, verbose=True):
        if self.data['nc'] != 3 or self.data.get('channels', 3) != 3:
            raise ValueError('P requires three classes and three image channels')
        names = self.data['names']
        names = list(names.values()) if isinstance(names, dict) else list(names)
        if names != list(CLASSES):
            raise ValueError('Expected class order D00,D10,D20')
        config = PConfig(**cfg['p_method']) if isinstance(cfg, dict) and 'p_method' in cfg else self.p_config
        model = PModel(config)
        if weights is not None:
            model.initialize_from_model(weights)
        self.p_config = config
        model.yaml['p_method'] = asdict(config)
        return model

    # Nối PDataset cho cả train/val; cấm data đã CLAHE và giữ kích thước theo cấu hình P.
    # Metadata input_stage=raw phải được người chuẩn bị dữ liệu khai báo rõ, không đoán từ pixel.
    def build_dataset(self, img_path, mode='train', batch=None):
        if self.data.get('p_input_stage') != 'raw' or self.args.cache:
            raise ValueError('Training data YAML must declare p_input_stage: raw and cache=False')
        if self.args.imgsz != self.p_config.imgsz or self.args.task != 'detect':
            raise ValueError('Trainer imgsz/task do not match P configuration')
        return PDataset(img_path=img_path, imgsz=self.args.imgsz, batch_size=batch,
                        augment=mode == 'train', hyp=self.args, rect=self.args.rect or mode == 'val',
                        stride=32, pad=0.0 if mode == 'train' else 0.5,
                        single_cls=False, classes=None, data=self.data, fraction=1.0,
                        synthetic_fixture_root=self.data.get('p_synthetic_fixture_root'),
                        preparation_manifest=self.data.get('p_preparation_manifest'),
                        cache=False, p_config=self.p_config, input_stage=self.data['p_input_stage'])
