"""YOLOv8-s + CA tại P3, checkpoint strict và API bbox theo hợp đồng TV2.

Không tải weights từ mạng. Checkpoint bundle P là state_dict + metadata, không phải
native Ultralytics trainer.pt. Model ngẫu nhiên chỉ được predict khi opt-in kỹ thuật.
"""

from dataclasses import asdict, replace
from pathlib import Path

import numpy as np
import torch
from torch import nn
from ultralytics.data.augment import LetterBox
from ultralytics.nn.modules import Detect
from ultralytics.nn.tasks import DetectionModel, yaml_model_load
from ultralytics.utils import ROOT as ULTRA_ROOT
from ultralytics.utils.nms import non_max_suppression
from ultralytics.utils.ops import scale_boxes

from .attention import CoordinateAttention
from .preprocessing import PConfig, preprocess

CLASSES = ('D00', 'D10', 'D20')
FORMAT = 'tv3-yolov8s-ca-p3-v1'


class PModel(DetectionModel):
    # Build đúng scale s của package, giữ node0–21 rồi chèn CA22 và chuyển Detect sang23.
    # Không đăng ký parser/global hook; forward graph và loss vẫn dùng Ultralytics gốc.
    def __init__(self, config: PConfig | None = None):
        self.p_config = config or PConfig()
        cfg = yaml_model_load(ULTRA_ROOT / 'cfg/models/v8/yolov8s.yaml')
        super().__init__(cfg, nc=3, verbose=False)
        head = self.model[-1]
        if len(self.model) != 23 or not isinstance(head, Detect) or head.f != [15, 18, 21]:
            raise RuntimeError('Unsupported YOLOv8 graph; re-audit before inserting CA')
        channels = [m[0].conv.in_channels for m in head.cv2]
        if channels != [128, 256, 512]:
            raise RuntimeError(f'Expected scale s features, got {channels}')
        ca = CoordinateAttention(128, self.p_config.reduction,
                                 self.p_config.enable_c_block and self.p_config.enable_ca)
        ca.i, ca.f, ca.type = 22, 15, 'TV3.CoordinateAttention'
        ca.np = sum(p.numel() for p in ca.parameters())
        head.i, head.f = 23, [22, 18, 21]
        self.model = nn.Sequential(*list(self.model.children())[:-1], ca, head)
        self.save = sorted(set(self.save + [22]))
        self.names = dict(enumerate(CLASSES))
        self.yaml['p_method'] = asdict(self.p_config)

    # Warm-start từ model s thực: giữ nguyên keys0–21, chuyển keys Detect22→23.
    # Chỉ bỏ classifier cuối khi đổi nc nguồn; mọi thiếu/sai backbone hoặc head khác đều lỗi.
    def initialize_from_model(self, source: DetectionModel):
        if not isinstance(source, DetectionModel):
            raise ValueError('Expected an unfused Ultralytics DetectionModel')
        if isinstance(source, PModel):
            if source.p_config.reduction != self.p_config.reduction or source.names != self.names:
                raise ValueError('P architecture/classes do not match')
            self.load_state_dict(source.state_dict(), strict=True)
            return {'transferred_tensors': len(source.state_dict()), 'skipped_classifier_keys': []}
        if len(source.model) != 23 or source.model[-1].f != [15, 18, 21]:
            raise ValueError('Expected plain YOLOv8-s source graph')
        target, transferred, skipped = self.state_dict(), {}, []
        source_nc = source.model[-1].nc
        if source_nc == 3 and list(source.names.values()) not in [list(CLASSES), ['0', '1', '2']]:
            raise ValueError('Source three-class order must be D00,D10,D20')
        for key, value in source.state_dict().items():
            mapped = key.replace('model.22.', 'model.23.', 1) if key.startswith('model.22.') else key
            if mapped not in target or target[mapped].shape != value.shape:
                classifier = (source_nc != 3 and mapped.startswith('model.23.cv3.')
                              and mapped.endswith(('.2.weight', '.2.bias')))
                if classifier:
                    skipped.append(mapped)
                    continue
                raise ValueError(f'Incompatible source tensor: {key}')
            transferred[mapped] = value
        expected = {key for key in target if not key.startswith('model.22.')}
        if expected != set(transferred) | set(skipped):
            raise ValueError('Source is missing detector tensors; refusing partial initialization')
        target.update(transferred)
        self.load_state_dict(target, strict=True)
        return {'transferred_tensors': len(transferred), 'skipped_classifier_keys': skipped}


class PDetector:
    # Mặc định chặn output từ model chưa train; allow_technical phải được caller bật rõ ràng.
    def __init__(self, model: PModel, *, allow_technical=False, status='technical_only'):
        if not isinstance(model, PModel):
            raise ValueError('Expected PModel')
        self.model = model.cpu().eval()
        self.allow_technical = allow_technical
        self.status = status

    # Lấy cùng cấu hình mà model/checkpoint đang dùng, tránh config inference lệch âm thầm.
    @property
    def config(self):
        return self.model.p_config

    # Chỉ đổi công tắc ở runtime; giữ nguyên tensor weights và Detect/resize/NMS.
    def set_ablation(self, *, enable_c_block=None, enable_clahe=None, enable_ca=None):
        flags = {k: v for k, v in locals().items() if k != 'self' and v is not None}
        self.model.p_config = replace(self.config, **flags)
        self.model.model[22].enabled = self.config.enable_c_block and self.config.enable_ca

    # Nhận raw BGR; CLAHE trước LetterBox, RGB/CHW/float01 sau đó dùng forward/NMS Ultralytics.
    # scale_boxes ánh xạ đúng một lần về H/W gốc; giữ output ba list tương thích An.
    def predict(self, image_bgr):
        if self.status != 'trained' and not self.allow_technical:
            raise ValueError('technical_only checkpoint: opt in for technical smoke tests')
        source = preprocess(image_bgr, self.config)
        resized = LetterBox((self.config.imgsz, self.config.imgsz), auto=False)(image=source)
        tensor = torch.from_numpy(np.ascontiguousarray(resized[:, :, ::-1].transpose(2, 0, 1)))
        tensor = tensor.unsqueeze(0).float() / 255
        self.model.eval()
        with torch.inference_mode():
            output = self.model(tensor)
            boxes = non_max_suppression(output, conf_thres=.001, iou_thres=.5, nc=3,
                                        max_det=100, agnostic=False)[0]
            boxes[:, :4] = scale_boxes(tensor.shape[2:], boxes[:, :4], source.shape[:2])
            valid = torch.isfinite(boxes).all(dim=1) & (boxes[:, 2] > boxes[:, 0]) & (boxes[:, 3] > boxes[:, 1])
            boxes = boxes[valid].cpu()
        return {'boxes': boxes[:, :4].tolist(), 'class_ids': boxes[:, 5].to(torch.int64).tolist(),
                'scores': boxes[:, 4].tolist()}


# Lưu bundle P không chứa object pickle; ghi exclusive để không ghi đè checkpoint/run trước.
# Mặc định luôn technical_only; chỉ nhận trained khi caller cung cấp metadata training thật.
def save_checkpoint(path, model: PModel, *, training_metadata=None):
    path = Path(path)
    if path.exists():
        raise FileExistsError(path)
    payload = {'format': FORMAT, 'config': asdict(model.p_config), 'classes': list(CLASSES),
               'status': 'technical_only' if training_metadata is None else 'trained',
               'training_metadata': training_metadata,
               'state_dict': {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}}
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        torch.save(payload, stream)


# Chỉ nạp file local theo schema P, rebuild kiến trúc rồi load strict (không silent partial).
# Metadata trained là khai báo nguồn, không tự chứng minh chất lượng hay nghiệm thu của nhóm.
def load_checkpoint(path, *, allow_technical=False):
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(path)
    payload = torch.load(path, map_location='cpu', weights_only=True)
    if payload.get('format') != FORMAT or payload.get('classes') != list(CLASSES):
        raise ValueError('Unsupported P checkpoint format/classes')
    status = payload.get('status')
    if status not in ('technical_only', 'trained'):
        raise ValueError('Invalid checkpoint status')
    if status == 'technical_only' and not allow_technical:
        raise ValueError('technical_only checkpoint is not trained P')
    if status == 'trained' and not payload.get('training_metadata'):
        raise ValueError('Missing training metadata')
    model = PModel(PConfig(**payload['config']))
    model.load_state_dict(payload['state_dict'], strict=True)
    return PDetector(model, allow_technical=allow_technical, status=status)
