# Trạng thái E1 của TV2 ngày 09/11/2026

E1 đã chạy xong sau khi An trả lời “cho phép mở” cho yêu cầu chấm A/B/C/P trên Evaluation. [Kết quả hiện hành](TV2_E1_RESULTS_2026-11-09.md) và [báo cáo đầy đủ](../reports/tv2_e1_20261109/report.md) thay cho trạng thái chờ E1 trước đó.

## Các bước đã thực hiện

- [x] Giữ bounding box D00/D10/D20, toàn ảnh, ảnh âm và split/tầng gốc.
- [x] Nhóm dùng runner An; Khôi xác nhận checkpoint P; Đạt xác nhận tầng thủ công và XML. [Bản ghi nhóm](TEAM_CONFIRMATIONS_2026-11-09.md).
- [x] Chọn checkpoint A12/B5/C3/P20 và confidence .15/.05/.10/.30 trên Development, giữ cố định khi mở Evaluation.
- [x] Kiểm executor riêng bằng dữ liệu tổng hợp; toàn bộ 104 test TV2 đạt.
- [x] Khóa 153 đầu vào và 18 bản sao source/config/protocol tại `results/tv2_e1_20261109/frozen_inputs.json`.
- [x] Ghi quyền của An vào [protocol được cho chạy](../deliverables/E1_authorized_20261109/authorized_protocol.json).
- [x] Chạy A/B/C/P trên đúng 27 ảnh Evaluation: 20 dương, 7 âm đối với ba lớp mục tiêu, 42 GT, 9 ảnh mỗi tầng.
- [x] Lưu predictions/overlay, metric tổng/tầng/lớp/từng ảnh, kiểm hash trước/sau và giữ đủ ảnh âm.
- [x] Audit độc lập: 1.948 giá trị metric khớp trong tolerance, source/checkpoint và 54 file Evaluation không đổi.
- [x] Phân tích 3 ca lỗi thật: Japan_000072, Japan_000100, Japan_000240; giữ nhãn/tầng, không đổi ngưỡng theo ảnh.
- [x] Hoàn thiện [Word 6 trang và slide 9 trang](../deliverables/tv2_e1_20261109/README.md), xem đủ các trang/slide render.

## Kết quả

AP50 A/B/C/P lần lượt 4.2939%/7.8375%/2.1475%/3.2656%. B cao nhất nhưng có 109 FP; P chưa vượt A/B. Cả bốn tuyến TP=0/FN=17 ở tầng thấp. Kết quả không chứng minh đã khắc phục thách thức tương phản thấp.

## Phần tiếp theo

- [ ] An đọc, diễn tập Q02 và ghép báo cáo theo yêu cầu nhóm; tài liệu không tự xác nhận đã diễn tập hoặc nghiệm thu.
- [ ] Ghi nghiệm thu B04/M03 với nhóm nếu cần; không suy thành toàn bộ đầu việc TV4 đã hoàn thành.
- [ ] Đạt chạy E3 theo thiết kế thống nhất. [Gói tích hợp E3](../deliverables/TV2_to_Dat_E3_20261109/README.md) có API đã kiểm, manifest 27 ảnh và thông số đề nghị giữ chung.
- [ ] E2/E4 và hồ sơ chung thuộc các chủ nhiệm tương ứng. Checkpoint/config khác cần tạo mốc và thiết kế đánh giá mới; Evaluation này đã được xem.

## Truy vết

`run01/` trong `results/tv2_e1_20261109/` là output nguyên bản, `independent_audit/` chứa script/audit. Không chạy lại để lựa điểm tốt hơn. CLI `run_detectors.py` vẫn chỉ chấm Development; E1 dùng `run_e1.py` với protocol được cho chạy đã lưu.

Các candidate/inventory trước khi nhận quyền giữ nguyên, cờ false trong đó mô tả thời điểm tạo. `freeze_tv2.py` create cũ chỉ bao phủ ABC; mốc E1 mới bao phủ ABCP và được kiểm bằng verify_freeze. Điểm inner-validation là kết quả chọn tham số, không thay kết quả E1.
