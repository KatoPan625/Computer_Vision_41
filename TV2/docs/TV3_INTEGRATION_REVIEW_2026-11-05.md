# Tiếp nhận TV3 và tích hợp TV2 — 05/11/2026

Đã nhận source từ `origin/TV3`, commit `7efd664aa3f1738a4837454d851caa1ffd3af7bd` (`TV3: ban giao P01 va P02 ky thuat`). Nhánh local hiện tại là `tv2/tv3-integration`, dựa trên commit đó; `main` vẫn ở `4cf332f`. Chưa commit/push phần tích hợp mới. Không sửa source/test của Khôi trong lượt này.

**B04 chưa hoàn tất.** An xác nhận Khôi mới push code, chưa gửi checkpoint P fine-tuned/log riêng. Không có metric chất lượng P hoặc E1 mới. Kết quả18 ảnh inner-validation Development hiện có không phải E1 chính thức.

## Đã nhận và kiểm tra

- P01 có mô tả C/F/P, công thức CLAHE/Coordinate Attention, nguồn kế thừa, giả thuyết và thiết kế E2/E3/E4. Có tài liệu để review, chưa thay nghiệm thu nhóm hoặc số liệu thực nghiệm.
- P02 có PModel, load/save bundle, API predict, công tắc ablation, dataset/trainer và kiểm thử kỹ thuật. README của Khôi xác nhận weights ngẫu nhiên, chưa có checkpoint fine-tuned; vòng train/EMA/resume đầy đủ chưa được kiểm chứng.
- Graph giữ node0–21 YOLOv8-s, chèn CA22 trên P3, Detect23 nhận `[22,18,21]`; P4/P5 và đường PAN giữ nguyên.
- CLAHE dùng LAB/L, clip2, grid8×8 trước resize; suy luận nhận raw BGR uint8 và trả box XYXY về kích thước ảnh gốc, D00/D10/D20=0/1/2, floor.001/NMS.5/cap100.

Không chạy audit/converter trên dữ liệu thật của TV3: audit đó có kiểm đường dẫn/stat Evaluation, ngoài phạm vi hiện được phép. Các tên Evaluation xuất hiện trong test là thư mục giả do test tạo.

## TV2 đã làm tiếp

`TV2/run_detectors.py evaluate --model P --checkpoint <bundle-P-đã-train> --output <thư-mục-mới>` đã có đường gọi source Khôi. Đây là cú pháp có placeholder; chưa có checkpoint thật để chạy chấm chất lượng P. `train` vẫn chỉ hỗ trợ A/B/C.

Runner truyền raw BGR trực tiếp cho P, không áp CLAHE bên TV2. Bộ chặn từ chối:

- Checkpoint `technical_only` hoặc định dạng/class không đúng API TV3.
- Thiếu dict `training_metadata`, `inner_split` không đúng danh sách45/18 đã khóa, hoặc `evaluation_used` khác boolean `false`.
- Metadata không ghi được thành JSON hữu hạn, tránh lỗi xuất provenance sau khi đã xuất metric.
- Cấu hình tắt master/CLAHE/CA: đó là ablation, không phải P đầy đủ.

Metadata đầu ra lưu P config thật, training metadata, hash ba source inference, checkpoint và predictions; `training_provenance_verified=false`. **Đây là kiểm khai báo và hợp đồng; không chứng minh checkpoint đã train đúng.** An/Tiến còn đối chiếu log, nguồn khởi tạo và quy tắc chọn epoch. Ngưỡng0.25 mặc định chưa được chọn tối ưu cho P; cần khóa cutoff P trên Development trước E1.

Chi tiết schema ở [hợp đồng P](p_handoff_contract.md). Không thay số liệu/checkpoint/config A/B/C hoặc split/tầng/XML.

## Kiểm chứng đã chạy

| Kiểm tra | Kết quả |
|---|---|
| TV2 trước thay đổi | 71/71 unittest đạt |
| TV2 sau tích hợp | **77/77 unittest đạt**, gồm6 test mới cho P; đã thấy test CLI/loader và metadata JSON thất bại trước khi sửa rồi chạy đạt |
| TV3 pipeline riêng | 28 passed,1 deselected; loại test optimizer dùng Development thật |
| TV3 synthetic, môi trường ban đầu | 50 passed,20 failed,2 deselected; nguyên nhân chung thiếu `tzdata` trên Windows |
| Sau cài timezone, UTF-8, trong sandbox | 64 passed,6 failed,2 deselected; lỗi tạo link và giả định tên file phân biệt hoa thường |
| Chạy lại synthetic với quyền filesystem rộng hơn | **66 passed,4 failed,2 deselected**,0 warning; hai hardlink fixture đã chạy đạt |
| P kỹ thuật trên4 ảnh Development | Hai lượt/ảnh khớp, raw không bị sửa, preprocessing đúng một lần và CLAHE khớp TV2; quality loader từ chối random bundle |

Đã cài duy nhất `tzdata==2026.6`, đúng pin có trong `TV3/requirements-lock-linux-cpu.txt`; chưa sửa requirements của Khôi hoặc cài lại toàn bộ môi trường. Python dùng3.13.15/pytest9.1.1; Khôi khóa pytest9.2.0 nên không tuyên bố tái lập đúng toàn bộ môi trường Linux. Python giải thích nhu cầu timezone trên Windows ở [tài liệu zoneinfo](https://docs.python.org/3.13/library/zoneinfo.html#data-sources).

Log local trong `.cache/`: `tv2_before_tv3_20261105.log`, `tv2_p_red_20261105.log`, `tv2_p_json_red_20261105.log`, `tv2_p_final_20261105.log`, `tv3_review_tests_20261105b.log`, `tv3_review_tests_20261105_utf8.log`, `tv3_review_tests_20261105_permissions.log`. Các log/runtime không được đưa vào Git theo quy ước repo.

### Bốn test TV3 còn thất bại

1. `test_dataset_audit.py::test_evaluation_alias_with_another_name_cannot_expose_original_content[symlink]`.
2. `test_prepare_p_data.py::test_source_alias_is_rejected_without_opening_evaluation[symlink]`.
3. `test_prepare_p_data.py::test_development_directory_alias_is_blocked_before_reading_content`.
4. `test_dataset_audit.py::test_ambiguous_xml_pairing_is_an_error_and_not_an_empty_success`.

Ba test đầu không tạo được symlink (`WinError1314`) trước khi chạy guard. Test thứ tư tạo `dev.xml` và `dev.XML`; trên Windows không phân biệt hoa thường, file sau ghi đè file trước nên không tạo được tình huống mơ hồ. Chưa kiểm chứng được bốn tình huống này tại máy An, không đổi chúng thành pass/skip. Hai real-data test được loại tường minh: `test_real_development_manifest_matches_the_frozen_population`, `test_optimizer_smoke_updates_ca_and_reloads_real_development`; chúng cần artifact dẫn xuất riêng của TV3 và không cần cho consumer inference hiện tại.

Warning giải mã cp1252 ở test subprocess biến mất khi đặt `PYTHONUTF8=1`; không sửa assertion hoặc cơ chế guard để làm test đạt.

### Bằng chứng chạy kỹ thuật trên ảnh thật

Artifact local: `results/tv2_tv3_integration_20261105/technical_contract.json`; script tái kiểm `verify_contract.py` cùng thư mục. Script ghi report exclusive, cần chọn output mới nếu chạy lại; giữ bundle kỹ thuật đã có. Bundle do lượt review tạo từ seed42, không phải checkpoint Khôi bàn giao hoặc mô hình đã train.

| ID Development | Kích thước | Vai trò | Số box ngẫu nhiên/lượt |
|---|---|---|---:|
| Japan_000006 | 600×600 | Ảnh dương | 100 |
| Japan_000018 | 600×600 | Ảnh dương | 100 |
| Japan_000218 | 600×600 | Ảnh âm | 100 |
| Japan_000087 | 1024×1024 | Kiểm tọa độ ảnh lớn | 100 |

Mỗi ảnh chạy hai lượt giống nhau; box hữu hạn, nằm trong ảnh, score/class/cap hợp lệ. Các box này chỉ dùng kiểm giao tiếp, **không tính AP/P/R/F1** và không biểu diễn chất lượng phát hiện nứt. Kiểm đủ63 ảnh Development/XML và dữ liệu dẫn xuất trước/sau bằng `ensure_data`; tất cả vẫn khớp manifest. Lần chọn mẫu đầu chưa có ảnh âm nên preflight dừng; lần chính thức thay bằng Japan_000218, không thay dữ liệu/split.

Bundle kỹ thuật SHA256: `5203dabc427cf03dba62b99731bde4830d2969d4e04ae0098532459f058138bd`. Không dùng bundle này cho báo cáo chất lượng hoặc làm P cuối.

## Phát hiện cần Khôi sửa hoặc bổ sung

1. **Guard nguồn train trỏ sai thư mục cho bố cục repo hiện tại.** `TV3/src/proposed_method/training.py:19` đặt `RAW_DATA` tại `TV3/Du_lieu_thu_nghiem`, còn dữ liệu gốc trên máy An ở root `Du_lieu_thu_nghiem`. Vì vậy guard có thể bỏ lọt dữ liệu gốc root. Ultralytics vẫn có thể ghi label cache dù `cache=False` chỉ tắt image cache. Khôi cần bảo vệ đúng nguồn/giới hạn input vào derived trước khi dùng trainer. TV2 chỉ gọi inference, không chạy trainer trên nguồn để thử lỗi này.
2. **Yêu cầu Windows thiếu timezone.** Thêm dependency có điều kiện `tzdata==2026.6; sys_platform == "win32"` vào requirements TV3 để người khác không lặp20 lỗi thiếu timezone. Điều chỉnh test link/case và encoding phù hợp nền tảng, ghi rõ trường hợp cần quyền hệ thống.
3. **Chưa có P fine-tuned/provenance.** Cần bundle trained, SHA256, nguồn weights s đã kiểm hash, config/lệnh/log train, seed/augmentation, danh sách45/18 và quy tắc chọn checkpoint bằng metric chung. Metadata `trained` có thể tự khai, không thay các artifact này.
4. **Chưa có P03/intermediates hoàn chỉnh hoặc số E2–E4.** E2 đề xuất clip1/2/4 và reduction4/8/16. E3 inference ON/OFF cùng checkpoint là thiết kế hợp lệ nhưng phải nêu lệch phân bố; A(n) so P(s) không tách được hiệu ứng CA/CLAHE. E4 còn dự thảo tiêu chí C, lát cắt/mẫu, stress và điểm gãy; khóa trước khi chạy tiếp.
5. **Bằng chứng dự đoán trước thực nghiệm còn hạn chế.** Git commit hiện chứa P01 và source cùng lúc; timestamp/hash không tự chứng minh P01 có trước code. Giữ nguyên lịch sử, bổ sung bằng chứng độc lập nếu có; không tạo mốc hồi tố.

CLAHE phù hợp hướng kỹ thuật truyền thống theo đề41; dùng YOLO/CA không tự chứng minh đóng góp xử lý C của nhóm. Báo cáo cần chỉ ra phần thích nghi/kết hợp tự thiết kế và kiểm chứng bằng thí nghiệm. Không suy diễn rằng đề bắt viết lại OpenCV.

## Bước tiếp và giới hạn

Khôi hoàn thiện trainer và giao checkpoint/log; An kiểm reload/suy luận/tái lập P trên Development, Tiến nghiệm thu evaluator/cutoff chung. Sau E2/protocol cuối, khóa source/config/checkpoint trước khi xin An mở E1. Chưa đủ đầu vào thì giữ B04 đang vướng, không tick hoàn tất chỉ vì đã nhận source.

Không huấn luyện lại A/B/C, không triển khai/train P thay Khôi, không đọc/chạy Evaluation thật, không sửa dữ liệu/split/tầng/nhãn, không merge/push tích hợp hoặc nhắn nhóm. Word/PPTX04/11 vẫn là sản phẩm Development tại mốc cũ; đọc tài liệu này để biết trạng thái bàn giao mới. Chưa kiểm cài sạch hoặc vòng huấn luyện P đầy đủ.
