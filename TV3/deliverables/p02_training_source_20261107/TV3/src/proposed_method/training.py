"""Dataset/trainer P: CLAHE một lần trên raw trước resize ở cả train và validation.

Chỉ dùng ảnh YOLO derived raw có thể ghi cache trong khu vực TV3; không dùng thư mục
ảnh gốc/XML hoặc nhánh CLAHE sẵn. Đây chưa phải runner train/E1–E4 của nhóm.
"""

from dataclasses import asdict
import math
from pathlib import Path

import cv2
import numpy as np
from ultralytics.data.dataset import YOLODataset
from ultralytics.models.yolo.detect import DetectionTrainer

from .detector import CLASSES, PModel
from .preprocessing import PConfig, preprocess

RAW_DATA = Path(__file__).resolve().parents[2] / 'Du_lieu_thu_nghiem'


class PDataset(YOLODataset):
    # Khóa input_stage=raw và cấm cache disk/RAM bên ngoài để không tái dùng ảnh CLAHE sẵn.
    # Buffer augmentation riêng bên dưới chỉ giữ ảnh đã xử lý đúng một lần.
    def __init__(self, *args, p_config=None, input_stage='raw', **kwargs):
        if input_stage != 'raw' or kwargs.get('cache') not in (None, False):
            raise ValueError('P dataset requires raw images and cache=False')
        self.p_config = p_config or PConfig()
        kwargs['cache'] = False
        super().__init__(*args, **kwargs)

    # Chặn đầu vào ảnh gốc/Evaluation trước khi YOLO tạo label cache; không sửa dataset gốc.
    def get_img_files(self, img_path):
        paths = img_path if isinstance(img_path, list) else [img_path]
        for item in paths:
            path = Path(item).resolve()
            if path.is_relative_to(RAW_DATA.resolve()) or any(p.casefold() == 'evaluation' for p in path.parts):
                raise ValueError('Use derived Development raw images, never the source dataset/Evaluation')
        files = super().get_img_files(img_path)
        for filename in files:
            path = Path(filename).resolve()
            if path.is_relative_to(RAW_DATA.resolve()) or any(p.casefold() == 'evaluation' for p in path.parts):
                raise ValueError('Source/Evaluation alias in derived image list')
        return files

    # Đọc raw bằng imdecode để hỗ trợ Unicode, CLAHE trước resize và bỏ qua .npy cache có sẵn.
    # Trả (ảnh, H/W gốc, H/W resized) như BaseDataset8.4.201, giữ đúng buffer cho mosaic.
    # Copy khi trả ảnh để augmentation in-place không sửa bản đã lưu trong buffer.
    def load_image(self, i, rect_mode=True, resize_short=False):
        if self.ims[i] is not None:
            return self.ims[i].copy(), self.im_hw0[i], self.im_hw[i]
        path = Path(self.im_files[i])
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
                        cache=False, p_config=self.p_config, input_stage=self.data['p_input_stage'])
