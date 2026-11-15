# Báo Cáo Thực Nghiệm E2 — Khảo Sát Tham Số và Chọn Cấu Hình P Trên Tập Development

**Người thực hiện:** TV4 (Tiến — Phụ trách Bộ chấm, Runner chung và Thí nghiệm E2)  
**Phối hợp:** TV3 (Khôi — Tác giả Phương pháp P, thực hiện suy luận lại E2 trên Development)  
**Phạm vi dữ liệu:** 18 ảnh Inner-Validation thuộc tập Development (phân chia chuẩn `TV2/reports/tv2_development/split.json`, `seed=42`, 6 ảnh/tầng tương phản)  
**Checkpoint sử dụng:** Duy nhất 1 checkpoint P đã huấn luyện và khóa (`TV3/results/p02_finetune/20261107T184550+0700/training/best.pt`, SHA256: `972fb4ac...`)  
**Ngưỡng vận hành:** Cố định $\tau_{conf} = 0.30$ (khóa theo chuẩn P04 / M04)  
**Thời điểm thực hiện:** 15/11/2026  

---

## 1. Mục Tiêu và Thiết Kế Khảo Sát (Experiment Setup)

Thí nghiệm E2 nhằm đánh giá tác động cơ chế của hai thành phần kỹ thuật cốt lõi trong Phương pháp Đề xuất P:
1. **Kỹ thuật 1 — Tiền xử lý tăng cường độ tương phản (CLAHE LAB/L):** Khảo sát tham số `clip_limit` với 3 mức độ:
   * `clip_limit = 1.0`: Tăng nhẹ độ tương phản cục bộ.
   * `clip_limit = 2.0`: Mức cân bằng mặc định của ứng viên P.
   * `clip_limit = 4.0`: Tăng mạnh độ tương phản cục bộ (nguy cơ khuếch đại nhiễu nền đường).
2. **Kỹ thuật 2 — Khối tập trung không gian/kênh Coordinate Attention (CA):** Khảo sát trạng thái:
   * `CA = ON`: Kích hoạt Coordinate Attention tại tầng cổ P3 (node 22).
   * `CA = OFF`: Tắt CA (identity mapping), chỉ dựa vào backbone YOLOv8-s.

Tổ hợp 2 yếu tố này tạo thành **6 cấu hình thử nghiệm độc lập** được suy luận lại từ raw Development bởi TV3 (tại `TV3/deliverables/e2_development_20261114/`):
* `E2_clip1_ca_off` (clip 1, CA OFF)
* `E2_clip1_ca_on` (clip 1, CA ON)
* `E2_clip2_ca_off` (clip 2, CA OFF)
* `E2_clip2_ca_on` (clip 2, CA ON — **Ứng viên P gốc**)
* `E2_clip4_ca_off` (clip 4, CA OFF)
* `E2_clip4_ca_on` (clip 4, CA ON)

---

## 2. Bảng Tổng Hợp Số Liệu Định Lượng (Quantitative Results)

Số liệu được tính toán thông qua Bộ chấm chuẩn mực `TV4Evaluator` (sử dụng backend chính thức `pycocotools 2.0.11`, $IoU=0.5:0.95$, $maxDets=100$, ngưỡng vận hành $\tau_{conf}=0.30$):

### 2.1. Kết quả Toàn cục trên 18 ảnh Inner-Validation (Overall Summary)

| Cấu hình | clipLimit | CA | mAP@0.5 | mAP@0.5:0.95 | Precision | Recall | F1-Score | TP | FP | FN | FP ảnh sạch |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| `E2_clip1_ca_off` | 1.0 | OFF | 0.0218 | 0.0062 | 0.0268 | 0.1875 | 0.0469 | 3 | 109 | 13 | 31 |
| `E2_clip1_ca_on` | 1.0 | ON | 0.2073 | 0.0624 | 0.6667 | 0.1250 | 0.2105 | 2 | 1 | 14 | **0** |
| `E2_clip2_ca_off` | 2.0 | OFF | 0.0355 | 0.0107 | 0.0455 | 0.2500 | 0.0769 | 4 | 84 | 12 | 32 |
| **`E2_clip2_ca_on` (P-Locked)** | **2.0** | **ON** | **0.2300** | **0.0738** | **0.6000** | **0.1875** | **0.2857** | **3** | **2** | **13** | **1** |
| `E2_clip4_ca_off` | 4.0 | OFF | 0.0249 | 0.0104 | 0.0385 | 0.1250 | 0.0588 | 2 | 50 | 14 | 23 |
| `E2_clip4_ca_on` | 4.0 | ON | 0.1309 | 0.0541 | 0.5000 | 0.1250 | 0.2000 | 2 | 2 | 14 | **1** |

> [!IMPORTANT]
> **Điểm gãy quan sát:** Cấu hình **`E2_clip2_ca_on`** đạt hiệu năng vượt trội toàn diện trên cả 3 chỉ số quan trọng nhất:
> * $mAP@0.5 = 0.2300$ (cao nhất)
> * $mAP@0.5:0.95 = 0.0738$ (cao nhất)
> * $F1 = 0.2857$ (cao nhất)

---

### 2.2. Phân Tích Phân Tầng Theo Độ Tương Phản (Stratified Contrast Breakdown)

| Cấu hình | Tầng tương phản | Ảnh | GT | Preds | TP | FP | FN | Precision | Recall | F1 | mAP@0.5 | mAP@0.5:0.95 |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **`E2_clip2_ca_on`** | Thấp (`Tuong_phan_thap`) | 6 | 3 | 0 | 0 | 0 | 3 | 0.0000 | 0.0000 | 0.0000 | 0.1122 | 0.0673 |
| | Trung bình (`Tuong_phan_trung_binh`) | 6 | 9 | 1 | 1 | 0 | 8 | 1.0000 | 0.1111 | 0.2000 | 0.1903 | 0.0677 |
| | Cao (`Tuong_phan_cao`) | 6 | 4 | 4 | 2 | 2 | 2 | 0.5000 | 0.5000 | 0.5000 | 0.3317 | 0.1327 |
| `E2_clip1_ca_on` | Thấp | 6 | 3 | 0 | 0 | 0 | 3 | 0.0000 | 0.0000 | 0.0000 | 0.1683 | 0.1010 |
| | Trung bình | 6 | 9 | 0 | 0 | 0 | 9 | 0.0000 | 0.0000 | 0.0000 | 0.1857 | 0.0431 |
| | Cao | 6 | 4 | 3 | 2 | 1 | 2 | 0.6667 | 0.5000 | 0.5714 | 0.3317 | 0.0997 |
| `E2_clip4_ca_on` | Thấp | 6 | 3 | 1 | 0 | 1 | 3 | 0.0000 | 0.0000 | 0.0000 | 0.0259 | 0.0026 |
| | Trung bình | 6 | 9 | 0 | 0 | 0 | 9 | 0.0000 | 0.0000 | 0.0000 | 0.1958 | 0.1120 |
| | Cao | 6 | 4 | 3 | 2 | 1 | 2 | 0.6667 | 0.5000 | 0.5714 | 0.2211 | 0.0884 |
| `E2_clip2_ca_off` | Thấp | 6 | 3 | 44 | 1 | 43 | 2 | 0.0227 | 0.3333 | 0.0426 | 0.0198 | 0.0059 |
| | Trung bình | 6 | 9 | 32 | 1 | 31 | 8 | 0.0313 | 0.1111 | 0.0488 | 0.0349 | 0.0116 |
| | Cao | 6 | 4 | 12 | 2 | 10 | 2 | 0.1667 | 0.5000 | 0.2500 | 0.1106 | 0.0442 |

---

### 2.3. Phân Tích Hiệu Năng Theo Từng Lớp Vết Nứt (Per-Class Breakdown)

| Cấu hình | Lớp vết nứt | GT Count | mAP@0.5 | mAP@0.5:0.95 | Nhận xét |
|---|---|:---:|:---:|:---:|---|
| **`E2_clip2_ca_on`** | `D00` (Nứt dọc) | 6 | 0.0000 | 0.0000 | Vết nứt mảnh, độ tin cậy thấp hơn floor 0.30 |
| | `D10` (Nứt ngang) | 5 | 0.0693 | 0.0416 | Cao nhất trong các cấu hình CA ON |
| | `D20` (Nứt lưới/cá sấu) | 5 | **0.6208** | **0.1797** | Hiệu năng vượt trội, bắt trọn các mảng nứt lớn |
| `E2_clip1_ca_on` | `D00` (Nứt dọc) | 6 | 0.0000 | 0.0000 | |
| | `D10` (Nứt ngang) | 5 | 0.0520 | 0.0312 | Thấp hơn clip=2.0 |
| | `D20` (Nứt lưới/cá sấu) | 5 | 0.5700 | 0.1559 | Thấp hơn clip=2.0 |
| `E2_clip4_ca_on` | `D00` (Nứt dọc) | 6 | 0.0000 | 0.0000 | |
| | `D10` (Nứt ngang) | 5 | 0.0000 | 0.0000 | Bị nhiễu hạt xóa mất đặc trưng nứt ngang |
| | `D20` (Nứt lưới/cá sấu) | 5 | 0.3926 | 0.1622 | Giảm mạnh do sỏi đá bị đẩy tương phản quá mức |

---

## 3. Phân Tích Cơ Chế và Nhận Xét Khoa Học (Physical Mechanism Insights)

### 3.1. Cơ chế của Khối Coordinate Attention (CA)
* **Khả năng triệt tiêu False Alarm vượt bậc:**
  * Khi **CA OFF**, detector YOLOv8-s sinh ra từ **50 đến 109 dự đoán giả (FP)** trên 18 ảnh, trong đó có tới **23 đến 32 FP rơi vào các ảnh sạch (ảnh negative hoàn toàn không có vết nứt)**. Kết cấu hạt đá dăm trên mặt đường bị mô hình nhầm lẫn thành vết nứt, khiến Precision chỉ đạt $2.6\% - 4.5\%$ và mAP@0.5 tụt xuống mức không sử dụng được ($0.021 - 0.035$).
  * Khi **CA ON**, số lượng FP giảm ngoạn mục xuống chỉ còn **1 đến 2 hộp**, số FP trên ảnh sạch giảm về gần như triệt để ($0 - 1$ hộp). Precision tăng vọt lên **$50.0\% - 66.7\%$**.
  * **Giải thích cơ chế:** Khối Coordinate Attention phân rã đặc trưng theo hai hướng không gian độc lập ($X$ và $Y$). Vết nứt mặt đường là đối tượng có tính định hướng một chiều rất mạnh (dài và hẹp), trong khi các hạt đá dăm hoặc vệt dầu loang là các cụm đẳng hướng hai chiều. Nhờ cơ chế chiếu 1D của CA, mạng dễ dàng phân biệt được cấu trúc dải hẹp của vết nứt và dập tắt hoàn toàn các kích hoạt do kết cấu sỏi đá gây ra.

### 3.2. Đánh đổi (Trade-off) của Tham số CLAHE `clip_limit`
* **`clip_limit = 1.0` (Tăng tương phản nhẹ):**
  * Tăng nhẹ độ dốc tương phản giúp giảm nhiễu nền đường, đạt độ chính xác cao nhất (Precision 66.7%, 0 FP trên ảnh sạch), nhưng biên độ tương phản chưa đủ để kích hoạt detector trên các vết nứt trung bình/mờ $\rightarrow$ mAP@0.5 dừng ở 0.2073.
* **`clip_limit = 2.0` (Cân bằng tối ưu — Điểm cực đại):**
  * Tăng vừa đủ độ tương phản của rãnh nứt mà không biến hạt đá dăm thành cạnh giả.
  * Giúp detector bắt thêm vết nứt ở tầng Trung bình (TP tăng lên 3), đẩy mAP@0.5 đạt đỉnh **0.2300**, mAP@0.5:0.95 đạt đỉnh **0.0738**, và F1 đạt đỉnh **0.2857**.
* **`clip_limit = 4.0` (Khuếch đại quá mức — Điểm gãy suy giảm):**
  * Khi clip_limit quá cao, histogram của từng ô cục bộ bị dồn ép mạnh, các hạt sỏi nhỏ và bóng đổ vi mô của bề mặt bê tông nhựa bị biến thành các đường biên có độ tương phản gắt gao.
  * Hậu quả: Mạng bị "ngộ độc" đặc trưng cạnh giả, làm mất dấu vết nứt ngang D10 ($mAP50 = 0.0$), mAP@0.5 toàn cục rớt thẳng từ $0.2300$ xuống $0.1309$ (giảm $43\%$).

---

## 4. Minh Chứng Trực Quan (Visual Artifacts)

### 4.1. Ảnh Trung Gian Tiền Xử Lý CLAHE (Intermediate Sweep Images)
Đã sinh các chuỗi so sánh trực quan từ ảnh gốc đến các mức clip 1, 2, 4 trên 3 ca tiêu biểu đại diện cho 3 tầng tương phản (lưu tại `TV4/results/e2_survey/intermediate_images/`):
* [Japan_000070_clahe_sweep_comparison.png](file:///d:/Xử lý hình ảnh/BT lon/Computer_Vision_41/TV4/results/e2_survey/intermediate_images/Japan_000070_clahe_sweep_comparison.png) — *Tầng Thấp: Cho thấy vết nứt rãnh sâu dần hiện rõ ở clip=2.0 nhưng bắt đầu nổi nhiễu hạt ở clip=4.0.*
* [Japan_000091_clahe_sweep_comparison.png](file:///d:/Xử lý hình ảnh/BT lon/Computer_Vision_41/TV4/results/e2_survey/intermediate_images/Japan_000091_clahe_sweep_comparison.png) — *Tầng Trung bình: Minh họa độ nổi khối của vân nứt cá sấu.*
* [Japan_001180_clahe_sweep_comparison.png](file:///d:/Xử lý hình ảnh/BT lon/Computer_Vision_41/TV4/results/e2_survey/intermediate_images/Japan_001180_clahe_sweep_comparison.png) — *Tầng Cao: Mặt đường nhựa tiêu chuẩn.*

### 4.2. Biểu Đồ So Sánh Định Lượng Nhóm (Stratified Figures)
* [stratified_map50_comparison.png](file:///d:/Xử lý hình ảnh/BT lon/Computer_Vision_41/TV4/results/e2_survey/figures/stratified_map50_comparison.png) — *Đồ thị cột nhóm so sánh mAP@0.5 giữa 6 cấu hình qua 3 tầng tương phản và toàn tập.*
* [stratified_f1_comparison.png](file:///d:/Xử lý hình ảnh/BT lon/Computer_Vision_41/TV4/results/e2_survey/figures/stratified_f1_comparison.png) — *Đồ thị cột nhóm so sánh F1-Score.*

### 4.3. Bảng Dữ Liệu Tái Lập (CSV Artifacts)
* [comparison_summary.csv](file:///d:/Xử lý hình ảnh/BT lon/Computer_Vision_41/TV4/results/e2_survey/comparison_summary.csv) — Bảng chỉ số chi tiết từng tầng và toàn tập.
* [comparison_by_class.csv](file:///d:/Xử lý hình ảnh/BT lon/Computer_Vision_41/TV4/results/e2_survey/comparison_by_class.csv) — Bảng chỉ số chi tiết theo 3 lớp mục tiêu D00, D10, D20.
* [survey_clip_limit_ca_on.csv](file:///d:/Xử lý hình ảnh/BT lon/Computer_Vision_41/TV4/results/e2_survey/survey_clip_limit_ca_on/survey_clip_limit_ca_on.csv) — Bảng khảo sát đơn biến clip_limit khi bật CA.
* [survey_clip_limit_ca_off.csv](file:///d:/Xử lý hình ảnh/BT lon/Computer_Vision_41/TV4/results/e2_survey/survey_clip_limit_ca_off/survey_clip_limit_ca_off.csv) — Bảng khảo sát đơn biến clip_limit khi tắt CA.

---

## 5. Kết Luận và Khóa Cấu Hình Cho E3 & E4

1. **Khẳng định khoa học:** Cấu hình **`clip_limit = 2.0`** kết hợp **`Coordinate Attention = ON`** (`E2_clip2_ca_on`) là cấu hình tối ưu tuyệt đối trên tập Development.
2. **Khóa thông số sản xuất:**
   * Tiền xử lý: CLAHE LAB/L với `clip_limit = 2.0`, `tile_grid_size = (8, 8)`.
   * Kiến trúc mạng: YOLOv8-s tích hợp Coordinate Attention tại P3 (`reduction = 8`).
   * Điểm cắt độ tin cậy: Khóa $\tau_{conf} = 0.30$ chung cho toàn bộ các thí nghiệm so sánh E3 và E4 tiếp theo.
3. **Bàn giao:** Đạt (TV1) và TV5 có thể trực tiếp trích dẫn bảng số liệu và đồ thị trong báo cáo này để phục vụ viết thuyết minh mục Thí nghiệm E2 và chuẩn bị cho Thí nghiệm E3 (Ablation Study).
