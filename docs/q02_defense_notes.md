# Q02 — ghi chú bảo vệ TV2, bản nháp detector

An cần tự giải thích bằng artifact thật. Các số hiện tại chỉ là Development/inner-validation, **chưa phải E1 chính thức**. Otsu là khảo sát phụ, không phải A/B/C.

1. **A/B/C và P khác nhau thế nào?** A là YOLOv8-n ảnh gốc; B cùng YOLOv8-n nhưng CLAHE ở train và inference; C Faster R-CNN ResNet50-FPN. P nhóm chọn YOLOv8-s+CLAHE+Coordinate Attention, do Khôi bàn giao và chưa chạy trong project. A là mốc ảnh gốc chính; B/C là các baseline bổ sung.

2. **Vì sao không dùng weights COCO nguyên bản để kết luận phát hiện nứt?** COCO là khởi tạo đặc trưng, chưa có head cho D00/D10/D20. Đã fine-tune từ weights COCO chính thức trên 45 ảnh inner-train, thay head/mapping phù hợp. Nguồn/hash ở `weights/pretrained/sources.json`; không dùng weights RDD không rõ đã học ảnh Evaluation hay chưa.

3. **Ba lớp và tọa độ được quy ước thế nào?** Class chuẩn/YOLO D00/D10/D20=0/1/2; Torchvision dành 0 cho background nên dùng 1/2/3 rồi adapter đổi về chuẩn. Box xuất XYXY half-open trên ảnh gốc, kèm score. Loader đang giả định VOC 1-based inclusive→0-based half-open; giả định này công khai để Đạt/Tiến xác nhận.

4. **CLAHE tác động lên đại lượng nào? Có chắc giúp không?** CLAHE cân bằng histogram cục bộ với giới hạn tương phản; B áp trên L của LAB, clip 2.0, grid 8×8 trước tiền xử lý model, đúng một lần. Nó có thể làm nổi nét nứt nhưng cũng tăng kết cấu/nhiễu. Lần validation này B AP50 thấp hơn A, nên chưa có bằng chứng CLAHE giúp với cấu hình/ngân sách đã dùng; không suy rộng thành kết luận cho mọi cấu hình hoặc cho P.

5. **mAP50, mAP50–95 khác F1 thế nào?** AP dùng xếp hạng confidence để tổng hợp precision–recall theo từng lớp; mAP lấy mean AP của các lớp có GT theo backend. mAP50 dùng IoU .5; mAP50–95 gộp mười mức .50:.05:.95. P/R/F1 phụ là một điểm tại cutoff confidence và IoU đã khóa. Vì vậy có AP khác 0 nhưng F1=0 ở cutoff .25 không mâu thuẫn.

6. **Vì sao mọi model dùng một evaluator?** YOLO, Faster R-CNN và P cần cùng quy ước class, IoU, max detections và lớp không GT. Dùng pycocotools COCO bbox chung; không ghép AP native YOLO với một phép F1 greedy cũ. AP tính lại trên tập ảnh từng tầng hoặc toàn tập, không lấy trung bình AP từng ảnh/ba mAP tầng. Lớp không GT ghi N/A; ảnh âm vẫn tham gia và có thể tạo FP.

7. **Chọn checkpoint và confidence ra sao?** Development 63 ảnh tạo manifest 45 train/18 validation theo tầng, seed 42; không đổi split gốc. Chọn checkpoint bằng common COCO AP50 lớn nhất, hòa lấy epoch sớm: A12, B5, C3; native best YOLO không phải selector. Cutoff P/R/F1 chọn trên cùng validation bằng micro-F1, hòa lấy cutoff cao hơn: A=.15/B=.05/C=.10; mọi tầng cùng cutoff của model. Không chọn bằng Evaluation.

8. **Điểm hiện tại có phải độ chính xác trên dữ liệu mới?** Chưa. Inner-validation AP50 A=.253881, B=.096671, C=.168588 là kết quả đã dùng để chọn checkpoint; confidence cũng chọn trên đó, nên có thiên lệch tuning. Tập chỉ có 18 ảnh/16 GT, khác tỷ lệ lớp/âm giữa tầng. `all_development` gồm cả ảnh train; không được gọi là đánh giá độc lập hoặc E1.

9. **So A với P có chứng minh CLAHE/attention chịu lực không?** Không tách được vì A dùng n, P dùng s, lại thay cả CLAHE/attention. E3 phải giữ YOLOv8-s và điều kiện còn lại cố định khi bỏ từng thành phần; Khôi/Đạt chủ trì, Tiến hỗ trợ đo. Việc gọi một model đóng gói không tự thành đóng góp riêng theo đề 41; phải giải thích cơ chế và phần thích nghi của nhóm.

10. **TV2 còn thiếu gì và có thể kết luận C chưa?** A/B/C Development đã chạy, nhưng P chưa bàn giao để tích hợp thật, Evaluation chưa được cho chạy và chưa có ≥3 ca lỗi E1. Dữ liệu hiện chưa kiểm soát riêng loại nứt, nền, ánh sáng/tỷ lệ; chưa đủ quy thất bại riêng cho tương phản thấp. An cần trình bày đúng giới hạn, nhận P, khóa protocol nhóm rồi xin quyền chạy E1; không tự làm P/E2–E4 thay các bạn.

Nguồn kiểm tra: [protocol](detector_protocol.md), [hướng dẫn bàn giao](detector_handoff.md), [kế hoạch E1](e1_run_plan.md); `results/detector_training/*_run01/training_config.json`, `results/detector_calibration/run01/`, `results/detector_development/*_calibrated01/`. Các câu trả lời là ghi chú luyện tập, không thay diễn tập Q02 hoặc xác nhận nghiệm thu.
