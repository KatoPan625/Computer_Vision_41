# Kịch Bản Slide Thuyết Trình — Phân Hệ TV4
**Người thực hiện:** TV4 (Tiến — Phụ trách Bộ chấm, Runner chung và Thí nghiệm E2)  
**Tập tin trình chiếu đi kèm:** [slides/TV4_slides.pptx](slides/TV4_slides.pptx)  

---

### Slide 1: Tiêu Đề
* **Tiêu đề:** PHÂN HỆ TV4: BỘ CHẤM CHUẨN, RUNNER CHUNG VÀ THỰC NGHIỆM E2 (SENSITIVITY ANALYSIS)
* **Phụ đề:** Đề tài "Phát hiện vết nứt có độ tương phản thấp trên mặt đường nhựa" — Nhóm Computer Vision 41
* **Speaker Notes:** Kính chào thầy cô và các bạn. Hôm nay em đại diện phân hệ TV4 trình bày về hạ tầng đo lường dùng chung của nhóm gồm Bộ chấm chuẩn mực quốc tế, Runner đa cấu hình tự động và kết quả phân tích độ nhạy tham số trong Thực nghiệm E2.

---

### Slide 2: Giao Thức Đánh Giá & Bộ Tính Điểm Chuẩn COCO
* **Nội dung:**
  * **Bounding Box thay vì Mask:** Vết nứt chỉ chiếm 1-5% diện tích hộp, 95-99% là nền đường. Dữ liệu RDD2022 không có polygon mask gán nhãn manual; bài toán thực tế là phát hiện và phân loại đoạn đường hư hỏng.
  * **Chuẩn COCO:** mAP@0.5 (primary), mAP@0.5:0.95 (secondary) tính trên 101 điểm nội suy Recall R101 qua backend `pycocotools 2.0.11`.
  * **Global Pooling:** Gộp toàn bộ dự đoán toàn tập/tầng để tính PR curve, không lấy trung bình cộng theo ảnh.
  * **Quy tắc 1-1 & phạt Duplicate:** Ghép tham lam theo score giảm dần. Box trùng lặp thứ hai bị phạt nặng thành FP. Bảo toàn 100% ảnh sạch (negative images).
* **Speaker Notes:** Điểm mấu chốt của TV4 là xây dựng bộ chấm độc lập loại bỏ hoàn toàn sai lệch tính toán, đảm bảo dù chạy trên máy nào số liệu cũng khớp chính xác 100% với chuẩn COCO quốc tế.

---

### Slide 3: Kiến Trúc Runner Chung & Cơ Chế Chống Rò Rỉ Dữ Liệu
* **Nội dung:**
  * **UnifiedRunner đa cấu hình:** Chạy batch song song A/B/C/P/Ablations, tự động xuất bảng so sánh `comparison_summary.csv` và `comparison_by_class.csv` cho Đạt (TV1) làm Bảng 1 & 2 trong báo cáo Word.
  * **Chống rò rỉ dữ liệu (Leakage Guard):** Cấu hình E1, E3, E4 chỉ nhận cutoff cố định (P=0.30, A=0.15, B=0.05, C=0.10). Chế độ 'auto' bị cấm tuyệt đối trên E1/E3/E4.
  * **Kiểm tra 18 inner-val IDs:** Chế độ auto trên Development bắt buộc đối chiếu khớp đúng 18 ID từ `TV2/split.json`.
* **Speaker Notes:** Runner chung giải quyết bài toán cốt lõi: ngăn ngừa tuyệt đối rủi ro rò rỉ dữ liệu từ tập Evaluation sang tập Development.

---

### Slide 4: Kết Quả Định Lượng Thực Nghiệm E2
* **Nội dung:** Bảng so sánh 6 cấu hình trên 18 ảnh Development:
  * `E2_clip1_ca_off`: mAP50 = 0.0218, F1 = 0.0469, FP = 109
  * `E2_clip1_ca_on`: mAP50 = 0.2073, F1 = 0.2105, FP = 1
  * `E2_clip2_ca_off`: mAP50 = 0.0355, F1 = 0.0769, FP = 84
  * **`E2_clip2_ca_on` (P đã khóa): mAP50 = 0.2300, F1 = 0.2857, FP = 2**
  * `E2_clip4_ca_off`: mAP50 = 0.0249, F1 = 0.0588, FP = 50
  * `E2_clip4_ca_on`: mAP50 = 0.1309, F1 = 0.2000, FP = 2
* **Speaker Notes:** Trên 18 ảnh Development, cấu hình P đã khóa (clip 2, CA ON) cho mAP50 cao nhất; vì chỉ có 16 GT, chênh lệch 1 TP giữa các cấu hình chưa đủ để kết luận tối ưu.

---

### Slide 5: Phân Tích Cơ Chế & Giới Hạn Khoa Học
* **Nội dung:**
  * **Cơ chế CA:** Triệt tiêu FP từ 84-109 xuống còn 1-2 hộp nhờ trích xuất đặc trưng định hướng 1 chiều.
  * **Đánh đổi clip_limit:** clip=1.0 thiếu tương phản, clip=4.0 khuếch đại hạt sỏi làm mất vết nứt ngang D10. clip=2.0 cân bằng tốt nhất.
  * **Giới hạn Train-Inference Mismatch:** Checkpoint P được train với clip 2 và CA ON. Việc đổi clip hoặc tắt CA lúc suy luận tạo lệch phân bố train-test, do đó số FP tăng khi CA OFF không chứng minh cơ chế lọc hướng độc lập của CA, và clip 2 đạt kết quả cao một phần vì trùng với lúc train.
* **Speaker Notes:** Đây là phần thể hiện tư duy khoa học phản biện sâu sắc của nhóm, thẳng thắn thừa nhận giới hạn train-inference mismatch theo đúng tinh thần câu hỏi phản biện 21.

---

### Slide 6: Tổng Kết Bàn Giao
* **Nội dung:** Bàn giao trọn vẹn văn bản Word, Slide PowerPoint, Bảng CSV, Biểu đồ và file cấu hình P đã khóa phục vụ Đạt (TV1) thực hiện E3 và TV5 thực hiện E4.
