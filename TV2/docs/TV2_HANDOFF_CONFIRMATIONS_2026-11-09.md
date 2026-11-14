# Xác nhận từ TV2 để các thành viên làm tiếp

Ngày 09/11/2026, An đã hoàn thành phần chạy baseline, tích hợp checkpoint P, E1 và tài liệu kết quả. Báo cáo này tổng hợp nội dung TV2 đã kiểm được, tài liệu cần lấy và các quyết định chủ nhiệm E2/E3/E4 còn cần chốt. Các ô chưa đánh dấu chưa được xem là xác nhận hoặc nghiệm thu của thành viên đó.

## Các nội dung đã chốt

| Nội dung | TV2 xác nhận |
|---|---|
| Tác vụ | Bounding box, phân biệt D00/D10/D20; suy luận toàn ảnh, giữ ảnh âm đối với ba lớp |
| Dữ liệu | Giữ split 63 Development/27 Evaluation; Development chia nội bộ 45 train/18 validation, seed 42 |
| Evaluation đã dùng E1 | 27 ảnh, 9 ảnh mỗi tầng, 20 dương/7 âm, 42 GT; D00=18/D10=13/D20=11 |
| Tầng tương phản | Đạt xác nhận chia thủ công qua sáng/màu và ranh giới; chưa có ngưỡng định lượng |
| XML | VOC 1-based inclusive → 0-based half-open bằng `(xmin-1,ymin-1,xmax,ymax)` |
| Runner/metric | Nhóm chọn runner An; pycocotools 2.0.11, AP50 chính, AP50–95 và P/R/F1 phụ, IoU matching .5 |
| Confidence P/R/F1 | A=.15, B=.05, C=.10, P=.30; mỗi model một ngưỡng cho mọi tầng |
| Checkpoint P | Khôi xác nhận bản đã nhận, epoch 20, SHA256 `972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e` |
| Suy luận P | Raw BGR uint8; CLAHE LAB/L clip 2, grid 8; LetterBox 640; CA reduction 8 tại P3; floor .001/NMS .5/cap 100 |
| Tích hợp ablation | Đã chạy 18 predict trên 3 ảnh Development; nạp strict, weights/raw không đổi, reset full khớp ban đầu |

Nguồn: [xác nhận nhóm](TEAM_CONFIRMATIONS_2026-11-09.md), [biên bản nhận P](P_HANDOFF_RECEIPT_2026-11-08.md), [báo cáo E1](../reports/tv2_e1_20261109/report.md). Evaluation đã mở theo quyền của An ngày 09/11; khi dùng tiếp, công bố rằng tập này đã được xem.

## Đạt TV1 sử dụng cho E3

**An có thể xác nhận ngay:** checkpoint P nạp và predict được ở full, CLAHE OFF, CA OFF, both OFF qua `PDetector.set_ablation()`. Master OFF khớp both OFF; bật lại full khớp ban đầu. CLI E1 của An giữ full P; runner E3 của Đạt gọi API công tắc rồi `predict(raw_bgr)`, giữ đúng một lần CLAHE.

Đạt lấy [gói E3](../deliverables/TV2_to_Dat_E3_20261109/README.md): manifest 27 ảnh/đường tương đối/hash ảnh/XML, bảng cờ, thông số và biên bản kiểm. Dự đoán full P để đối chiếu ở [predictions/P.json](../reports/tv2_e1_20261109/predictions/P.json).

**Đạt cần chốt thiết kế E3 trước khi chạy:**

- [ ] Dùng đúng 27 ID trong `evaluation_images.csv` hay tập khác; nếu khác, công bố lý do và giữ bốn mode trên cùng tập.
- [ ] Bốn mode giữ cùng YOLOv8-s/checkpoint P; chỉ đổi CLAHE/CA, master giữ ON; không dùng A=YOLOv8-n thay both OFF.
- [ ] Giữ cutoff .30 và các thông số/evaluator trên cho mọi mode/tầng; không chọn ngưỡng riêng theo điểm Evaluation.
- [ ] Báo rõ đây là **ablation inference trên checkpoint đã train full**, chưa đo tác động huấn luyện lại khi bỏ khối.
- [ ] Xuất bảng 4 mode × (ALL + 3 tầng), kèm số ảnh/GT, TP/FP/FN, P/R/F1, AP50/AP50–95, dự đoán và hash cấu hình/weights/source.

Hàng full cùng dữ liệu/cấu hình cần đối chiếu E1 P: AP50=`0.03265593967475221`, AP50–95=`0.016115874497074526`, TP/FP/FN=`2/4/40`. Tầng thấp không có GT D20 nên AP lớp đó là N/A. Nếu có sai lệch kỹ thuật, ghi nguyên nhân trước khi diễn giải ablation.

## Khôi TV3 cung cấp P và các biến thể cho E2

**Đã có xác nhận:** checkpoint full P đã nhận, kiểm checksum/log/source và suy luận thành công. Không cần hỏi lại Khôi rằng An đã nhận hoặc nạp được checkpoint này chưa. Xác nhận checkpoint chưa thay cho kết quả E2 hoặc toàn bộ P04.

**Khôi và người chạy E2 cần chốt:**

- [ ] Danh sách biến thể dùng thật theo [registry TV3](../../TV3/configs/p04_variants.json): clip 1/2/4 và reduction 4/8/16, hoặc ghi rõ thiết kế thay thế đã thống nhất.
- [ ] Với khảo sát train/inference nhất quán, bàn giao checkpoint riêng, config train, split, log và SHA256 tương ứng từng biến thể. Thay clip ở inference trên weights clip 2 cần ghi là can thiệp inference/stress.
- [ ] Reduction khác làm thay kích thước tham số CA; dùng kiến trúc/checkpoint tương ứng, không sửa nhãn config của bundle reduction 8 rồi nhận đã có biến thể mới.
- [ ] Giữ Development để chọn mô hình/tham số; công bố việc Evaluation đã được mở E1 khi thiết kế và báo cáo thí nghiệm sau.

Tiến/Đạt cần nhận weights qua gói riêng từ Khôi. `git pull` cung cấp code/config và bằng chứng nhỏ, không chứa checkpoint hoặc bộ ảnh gốc.

## Tiến TV4 sử dụng evaluator và tổ chức E2

**An xác nhận:** E1 đã dùng cùng pycocotools 2.0.11 cho A/B/C/P. Audit đối chiếu TV4 primary COCO và matching riêng trên 1.948 giá trị, không có sai lệch vượt tolerance; [audit.json](../reports/tv2_e1_20261109/audit.json) và CSV/dự đoán được bàn giao. Quyết định dùng runner An đã có, không cần hỏi lại lựa chọn backend này.

**Tiến cần chốt phần thực hiện/tiếp nhận:**

- [ ] Dùng cùng schema lớp/box/score, floor/cap, quy tắc matching, cutoff và N/A; overall tính lại từ tập gộp, không lấy mean AP từng ảnh hoặc ba tầng.
- [ ] Thống nhất với Khôi biến thể/checkpoint và tập ảnh của E2, giữ các điều kiện còn lại cố định; ghi rõ thay tham số lúc train hay chỉ inference.
- [ ] Xác nhận bảng/biểu đồ và ảnh trung gian E2 sẽ bàn giao cho nhóm, cùng lệnh chạy, hash và các giới hạn so sánh.
- [ ] Ghi nghiệm thu B04/M03 theo sản phẩm thực tế; không tự đánh dấu toàn bộ TV4 đã xong chỉ từ việc evaluator khớp.

Tiến có thể dùng `TV2/replay_e1.py` để tính lại bảng E1 từ nhãn JSON và predictions đã xuất, không cần weights, ảnh gốc hoặc chạy mô hình. Xem [hướng dẫn lấy và dùng bản TV2](GITHUB_HANDOFF.md).

## TV5 sử dụng cho công trình liên quan và E4

**TV2 bàn giao được:** [bảng E1](../reports/tv2_e1_20261109/e1_results.csv), dự đoán, 3 ca lỗi, [Word/PowerPoint](../deliverables/tv2_e1_20261109/README.md) và giới hạn kết luận. AP50 E1 A/B/C/P lần lượt **4.2939%/7.8375%/2.1475%/3.2656%**. P chưa vượt A/B; cả bốn TP0/FN17 tầng thấp tại cutoff đã khóa. Không dùng điểm inner-validation cao hơn thay E1 hoặc kết luận đã xử lý xong tương phản thấp.

**TV5 cần chốt thiết kế/báo cáo E4:**

- [ ] Danh sách ảnh, phép biến đổi và các mức stress; giữ một mức gốc làm mốc đối chiếu E1 khi cùng dữ liệu/cấu hình.
- [ ] Giữ weights/cutoff/evaluator và danh sách ảnh giữa các mức. Biến đổi sáng/tương phản giữ hình học thì dùng nhãn gốc; nếu đổi hình học phải xử lý box tương ứng và công bố rõ.
- [ ] Ghi seed khi có ngẫu nhiên, công thức/giá trị tham số và ảnh trung gian để tái lập; không suy nhãn tầng thủ công là khoảng đo tương phản định lượng.
- [ ] Đưa các hạn chế vào phần viết chung: tập nhỏ, lệch lớp/ảnh âm, A(n) khác P(s), E3 inference chưa thay ablation train lại.

Trạng thái E2/E3/E4 do chủ nhiệm tương ứng xác nhận; báo cáo này ghi phần TV2 hỗ trợ, không tự nghiệm thu các thí nghiệm đó.

## Mẫu phản hồi ngắn để nhóm chốt

- **Đạt:** “Đồng ý/điều chỉnh tập ảnh, bốn mode inference, cùng checkpoint và bộ thông số E3 trong gói An.”
- **Khôi:** “Danh sách biến thể E2 sẽ bàn giao là …; mỗi checkpoint/config/log/SHA nằm tại …; thiết kế train/inference là ….”
- **Tiến:** “E2 dùng evaluator/schema/tập ảnh …; người chạy, bảng/biểu đồ và ngày bàn giao là …; trạng thái M03 là ….”
- **TV5:** “E4 dùng phép biến đổi/mức stress/tập ảnh …; mốc gốc, seed và đầu ra dự kiến là ….”

An còn đọc, diễn tập Q02 và phối hợp ghép/duyệt báo cáo. Các đề nghị/ô chờ bên trên chưa phải lời xác nhận đã nhận từ các thành viên. Nhóm dùng [nhánh TV2 bàn giao](https://github.com/KatoPan625/Computer_Vision_41/tree/tv2/tv3-integration) và tiếp tục làm trong thư mục/nhánh của mình; không reset để lấy bản mới.
