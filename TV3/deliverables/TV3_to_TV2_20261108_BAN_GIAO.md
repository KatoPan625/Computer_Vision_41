# Bàn giao TV3 cho TV2 — 08/11/2026

Gói này tập hợp các tệp hiện có trong source/workspace TV3 theo ba nhóm yêu cầu trong ảnh. Đây là bản sao để TV2 tiếp nhận và tích hợp; giữ nguyên byte của artifact lịch sử.

## 1. Đối chiếu danh sách yêu cầu

| Yêu cầu | Tệp trong gói | Kết quả kiểm tra khi đóng gói |
|---|---|---|
| `best.pt` đã train, kèm SHA256 | `TV3/results/p02_finetune/20261107T184550+0700/training/best.pt` | Hash khớp `training_result.json`; đọc bundle xác nhận `status=trained`, epoch 20, 240 optimizer steps, EMA FP32 |
| Config/kết quả/history đúng run | `TV3/results/p02_finetune/20261107T184550+0700/training/{training_config.json,training_result.json,history.jsonl}` | 20 dòng epoch 1–20, loss hữu hạn, best epoch 20 |
| Log và lệnh train đúng run | `TV3/results/p02_finetune/20261107T184550+0700/training.log`, `TV3/results/p02_finetune/20261107T184550+0700/command.json` | Giữ nguyên bản gốc; có thêm resolved args, CSV và kiểm checkpoint |
| Nguồn/hash weights khởi tạo | `TV3/reports/proposed_method/p_pretrained_source_20261107.json` và `TV3/weights/pretrained/yolov8s-v8.4.0.pt` | Đã kèm file weights thật; SHA256 khớp provenance và config run |
| Source đúng lúc train | `TV3/results/p04_support/20261108T065500+0700/original_training_source/` | 8/8 file khớp `training_config.json → source_sha256` |
| So sánh CLAHE OpenCV–NumPy | `evidence/clahe_opencv_numpy/comparison.json` | Bằng chứng đã lưu trên 63 ảnh Development, clip 1/2/4; L và BGR khớp từng pixel trong miền đã kiểm |
| P03 | `evidence/clahe_opencv_numpy/p03_preview/` | Metadata + 27 PNG + 3 tensor NPZ của Japan_000070/000087/000345; 30/30 hash khớp metadata |

SHA256 của `best.pt` (44.774.115 bytes):

```text
972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e
```

SHA256 weights khởi tạo (22.588.772 bytes):

```text
1f47a78bf100391c2a140b7ac73a1caae18c32779be7d310658112f7ac9aa78a
```

Nguồn pretrained được ghi trong provenance: https://github.com/ultralytics/assets/releases/download/v8.4.0/yolov8s.pt (assets v8.4.0, license AGPL-3.0).

## 2. Hai phiên bản source cần phân biệt

- `TV3/src/`, `TV3/scripts/`, `TV3/configs/`, `TV3/tests/`, `TV3/docs/`: source hiện tại, có CLAHE NumPy và các kiểm tra đường dẫn/dataset mới.
- `TV3/results/p04_support/20261108T065500+0700/original_training_source/`: tám tệp lịch sử đã lưu và được đối chiếu hash với run train 07/11. Đây là những tệp được ghi hash lúc train, không phải tuyên bố đã có toàn bộ môi trường lịch sử độc lập.
- Checkpoint 07/11 được train với CLAHE OpenCV. Bằng chứng 08/11 kiểm tương đương với NumPy trên Development; không đổi nhãn provenance thành "train bằng NumPy".
- Metadata P03 mới có hash source hiện tại; tám hash đều khớp ở thời điểm đóng gói.

## 3. TV2 tiếp nhận và sử dụng

1. Giải nén vào thư mục riêng. Đọc `MANIFEST.json` để biết đường nguồn của từng tệp. Các tệp trong `evidence/` được chuyển từ cache bằng chứng sang vị trí dễ thấy; nội dung vẫn giữ nguyên.
2. Kiểm toàn bộ tệp từ thư mục gốc gói bằng `sha256sum -c SHA256SUMS.txt` trên Linux, hoặc công cụ SHA256 tương đương.
3. Runtime được ghi nhận là Python 3.13, CPU; dùng `TV3/requirements-lock-linux-cpu.txt` để dựng môi trường trên máy nhận theo `TV3/README.md`. Gói không kèm `.venv`.
4. Chạy Python từ thư mục có cả `TV2/` và `TV3/`. Gói kèm các module TV2 mà TV3 cần để tham chiếu; TV2 đối chiếu trước khi tích hợp với source của mình.
5. Nạp bundle bằng `TV3.src.proposed_method.detector.load_checkpoint`; truyền ảnh raw BGR uint8 vào `predict`. Bundle P là state_dict + metadata riêng, không dùng trực tiếp như checkpoint native của `YOLO(best.pt)`.

Ví dụ inference trên ảnh raw trong P03 đi kèm, sau khi đã cài đúng môi trường:

```python
from pathlib import Path
import cv2
import numpy as np
import torch
from TV3.src.proposed_method.detector import load_checkpoint

torch.set_num_threads(4)
checkpoint = Path('TV3/results/p02_finetune/20261107T184550+0700/training/best.pt')
image_path = Path('evidence/clahe_opencv_numpy/p03_preview/Japan_000087/raw_bgr.png')
image = cv2.imdecode(np.fromfile(image_path, dtype=np.uint8), cv2.IMREAD_COLOR)
if image is None:
    raise ValueError(f'Cannot decode image: {image_path}')
detector = load_checkpoint(checkpoint)
print(detector.predict(image))
```

TV2 có thể dùng `set_ablation(enable_clahe=False)` hoặc `set_ablation(enable_ca=False)` theo contract hiện có. Đọc thêm `TV2/docs/p_handoff_contract.md` và `TV3/docs/proposed_method/P04_handoff.md` trước tích hợp.

## 4. Phạm vi và việc TV2 cần tiếp tục

- Đã có đủ loại bằng chứng trong ảnh. Các con số so sánh CLAHE và log test là kết quả lịch sử được chép lại; lượt đóng gói chỉ kiểm integrity, metadata và hash, không chạy lại train/thí nghiệm hoặc full test suite.
- Metric validation dùng để chọn epoch là diagnostic, chưa phải kết quả đánh giá chính thức. B04/API, evaluator/cutoff và khóa P04 còn chờ tiếp nhận/xác nhận theo báo cáo kỹ thuật đi kèm. Không coi ZIP này là candidate P04 đã khóa cuối.
- Không kèm toàn bộ dataset raw/derived. Đã kèm split, manifest, data.yaml và audit JSON để truy vết. Tái lập trên toàn bộ 63 ảnh cần nhận riêng đúng dữ liệu Development và nhãn. Không đóng gói dữ liệu Evaluation.
- Các đường tuyệt đối máy cũ trong metadata/log/data.yaml giữ nguyên để bảo toàn hash. Khi tái lập, làm theo hướng dẫn relocation trong README TV3; không sửa artifact lịch sử để ép hash khớp.
- Chỉ kèm `best.pt`. `last.pt` đã được kiểm tra có cùng SHA256 với best nên bỏ bản trùng; metadata gốc vẫn ghi cả hai. Không kèm các checkpoint epoch trung gian hoặc smoke/random, fixture test, cache runtime hay venv.

`MANIFEST.json` ghi SHA256 và đường gốc của từng tệp sao chép. `SHA256SUMS.txt` bao phủ mọi tệp trong ZIP trừ chính nó. File `.zip.sha256` nằm cạnh ZIP để kiểm cả gói.
