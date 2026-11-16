# Phần Viết Báo Cáo Phân Hệ TV4 và Thực Nghiệm E2
*(Bản văn bản hoàn chỉnh dành cho Đạt TV1 tổng hợp vào Báo Cáo Đề Tài Word và Slide Tổng)*

**Người thực hiện:** TV4 (Tiến — Phụ trách Bộ chấm, Runner chung và Thí nghiệm E2)  
**Phân hệ:** Đề tài "Phát hiện vết nứt có độ tương phản thấp trên mặt đường nhựa" (Computer Vision 41)  
**File Word đi kèm:** [TV4_bao_cao_phan_he_va_E2.docx](TV4_bao_cao_phan_he_va_E2.docx)  

---

## 1. Giao Thức Đánh Giá và Phương Pháp Tính Điểm Chuẩn

### 1.1. Bản chất dữ liệu và lý do chọn Bounding Box thay vì Mask
Toàn bộ tập dữ liệu nghiên cứu được kế thừa từ tập RDD2022 (Japan) với nhãn gốc dạng Pascal VOC XML. Trong mỗi tệp XML, các tổn hại bề mặt đường được khoanh vùng bằng nhãn hình hộp chữ nhật `<bndbox>` (gồm `xmin`, `ymin`, `xmax`, `ymax`). Dữ liệu hoàn toàn **không có mặt nạ phân đoạn pixel (Segmentation Polygon Mask)** do chuyên gia gán thủ công.

Về mặt hình học, vết nứt mặt đường là các cấu trúc hình học cực kỳ thanh mảnh, uốn lượn; hộp chữ nhật bao quanh vết nứt (bounding box) chứa phần lớn là kết cấu nền đường nhựa xung quanh (background asphalt texture), diện tích rãnh nứt thực tế ước lượng chưa đo chỉ chiếm một phần rất nhỏ. Nếu áp dụng các độ đo phân đoạn như Mask mIoU hay Dice Coefficient lên bounding box, giá trị thu được sẽ bị làm loãng hoàn toàn bởi diện tích nền đường, không phản ánh đúng bản chất vết nứt. Mặt khác, trong bài toán kiểm định công trình giao thông thực tế, mục tiêu cốt lõi là khoanh vùng vị trí đoạn nứt nguy hiểm (Localization & Categorization) để xếp lịch bảo trì sửa chữa. Do đó, toàn bộ đề tài quy chuẩn bài toán về tác vụ **Object Detection**.

### 1.2. Hệ thống Metric COCO (dùng pycocotools 2.0.11, có test với đáp án tính tay)
Nhóm thống nhất chuẩn hóa phép đo theo chuẩn **COCO Detection Benchmark** thông qua backend chính thức `pycocotools 2.0.11` và được kiểm chứng đối chiếu với đáp án tính tay:
* **Metric xếp hạng đa ngưỡng (Ranking Metric):**
  * **$mAP@0.5$ (mAP50) — Metric chính (Primary Metric):** Đo diện tích dưới đường cong Precision-Recall tại ngưỡng trùng khớp $IoU = 0.50$ trên 101 điểm nội suy recall ($R_{101}$).
  * **$mAP@0.5:0.95$ (mAP50-95) — Metric phụ (Secondary Metric):** Trung bình mAP trên 10 ngưỡng IoU từ $0.50$ đến $0.95$ (bước nhảy $0.05$).
  * **Quy tắc gộp toàn cục (Global Pooling):** Toàn bộ dự đoán của các ảnh trong tập/tầng được gom chung lại thành một pool duy nhất để tính đường cong PR, tuyệt đối không lấy trung bình cộng của từng ảnh riêng lẻ.
* **Metric điểm vận hành cố định (Operational Metrics):**
  * Tại điểm cắt độ tin cậy $	au_{conf} = 0.30$ (đã khóa cho P) và $	au_{IoU} = 0.5$, tính toán Precision, Recall và F1-Score:
    $$Precision = \frac{TP}{TP + FP}, \quad Recall = \frac{TP}{TP + FN}, \quad F1 = \frac{2 \cdot Precision \cdot Recall}{Precision + Recall}$$

### 1.3. Quy tắc ghép nhãn 1-1 và xử lý trường hợp ngoại lệ
* **Bảo toàn nhãn mục tiêu:** Chỉ ghép nhãn trong không gian 3 lớp bắt buộc: `D00` (Nứt dọc), `D10` (Nứt ngang), `D20` (Nứt lưới/cá sấu). Dự đoán đúng vị trí nhưng sai lớp bị tính là 1 FP và 1 FN.
* **Ghép tham lam theo độ tin cậy (Greedy Confidence Matching):** Sắp xếp dự đoán theo score giảm dần. Dự đoán có score cao nhất đạt $IoU \ge 0.5$ với Ground Truth (GT) chưa ghép sẽ trở thành True Positive (TP).
* **Trừng phạt nghiêm khắc dự đoán trùng lặp (Duplicate Detection):** Nếu nhiều bounding box cùng bao phủ một hộp GT, chỉ hộp có score cao nhất được nhận TP, toàn bộ các hộp còn lại bị phạt thành **False Positive (FP)**.
* **Bảo toàn 100% ảnh sạch (Zero-target / Negative Images):** Không loại bỏ ảnh âm. Mọi dự đoán xuất hiện trên ảnh sạch đều bị tính là **False Positive (False Alarm)**, đảm bảo đánh giá trung thực tỷ lệ báo động giả trên mặt đường nguyên vẹn.

---

## 2. Kiến Trúc Bộ Chấm và Runner Đa Cấu Hình (UnifiedRunner)

TV4 cung cấp module `UnifiedRunner` (`TV4/src/runner.py`) nhằm thống nhất quy trình chạy thực nghiệm song song:
1. **Tự động hóa chạy batch nhiều mô hình:** Cho phép nạp đồng thời Baseline A, B, C, Phương pháp P và các biến thể Ablation E3. Tự động xuất file tổng hợp `comparison_summary.csv` và `comparison_by_class.csv` (Đạt dùng làm Bảng 1 & 2 trong báo cáo Word), cùng thư mục `figures/` chứa biểu đồ cột phân tầng và `cases/` chứa ảnh overlay chẩn đoán lỗi.
2. **Cơ chế chống rò rỉ dữ liệu (Evaluation Leakage Protection):**
   * Các cấu hình thuộc E1, E3, E4 chỉ nhận cutoff cố định (P = 0.30, A = 0.15, B = 0.05, C = 0.10). Chế độ `"auto"` bị cấm trên E1/E3/E4 để tránh việc tinh chỉnh ngưỡng trên tập kiểm thử.
   * Khi thực hiện hiệu chuẩn `"auto"` trên tập Development, hệ thống bắt buộc kiểm tra đối chiếu danh sách 18 ID inner-validation chính thức từ `TV2/reports/tv2_development/split.json`. Nếu thiếu hoặc sai split, runner sẽ ném ngoại lệ `ValueError`.
3. **Cơ chế khảo sát tham số E2:** Hàm `run_parameter_survey_e2` bắt buộc nhận `predictions_by_value` (dict ánh xạ từng giá trị tham số sang tập dự đoán độc lập tương ứng), loại trừ hoàn toàn việc âm thầm dùng chung dự đoán khi quét tham số mô hình.

---

## 3. Cấu Hình Phương Pháp P Khóa Trên Development

Theo quyết định chính thức của nhóm tại [GitHub Issue #9](https://github.com/KatoPan625/Computer_Vision_41/issues/9), cấu hình Phương pháp P đã được **chốt và khóa chính thức từ ngày 13/11/2026** (trước khi tiến hành E2) nhằm bảo đảm nguyên tắc khoa học, tránh rò rỉ dữ liệu sau khi tập Evaluation đã mở trong E1.

* **Kiến trúc mô hình:** YOLOv8-s tích hợp khối Coordinate Attention tại tầng P3 neck (node 22, `reduction = 8`).
* **Trọng số huấn luyện:** Checkpoint `best.pt` (SHA256: `972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e`), huấn luyện 20 epochs trên 45 ảnh Development (`seed = 42`).
* **Tiền xử lý CLAHE:** Kênh LAB/L với `clip_limit = 2.0`, `tile_grid_size = (8, 8)`, kích thước ảnh `imgsz = 640`.
* **Điểm cắt độ tin cậy:** Khóa cố định $\tau_{conf} = 0.30$ chung cho toàn bộ các thí nghiệm E2, E3 và E4.
* **Chi tiết file JSON bàn giao:** [`p_locked_config.json`](p_locked_config.json).

---

## 4. Kết Quả Thực Nghiệm E2 — Phân Tích Độ Nhạy Tham Số Trên Development

Thực nghiệm E2 thực hiện phân tích độ nhạy (Sensitivity Analysis) trên 18 ảnh Inner-Validation (Development) với 6 cấu hình suy luận độc lập (`TV3/deliverables/e2_development_20261114/`) nhằm khảo sát sự biến thiên khi thay đổi độ mạnh CLAHE (`clip_limit` 1.0, 2.0, 4.0) và trạng thái Coordinate Attention (CA ON / OFF):

### 4.1. Bảng số liệu toàn cục trên 18 ảnh Inner-Validation

| Cấu hình | clipLimit | CA | mAP@0.5 | mAP@0.5:0.95 | Precision | Recall | F1-Score | TP | FP | FN | FP ảnh âm |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| `E2_clip1_ca_off` | 1.0 | OFF | 0.0218 | 0.0062 | 0.0268 | 0.1875 | 0.0469 | 3 | 109 | 13 | 31 |
| `E2_clip1_ca_on` | 1.0 | ON | 0.2073 | 0.0624 | 0.6667 | 0.1250 | 0.2105 | 2 | 1 | 14 | **0** |
| `E2_clip2_ca_off` | 2.0 | OFF | 0.0355 | 0.0107 | 0.0455 | 0.2500 | 0.0769 | 4 | 84 | 12 | 32 |
| **`E2_clip2_ca_on` (P đã khóa)** | **2.0** | **ON** | **0.2300** | **0.0738** | **0.6000** | **0.1875** | **0.2857** | **3** | **2** | **13** | **1** |
| `E2_clip4_ca_off` | 4.0 | OFF | 0.0249 | 0.0104 | 0.0385 | 0.1250 | 0.0588 | 2 | 50 | 14 | 23 |
| `E2_clip4_ca_on` | 4.0 | ON | 0.1309 | 0.0541 | 0.5000 | 0.1250 | 0.2000 | 2 | 2 | 14 | **1** |

### 4.2. Phân tích phân tầng tương phản và theo lớp
* **Tầng tương phản:** Cấu hình P (`E2_clip2_ca_on`) đạt $mAP@0.5$ lần lượt là $0.1122$ (tầng Thấp), $0.1903$ (tầng Trung bình), và $0.3317$ (tầng Cao).
* **Theo lớp:** Lớp nứt lưới `D20` đạt hiệu năng cao nhất với $mAP@0.5 = 0.6208$; lớp nứt ngang `D10` đạt $0.0693$; lớp nứt dọc `D00` có $mAP@0.5 = 0.0$ trên 6 GT.

---

## 5. Phân Tích Cơ Chế Khoa Học và Giới Hạn Phương Pháp Luận

1. **Đánh giá thống kê trên tập Development:**
   * **Trên 18 ảnh Development, cấu hình P đã khóa (clip 2, CA ON) cho mAP50 cao nhất; vì chỉ có 16 GT, chênh lệch 1 TP giữa các cấu hình chưa đủ để kết luận tối ưu.**
2. **Quan sát thực nghiệm đối với CLAHE và CA:**
   * **Ảnh hưởng của Coordinate Attention:** Khi tắt CA lúc suy luận, FP tăng từ 1–2 lên 50–109 box (có tới 23–32 FP trên ảnh âm); vì checkpoint được train với CA ON, điều này cho thấy mô hình phụ thuộc vào CA, chưa chứng minh cơ chế lọc hướng độc lập.
   * **Biến thiên của tham số clip_limit:** Khi tăng từ `clip=1.0` lên `clip=2.0`, mAP50 tăng từ 0.2073 lên 0.2300; khi tăng tiếp lên `clip=4.0`, mAP50 giảm xuống 0.1309 và lớp D10 có mAP50 = 0.0 do nhiễu hạt sỏi đá che lấp đặc trưng. Tuy nhiên không thể khẳng định clip=2.0 là tối ưu toàn diện do clip=2.0 trùng với điều kiện lúc train.
3. **Giới hạn phương pháp luận (Train-Inference Mismatch và Lựa chọn Checkpoint):**
   * Checkpoint P duy nhất trong thí nghiệm được huấn luyện cố định với `clip_limit = 2.0` và `CA = ON`. Việc đổi clip hoặc tắt CA lúc suy luận chỉ là **inference-only ablation**, tạo sự lệch phân bố giữa huấn luyện và kiểm thử (**train-test mismatch / covariate shift**). Do đó, số FP tăng vọt khi CA OFF phản ánh mô hình phụ thuộc vào CA, chưa chứng minh độc lập cơ chế lọc hướng; đồng thời cấu hình clip=2.0 đạt kết quả cao một phần lớn là vì **trùng với điều kiện tiền xử lý lúc huấn luyện** (tương tự như giới hạn trong câu 21 của `TV2/docs/q02_defense_notes.md`).
   * Theo tài liệu của TV3 (`TV3/README.md`), epoch tốt nhất của P được chọn bằng AP50 trên chính 18 ảnh inner-validation này. Vì vậy con số $mAP@0.5 = 0.2300$ của cấu hình P đã khóa là một kết quả lạc quan, và việc nó đạt mAP cao nhất trong E2 một phần do lựa chọn đó.
