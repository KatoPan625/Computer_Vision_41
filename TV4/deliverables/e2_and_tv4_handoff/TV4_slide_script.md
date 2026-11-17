# Kịch Bản Slide Thuyết Trình & Câu Hỏi Phản Biện (Q&A) — Phân Hệ TV4
**Người thực hiện:** TV4 (Tiến — Phụ trách Bộ chấm, Runner chung và Thí nghiệm E2)  
**Tập tin trình chiếu đi kèm:** [slides/TV4_slides.pptx](slides/TV4_slides.pptx)  

---

### Slide 1: Tiêu Đề
* **Tiêu đề:** PHÂN HỆ TV4: BỘ CHẤM CHUẨN, RUNNER CHUNG VÀ THỰC NGHIỆM E2 (SENSITIVITY ANALYSIS)
* **Phụ đề:** Đề tài "Phát hiện vết nứt có độ tương phản thấp trên mặt đường nhựa" — Nhóm Computer Vision 41
* **Speaker Notes:** Kính chào thầy cô và các bạn. Hôm nay em đại diện phân hệ TV4 trình bày về hạ tầng đo lường dùng chung của nhóm gồm Bộ chấm dùng pycocotools 2.0.11 có test với đáp án tính tay, Runner đa cấu hình tự động và kết quả phân tích độ nhạy tham số trong Thực nghiệm E2.

---

### Slide 2: Giao Thức Đánh Giá & Bộ Tính Điểm Chuẩn COCO
* **Nội dung:**
  * **Bounding Box thay vì Mask:** Bounding box chứa phần lớn là nền đường nhựa (diện tích vết nứt ước lượng chưa đo chỉ chiếm phần rất nhỏ). Dữ liệu RDD2022 không có polygon mask gán nhãn manual; bài toán thực tế là phát hiện và phân loại đoạn đường hư hỏng (Object Detection).
  * **Chuẩn COCO:** mAP@0.5 (primary), mAP@0.5:0.95 (secondary) tính trên 101 điểm nội suy Recall R101 qua backend `pycocotools 2.0.11` (có test với đáp án tính tay).
  * **Global Pooling:** Gộp toàn bộ dự đoán toàn tập/tầng để tính PR curve, không lấy trung bình cộng theo ảnh.
  * **Quy tắc 1-1 & phạt Duplicate:** Ghép tham lam theo score giảm dần. Box trùng lặp thứ hai bị phạt nặng thành FP. Bảo toàn 100% ảnh sạch (negative images).
* **Speaker Notes:** TV4 xây dựng bộ chấm độc lập loại bỏ hoàn toàn sai lệch tính toán, đảm bảo dù chạy trên máy nào số liệu cũng nhất quán với chuẩn COCO thông qua pycocotools 2.0.11 và đã được kiểm chứng bằng bộ 27 unit tests tự động.

---

### Slide 3: Kiến Trúc Runner Chung & Cơ Chế Chống Rò Rỉ Dữ Liệu
* **Nội dung:**
  * **UnifiedRunner đa cấu hình:** Chạy batch song song A/B/C/P/Ablations, tự động xuất bảng so sánh `comparison_summary.csv` và `comparison_by_class.csv` cho Đạt (TV1) làm Bảng 1 & 2 trong báo cáo Word.
  * **Chống rò rỉ dữ liệu (Leakage Guard):** Cấu hình E1, E3, E4 chỉ nhận cutoff cố định (P=0.30, A=0.15, B=0.05, C=0.10). Chế độ 'auto' bị cấm trên E1/E3/E4 để tránh rò rỉ dữ liệu.
  * **Kiểm tra 18 inner-val IDs:** Chế độ auto trên Development bắt buộc đối chiếu khớp đúng 18 ID từ `TV2/split.json`.
* **Speaker Notes:** Runner chung giải quyết bài toán cốt lõi: ngăn ngừa rủi ro rò rỉ dữ liệu giữa tập Evaluation và tập Development bằng cơ chế khóa chặt cutoff cố định.

---

### Slide 4: Kết Quả Định Lượng Thực Nghiệm E2
* **Nội dung:** Bảng so sánh 6 cấu hình trên 18 ảnh Development:
  * `E2_clip1_ca_off`: mAP50 = 0.0218, F1 = 0.0469, FP = 109
  * `E2_clip1_ca_on`: mAP50 = 0.2073, F1 = 0.2105, FP = 1
  * `E2_clip2_ca_off`: mAP50 = 0.0355, F1 = 0.0769, FP = 84
  * **`E2_clip2_ca_on` (P đã khóa): mAP50 = 0.2300, F1 = 0.2857, FP = 2**
  * `E2_clip4_ca_off`: mAP50 = 0.0249, F1 = 0.0588, FP = 50
  * `E2_clip4_ca_on`: mAP50 = 0.1309, F1 = 0.2000, FP = 2
  * **Phân tích theo lớp:** Lớp D20 đạt mAP50 = 0.6208, D10 đạt 0.0693, D00 có mAP50 = 0.0 trên 6 GT.
* **Speaker Notes:** Trên 18 ảnh Development, cấu hình P đã khóa (clip 2, CA ON) cho mAP50 cao nhất; vì chỉ có 16 GT, chênh lệch 1 TP giữa các cấu hình chưa đủ để kết luận tối ưu.

---

### Slide 5: Phân Tích Cơ Chế & Giới Hạn Khoa Học
* **Nội dung:**
  * **Quan sát đối với CA:** Khi tắt CA lúc suy luận, FP tăng từ 1–2 lên 50–109; vì checkpoint được train với CA ON, điều này cho thấy mô hình phụ thuộc vào CA, chưa chứng minh cơ chế lọc hướng độc lập.
  * **Biến thiên clip_limit:** Khi tăng từ clip=1 lên clip=2, mAP50 tăng từ 0.2073 lên 0.2300; khi tăng tiếp lên clip=4, mAP50 giảm xuống 0.1309 và D10 giảm xuống mAP50 = 0.0104 ở clip 4 (từ 0.0693 ở clip 2). Không khẳng định clip=2 là tối ưu toàn diện do trùng với điều kiện lúc train.
  * **Giới hạn Train-Inference Mismatch:** Checkpoint P được train với clip 2 và CA ON. Việc đổi clip hoặc tắt CA lúc suy luận tạo lệch phân bố train-test, do đó số FP tăng khi CA OFF phản ánh mô hình phụ thuộc vào CA, và clip 2 cao một phần vì trùng với lúc train.
  * **Giới hạn chọn checkpoint:** Theo TV3/README.md, epoch tốt nhất của P được chọn bằng AP50 trên chính 18 ảnh inner-validation này. Vì vậy 0.2300 là số lạc quan, và việc nó cao nhất trong E2 một phần do lựa chọn đó.
* **Speaker Notes:** Đây là phần thể hiện tư duy khoa học phản biện sâu sắc của nhóm, thẳng thắn thừa nhận hai giới hạn then chốt: train-inference mismatch và việc checkpoint được chọn bằng AP50 trên chính tập inner-val này.

---

### Slide 6: Tổng Kết Bàn Giao
* **Nội dung:** Bàn giao trọn vẹn văn bản Word, Slide PowerPoint, Bảng CSV, Biểu đồ và file cấu hình P đã khóa phục vụ Đạt ghép báo cáo/slide (D05) và Huy làm E4.

---

## Phần Hỏi - Đáp Phản Biện Bảo Vệ Đồ Án (Q&A)

### Câu 1: Tại sao cấu hình P đã khóa (clip 2, CA ON) đạt mAP@0.5 = 0.2300 cao nhất trên tập Development? Có thể kết luận đây là cấu hình tối ưu tuyệt đối không?
* **Trả lời:** Không thể kết luận đây là cấu hình tối ưu tuyệt đối. Có 3 lý do khoa học rõ ràng:
  1. Tập inner-validation chỉ gồm 18 ảnh với tổng cộng 16 hộp Ground Truth. Chênh lệch giữa mAP50 = 0.2300 (3 TP) và 0.2073 (2 TP) thực chất chỉ là đúng thêm đúng 1 hộp GT ở tầng Trung bình.
  2. Checkpoint duy nhất của P được huấn luyện cố định với `clip_limit = 2.0` và `CA = ON`. Khi suy luận với chính bộ tham số này, mô hình đạt kết quả cao một phần lớn do hoàn toàn trùng khớp với điều kiện huấn luyện.
  3. Theo tài liệu `TV3/README.md`, epoch tốt nhất của P được chọn bằng AP50 trên chính 18 ảnh inner-validation này. Vì vậy 0.2300 là con số có phần lạc quan và việc nó cao nhất trong E2 một phần do lựa chọn đó. E2 chỉ đóng vai trò phân tích độ nhạy.

### Câu 2: Khi tắt khối Coordinate Attention (CA OFF) lúc suy luận, số lượng False Positive tăng vọt từ 1–2 lên 50–109 hộp. Hiện tượng này có chứng minh được cơ chế lọc hướng của CA không?
* **Trả lời:** Chưa đủ để chứng minh một cách độc lập cơ chế lọc hướng của CA. Lý do là trong thí nghiệm E2, ta chỉ tắt CA ở pha suy luận (inference-only ablation) trên checkpoint vốn dĩ đã được huấn luyện cùng với CA. Mạng nơ-ron đã học cách dựa dẫm vào các bản đồ trọng số của CA ở các tầng sau; khi đột ngột gỡ bỏ CA, sự lệch phân bố đặc trưng (covariate shift) khiến mạng dự đoán bừa bãi. Để chứng minh độc lập cần train lại một mô hình không có CA; nhóm không làm việc này (quyết định #9), nên đây là giới hạn của đề tài. E3 cũng là ablation lúc suy luận và có cùng giới hạn.

### Câu 3: Tại sao nhóm không sử dụng bài toán Phân đoạn vết nứt (Segmentation Mask) mà lại quy về Hộp bao (Bounding Box)?
* **Trả lời:**
  1. Về mặt dữ liệu: Bộ dữ liệu RDD2022 hoàn toàn không có nhãn polygon mask pixel gán thủ công từ chuyên gia.
  2. Về mặt hình học: Vết nứt là cấu trúc dài mảnh; bounding box bao quanh chứa phần lớn là kết cấu mặt đường nhựa xung quanh (diện tích vết nứt thực tế ước lượng chưa đo chỉ chiếm một phần rất nhỏ). Nếu áp dụng Mask mIoU trên bounding box, giá trị đo sẽ bị loãng hoàn toàn bởi nền đường.
  3. Về mặt ứng dụng thực tế: Trong công tác bảo trì giao thông, định vị đoạn nứt và phân loại mức độ nguy hiểm (Object Detection) là yêu cầu cốt lõi để lập kế hoạch duy tu.

### Câu 4: Tại sao nhóm không sử dụng kết quả E2 trên Development để tìm và khóa lại một cấu hình mới tối ưu hơn cho P?
* **Trả lời:** Theo quyết định chính thức tại GitHub Issue #9, cấu hình P đã được chốt và khóa từ ngày 13/11/2026 trước khi bước vào E2. Nguyên tắc khoa học bắt buộc là: vì tập Evaluation (27 ảnh) đã được mở và chấm trong E1 từ ngày 09/11/2026, nên nếu dùng E2 để tìm kiếm hoặc thay đổi cấu hình P sẽ vô tình biến tập Evaluation thành một tập chọn mô hình gián tiếp, gây ra rò rỉ dữ liệu (data leakage). Do đó, E2 hoàn toàn chỉ đóng vai trò phân tích độ nhạy (Sensitivity Analysis).
