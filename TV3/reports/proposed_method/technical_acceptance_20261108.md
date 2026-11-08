# Biên bản tự nghiệm thu kỹ thuật và bàn giao TV3 — 08/11/2026

**Kết luận:** P02/P03 đạt kiểm chứng kỹ thuật trong phạm vi TV3; chưa phải
nghiệm thu cuối toàn nhóm. P01 còn thiếu chứng cứ thời điểm; YC06 cần xác nhận
học thuật. P04 **BLOCKED FOR FINAL ACCEPTANCE**. Không tick Sheet, commit,
push, merge, train lại hoặc chạy E1–E4.

## 1. Phạm vi và căn cứ

Yêu cầu: lượt review → sửa lỗi có căn cứ → kiểm chứng → tự nghiệm thu → bàn giao
của Khôi. Đọc source thực tế, không dùng `Codex_Dac_ta_Khoi_CV41.md` làm thuật
toán hiện hành. Ba reviewer subagent nhận ngữ cảnh mới, đọc P01/YC06, P02 và
P03 từ đầu. Hai reviewer cũng triển khai bản sửa trong phạm vi được giao;
review chéo và kiểm chứng của agent chính được tách khỏi tự nhận xét của tác
giả. Đây là review kỹ thuật có AI hỗ trợ, không là phê duyệt của giảng viên.

Căn cứ đã đọc:

- [Sheet hiện hành](https://docs.google.com/spreadsheets/d/1U3eKPJvzB_JJO3hENR_-Q1INyRrexBu0mec9x0Op7AE/edit),
  `Công việc!A9:K20`, `Yêu cầu 41!A5:H10`; bản đọc ở scratch của lượt này.
- [PDF đề bài](../../Computer_Vision%2041.pdf), đặc biệt trang 7;
  [P01 nguyên bản](../../docs/proposed_method/P01_theory.md).
- [Protocol An](../../../TV2/docs/detector_protocol.md),
  [contract P/B04](../../../TV2/docs/p_handoff_contract.md),
  [README TV3](../../README.md).

Sheet vẫn ghi P01/P02 chưa duyệt, P03 đang làm, P04 chưa bắt đầu; M03/M04/R02
chưa bắt đầu và B04 đang vướng. Trạng thái kỹ thuật dưới đây không thay các ô
nghiệm thu đó. Chỉ đọc Development và fixture; không truy cập Evaluation thật,
kể cả metadata. Không sửa split45/18, class0/1/2=D00/D10/D20, seed hay API An.

## 2. Tiêu chí và bằng chứng

| Mã | Tiêu chí | Kết quả | Bằng chứng / giới hạn |
|---|---|---|---|
| P01-01 | Công thức, cơ chế, liên hệ môn học và phần kế thừa/đóng góp | PASS về nội dung kỹ thuật | P01 mục3–5; `clahe.py`, `attention.py`, graph `detector.py`; giả thuyết P3 có nêu giới hạn, không nhận tối ưu đã được chứng minh |
| P01-02 | Dự đoán lưu trước khi triển khai P | NOT VERIFIED | Git chỉ có `7efd664` (05/11/2026 13:49:15 +07) thêm P01 và source P02 cùng commit; không chứng minh thứ tự trước-code |
| P01-03 | Bảo toàn lý thuyết/dự đoán đã đăng ký | PASS | SHA toàn file và đoạn preregistration không đổi; không chỉnh P01 |
| P02-01 | Tái dùng pipeline, đúng graph/API An | PASS | YOLOv8-s; CA22 từ15/P3; Detect23=[22,18,21]; giữ PAN/P4/P5; BGR uint8→XYXY ảnh gốc; floor .001/NMS .5/max100 |
| P02-02 | Guard namespace, manifest, split/ID và cache trước I/O không hợp lệ | PASS trong giả định file không bị thay đồng thời | 50 ca guard; spy metadata/byte I/O trên alias giả; cache GT đối chiếu file YOLO nguồn |
| P02-03 | Train/inference dùng cùng CLAHE tự cài trước resize | PASS | Dùng chung `preprocess`; histogram/cap/redistribution/CDF/LUT/nội suy NumPy; OpenCV CLAHE chỉ làm oracle trong test |
| P02-04 | Có checkpoint fine-tuned thật và strict load/predict | PASS kỹ thuật | Run20 epoch/240 steps; pretrained349 tensor exact, CA riêng; best/last hash; 3 ảnh Development load/predict/feature đối chiếu thật |
| P03-01 | Ảnh từng bước, tên/miền tham số và metadata | PASS kỹ thuật | Export Development mới có raw/L/BGR/letterbox/P3/gate/tensor/config/source hashes; config mặc định và miền khảo sát giữ nguyên |
| P03-02 | Bốn toggle chỉ thay thành phần có chủ đích | PASS kỹ thuật | Cùng checkpoint/weights/BN/resize/NMS; CA OFF identity; đổi CA không đổi input/P3 trước CA/P4/P5; không phải E3 chính thức |
| P04-01 | Inventory và snapshot lịch sử | PASS về integrity/hỗ trợ | 55/55 file bundle lịch sử khớp; inventory hiện có conftest/lock/scripts/source/contracts/dependency TV2 |
| P04-02 | Provenance khi đổi root repo | PASS cho verification đã kiểm | Bind path cũ bằng chuỗi vào root hiện tại, vẫn kiểm hash audit/split/126 nguồn/127 derived; fixture clone không đọc root cũ, manifest/audit/YAML nguyên byte |
| P04-03 | Khóa source/config và bàn giao phiên bản cuối | BLOCKED | Core source khác lúc train nên create candidate bị chặn; M04/B04/protocol và xác nhận nhóm chưa đủ; không nới guard hoặc tạo snapshot mới |
| YC06-01 | Phân biệt kỹ thuật kế thừa, tự cài và đóng góp P | PASS về mô tả/source | CLAHE/CA/YOLO là kế thừa; NumPy CLAHE tự cài; phần thiết kế là phối hợp CLAHE và CA tại P3 |
| YC06-02 | Đủ điều kiện học thuật theo PDF tr7 | CONDITIONAL | Không dùng nguyên CLAHE đóng gói trong production; vẫn cần xác nhận ranh giới đóng góp và minh chứng thực nghiệm, không tự nhận thuật toán mới hoặc điểm trục2 |

PDF trang7 cho phép kế thừa có trích dẫn và thích nghi/kết hợp có lý luận,
nhưng loại phần đóng gói tự làm chính việc khắc phục C khỏi đóng góp được tính
điểm. NumPy CLAHE không tự chứng minh tính mới. Suy luận P3, công thức CA và
giới hạn SNR/texture trong P01 nhất quán source hiện tại. Không có căn cứ buộc
thay kiến trúc hoặc sửa dự đoán.

## 3. Lỗi phát hiện và sửa tối thiểu

| Lỗi | Mức | Trước sửa | Sau sửa |
|---|---|---|---|
| P03/shared safe_path và entry P04 resolve alias trước guard, có thể chạm metadata đích | Cao | P03:7 regression FAIL; P04 entry:6 FAIL, đều dùng fixture giả | Preflight đường tuyệt đối và từng component trước resolve/stat/list/open; từ chối ancestor symlink và namespace Evaluation |
| Cache giữ đúng ảnh nhưng có thể thay class/box hoặc kiểu geometry | Trung bình | 8 ca sửa cache native thật trong fixture FAIL, 2 preservation PASS | Cache cls/bboxes/normalized/format/segments/keypoints phải khớp YOLO float32 nguồn; từ chối sai lệch, không ghi lại cache |
| Manifest/audit chứa root tuyệt đối cũ, verification không dùng được sau di chuyển | Trung bình | 9 FAIL/5 PASS trong nhóm relocation/tampering | 14 PASS; bind layout cố định, không tìm file tùy ý hoặc bỏ kiểm hash; manifest/audit giữ nguyên |
| Inventory gọi exists trên tài liệu symlink trước preflight | Trung bình | 1 FAIL/1 PASS trong regression inventory alias | 2 PASS; preflight file tùy chọn/thư mục trước exists/glob |
| Hướng dẫn hiện hành nói inventory thiếu conftest, lệnh full suite không phù hợp giới hạn | Tài liệu | Mâu thuẫn README/phụ lục và inventory thực tế | Phân biệt snapshot cũ/inventory mới; hướng dẫn test được phép; ghi rõ create đang bị chặn |

Không phát hiện cache nhãn lịch sử thực tế bị sai. Đối chiếu chỉ đọc cache
train45/val18 với từng file YOLO nguồn đều khớp; cache giữ nguyên bytes.
Lỗi cache là khả năng đã tái hiện trong fixture, không phải lý do kết luận
run P02 cũ huấn luyện sai.

## 4. Kết quả kiểm chứng mới

**221 PASS = 216 unit + 5 integration; 0 FAIL, 0 SKIP.** Tổng225 ca hiện hành;
4 ca không chạy theo phạm vi, không được ghi là PASS:

- `test_real_development_manifest_matches_the_frozen_population`: audit này
  kiểm metadata Evaluation thật nên không chạy.
- `test_optimizer_smoke_updates_ca_and_reloads_real_development` và hai ca
  one-epoch fine-tune trong `test_finetune_p.py`: không có căn cứ phải chạy
  optimizer/train lại trong lượt nghiệm thu.

Unit từng module: CLAHE40, audit fixture25, guard50, finetune22, P03 export18,
P04 handoff13, pipeline28, prepare20. Năm integration thực chạy: mapping
pretrained, hai export P03, so sánh CLAHE/checkpoint thật và kiểm source drift
chặn candidate. Test mock/spy chỉ quan sát hoặc chặn I/O; cache fixture đi qua
loader native, integration dùng checkpoint/model thật. Không lấy mock hoặc số
PASS làm bằng chứng accuracy.

Scratch duy nhất của lượt này: `TV3/.cache/acceptance_fc1p4xis/`.
`unit.xml`, `integration.xml` là log test; `development_check/comparison.json`
lưu pixel/timing/predict/feature; `development_check/p03_preview/` là export mới.
Scratch bị Git ignore, cần chia sẻ riêng nếu nhóm muốn đối chiếu.

| Clip | Max/mean abs diff và tỷ lệ khác (L và BGR) trên63 Development | OpenCV ms/ảnh | NumPy ms/ảnh |
|---|---|---:|---:|
| 1 | 0 / 0 / 0 | 2.12 | 21.15 |
| 2 | 0 / 0 / 0 | 2.25 | 21.63 |
| 4 | 0 / 0 / 0 | 2.21 | 21.65 |

Timing median3 lượt sau warm-up, CPU4 threads, BGR→LAB/CLAHE→BGR không I/O;
NumPy khoảng9.6–10 lần OpenCV trong lượt đo này. Không chọn tham số, tính metric
hoặc xem đây là E2. Không bảo đảm bit-exact/timing trên mọi ảnh và mọi máy.

Checkpoint còn hợp lệ để inference đã kiểm: best/last đều
`972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e`,
mỗi file44,774,115 bytes. Pretrained chính thức YOLOv8-s assets v8.4.0,
runtime Ultralytics8.4.201; nguồn/SHA/license giữ trong provenance cũ và README.
History có20 epoch,12 optimizer steps/epoch, loss hữu hạn, chọn best epoch20
theo AP50 validation đã ghi trước; đây là diagnostic chọn epoch, chưa phải
metric Tiến nghiệm thu. Không gọi checkpoint này là vừa train bằng NumPy:
archive xác nhận run07/11 dùng OpenCV CLAHE.

Trên Japan_000070/Japan_000087/Japan_000345, boxes/class/confidence và
input/P3/P4/P5/gates khớp từng phần tử giữa preprocessing cũ/mới; số box
49/22/23 tại floor .001 không phải TP hay điểm chất lượng. Chưa có sai khác
đầu vào trong miền kiểm buộc fine-tune lại; không train lại chỉ để đổi hash.

P01 SHA toàn file giữ
`29a9ba3aa80a88a88c00c0a90c84c02133024edb53ede6d86931d077fa2fd6fc`;
prereg giữ `3bb333040e5cee4e9316f424fe8b31d59af90f52ff4a31b7a3fa48f56af29b1a`.
Commit05/11 chứng minh trước run fine-tune07/11, không chứng minh trước code.

## 5. Relocation và giới hạn bàn giao P04

Verification dùng bản sao đúng layout `TV3/results/dataset_audit/...`,
`TV3/Du_lieu_thu_nghiem/Chia_tap_du_lieu/Development/...` và derived đã nhận.
Đường dẫn trong metadata cũ được xử lý như chuỗi provenance; checksum vẫn là
checksum byte cũ. Không stat/open root máy cũ. Nếu `data.yaml` còn root cũ,
training bị chặn trước dựng model; phải export derived mới từ Development và
audit đã nhận, không sửa YAML/hash cũ. Cài sạch/clone sạch end-to-end trên máy
khác hoặc GPU **NOT VERIFIED**; regression relocation không thay kiểm đó.

Candidate lịch sử `20261108T065500+0700/candidate` có55/55 bundle entries khớp;
candidate.json SHA giữ
`b12e070158de031c724b57e7fb2ea7468275b60104522f391e2c470afacada5e`.
Strict verify checkout tiếp tục báo mismatch; create với nguồn train cũ bị
chặn do core đã đổi. Không tạo candidate mới: quy trình hiện tại chưa chấp
nhận source mới là nguồn train cũ và các điều kiện khoa học còn thiếu. Bằng
chứng pixel/predict tương đương không tự cho phép bỏ guard provenance.

## 6. File thực sự thay đổi trong lượt nghiệm thu này

So với baseline212 file không bị ignore tại đầu lượt (không so riêng với HEAD):

- Source: `src/proposed_method/training.py`, `dataset_guard.py`.
- Script: `scripts/proposed_method/export_p03.py`, `finetune_p.py`,
  `prepare_p_data.py`, `p04_handoff.py`.
- Test: `tests/proposed_method/test_dataset_guard.py`, `test_finetune_p.py`,
  `test_p03_export.py`, `test_p04_handoff.py`, `test_prepare_p_data.py`.
- Hướng dẫn: `README.md`, `docs/proposed_method/P04_handoff.md`.
- Thêm duy nhất biên bản này trong `reports/proposed_method/`.

Các file `clahe.py`, `preprocessing.py`, `attention.py`, `detector.py`, config,
P01 và những file dirty/untracked khác đã có trước lượt không được tính là
thay đổi mới. Không sửa file ngoài TV3. Không sửa artifact lịch sử; đối chiếu
832 file results/weights đã ghi baseline, cùng kiểm bundle55 file riêng.

## 7. Kết luận riêng và giao việc bắt buộc

| Nhiệm vụ | Kết quả kỹ thuật TV3 | Nghiệm thu cuối | Bằng chứng chính | Việc còn thiếu |
|---|---|---|---|---|
| P01 | CONDITIONAL: cơ chế đạt, thời điểm NOT VERIFIED | BLOCKED theo tiêu chí bắt buộc hiện có | P01/source/Git7efd664 | Huy/nhóm xác nhận R01/rubric/E4 và cách xử lý thiếu chứng cứ trước-code |
| P02 | PASS | CONDITIONAL | Checkpoint/hash/history,126 nguồn/127 derived, strict reload/predict/mapping | An tiếp nhận B04; phụ thuộc P01, Tiến xác nhận evaluator/protocol |
| P03 | PASS | CONDITIONAL | Export Development mới, tham số, bốn toggle cùng weights | Bàn giao/tiếp nhận của An/Đạt/Tiến; chưa là kết quả E3 chính thức |
| P04 | PASS phần hỗ trợ; BLOCKED đóng gói/khóa cuối | BLOCKED FOR FINAL ACCEPTANCE | Inventory/relocation, archive nguyên vẹn, source mismatch bị chặn | M04/B04, protocol E3/E4 và provenance cho phiên bản source mới |
| YC06 | CONDITIONAL | CONDITIONAL, chưa được duyệt | PDFtr7/P01/mã CLAHE tự viết/CA và tích hợpP3 | Nhóm/giảng viên xác nhận ranh giới đóng góp; minh chứng thực nghiệm liên quan |

- **An:** nhận source/version, bundle và raw predict; kiểm lại API/bốn toggle,
  ảnh1024/ảnh âm; phối hợp cache B04 đủ63 ID khi protocol được chốt.
- **Tiến:** chốt evaluator/backend/version, cutoff P và cấu hình chọn M04;
  chưa tự nhận M02/M03/M04 hoặc metric nhóm đã nghiệm thu.
- **Đạt:** xác nhận convention XML/tầng/rubric C, protocol và điều kiện cố định
  E3; nhận ảnh trung gian và cấu hình toggle.
- **Huy:** R01/R02, C định lượng, phép tăng C/mức/tiêu chí gãy trước E4;
  cùng nhóm xác nhận YC06 và thiếu chứng cứ thời điểm P01.

## 8. Lệnh tái lập và điều kiện commit

Chạy từ repo root với môi trường/artefact nhận riêng theo README:

```bash
export PYTHONDONTWRITEBYTECODE=1
TV3/.venv/bin/python -B -m pytest TV3/tests -m unit \
  -q -p no:cacheprovider --strict-markers
TV3/.venv/bin/python -B -m pytest TV3/tests \
  -m 'integration and not smoke' \
  -k 'not real_development_manifest_matches_the_frozen_population' \
  -q -p no:cacheprovider --strict-markers
git diff --check
```

Để giữ bằng chứng so sánh thay vì dọn fixture, đặt `P_CLAHE_EVIDENCE_DIR` thành
output **mới** dưới `TV3/.cache` khi chạy integration. Không ghi đè scratch cũ.

Source đủ điều kiện xem xét commit trong phạm vi đã kiểm; staged rỗng, HEAD
`30b87f7c939afabf57e341fc8b834ae5754e310b`, checkout đang **main**. Chưa commit,
chuyển nhánh hoặc thao tác remote. Khôi cần chọn đúng nhánh TV3 và review file
đưa vào commit; có nhiều thay đổi tồn tại trước lượt này, không dùng `git add .`
để gom cả `.agents`/runtime. Dataset/checkpoint/derived/cache/results lớn nhận
riêng, không push GitHub. Git diff sạch whitespace không tự chứng minh source
untracked đã được review; các file đó đã được đọc và kiểm hash theo baseline.

Ba việc quan trọng còn lại: xử lý P01/YC06 với bằng chứng/xác nhận thực;
hoàn tất phụ thuộc/provenance để khóa P04; kiểm cài và tái lập trên máy người
nhận. Không đề nghị thay kiến trúc hoặc cleanup lan rộng.
