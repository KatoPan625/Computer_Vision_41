# P04 — hỗ trợ E2–E4 và ghi phiên bản P

## Trạng thái hiện tại sau Issue #11

Leader **KatoPan625** đã khóa production P theo [Issue #9](https://github.com/KatoPan625/Computer_Vision_41/issues/9): checkpoint SHA256 `972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e`, clip2/grid8/r8/input640, CLAHE/CA ON, cutoff **0.30**. Hồ sơ chính thức: [P_LOCK.md](P_LOCK.md). **Khóa sau E1, không chọn lại theo Evaluation.** Ngày khóa có hiệu lực: **13/11/2026**, theo [leader xác nhận](https://github.com/KatoPan625/Computer_Vision_41/issues/11#issuecomment-6879378184); hạn 15/11 không phải ngày khóa.

Mốc công bố Issue #9 là **13/11/2026 12:39:07 UTC+07:00** (`created_at=2026-11-13T05:39:07Z`), không phải bằng chứng ngày khóa có hiệu lực. Quyết định yêu cầu E1/E3/E4 giữ cùng bản P, E2 chỉ khảo sát độ nhạy trên Development và không chọn lại P/chạy lại E1. Evaluation đã mở cho E1 ngày 09/11/2026; không lấy mốc này thay ngày khóa. Nguồn API và metadata cập nhật issue được ghi riêng trong P_LOCK.

Quyết định này thay trạng thái “chờ khóa phiên bản” trong hướng dẫn hiện tại; không tự xác nhận toàn bộ nghiệm thu P04/M04/B04/E2–E4. Snapshot Sheet, báo cáo, preregistration P01 và artifact có ngày vẫn giữ nguyên để truy vết.

## Phần hỗ trợ đã triển khai

- Registry `p04_variants.json` mô tả khảo sát P01: clip1/2/4, r4/8/16, bốn toggle inference. Khảo sát train/inference nhất quán cần checkpoint tương ứng; r khác đổi kiến trúc.
- Launcher hiện có nhận PConfig tường minh, giữ mặc định/ngân sách. Không train lại checkpoint khóa.
- Candidate tool đóng gói source/config/checkpoint hash/manifest/split/P01/môi trường/log, kiểm source drift và từ chối ghi đè. Candidate 08/11 là snapshot lịch sử, không phải hồ sơ khóa leader hiện tại.
- Issue #11 bổ sung CLI E2 **inference-only trên Development** cho clip1/2/4 × CA ON/OFF; dùng cùng weights khóa, cutoff0.30. Ngày14/11 đã chạy đủ sáu cấu hình, mỗi cấu hình18 inner-validation, exit0; predictions mặc định clip2/CA ON khớp nguyên bộ cache bàn giao09/11. [Lệnh và bằng chứng](P04_handoff.md#e2-development-inference-only) không mở Evaluation, không tính metric/chọn tham số, không nới guard production P03. Sáu JSON bàn giao có tại `TV3/deliverables/e2_development_20261114/`, không phụ thuộc cache bị ignore.
- CI PR vào `main` chạy unit Python3.13 trên Ubuntu/Windows, kiểm đường `.pt` mới. Windows thật **315 passed, 0 failed, 0 skipped, 0 warnings**, chín integration deselected, tại commit `63a382d8032e40a712004cad1807a012f4a72cc2`; [log](https://github.com/KatoPan625/Computer_Vision_41/actions/runs/43591100828/job/132435801271). Các thay đổi chưa push sau commit đó chưa được Windows CI kiểm.

## Phân biệt khóa production và provenance candidate

`p04_handoff.py create/verify` tiếp tục từ chối khi core source hiện tại khác source run07/11. Giữ source training/snapshot/hash lịch sử; không tạo candidate mới hoặc sửa guard để ép PASS. Các cờ `scientific_freeze=false`, `p04_complete=false` của công cụ candidate không phủ nhận khóa production đã được leader xác nhận; chúng không tự nghiệm thu P04.

Source training nguyên byte (8/8 hash) và ba metadata training được đưa vào [bộ bàn giao source](../../deliverables/p02_training_source_20261107/), đối chiếu tại [index có SHA](../../deliverables/TV3_to_TV2_20261108_verification.json). Git HEAD ghi trong run chỉ khớp5/8 file, nên checkout commit đó riêng lẻ không tái lập đúng source gốc. Không thay hash/P01 hoặc nhận source NumPy hiện tại là source train OpenCV07/11.

## Phần cần phối hợp và nghiệm thu

Tiến xác nhận phạm vi báo cáo M04/E2 và evaluator; An nghiệm thu nhận B04; Đạt/Huy xác nhận phần protocol/nghiệm thu E3/E4 còn thiếu. E1 authorized protocol và E3 manifest đã ghi cùng hash/cutoff; xem đối chiếu trong P_LOCK. Không chọn lại mô hình/cutoff bằng Evaluation hoặc kết luận cải thiện detection từ preview/test kỹ thuật.

| Tiêu chí P04 | Kết quả14/11 | Phần còn chờ |
|---|---|---|
| Ghi checkpoint/config/cutoff và nguồn khóa leader | ĐẠT kỹ thuật | Ngày khóa có hiệu lực CHƯA XÁC MINH; người kiểm tra nghiệm thu |
| Giải thích biến thể và chạy lại clip1/2/4 × CA ON/OFF trên Development | ĐẠT phần TV3 | Tiến nhận/chấm sáu bộ predictions bằng runner đã sửa; không nhận đây là M04 hoàn tất |
| Khảo sát ít nhất ba giá trị tham số CA | CHƯA ĐẠT | Các checkpoint trained hiện có đều r8; không có model r4/r16 hợp lệ, không train lại hoặc ép nạp sai kiến trúc |
| H3/E4 sẵn sàng chạy chính thức | CHƯA ĐẠT | Huy/Tiến/Đạt chốt protocol/rubric/lưới/tiêu chí và xác nhận trước E4; không tự báo thay họ |
| Tái lập source training | ĐẠT đối chiếu8/8 hash | Chưa chạy lại training; máy nhận cần đúng môi trường/data và nghiệm thu provenance |
| Nghiệm thu toàn P04 | CHƯA ĐẠT | Phụ thuộc M04/E4/biên nhận; Sheet Duyệt chưa được người kiểm tra đánh dấu |

Nguồn kế hoạch ban đầu là Sheet `BT lớn`, tab Công việc, hàng20 đọc ngày08/11; [snapshot](../../reports/proposed_method/p04_sheet_snapshot_20261108.json) và [báo cáo hỗ trợ](../../reports/proposed_method/P04_support_20261108.md) lưu trạng thái lúc đó, không thay trạng thái hiện tại trong tài liệu này.
