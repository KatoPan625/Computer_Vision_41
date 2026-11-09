# Q02 câu hỏi bảo vệ phần TV2

Bản hiện hành sau E1 ngày 09/11/2026. An luyện tập dựa trên [báo cáo](../reports/tv2_e1_20261109/report.md), [ca lỗi](../reports/tv2_e1_20261109/case_analysis.md) và [bộ Word/slide](../deliverables/tv2_e1_20261109/README.md).

1. **A/B/C/P là gì?** A là YOLOv8-n ảnh gốc; B cùng YOLOv8-n thêm CLAHE; C là Faster R-CNN ResNet50-FPN; P là YOLOv8-s, CLAHE và Coordinate Attention tại P3. A và P còn khác kích thước mô hình/cách train, nên chưa tách riêng tác dụng CLAHE/CA.

2. **Vì sao bounding box?** XML có box, chưa có mask từng nét. Class chuẩn D00/D10/D20 là 0/1/2; Torchvision dùng 1/2/3 rồi adapter đổi lại. Box không thay cho mask-GT.

3. **Tọa độ XML ra sao?** Đạt xác nhận VOC 1-based inclusive, gốc trên trái. Đổi một lần sang 0-based half-open bằng `(xmin-1,ymin-1,xmax,ymax)`. Không trừ thêm xmax/ymax và không crop theo GT.

4. **Chọn epoch và cutoff thế nào?** Development 63 ảnh chia 45 train/18 validation, seed 42. Chọn common COCO AP50 lớn nhất, hòa lấy epoch sớm: A12/B5/C3/P20. Cutoff chọn theo micro-F1, hòa lấy ngưỡng cao hơn: .15/.05/.10/.30; mỗi model dùng chung mọi tầng. Không chọn lại bằng Evaluation.

5. **E1 khác inner-validation thế nào?** 18 ảnh đã dùng chọn tham số nên điểm là chẩn đoán phát triển. E1 dùng 27 ảnh giữ riêng, sau quyền của An và khóa cấu hình. Evaluation đã mở ngày 09/11; thí nghiệm sau phải công bố tập này đã được xem.

6. **Metric chung là gì?** pycocotools 2.0.11 COCO bbox; AP50 chính, AP50–95 và P/R/F1 phụ. Floor .001, NMS .5, cap 100/ảnh; matching cùng lớp một-một, IoU≥.5. AP dùng mọi score sau floor, F1 dùng cutoff. Overall tính từ tập gộp; lớp không GT ghi N/A; giữ ảnh âm.

7. **Kết quả E1 ra sao?** AP50 A/B/C/P là 4.2939%/7.8375%/2.1475%/3.2656%. B dẫn đầu nhưng có TP8/FP109/FN34 và 24 FP trên ảnh âm. P có TP2/FP4/FN40, recall 4.7619%; chưa vượt A/B. Không dùng điểm validation cao hơn thay E1.

8. **Vì sao tầng thấp F1=0 mà AP>0?** Cả bốn TP0/FN17 ở cutoff đã khóa; AP vẫn xét box score thấp. FP A/B/C/P là 0/17/10/0. Tầng thấp không có D20, tầng cao có 6 D20 và 5 ảnh âm; không quy riêng chênh lệch theo tầng cho tương phản.

9. **Tầng tương phản có khách quan chưa?** Đạt chia thủ công theo sáng/màu và ranh giới: thấp gần nền, trung bình thấy nhưng chưa nổi, cao rõ. Chưa có chỉ số/ngưỡng định lượng; nhãn cấp ảnh không bảo đảm mọi box có độ rõ giống nhau. Giữ nguyên tầng.

10. **Ba ca lỗi nói được gì?** Japan_000072 có một D00 đạt IoU .575029 nhưng score .004774; các GT khác còn lỗi định vị. Japan_000100 có FP D00 score .347258, IoU 0; B có 1 TP kèm 15 FP. Japan_000240 vẫn bỏ sót 5 GT ở tầng cao. Nền, lớp, phối cảnh và kích thước cùng gây nhiễu; đây chưa phải chứng minh nhân quả.

11. **Số liệu đã kiểm thế nào?** Trước E1 có 104 test TV2 đạt. Audit đọc lại XML, so TV4 primary COCO và matching riêng: 1.948 giá trị, sai số lớn nhất 2.78e-17. 153 đầu vào, 18 bản sao và 54 file Evaluation giữ hash. Chưa cài sạch hoặc tái huấn luyện toàn bộ; metadata khai báo không thay bằng chứng lịch sử train.

12. **Đã tích hợp ablation chưa?** Đã kiểm 18 predict trên 3 ảnh Development với full, CLAHE OFF, CA OFF, both OFF, master OFF và reset full. API là `PDetector.set_ablation()` rồi `predict(raw_bgr)`; E1 CLI giữ full P. Đạt chạy E3 với cùng YOLOv8-s/weights/cutoff .30, không dùng A(n) thay both OFF. Đây là ablation inference, chưa đo hiệu ứng train lại khi bỏ khối. [Gói E3](../deliverables/TV2_to_Dat_E3_20261109/README.md).

13. **CLAHE của P áp ở đâu?** Raw BGR được xử lý LAB/L clip 2, grid 8 trước LetterBox 640, đúng một lần. Checkpoint train bằng OpenCV; source NumPy hiện tại khớp pixel 63 ảnh Development ở default. Không suy mọi ảnh/cấu hình đều bit-exact. Tắt CLAHE giữ raw, tắt CA là identity.

14. **TV2 còn gì?** Code, tích hợp, E1, bảng, 3 ca lỗi, Word và slide đã có sản phẩm. An còn diễn tập Q02; nhóm duyệt và ghép báo cáo. E2/E3/E4 thuộc các chủ nhiệm; bản chia sẻ TV2 ở nhánh `tv2/tv3-integration`.
