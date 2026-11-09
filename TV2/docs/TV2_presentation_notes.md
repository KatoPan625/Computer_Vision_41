# Lời trình bày TV2 sau E1

Dùng [slide 9 trang](../deliverables/tv2_e1_20261109/slides/TV2_E1.pptx) và [Word 6 trang](../deliverables/tv2_e1_20261109/TV2_bao_cao_E1.docx). Thời gian dự kiến khoảng 6 phút; An cần tự diễn tập Q02.

## Slide 1 Phạm vi và kết quả chính

Khoảng 30 giây. Tôi phụ trách baseline, tích hợp P và E1. Đầu ra là khung bao D00, D10, D20 trên toàn ảnh. E1 đã chạy trên 27 ảnh sau khi tôi cho phép mở và khóa cấu hình. B đạt AP50 cao nhất 7,84%, P đạt 3,27% và chưa vượt A/B. Tôi trình bày số liệu thực tế cùng giới hạn.

## Slide 2 Dữ liệu và nhãn

Khoảng 40 giây. Giữ split 63 Development/27 Evaluation. Development chia 45 train/18 validation để chọn epoch và confidence. Evaluation có 20 ảnh dương, 7 âm, 42 GT. Mỗi tầng 9 ảnh nhưng thành phần lớp/ảnh âm khác nhau: thấp không có D20, cao có 5 ảnh âm. Đạt chia tầng thủ công, chưa có ngưỡng định lượng. XML đổi một lần `(xmin-1,ymin-1,xmax,ymax)` sang half-open.

## Slide 3 Các tuyến và protocol

Khoảng 40 giây. A/B cùng YOLOv8-n và ngân sách; B thêm CLAHE. C là Faster R-CNN ResNet50-FPN. P là YOLOv8-s, CLAHE và CA tại P3 do Khôi bàn giao. Chọn A12/B5/C3/P20 trên Development, cutoff .15/.05/.10/.30. Một evaluator pycocotools 2.0.11, floor .001, NMS .5, cap 100. Giữ ảnh âm, không đưa XML vào mô hình.

## Slide 4 Kết quả tổng

Khoảng 50 giây. Bảng dùng phần trăm: AP50 A=4,29/B=7,84/C=2,15/P=3,27. B có 8 TP nhưng 109 FP, gồm 24 FP trên ảnh âm. P có 2 TP/4 FP/40 FN, recall 4,76%. P chưa vượt A/B ở metric chính. Không chọn metric thuận lợi hoặc chỉnh ngưỡng sau khi xem điểm. Chưa thể kết luận CLAHE/CA luôn có hại hoặc mô hình đã hội tụ tối ưu.

## Slide 5 Tầng thấp và nhiễu

Khoảng 45 giây. Cả bốn TP0/FN17 ở tầng thấp, FP lần lượt 0/17/10/0. AP vẫn có thể dương vì score thấp còn được xét dù chưa qua cutoff P/R/F1. Không lấy mean ba mAP tầng làm overall. D20 không có GT ở tầng thấp nên N/A. Lệch lớp, ảnh âm và nhãn chủ quan ngăn kết luận riêng về tác động tương phản.

## Slide 6 Japan_000072 tầng thấp

Khoảng 45 giây. A và P cùng bỏ sót 3 GT. Ảnh tối, nét mảnh và có phối cảnh; đường chỉ ở phần dưới. Một D00 có IoU .575 nhưng score .0048 dưới .15. Hai GT khác còn thiếu box đúng lớp/định vị tốt. Xanh là GT, đỏ là dự đoán qua ngưỡng. Không thay ROI hoặc hạ cutoff theo ảnh.

## Slide 7 Japan_000100 tầng trung bình

Khoảng 45 giây. Ảnh có mũi tên sơn, mảng vá và bóng. A có FP D00 score .347 nhưng IoU 0 với mọi GT; vẫn bỏ sót 3 GT. B nhận đúng một GT nhưng có 15 FP. P vẫn FN3. Ca này cho thấy yếu tố nền, lớp và định vị; một TP chưa xác lập tác dụng nhân quả của CLAHE.

## Slide 8 Japan_000240 tầng cao

Khoảng 45 giây. A bỏ sót 5 GT ngay cả khi một số nét nhìn rõ. P thêm 2 FP, gồm box D20 lớn gộp nhiều vùng nền. Còn mục tiêu nhỏ ở xa, sai lớp và IoU chưa đủ. Nhãn cấp ảnh không bảo đảm mọi GT có độ rõ giống nhau; giả thuyết chỉ tương phản thấp quyết định mọi lỗi chưa được ủng hộ.

## Slide 9 Kết luận và bàn giao

Khoảng 40 giây. E1 đã có số liệu, hash và 3 ca lỗi thật; audit độc lập 1.948 giá trị khớp trong tolerance. P chưa khắc phục thách thức trong lượt này. So A(n)/P(s) chưa tách riêng CLAHE/CA; Đạt thực hiện E3 trên cùng weights P với công tắc đã kiểm. TV2 kiểm 18 predict trên 3 ảnh Development, chưa chạy E3. Tôi còn luyện Q02 và ghép báo cáo; E2/E4 do chủ nhiệm tương ứng hoàn thiện.

Nguồn: [báo cáo E1](../reports/tv2_e1_20261109/report.md), [ca lỗi](../reports/tv2_e1_20261109/case_analysis.md), [Q&A](q02_defense_notes.md), [bàn giao E3](../deliverables/TV2_to_Dat_E3_20261109/README.md). Các bản Word/PPTX ngày 04/11 giữ làm lịch sử Development. Chưa kiểm cài sạch, huấn luyện lại toàn bộ hoặc chỉnh sửa deck trong PowerPoint native.
