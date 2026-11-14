# Bàn giao TV3 cho TV2 — 08/11/2026

## Cập nhật tiếp nhận 14/11/2026

**P02/P03 ĐẠT kỹ thuật; chưa thay nghiệm thu của chủ nhiệm.** Production P
đã được leader khóa theo [P_LOCK](../docs/proposed_method/P_LOCK.md): checkpoint
SHA256 **`972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e`**,
**cutoff 0.30**, Full ON clip2/grid8/r8/input640. Hồ sơ E1/E3 ghi cùng
checkpoint/cutoff; E4 phải dùng bản khóa khi có protocol, chưa xác nhận E4 đã
chạy. **Khóa sau E1, không chọn lại theo Evaluation.** Ngày khóa có hiệu lực:
**13/11/2026**, theo [leader xác nhận](https://github.com/KatoPan625/Computer_Vision_41/issues/11#issuecomment-6879378184). Các câu chưa có cutoff/còn chờ khóa
ở hồ sơ 08/11 bên dưới là lịch sử và được cập nhật bởi mục này.

**Checkpoint đã có trong Git** tại đường gốc được ghi bên dưới. Các mục khác
của ZIP (source train gốc, full tensor/log/dataset manifest) nhận riêng; clone
repo không tải theo ZIP bị ignore. Không stage/commit/push hoặc chuyển file ra
ngoài trong phần đối chiếu P02/P03 này. Không đổi trọng số/cutoff hoặc chạy lại
training. Sáu lượt inference Development mới thuộc phần P04/E2 được ghi riêng
trong [P04 handoff](../docs/proposed_method/P04_handoff.md#e2-development-inference-only),
không dùng để thay provenance hoặc số liệu run P02/P03 lịch sử.

### Minh chứng P02 và tái lập có giới hạn rõ ràng

Đọc [P02 checkpoint handoff cập nhật](P02_CHECKPOINT_HANDOFF_20261109.md#cập-nhật-tiếp-nhận-14112026--dùng-trước-hồ-sơ-lịch-sử)
cho đường run, snapshot và hướng dẫn nhận. Đã kiểm file/bundle thực tế: đúng
44,774,115 bytes, `trained`, epoch20, 240 optimizer steps, EMA FP32, 366 tensor
hữu hạn, 20 dòng history; kết quả run ghi 8/8 tham số CA cập nhật. 126/126
raw/XML nguồn và 127/127 derived khớp manifest. Đây là integrity/provenance,
không là phép đánh giá accuracy mới.

`training_config.git_head=30b87f7c939afabf57e341fc8b834ae5754e310b`
chỉ khớp 5/8 source hash lúc train. Tám file tại
`TV3/results/p04_support/20261108T065500+0700/original_training_source/`
khớp 8/8; archive này là nguồn đối chiếu byte cho run 07/11. Đã sao nguyên
byte chúng vào [snapshot source P02](p02_training_source_20261107/) cùng
`training_metadata/{training_config.json,training_result.json,history.jsonl}`.
**11 file/67,340 bytes**, giữ cấu trúc đường gốc và metadata lịch sử, đều
không bị ignore và đã được commit trong PR #20. Verification JSON liệt kê từng
đường/hash ở `current_review_20261114.training_source.files`. Source snapshot
này nhận được khi lấy đúng nhánh/commit bàn giao; chưa có biên nhận từ người nhận.
Source hiện tại khác ở launcher `finetune_p.py`, `preprocessing.py`,
`training.py` và dependency `TV2/src/dataset.py`; không dùng checkout revision
đơn lẻ để khẳng định đã tái lập source train. Training dùng CLAHE OpenCV,
production hiện tại dùng NumPy. Giữ snapshot và guard mismatch; không nới
`p04_handoff.py` để ép PASS. Môi trường/đường dẫn tuyệt đối/dataset và source
ngoài tám file vẫn cần kiểm trên máy nhận trước lượt train được ủy quyền.

### P03: đường truy cập thực tế và cách đọc

Tám PNG P03 hiện đã được Git theo dõi ở
[assets của gói P05](p05/assets/), gồm raw/output `Japan_000070`, L trước/sau
`Japan_000087` và raw/output/P3 trước/sau `Japan_000345`. Các file bổ sung
cùng thư mục dưới đây **đã được commit trong PR #20**; người nhận cần lấy
đúng nhánh/commit bàn giao để có đầy đủ:

| File trong `TV3/deliverables/p05/assets/` | Nội dung và giới hạn |
|---|---|
| `P03_metadata_20261108.json` | Bản nguyên byte metadata export 08/11 15:07:38 +07, nguồn NumPy/checkpoint trained; SHA256 `8cd75f0cbef506de10aa6e1607e0fcb83f0188fbc6496286f4c8d21643d87c03` |
| `Japan_000345_{l_before,l_after,letterbox_bgr,gate_h,gate_w}.png` | Bản nguyên byte các bước đã xuất; cùng raw/output/P3 đã có thành chuỗi minh họa đầy đủ cho một ảnh |
| `Japan_000345_tensor_excerpt.npz` | Số tensor thật lấy từ NPZ đã lưu: gate đầy đủ, mẫu input/P3/P4/P5; chỉ là excerpt với chỉ số chính xác trong verification JSON, không thay NPZ đầy đủ |

Metadata nguyên bản có đường cache/đường tuyệt đối của máy xuất và liệt kê cả
30 artifact của ba ảnh; **không phải mọi file đó được đưa vào gói nhỏ**.
Ánh xạ file thật trong gói và hash nằm ở
[`current_review_20261114.p03_shareable`](TV3_to_TV2_20261108_verification.json).
Không sửa đường/hash trong metadata gốc. Trên workspace đã kiểm, 30/30 artifact
gốc và 8/8 source hash preview khớp; không chạy lại export để tạo kết quả đó.

PNG L giữ giá trị uint8; ảnh P3 là `mean(abs(feature), channel)` với cùng
thang tuyến tính trước/sau cho mỗi ảnh; PNG gate là trung bình kênh, thang
[0,1] → [0,255]. Màu/sáng feature không là ảnh mặt đường phục hồi và không
chứng minh detection tốt hơn. NPZ dùng `numpy.load(path, allow_pickle=False)`;
excerpt giữ dtype float32 gốc, không lượng tử hóa hoặc tạo gate giả.

Full P03 (27 PNG + 3 NPZ) đã có trong ZIP lịch sử dưới
`TV3_to_TV2_20261108/evidence/clahe_opencv_numpy/p03_preview/` với metadata của
lượt export cũ trong ZIP. ZIP hiện khớp hash/kích thước gốc và CRC; không sửa
hay đóng gói lại ZIP để ghép metadata mới. Cache cục bộ không tự đến máy nhận.
Nếu cần toàn tensor của cả ba ảnh, người gửi/người nhận phải xác nhận nhận
ZIP cùng checksum riêng; chưa có biên nhận truyền file trong lượt này.

### Chủ nhiệm còn cần xác nhận

- **An:** xác nhận nhận đúng checkpoint/source và tích hợp B04 độc lập theo contract.
- **Tiến/Đạt:** xác nhận tiếp nhận P03, backend/protocol và phần thuộc chủ nhiệm;
  cutoff production 0.30 đã khóa, không sweep/chọn lại từ Evaluation.
- **Sheet:** P02 hàng14, P03 hàng15, hạn15/11/2026; `Duyệt=false` theo snapshot
  đã đối chiếu. ĐẠT kỹ thuật không tự thay duyệt chính thức.

Kết quả Windows native **315 passed/0 failed/0 skipped** chỉ áp dụng commit
**`63a382d`** đã báo cáo. JSON dưới đây giữ nguyên mọi trường kiểm ZIP ngày
08/11, thêm trường hiện tại tách phạm vi; `status=PASS` gốc không là chứng nhận
nghiệm thu hiện hành. Lượt này chỉ đọc lại hash/metadata/tensor, không chạy
suite, inference, training hay chấm lại metric.

## Hồ sơ đóng gói lịch sử ngày 08/11/2026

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
