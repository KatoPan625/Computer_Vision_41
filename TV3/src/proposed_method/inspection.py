"""Quan sát pipeline P hiện hữu; không đổi forward, không tạo metric/cache dự đoán."""

import torch

from .preprocessing import preprocess


PARAMETER_REFERENCE = {
    'clip_limit': {'default': 2., 'domain': 'finite > 0', 'survey': [1., 2., 4.]},
    'tile_grid_size': {'default': [8, 8], 'domain': 'two positive integer tile counts',
                       'survey': [[4, 4], [8, 8], [16, 16]], 'note': 'optional separate survey'},
    'reduction': {'default': 8, 'domain': 'positive integer; bottleneck=max(8,128//r)',
                  'survey': [4, 8, 16], 'requires_compatible_checkpoint': True},
    'imgsz': {'default': 640, 'domain': 'integer >=32, divisible by32', 'survey': [640]},
    'enable_c_block': {'default': True, 'domain': [False, True]},
    'enable_clahe': {'default': True, 'domain': [False, True]},
    'enable_ca': {'default': True, 'domain': [False, True]},
}


def preprocessing_stages(image_bgr, config):
    """Pixel từ chính preprocess; OFF không tính LAB/CLAHE để tạo ảnh minh họa giả."""
    stages = {}
    preprocess(image_bgr, config, stages=stages)
    return stages


def capture_model_stages(detector, image_bgr):
    """Chạy predict thật đúng một lần; hook chỉ copy input/feature/gate thực sang CPU.

    Không xuất boxes/scores từ model technical. Gate là sigmoid(logit) tại Conv
    mà forward CA đang dùng, không chạy lại BN/CA. OFF không có gate.
    """
    arrays, handles = {}, []

    def store(name, tensor):
        arrays[name] = tensor.detach().cpu().numpy().copy()

    def input_hook(module, inputs):
        store('input_tensor', inputs[0])

    def output_hook(name, sigmoid=False):
        def capture(module, inputs, output):
            store(name, output.sigmoid() if sigmoid else output)
        return capture

    try:
        handles.append(detector.model.register_forward_pre_hook(input_hook))
        for index, name in ((15, 'p3_before_ca'), (18, 'p4'), (21, 'p5'), (22, 'p3_after_ca')):
            handles.append(detector.model.model[index].register_forward_hook(output_hook(name)))
        ca = detector.model.model[22]
        handles.append(ca.conv_h.register_forward_hook(output_hook('gate_h', True)))
        handles.append(ca.conv_w.register_forward_hook(output_hook('gate_w', True)))
        with torch.inference_mode():
            detector.predict(image_bgr)
    finally:
        for handle in handles:
            handle.remove()
    return arrays
