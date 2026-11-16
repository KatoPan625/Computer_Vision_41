# Gói Bàn Giao Phân Hệ TV4: Thiết Lập Đo Lường, Thực Nghiệm E2 và Slide Thuyết Trình

**Người thực hiện:** TV4 (Tiến — Phụ trách Bộ chấm, Runner chung và Thí nghiệm E2)  
**Người nhận bàn giao:** Đạt (TV1 — Biên tập báo cáo tổng và Thí nghiệm E3) và TV5 (Thí nghiệm E4 và Hướng dẫn tái lập)  
**Ngày bàn giao:** 16/11/2026  
**Cam kết tương thích:** Toàn bộ liên kết trong thư mục này sử dụng **đường dẫn tương đối (relative links)**, bảo đảm hoạt động chính xác trên mọi máy tính.

---

## 1. Danh Mục Thành Phẩm Bàn Giao

| Thành phần bàn giao | Định dạng tập tin | Mục đích sử dụng |
| :--- | :--- | :--- |
| **Phần viết báo cáo đề tài** | [TV4_bao_cao_phan_he_va_E2.docx](TV4_bao_cao_phan_he_va_E2.docx)<br>[TV4_noi_dung_bao_cao.md](TV4_noi_dung_bao_cao.md) | Đạt (TV1) copy/ghép thẳng vào các mục Phương pháp đánh giá, Runner chung và Thực nghiệm E2 trong Báo cáo Word chung. |
| **Slide thuyết trình phân hệ TV4** | [slides/TV4_slides.pptx](slides/TV4_slides.pptx)<br>[TV4_slide_script.md](TV4_slide_script.md) | Slide PowerPoint chuẩn 16:9 thiết kế sẵn (6 slide) kèm kịch bản thuyết minh chi tiết và câu hỏi phản biện bảo vệ đồ án (Q&A). |
| **Cấu hình P đã khóa trên Dev** | [p_locked_config.json](p_locked_config.json) | File JSON đặc tả đầy đủ kiến trúc, trọng số và cutoff 0.30 của P đã khóa ngày 13/11 theo Issue #9. |
| **Bảng số liệu CSV tái lập** | [artifacts/comparison_summary.csv](artifacts/comparison_summary.csv)<br>[artifacts/comparison_by_class.csv](artifacts/comparison_by_class.csv)<br>[artifacts/survey_clip_limit_ca_on.csv](artifacts/survey_clip_limit_ca_on.csv)<br>[artifacts/survey_clip_limit_ca_off.csv](artifacts/survey_clip_limit_ca_off.csv) | Dùng làm Bảng 1 & 2 trong báo cáo và slide; số liệu phân tầng chi tiết. |
| **Biểu đồ cột phân tầng** | [artifacts/figures/stratified_map50_comparison.png](artifacts/figures/stratified_map50_comparison.png)<br>[artifacts/figures/stratified_f1_comparison.png](artifacts/figures/stratified_f1_comparison.png) | Chèn trực tiếp vào mục Kết quả thực nghiệm của slide và báo cáo. |
| **Ảnh trung gian tiền xử lý CLAHE** | [artifacts/intermediate_images/Japan_000070_clahe_sweep_comparison.jpg](artifacts/intermediate_images/Japan_000070_clahe_sweep_comparison.jpg)<br>[artifacts/intermediate_images/Japan_000091_clahe_sweep_comparison.jpg](artifacts/intermediate_images/Japan_000091_clahe_sweep_comparison.jpg)<br>[artifacts/intermediate_images/Japan_001180_clahe_sweep_comparison.jpg](artifacts/intermediate_images/Japan_001180_clahe_sweep_comparison.jpg) | Minh họa sự biến thiên độ tương phản qua các mức clip_limit 1.0, 2.0, 4.0 trên 3 ca tiêu biểu (định dạng JPG nhẹ < 250 KB). |

---

## 2. Tóm Tắt Cách Tính Điểm và Quy Tắc Ghép Nhãn Chuẩn

1. **Vì sao dùng Bounding Box thay vì Mask:**
   * Dữ liệu RDD2022 không có nhãn mask pixel; hộp chữ nhật bao quanh vết nứt (bounding box) chứa phần lớn là kết cấu nền đường nhựa xung quanh (diện tích vết nứt thực tế ước lượng chưa đo chỉ chiếm phần rất nhỏ). Đo Mask mIoU sẽ bị sai lệch hoàn toàn bởi nền đường. Bài toán bảo trì thực tế là Object Detection.
2. **Hệ thống Metric 2 cấp độ:**
   * **Cấp 1 (Ranking):** $mAP@0.5$ (chính) và $mAP@0.5:0.95$ (phụ) theo chuẩn COCO nội suy 101 điểm Recall ($R_{101}$) dùng `pycocotools 2.0.11`, có test với đáp án tính tay. Toàn bộ dự đoán được gộp chung (**Global Pooling**), không trung bình cộng ảnh.
   * **Cấp 2 (Operational):** Precision, Recall, F1 tại điểm cắt $\tau_{conf} = 0.30$ và $\tau_{IoU} = 0.5$.
3. **Quy tắc ghép nhãn 1-1 và xử lý ngoại lệ:**
   * Ghép tham lam theo score giảm dần, bảo toàn nhãn (D00, D10, D20).
   * **Duplicate Detection:** Dự đoán trùng lặp thứ 2 trở đi trên cùng 1 GT bị phạt thành False Positive (FP).
   * **Negative Images:** Bảo toàn 100% ảnh không có mục tiêu; mọi dự đoán trên ảnh sạch đều bị tính là FP.

---

## 3. Cấu Hình P Đã Khóa và Phân Tích Độ Nhạy E2

* **Trạng thái khóa P:** Cấu hình Phương pháp P (YOLOv8-s, CLAHE clip 2, CA ON tại P3, reduction 8, imgsz 640, cutoff $\tau_{conf} = 0.30$) đã được **khóa chính thức từ ngày 13/11/2026** (theo [Issue #9](https://github.com/KatoPan625/Computer_Vision_41/issues/9)). E2 không dùng để chọn hay khóa lại P (tránh biến Evaluation thành tập chọn mô hình sau khi E1 đã mở).
* **Kết quả trên 18 ảnh Development:**
   * Cấu hình P đã khóa đạt $mAP@0.5 = 0.2300$, $mAP@0.5:0.95 = 0.0738$, $F1 = 0.2857$.
   * **Nhận xét quan trọng:** *"Trên 18 ảnh Development, cấu hình P đã khóa (clip 2, CA ON) cho mAP50 cao nhất; vì chỉ có 16 GT, chênh lệch 1 TP giữa các cấu hình chưa đủ để kết luận tối ưu."*
* **Giới hạn Train-Inference Mismatch và Lựa chọn Checkpoint:**
   * Checkpoint duy nhất được huấn luyện cố định với clip 2 và CA ON. Việc đổi clip hoặc tắt CA lúc suy luận tạo lệch phân bố train-test.
   * Vì vậy, số FP tăng vọt khi CA OFF phản ánh mô hình phụ thuộc vào trọng số của CA, chưa chứng minh được cơ chế lọc hướng độc lập của CA, và clip 2 đạt kết quả cao một phần lớn vì trùng với điều kiện lúc train (tương tự giới hạn câu 21 trong `TV2/docs/q02_defense_notes.md`).
   * Theo tài liệu của TV3 (`TV3/README.md`), epoch tốt nhất của P được chọn bằng AP50 trên chính 18 ảnh inner-validation này. Vì vậy 0.2300 của cấu hình P đã khóa là số lạc quan, và việc nó cao nhất trong E2 một phần do lựa chọn đó.

---

## 4. Hướng Dẫn Tái Lập Toàn Bộ Số Liệu và Tài Liệu Bàn Giao

### Bước 1: Tái lập bảng số liệu CSV, biểu đồ phân tầng và ảnh trung gian
```powershell
python TV4/run_e2_survey.py
```
Lệnh này sẽ tự động đọc dữ liệu 18 ảnh validation, tính toán qua `TV4Evaluator` (chuẩn `pycocotools 2.0.11`) và lưu kết quả vào `TV4/results/e2_survey/`.

### Bước 2: Tái sinh toàn bộ gói tài liệu bàn giao (.docx, .pptx, .md và artifacts)
```powershell
python TV4/scripts/build_tv4_deliverables.py
```
Lệnh này sẽ tự động đóng gói toàn bộ báo cáo Word, bài thuyết trình PowerPoint, các tệp Markdown và sao chép các tệp kết quả vào thư mục `TV4/deliverables/e2_and_tv4_handoff/`.
