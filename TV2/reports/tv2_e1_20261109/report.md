# E1 phát hiện vết nứt mặt đường của TV2

An đã chạy E1 trên 27 ảnh Evaluation ngày 09/11/2026 sau khi nhận quyền mở tập này. B đạt mAP@0.5 cao nhất trong bốn cấu hình đã khóa (7,8375%), nhưng còn nhiều báo nhầm. P đạt 3,2656%, chưa cải thiện so với A hoặc B. Tại ngưỡng đã chọn trên Development, cả bốn tuyến bỏ sót toàn bộ 17 khung nhãn ở tầng thấp. Kết quả chưa chứng minh giải quyết được thách thức tương phản thấp.

## Dữ liệu và protocol đã khóa

Đầu ra là khung bao ba lớp D00/D10/D20 trên toàn ảnh. Giữ nguyên split gốc 63 Development/27 Evaluation, ảnh âm, nhãn và tầng. Nhóm phân tầng thủ công bằng độ sáng/màu và độ rõ ranh giới; chưa có chỉ số/ngưỡng tương phản định lượng. XML VOC 1-based inclusive được đổi một lần thành 0-based half-open bằng `(xmin-1, ymin-1, xmax, ymax)`.

| Tầng | Ảnh | Dương | Âm | GT | D00 | D10 | D20 |
|---|---|---|---|---|---|---|---|
| Thấp | 9 | 8 | 1 | 17 | 9 | 8 | 0 |
| Trung bình | 9 | 8 | 1 | 15 | 7 | 3 | 5 |
| Cao | 9 | 4 | 5 | 10 | 2 | 2 | 6 |

Tổng: 27 ảnh, 20 dương, 7 âm, 42 GT (D00=18/D10=13/D20=11). ID và hash ảnh không trùng Development; các ảnh gần nhau theo cảnh/chuỗi chụp chưa được kiểm độc lập về tương quan. Tầng thấp không có D20, trong khi D20 chiếm 6/10 GT tầng cao; phân bố lớp và ảnh âm gây nhiễu khi so tầng.

A=YOLOv8-n raw; B=YOLOv8-n+CLAHE; C=Faster R-CNN ResNet50-FPN; P=YOLOv8-s+CLAHE+Coordinate Attention. Checkpoint chọn trên inner-validation là A12/B5/C3/P20, confidence P/R/F1 A=.15/B=.05/C=.10/P=.30. Một cấu hình mỗi tuyến cho mọi tầng; không huấn luyện, chọn ngưỡng hoặc thay dữ liệu sau khi mở Evaluation. Khởi tạo COCO và lịch sử train được giữ riêng; kiểm artifact không thay cho tái huấn luyện độc lập.

Suy luận dùng floor .001, NMS IoU .5, cap 100/ảnh; COCO bbox pycocotools 2.0.11 tính AP50 và AP50–95. P/R/F1 dùng matching cùng lớp một-một, IoU≥.5 tại cutoff đã khóa. AP giữ score dưới cutoff P/R/F1; lớp không GT ghi N/A. Overall được tính lại trên toàn tập, không lấy trung bình điểm ba tầng.

## Kết quả E1 chính thức của lượt cấu hình này

Các cột metric trong bảng dưới dùng đơn vị phần trăm; TP/FP/FN là số đếm.

| Tuyến | Cutoff | AP50 % | AP50–95 % | P % | R % | F1 % | TP/FP/FN | FP ảnh âm |
|---|---|---|---|---|---|---|---|---|
| A | 0.15 | 4.2939 | 1.9460 | 20.0000 | 2.3810 | 4.2553 | 1/4/41 | 0 |
| B | 0.05 | 7.8375 | 2.5659 | 6.8376 | 19.0476 | 10.0629 | 8/109/34 | 24 |
| C | 0.1 | 2.1475 | 0.7454 | 10.5263 | 9.5238 | 10.0000 | 4/34/38 | 12 |
| P | 0.3 | 3.2656 | 1.6116 | 33.3333 | 4.7619 | 8.3333 | 2/4/40 | 2 |

![mAP50 E1](figures/e1_ap50.png)

B có 8 TP nhưng 109 FP, gồm 24 FP trên ảnh âm. P có 2 TP/4 FP/40 FN; recall 4,7619%. P chưa vượt baseline theo metric chính. Không suy kết quả này thành CLAHE/CA luôn không hiệu quả hoặc các mô hình đã hội tụ tối ưu.

## Kết quả theo tầng và lớp

| Tuyến | Tầng | GT | AP50 % | TP/FP/FN |
|---|---|---|---|---|
| A | Cao | 10 | 1.9086 | 0/0/10 |
| A | Thấp | 17 | 2.0132 | 0/0/17 |
| A | Trung bình | 15 | 7.4285 | 1/4/14 |
| B | Cao | 10 | 6.0820 | 4/54/6 |
| B | Thấp | 17 | 3.9019 | 0/17/17 |
| B | Trung bình | 15 | 12.8067 | 4/38/11 |
| C | Cao | 10 | 1.7075 | 1/10/9 |
| C | Thấp | 17 | 0.1946 | 0/10/17 |
| C | Trung bình | 15 | 5.2731 | 3/14/12 |
| P | Cao | 10 | 0.7013 | 0/4/10 |
| P | Thấp | 17 | 0.0625 | 0/0/17 |
| P | Trung bình | 15 | 15.6823 | 2/0/13 |

![Kết quả theo tầng](figures/e1_by_tier.png)

Ở tầng thấp, A và P không có dự đoán qua cutoff; B có 17 FP, C có 10 FP, cả bốn có FN=17. AP thấp vẫn có thể lớn hơn 0 vì dự đoán score thấp được đưa vào AP. AP của lớp D20 trong tầng thấp là N/A, không thay bằng 0 để lấy mean.

| Tuyến | Lớp | GT | AP50 % |
|---|---|---|---|
| A | D00 | 18 | 0.4841 |
| A | D10 | 13 | 0.0000 |
| A | D20 | 11 | 12.3976 |
| B | D00 | 18 | 0.7429 |
| B | D10 | 13 | 0.3317 |
| B | D20 | 11 | 22.4378 |
| C | D00 | 18 | 0.4547 |
| C | D10 | 13 | 0.0000 |
| C | D20 | 11 | 5.9877 |
| P | D00 | 18 | 0.1315 |
| P | D10 | 13 | 0.0000 |
| P | D20 | 11 | 9.6653 |

## Phân tích ca lỗi thật

[Ba ca lỗi Evaluation](case_analysis.md) kèm ảnh gốc/overlay, GT, dự đoán, IoU, score và nhận xét nhiễu. Chọn trường hợp thất bại của A theo quy tắc được ghi trong hồ sơ ca lỗi; so thêm B/P trên cùng ảnh. Các ca này không dùng để chọn lại tham số. Khung VOC chỉ xác định vùng đối tượng, không phải mask nét nứt.

## Kiểm chứng và giới hạn

Executor đã qua 104 test TV2 trước khi chạy. Audit độc lập đọc lại XML, so TV4 primary COCO và matching riêng: 1.948 phép so sánh, sai số lớn nhất 2.78e-17, không có khác biệt vượt tolerance. 153 đầu vào đã khóa, 18 bản sao source/config/protocol và 54 file Evaluation khớp hash trước/sau. Audit không huấn luyện hoặc suy luận lại mô hình.

E1 chỉ có 27 ảnh, chưa có nhiều seed hoặc khoảng tin cậy; nhãn tương phản chủ quan và lệch lớp/ảnh âm theo tầng. A(n) so P(s) đồng thời khác scale, cách train và thành phần, nên chưa tách được hiệu ứng CLAHE/CA. E2/E3/E4 thuộc phần các thành viên khác; xác nhận checkpoint không tự chứng minh các thí nghiệm đó hoàn thành. Điểm inner-validation trước đây đã dùng chọn epoch/confidence, giữ riêng với E1 này. Sau khi tập đã mở, thí nghiệm cải tiến tiếp theo cần ghi nhận tập này đã được xem và có thiết kế đánh giá mới phù hợp.

## Artifact và tái kiểm

- Protocol có quyền: `TV2/deliverables/E1_authorized_20261109/authorized_protocol.json`, SHA256 `1a465a43f975ecdf2faef9f6ddecc2aac7c72eecd334e07b40179f20307d4b71`.
- Receipt/dự đoán/overlay đầy đủ: `results/tv2_e1_20261109/run01/`.
- Mốc đầu vào: `results/tv2_e1_20261109/frozen_inputs.json` và `snapshot/`.
- Audit: `results/tv2_e1_20261109/independent_audit/audit.json` và `audit_e1.py`.
- CSV tổng/tầng/lớp/từng ảnh, dataset summary và hình đã sao chép vào thư mục báo cáo này. Dữ liệu, weights và runtime results nằm ngoài Git.

Không đổi dữ liệu, split, tầng, nhãn hoặc weights; không làm P/E2–E4 thay các thành viên. Bảng và ca lỗi E1 đã có; phần Word/PPTX cuối và An diễn tập Q02 được ghi trạng thái riêng trong bàn giao.
