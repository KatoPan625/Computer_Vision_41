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

14. **TV2 còn gì?** Code, tích hợp, E1, bảng, 3 ca lỗi, Word và slide đã có sản phẩm. An còn diễn tập Q02; nhóm duyệt và ghép báo cáo. E2/E3/E4 thuộc các chủ nhiệm; TV2 đã ghép vào `main` qua PR #5 (14/11).

## Câu hỏi phản biện bổ sung — 10/11/2026

Số liệu lấy từ [e1_results.csv](../reports/tv2_e1_20261109/e1_results.csv), [dataset_summary.csv](../reports/tv2_e1_20261109/dataset_summary.csv), [báo cáo Development](../reports/tv2_development/report.md) và [biên nhận P](P_HANDOFF_RECEIPT_2026-11-08.md).

15. **Vì sao P không vượt A/B trên E1?** Ngay trên 18 ảnh inner-validation, P (AP50 0.230040) đã thấp hơn A (0.253881), nên E1 không phải lần đầu P yếu hơn A. Trên E1, P chỉ có TP2/FP4/FN40: cutoff .30 cho rất ít box, precision 33.3% nhưng recall 4.76%. P khác A cùng lúc ở kích thước mô hình (s/n), CLAHE, CA và cách train, nên không tách được nguyên nhân cho từng khối; E3 (ablation inference) mới trả lời một phần. P có AP50 cao nhất ở tầng trung bình (15.68% so với A/B/C 7.43/12.81/5.27%) nhưng thấp nhất ở tầng thấp và cao. Với 42 GT, chênh lệch vài TP đủ đảo thứ hạng, nên chỉ nói "chưa vượt", không nói "kém hơn có ý nghĩa".

16. **Vì sao tầng thấp TP=0 ở cả 4 tuyến?** Ở cutoff đã khóa, A/P không ra box nào ở tầng thấp, B ra 17 box và C 10 box nhưng đều sai (FP), nên cả bốn TP0/FN17. AP50 tầng thấp vẫn >0 (A/B/C/P 2.01/3.90/0.19/0.06%) vì AP xét cả box score thấp dưới cutoff. Trong inner-validation, tầng thấp chỉ có 3 GT (đều D10), nên mô hình và cutoff gần như không được chọn theo ca khó này. Tầng thấp E1 có 9 D00/8 D10/0 D20, khác thành phần lớp các tầng khác, nên không quy toàn bộ cho độ tương phản. Đây là giới hạn chính cần nói thẳng: chưa phương pháp nào giải được ca tương phản thấp trên dữ liệu này.

17. **Vì sao B tốt nhất trên Evaluation nhưng kém nhất trên Development?** Trên 18 ảnh validation (16 GT), B có AP50 0.096671, thấp nhất trong A/B/C/P; trên E1, B cao nhất với 7.8375%. Cả hai tập đều rất nhỏ nên thứ hạng không ổn định: B đạt 8 TP so với A 1 TP, chênh lệch nằm trong vài box. Cutoff .05 của B làm ra nhiều box (117 box, 109 FP, 24 FP trên ảnh âm), nên recall cao hơn nhưng precision chỉ 6.84%. Phân bố lớp/tầng giữa validation và Evaluation cũng khác (ví dụ E1 có 11 D20 ở tầng trung bình/cao). Kết luận đúng: chưa có tuyến nào thắng ổn định; không chọn B "sau khi thấy" Evaluation.

18. **E1 chạy trước E2 có làm rò rỉ dữ liệu không?** Bản thân E1 không rò rỉ: source/config/checkpoint/cutoff được khóa hash trước khi đọc Evaluation và không đổi sau khi có kết quả. Rủi ro chỉ phát sinh nếu E2 (Tiến) hoặc P04 (Khôi) đổi tham số P sau khi đã thấy số E1, vì khi đó Evaluation thành tập chọn mô hình. Nhóm đang chốt một trong hai phương án: (A, đề xuất) khóa P hiện tại làm bản cuối, E2 chỉ khảo sát trên Development, E1 giữ nguyên; (B) cho đổi tham số rồi chạy lại E1 và ghi rõ Evaluation đã bị xem. E3 dùng lại cùng 27 ảnh cũng phải ghi rõ tập này đã mở. Cập nhật 13/11: leader chốt phương án A (issue #9): khóa P, E2 chỉ chạy trên Development, không chạy lại E1.

19. **Tầng tương phản được xác định ra sao, giới hạn là gì?** Đạt gán thủ công theo cấp ảnh (sáng/màu và độ rõ ranh giới vết nứt so với nền), mỗi tầng 9 ảnh Evaluation. Chưa có chỉ số định lượng (ví dụ chênh lệch cường độ trong/ngoài box) hay ngưỡng, và chưa đo độ đồng thuận giữa người gán. Nhãn cấp ảnh không bảo đảm mọi box trong ảnh có cùng độ rõ. Tầng thấp không có D20, nên so sánh giữa tầng lẫn với hiệu ứng lớp. Nhóm giữ nguyên tầng, không sửa theo điểm mô hình; tiêu chí định lượng là việc cần bổ sung (Đạt).

20. **42 GT có đủ để kết luận không?** Không đủ cho kết luận thống kê mạnh: mỗi TP chiếm khoảng 2.4% recall, mỗi tầng chỉ 10–17 GT. Nhóm chưa tính khoảng tin cậy (ví dụ bootstrap theo ảnh), nên không khẳng định chênh lệch giữa tuyến là có ý nghĩa. Điều chắc chắn được: cả bốn tuyến đều yếu (AP50 < 8%) và đều TP0 ở tầng thấp tại cutoff đã khóa. Kết quả nên trình bày như nghiên cứu khả thi trên tập nhỏ, kèm ca lỗi cụ thể thay cho tuyên bố tổng quát.

## Câu hỏi bổ sung về E3 — 14/11/2026

Số liệu lấy từ [e3_comparison.csv](../../TV1/results/e3/evaluation/e3_comparison.csv), báo cáo D04 `TV1/Bao_cao_ket_qua_E3_inference_time_ablation_D04.docx` và [hồ sơ dữ liệu TV1](../../TV1/DATA_DOCUMENTATION_TV1_revised.md).

21. **E3 cho thấy khối nào giúp ích?** E3 bật/tắt CLAHE và CA lúc suy luận trên cùng checkpoint P, cùng 27 ảnh và cutoff .30. AP50 full/CLAHE OFF/CA OFF/both OFF là 3.27/6.91/0.79/0.87%; TP/FP/FN lần lượt 2/4/40, 0/1/42, 3/116/39, 0/191/42. Full khớp P của E1. Tắt CA làm FP tăng mạnh vì cutoff .30 được chọn cho bản full, còn tắt CA lúc suy luận làm phân bố score đổi. Vì không train lại, E3 không tách được tác dụng thật của từng khối; chỉ nói được rằng mô hình đã train phụ thuộc vào CA.

22. **Tắt CLAHE thì AP50 tăng, vậy CLAHE có hại không?** AP50 tăng từ 3.27% lên 6.91%, nhưng ở cutoff .30 CLAHE OFF có TP0 và chỉ 1 box (FP trên ảnh âm). AP tăng nhờ thứ hạng các box score thấp, chủ yếu ở tầng trung bình (18.31% so với 15.68%). Kết luận đúng: "E3 không chứng minh được CLAHE giúp ích", không phải "tắt CLAHE tốt hơn".

23. **Tầng tương phản có được số đo xác nhận không?** Chưa. Đạt đo ΔL (chênh lệch trung bình kênh L trong và ngoài box) trên 90 ảnh: trung vị tầng thấp/trung bình/cao là 36.50/32.41/16.31, ngược với tên tầng. Box chứa cả nền nên ΔL chỉ là proxy, nhưng đủ để nói nhãn tầng thủ công chưa được số đo xác nhận. Nhóm không chia lại tầng sau khi có kết quả; kết quả "theo tầng" chỉ đúng với nhãn gán thủ công.
