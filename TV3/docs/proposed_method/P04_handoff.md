# P04 — hỗ trợ E2–E4 và khóa bản ứng viên P

Ngày 08/11/2026, TV3. Đây là bàn giao **candidate**, chưa phải phiên bản P cuối
được nhóm nghiệm thu. Khôi xác nhận chưa có M04/E3/E4 chính thức; chỉ hoàn thiện
phần độc lập, không tự đặt protocol còn thiếu.

## Căn cứ Sheet và trạng thái

[Sheet trực tuyến](https://docs.google.com/spreadsheets/d/1U3eKPJvzB_JJO3hENR_-Q1INyRrexBu0mec9x0Op7AE/edit)
là nguồn chính; [snapshot đọc trực tiếp](../../reports/proposed_method/p04_sheet_snapshot_20261108.json)
được đối chiếu trong phiên 08/11/2026:

| Mục | Nội dung / trạng thái quan sát |
|---|---|
| Dòng 20 — P04 | **Hỗ trợ E2–E4 và khóa phiên bản P** |
| Sản phẩm P04 | **Giải thích tham số/biến thể; sửa lỗi trên dev; ghi phiên bản, cấu hình và dự đoán trước đánh giá.** |
| Hạn / phụ thuộc | **19/11** / **P03, M04** |
| P03 | **Đang làm** |
| M03 / M04 / R02 | **Chưa bắt đầu** / **Chưa bắt đầu** / **Chưa bắt đầu** |

YC03 giới hạn phát triển trên Development; YC08 cần ít nhất ba giá trị cho mỗi
kỹ thuật chính; YC09 chỉ bật/tắt khối C, giữ các điều kiện khác; YC10 cần dự đoán
trước cho C có kiểm soát và đối chiếu điểm gãy quan sát. Có tài liệu/source trong
repo không thay cho trạng thái hoặc nghiệm thu trên Sheet. P03/M04 chưa xong nên
chưa thể xác nhận hoàn tất phụ thuộc P04. Không sửa Sheet.

## Hợp đồng có sẵn và phần còn chờ

- [TV2 contract](../../../TV2/docs/p_handoff_contract.md) yêu cầu hàm load và
  `predict(image_bgr)`: raw BGR uint8, không nhận XML/GT;
  box XYXY half-open trên ảnh gốc; D00/D10/D20=0/1/2; floor 0.001, NMS 0.5,
  max 100. CLAHE chỉ áp một lần. Runner TV2 nhận cache P để score, chưa có
  inference `--model P`. Cache `complete` cần đủ 63 ID, hash và config được chốt;
  không tạo cache hoàn chỉnh hoặc mượn confidence của baseline ở bước này.
- [TV4 README](../../../TV4/README.md) có API metric và mô tả ghép nhãn;
  E2 còn ghi “Kế tiếp”, chưa thấy runner chung/protocol E2 chính thức trong
  thư mục. [Protocol TV4](../../../TV4/docs/evaluation_and_matching_protocol.md)
  là căn cứ kỹ thuật để Tiến đối chiếu, không thay xác nhận M03/M04 live.
- Backend đã dùng để chọn epoch P là
  `TV2/src/detector_metrics.py`, được import trong
  `TV3/scripts/proposed_method/finetune_p.py`; fingerprints nằm trong
  [minh chứng fine-tune](../../reports/proposed_method/p02_finetune_verification_20261107.json).
  `TV4/src/evaluator.py` là implementation riêng, có fallback khi thiếu
  pycocotools. Chờ Tiến chốt nguồn/backend/version dùng chung; không tự đổi
  backend hoặc nhận hai implementation đã nghiệm thu tương đương.
- [TV1 README](../../../TV1/README.md) và [TV5 README](../../../TV5/README.md)
  hiện là chỗ nhận bàn giao, chưa có source/protocol E3/E4 của chủ nhiệm tương
  ứng. Các đề nghị E4 trong P01 vẫn là dự thảo, không coi là protocol đã duyệt.

## Candidate và các biến thể được hỗ trợ

**Cập nhật tự nghiệm thu kỹ thuật 08/11/2026:** candidate dưới đây là snapshot
lịch sử, không đại diện cho checkout sau cleanup/CLAHE NumPy/sửa guard.
Inventory hiện đã bao phủ `tests/conftest.py`, requirements lock và dependency
TV2. Hash snapshot cũ được giữ nguyên. `verify` đối chiếu checkout hiện tại sẽ
báo source mismatch; `create` với run cũ vẫn từ chối core source đã thay đổi.
Không sửa hash hoặc bypass guard để đóng gói. Xem
[biên bản kỹ thuật](../../reports/proposed_method/technical_acceptance_20261108.md)
để phân biệt khả năng dùng checkpoint, readiness bàn giao và nghiệm thu cuối.

Candidate hiện có: YOLOv8-s, CA22 từ P3/node15, Detect23=[22,18,21], CLAHE LAB/L
clip2/grid8 trước resize, r8, imgsz640, cả hai khối ON. Bundle thật:
`TV3/results/p02_finetune/20261107T184550+0700/training/best.pt`, SHA256
`972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e`.
Nguồn, ngân sách 20 epoch/seed 42/45 train–18 val, selector, version và giới hạn ở
[báo cáo fine-tune](../../reports/proposed_method/P02_finetune_20261107.md).
AP validation đã dùng chọn epoch là tuning diagnostic; confidence P còn chờ.

Theo [P01 mục 6.1](P01_theory.md), danh mục E2 có **năm cấu hình duy nhất**,
không phải chín tổ hợp factorial. Mỗi lượt chỉ đổi một yếu tố; giữ grid8,
imgsz640, split/seed/ngân sách/khởi tạo/optimizer/augmentation/selector.

| Cấu hình | clipLimit | r / bottleneck C=128 | Điều kiện trước E2 |
|---|---:|---:|---|
| Candidate gốc | 2 | 8 / 16 | Đã có checkpoint fine-tuned; chờ protocol/tiếp nhận |
| Clip thấp | 1 | 8 / 16 | Cần fine-tune với clip 1 nhất quán train/inference |
| Clip cao | 4 | 8 / 16 | Cần fine-tune với clip 4 nhất quán train/inference |
| CA rộng | 2 | 4 / 32 | Kiến trúc riêng, train và strict-load checkpoint r4 |
| CA hẹp | 2 | 16 / 8 | Kiến trúc riêng, train và strict-load checkpoint r16 |

Chỉ đổi clip lúc inference là stress test khác với E2 train/inference nhất
quán. Không nạp r4/r16 vào bundle r8 hoặc tự sửa config bundle. Khảo sát grid là
tùy chọn riêng trong P01; không thêm để thay clip/r hay mở rộng phạm vi hiện tại.

Ba biến thể toggle dưới đây cùng candidate gốc tạo bốn chế độ E3. Tất cả dùng
**cùng checkpoint đã train**, không train lại, không thay YOLOv8-s bằng baseline
A YOLOv8-n; giữ dữ liệu/resize/NMS/cutoff khóa chung.

| Biến thể thêm | CLAHE | CA | API hiện hữu |
|---|---|---|---|
| `ca_off` | ON | OFF | `set_ablation(enable_c_block=True, enable_clahe=True, enable_ca=False)` |
| `clahe_off` | OFF | ON | `set_ablation(enable_c_block=True, enable_clahe=False, enable_ca=True)` |
| `both_off` | OFF | OFF | `set_ablation(enable_c_block=True, enable_clahe=False, enable_ca=False)` |

Bật lại đầy đủ bằng cả ba cờ `True`. Master OFF buộc bypass cả CLAHE và CA;
CLAHE OFF giữ raw nguyên giá trị, CA OFF là identity. Đây là ablation inference,
có thể lệch phân bố vì checkpoint được train ON; không suy thành hiệu ứng train
lại. Source: `TV3/src/proposed_method/detector.py`, `preprocessing.py`,
`inspection.py`; preview dùng `TV3/scripts/proposed_method/export_p03.py`, chỉ
đổi toggle khi kèm checkpoint. Không viết runner/metric E2–E4 khác.

## Điểm cần chủ nhiệm xác nhận trước khóa cuối

- **Tiến:** chọn chính xác nguồn evaluator/backend/version và protocol M04/E2
  nào; chọn confidence P trên đúng 18 inner-validation theo quy tắc nào rồi khóa
  chung cho E3? Đối chiếu `TV2/docs/detector_protocol.md`,
  `TV2/src/detector_metrics.py`, `TV4/src/evaluator.py`,
  `TV3/configs/p_finetune_requirements.json`. Không tự dùng mặc định 0.25.
- **Đạt:** xác nhận convention XML/tầng dữ liệu và protocol E3 cùng checkpoint,
  danh sách ảnh, cutoff, điều kiện cố định, bằng chứng toggle/hash nào? Đối chiếu
  `TV2/docs/detector_protocol.md`, `TV1/README.md`, P01 mục 6.2 và API trên.
- **Huy/nhóm:** cung cấp R01/R02 và chốt C định lượng, phép tạo mức C, lưới mức,
  lát cắt/mẫu pixel, tiêu chí điểm gãy trước chạy E4? Đối chiếu `TV5/README.md`
  và P01 mục 6.3/H3. Không lấy bbox làm mask nứt hoặc bịa alpha gãy; chưa triển
  khai phép stress/tiêu chí mới khi thiếu xác nhận.
- **An:** nhận artifact/code/version bằng cách nào và độc lập nghiệm thu load,
  raw predict, ảnh 1024 px/ảnh âm, tái lập cache B04 theo config Tiến chốt? Đối chiếu
  `TV2/docs/p_handoff_contract.md`, báo cáo fine-tune và
  `TV3/src/proposed_method/detector.py`. Bundle/results bị Git ignore, cần chia
  sẻ riêng; có checkpoint không đồng nghĩa đã tích hợp runner.

Giữ nguyên toàn [P01](P01_theory.md), đặc biệt mục 6.3 và đăng ký trước mục 8;
snapshot/hash mới chỉ khóa bản hiện tại, không chứng minh đã có Git commit trước
train. Chỉ ghi khóa **candidate** và những xác nhận thực sự đã nhận. Chưa khóa
khoa học cuối, chưa kết luận P tốt hơn baseline hoặc E2–E4 hoàn tất; không mở
Evaluation, chạy train khảo sát/E1–E4, commit/push hoặc sửa phần thành viên khác.

## Lệnh hỗ trợ và cách tích hợp

Chạy từ repo root, dùng venv TV3. Registry `TV3/configs/p04_variants.json`
được mở rộng thành tám file PConfig đầy đủ. Không có vòng sweep hay runner mới.
Các ô chưa xác nhận trong `TV3/configs/p04_integration_contract.json` để `null`;
không điền confidence/mức C giả. Khi có xác nhận, cập nhật bằng nguồn cụ thể,
tạo candidate mới và để người phụ trách xét nghiệm thu; công cụ này luôn giữ
`p04_complete=false`, không có lệnh tự khóa khoa học cuối.

Lệnh `create` bên dưới chỉ dùng khi source/checkpoint/provenance thỏa guard.
Ở checkout hiện tại với run 07/11, nó **bị chặn đúng chủ đích**; không chạy train
lại chỉ để làm candidate PASS. Khóa cuối còn chờ M04/B04 và protocol nhóm.

```bash
TV3/.venv/bin/python -B TV3/scripts/proposed_method/p04_handoff.py create \
  --training TV3/results/p02_finetune/20261107T184550+0700/training \
  --training-source TV3/results/p04_support/20261108T065500+0700/original_training_source \
  --output TV3/results/p04_support/my_new_candidate
TV3/.venv/bin/python -B TV3/scripts/proposed_method/p04_handoff.py verify \
  --output TV3/results/p04_support/my_new_candidate
TV3/.venv/bin/python -B -m pytest TV3/tests \
  -m 'unit or (integration and not smoke)' \
  -k 'not real_development_manifest_matches_the_frozen_population' \
  -q -p no:cacheprovider --strict-markers
```

Output phải chưa tồn tại. `candidate.json` ghi source/config/hash/phiên bản,
checkpoint thật, split45/18, P01 và danh mục biến thể. Source hiện tại được sao
vào `snapshot`, source thật của lần train gốc vào `training_source`, metadata/
history/log vào `training_metadata`. Checkpoint và dataset lớn chỉ tham chiếu
bằng path/hash: chia sẻ riêng cùng artifact gốc cho An. `verify` cần source,
dataset và môi trường khớp bản đã ghi; kiểm cả file đang dùng lẫn bản sao, không là chữ
ký chống sửa manifest hay bằng chứng nghiệm thu. Thay source/config/package cần
candidate mới, không sửa snapshot cũ. Launcher P04 có thêm tùy chọn nhưng source
train ngày07/11 được giữ đúng hash riêng, không gán source mới cho run cũ.

Sau khi Tiến chốt M04/ngân sách, một cấu hình train dùng lại launcher hiện có:

```bash
TV3/.venv/bin/python -B TV3/scripts/proposed_method/finetune_p.py \
  --data TV3/derived/p02_development_v1 \
  --pretrained TV3/weights/pretrained/yolov8s-v8.4.0.pt \
  --p-config TV3/results/p04_support/my_new_candidate/variants/reduction_4.json \
  --epochs 20 --imgsz 640 --batch 4 --seed 42 \
  --output TV3/results/p04_support/my_new_r4_training
```

Lệnh trên là hướng dẫn, chưa chạy khảo sát này. Không thay 20epoch/640 thành kết
quả test1epoch/64. CLI từ chối OFF khi train và từ chối imgsz không khớp JSON;
P03 export tiếp nhận file toggle cùng API cũ, chỉ được đổi boolean khi kèm
checkpoint. An load `best.pt` bằng API README mục 7–8; Tiến nhận registry và
nguồn metric; Đạt dùng các file toggle; Huy cung cấp protocol trước khi tạo
biến đổi C. Các test dùng optimizer/Development thật ở kích thước64 trong thư
mục tạm và xóa sau test, chỉ kiểm lifecycle, không chứng minh chất lượng E2.
