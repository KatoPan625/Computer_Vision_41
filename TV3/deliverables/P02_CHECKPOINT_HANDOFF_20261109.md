# Bàn giao checkpoint P02 cho An, Tiến và TV1 — 09/11/2026

**TV3 SẴN SÀNG BÀN GIAO CHECKPOINT.** Kiểm chứng mới đạt 30 kiểm tra PASS,
0 FAIL. Calibration chính thức còn bị chặn bởi lỗi truy cập ID trong script
TV4; TV3 giữ nguyên source của Tiến. B04, E3 và khóa P04 cuối cần chủ nhiệm
tiếp nhận/xác nhận, không được suy ra từ việc checkpoint chạy được.

## 1. File cần gửi và nguồn gốc

Gửi **cùng một file** cho An/Tiến, TV1 dùng lại file đó:

```text
TV3/results/p02_finetune/20261107T184550+0700/training/best.pt
SHA256: 972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e
Dung lượng: 44,774,115 bytes (khoảng 42.70 MiB)
```

Bundle `tv3-yolov8s-ca-p3-v1`, `status=trained`, epoch 20, 240 optimizer steps,
EMA FP32, 366 tensor hữu hạn; nạp strict bằng loader TV3 hiện hành đạt.
Đây là bundle inference riêng; không nạp trực tiếp bằng `YOLO(best.pt)` và
không dùng nó để resume nguyên trạng optimizer/scheduler.

Checkpoint được train ngày **07/11/2026 bằng CLAHE OpenCV**. Source hiện hành
dùng **CLAHE NumPy tự viết** trên LAB/L, clip2/grid8 trước resize, đúng một lần;
YOLOv8-s + CA r8 tại P3, imgsz640. Lượt kiểm mới xác nhận L/BGR khớp từng pixel
trên 63 ảnh Development ở clip1/2/4, dự đoán khớp trên cả 18 validation và
input/feature/gate khớp trên ba ảnh kiểm API. Tính tương đương thuộc miền đã
kiểm; không đổi provenance thành train bằng NumPy. Snapshot source train và
hash P04 lịch sử được giữ nguyên.

Chia sẻ `best.pt` riêng qua Drive/kênh truyền file nhóm cùng source và bằng
chứng dưới đây; không force-add weights/results vào GitHub. Người nhận kiểm:

```bash
sha256sum TV3/results/p02_finetune/20261107T184550+0700/training/best.pt
```

Không cần gửi bản trùng `last.pt`. Gói ZIP ngày 08/11 là gói lịch sử; tài liệu
này và bằng chứng mới bổ sung việc xác nhận split/bốn chế độ/calibration.

## 2. Split validation khớp chính xác

Đã so sánh **toàn bộ ID và thứ tự**, không chỉ seed, giữa:

- `TV2/reports/tv2_development/split.json` (chỉ đọc).
- `TV3/derived/p02_development_v1/manifest.json`.
- `training/dataset_manifest.json`, `training/training_config.json` của run P02.
- `training_metadata.split_ids` bên trong `best.pt`.

Cả 45 train và 18 validation khớp, không giao nhau. SHA256 file split TV2:
`751c98bc9a442635c9257f818a13a8908157f687fbbc9f450bd5759e1d881fb8`.

| Tầng | Sáu image ID validation |
|---|---|
| Thấp | Japan_000070, Japan_000092, Japan_000096, Japan_000098, Japan_000106, Japan_000112 |
| Trung bình | Japan_000018, Japan_000033, Japan_000080, Japan_000091, Japan_000099, Japan_000231 |
| Cao | Japan_000345, Japan_001180, Japan_010861, Japan_012475, Japan_012699, Japan_012898 |

## 3. Nạp và predict bằng API hiện tại

Chạy từ repo root, dùng môi trường TV3 đã kiểm; đầu vào là **raw BGR uint8**,
không CLAHE trước và không truyền XML/GT vào detector:

```bash
TV3/.venv/bin/python -B - <<'PY'
import os
os.environ['YOLO_CONFIG_DIR'] = 'TV3/.cache/ultralytics'
os.environ['YOLO_OFFLINE'] = 'True'
os.environ['YOLO_AUTOINSTALL'] = 'False'
from pathlib import Path
import cv2
import numpy as np
import torch
from TV3.src.proposed_method.detector import load_checkpoint

torch.set_num_threads(4)
checkpoint = Path('TV3/results/p02_finetune/20261107T184550+0700/training/best.pt')
image_path = Path('TV3/derived/p02_development_v1/images/val/Japan_000070.jpg')
image = cv2.imdecode(np.fromfile(image_path, np.uint8), cv2.IMREAD_COLOR)
if image is None:
    raise ValueError(f'Cannot decode image: {image_path}')
detector = load_checkpoint(checkpoint)
detector.set_ablation(enable_c_block=True, enable_clahe=True, enable_ca=True)
record = {'image_id': image_path.stem, **detector.predict(image)}
print(record)
PY
```

`predict` trả `boxes`, `class_ids`, `scores`; caller gắn `image_id` là stem không
có extension. Box float **XYXY 0-based half-open trên kích thước ảnh gốc**;
class `0=D00, 1=D10, 2=D20`; score trong [0,1]. Ba list cùng độ dài, ảnh không
có dự đoán vẫn giữ record với ba list rỗng. JSON cache là list các record.

Raw detections ở đây đã qua **score floor 0.001**, NMS **class-aware IoU 0.5**,
`max_det=100`; chưa lọc bằng cutoff P/R/F1 chính thức.

Dependency inference: source hiện hành `TV3/src/proposed_method/` và
`TV3/requirements-lock-linux-cpu.txt`. Đã kiểm Linux/Python **3.13.18**, CPU:
torch **2.15.0+cpu**, torchvision **0.29.2+cpu**, Ultralytics **8.4.201**,
NumPy **2.5.3**, opencv-python **5.0.0.93**, PyYAML **6.0.3**.
Calibration cần thêm pycocotools **2.0.11**, có trong lock. Dựng môi trường theo
lock/README trên máy nhận; lượt này không cài lại hoặc chứng minh cài sạch/GPU.
Inference không cần tải lại COCO pretrained; pretrained/provenance chỉ cần khi
đối chiếu nguồn khởi tạo.

## 4. Bốn chế độ dùng cùng checkpoint

Mỗi lần đổi chế độ, gọi `set_ablation` với **cả ba cờ tường minh**:

| Chế độ | enable_c_block | enable_clahe | enable_ca | Kết quả |
|---|---|---|---|---|
| Full P | True | True | True | PASS |
| CA OFF | True | True | False | PASS |
| CLAHE OFF | True | False | True | PASS |
| Both OFF | True | False | False | PASS |

Đã strict-load cùng `best.pt` cho từng chế độ và predict lặp trên
Japan_000070 (600×600), Japan_000087 (1024×1024, thuộc train), Japan_000345
(ảnh không có target). Mapping lớp, resize và NMS giữ nguyên; weights và
buffer BatchNorm không đổi. CLAHE OFF trả raw nguyên byte; CA OFF trả P3
identity, không chạy gate. Chỉ đổi CA giữ input/P3 trước CA/P4/P5 nguyên giá trị.
Số box trong JSON minh chứng chỉ kiểm API, không phải số phát hiện đúng.

Đây là **inference-time ablation** của checkpoint được train Full ON, có thể
lệch phân bố. Both OFF vẫn là weights P; không gọi nó là baseline raw được
train riêng. Chưa chạy hoặc chấm E3 chính thức.

## 5. Tiến: đầu vào calibration và blocker cần xử lý

Thư mục bằng chứng mới duy nhất:
`TV3/results/checkpoint_handoff/20261109T172309231651+0700/`.

- `predictions_full_validation18.json`: Full P, đúng 18 ID validation theo thứ
  tự split, giữ ảnh âm, không có cutoff chính thức.
- SHA256 cache: `a04333320f518977cf5fd08c4c9bcd685ae274c1c31b742b945dca753ec777a8`.
- `calibration_input_provenance.json`: hash checkpoint/cache/split/source,
  cấu hình, dependency; `confidence_threshold=null`.
- `verification.json`: metadata checkpoint, từng nhóm ID, kiểm bốn chế độ,
  tương đương preprocessing và fingerprint source TV4 đã đọc.

Tiến nhận cache/provenance, split TV2 và **Development theo layout chuẩn**,
gồm raw/GT mà loader đọc rồi lọc 18 validation; nhận checkpoint/source nếu cần
tái tạo cache. Cache này chỉ là đầu vào calibration, chưa là cache đủ63 của B04.

Đã đọc `TV4/calibrate_p.py`, `TV4/src/evaluator.py`, `runner.py`, `metrics.py`
và `matcher.py`; **không import hoặc chạy script TV4**. Schema TV3 tương thích
validator TV4. Backend khi có dependency là **pycocotools COCOeval bbox**;
version kiểm trong venv TV3 là **2.0.11**. TV4 không khai báo version evaluator
riêng, nên fingerprint file trong `verification.json` xác định source đã đối
chiếu. Khi thiếu pycocotools, TV4 dùng fallback NumPy/Python; Tiến cần xác nhận
backend/version chung, không tự coi fallback tương đương.

**BLOCKED ở TV4/calibrate_p.py:58:**

```python
getattr(s, 'image_id', s.get('image_id'))
```

Python tính `s.get(...)` trước khi gọi `getattr`. Loader TV2 và loader fallback
TV4 trả dataclass; mẫu giả cùng kiểu đã tái hiện
`AttributeError: 'Sample' object has no attribute 'get'`. Tiến cần thay bằng
accessor hỗ trợ attribute/dict (ví dụ cách `_get_attr` trong runner TV4), rồi
chạy calibration. TV3 không sửa source TV4 hoặc chọn threshold thay Tiến.

Lệnh sau **dành cho Tiến sau khi sửa lỗi**, output phải mới; TV3 chưa chạy:

```bash
TV3/.venv/bin/python -B -m TV4.calibrate_p \
  --predictions TV3/results/checkpoint_handoff/20261109T172309231651+0700/predictions_full_validation18.json \
  --data-root TV3/Du_lieu_thu_nghiem \
  --split-json TV2/reports/tv2_development/split.json \
  --output TV4/results/p_calibration/P02_NEW_RUN_AFTER_FIX
```

Script TV4 định nghĩa 12 cutoff ứng viên, tối đa micro-F1, hòa lấy cutoff cao
hơn; xuất `thresholds.csv`, `selection_p.json`. TV3 chưa chạy sweep, chưa tạo
hai file này và chưa chọn 0.25 hoặc cutoff khác.

Sau khi Tiến chốt, TV1/An đọc `chosen_cutoff` từ cùng quyết định đó và truyền
**cùng một giá trị `confidence_threshold` tường minh cho cả bốn chế độ và mọi
tầng**. Runner TV4 hỗ trợ điều này; tránh bỏ trường (default0.25) hoặc đặt
`"auto"` riêng cho mỗi chế độ. Giữ matching IoU0.5, weights, danh sách ảnh,
floor/NMS/max100 và backend giống nhau.

## 6. An/TV1 tiếp nhận và giới hạn

**An:** nhận `best.pt`, source inference hiện hành, lock và tài liệu này;
nhận thêm `training/{training_config.json,dataset_manifest.json,training_result.json,history.jsonl}`,
split TV2, nguồn pretrained và snapshot train gốc khi cần truy vết. Tích hợp
`load_checkpoint`/`predict`, kiểm raw BGR/ảnh1024/ảnh âm; sau quyết định Tiến,
tạo cache đủ63/provenance theo `TV2/docs/p_handoff_contract.md` và nghiệm thu
B04 ở phía TV2. Chưa có cutoff nên không gắn cache18 là `complete` cho B04.

**TV1:** nhận cùng checkpoint/API, bảng bốn chế độ và quyết định cutoff Tiến;
chỉ chạy E3 chính thức sau khi protocol/phiên bản được nhóm chốt. Khóa P04 cuối
còn vướng source hiện hành khác snapshot lúc train và các xác nhận chủ nhiệm;
không sửa snapshot/hash cũ để ép khớp.

Lượt này chỉ kiểm kỹ thuật và xuất input calibration: không train lại, không
tính metric hoặc chạy E1–E4 chính thức, không đọc Evaluation, không đổi nhánh,
commit/push/merge. Kết quả kiểm phạm vi cuối nằm tại `scope_verification.json`
trong cùng thư mục bằng chứng; các thay đổi có sẵn ở đầu lượt được giữ nguyên.
