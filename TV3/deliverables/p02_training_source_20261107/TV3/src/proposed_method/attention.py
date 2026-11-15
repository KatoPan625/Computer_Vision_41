"""CA theo Hou et al., CVPR2021, arxiv:2103.02907; bottleneck max(8,C//r).

Triển khai công thức pooling hai trục và gate; không nhận CA là kỹ thuật mới của nhóm.
"""

import torch
from torch import nn


class CoordinateAttention(nn.Module):
    # Tạo bottleneck dùng chung rồi hai gate sigmoid C→C; không đổi kích thước feature.
    def __init__(self, channels: int, reduction: int = 8, enabled: bool = True):
        super().__init__()
        if type(channels) is not int or channels <= 0 or type(reduction) is not int or reduction <= 0:
            raise ValueError('channels and reduction must be positive integers')
        mid = max(8, channels // reduction)
        self.channels = channels
        self.enabled = enabled
        self.conv1 = nn.Conv2d(channels, mid, 1)
        self.bn1 = nn.BatchNorm2d(mid)
        self.act = nn.Hardswish()
        self.conv_h = nn.Conv2d(mid, channels, 1)
        self.conv_w = nn.Conv2d(mid, channels, 1)

    # Pool theo W/H giữ tọa độ còn lại, ghép→Conv/BN/h-swish→tách và nhân hai gate.
    # Khi OFF trả đúng tensor đầu vào, không chạy Conv/BN hay đổi weights của mô hình.
    def forward(self, x):
        if x.ndim != 4 or x.shape[1] != self.channels:
            raise ValueError('CA expects N,C,H,W with the configured channel count')
        if not self.enabled:
            return x
        height, width = x.shape[2:]
        along_h = x.mean(dim=3, keepdim=True)
        along_w = x.mean(dim=2, keepdim=True).transpose(2, 3)
        encoded = self.act(self.bn1(self.conv1(torch.cat((along_h, along_w), dim=2))))
        h, w = torch.split(encoded, (height, width), dim=2)
        return x * self.conv_h(h).sigmoid() * self.conv_w(w.transpose(2, 3)).sigmoid()
