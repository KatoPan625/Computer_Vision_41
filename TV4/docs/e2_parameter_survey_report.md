# Báo Cáo Thực Nghiệm E2 — Khảo Sát và Phân Tích Độ Nhạy Tham Số Trên Tập Development

**Người thực hiện:** TV4 (Tiến — Phụ trách Bộ chấm, Runner chung và Thí nghiệm E2)  
**Phối hợp:** TV3 (Khôi — Tác giả Phương pháp P, thực hiện suy luận lại E2 trên Development)  
**Phạm vi dữ liệu:** 18 ảnh Inner-Validation thuộc tập Development (phân chia chuẩn `TV2/reports/tv2_development/split.json`, `seed=42`, 6 ảnh/tầng tương phản)  
**Checkpoint sử dụng:** Duy nhất 1 checkpoint P đã huấn luyện và khóa (`TV3/results/p02_finetune/20261107T184550+0700/training/best.pt`, SHA256: `972fb4ac...`)  
**Ngưỡng vận hành:** Cố định $\tau_{conf} = 0.30$ (khóa theo chuẩn P04 / M04)  
**Thời điểm thực hiện:** 15/11/2026  

---

## 1. Mục Tiêu và Thiết Kế Khảo Sát (Experiment Setup)

Thí nghiệm E2 nhằm thực hiện **phân tích độ nhạy (Sensitivity Analysis)** trên tập Development nhằm đánh giá phản ứng của Phương pháp Đề xuất P khi thay đổi hai thành phần kỹ thuật cốt lõi lúc suy luận:
1. **Kỹ thuật 1 — Tiền xử lý tăng cường độ tương phản (CLAHE LAB/L):** Khảo sát tham số `clip_limit` với 3 mức độ ($\ge 3$ giá trị):
   * `clip_limit = 1.0`: Tăng nhẹ độ tương phản cục bộ.
   * `clip_limit = 2.0`: Mức mặc định của mô hình P đã huấn luyện.
   * `clip_limit = 4.0`: Tăng mạnh độ tương phản cục bộ (nguy cơ khuếch đại nhiễu nền đường).
2. **Kỹ thuật 2 — Khối tập trung không gian/kênh Coordinate Attention (CA):** Khảo sát trạng thái:
   * `CA = ON`: Kích hoạt Coordinate Attention tại tầng cổ P3 (node 22).
   * `CA = OFF`: Tắt CA (identity mapping), chỉ dựa vào backbone YOLOv8-s.

Tổ hợp 2 yếu tố này tạo thành **6 cấu hình thử nghiệm độc lập** được suy luận lại từ raw Development bởi TV3 (tại `TV3/deliverables/e2_development_20261114/`):
* `E2_clip1_ca_off` (clip 1, CA OFF)
* `E2_clip1_ca_on` (clip 1, CA ON)
* `E2_clip2_ca_off` (clip 2, CA OFF)
* `E2_clip2_ca_on` (clip 2, CA ON — Cấu hình P đã khóa)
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
| **`E2_clip2_ca_on` (P đã khóa)** | **2.0** | **ON** | **0.2300** | **0.0738** | **0.6000** | **0.1875** | **0.2857** | **3** | **2** | **13** | **1** |
| `E2_clip4_ca_off` | 4.0 | OFF | 0.0249 | 0.0104 | 0.0385 | 0.1250 | 0.0588 | 2 | 50 | 14 | 23 |
| `E2_clip4_ca_on` | 4.0 | ON | 0.1309 | 0.0541 | 0.5000 | 0.1250 | 0.2000 | 2 | 2 | 14 | **1** |

> [!NOTE]
> Trên 18 ảnh Development, cấu hình P đã khóa (`clip_limit=2.0`, `CA=ON`) ghi nhận các chỉ số cao nhất trong 6 cấu hình khảo sát: $mAP@0.5 = 0.2300$, $mAP@0.5:0.95 = 0.0738$, $F1 = 0.2857$. Tuy nhiên, do kích thước tập inner-validation nhỏ (chỉ có 16 GT), sự khác biệt này cần được nhìn nhận trong khuôn khổ phân tích độ nhạy.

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
| **`E2_clip2_ca_on`** | `D00` (Nứt dọc) | 6 | 0.0000 | 0.0000 | Không phát hiện được vết nứt dọc (mAP50 = 0.0 trên 6 GT) |
| | `D10` (Nứt ngang) | 5 | 0.0693 | 0.0416 | Cao nhất trong các cấu hình CA ON |
| | `D20` (Nứt lưới/cá sấu) | 5 | **0.6208** | **0.1797** | Bắt tốt các mảng nứt lưới diện tích lớn |
| `E2_clip1_ca_on` | `D00` (Nứt dọc) | 6 | 0.0000 | 0.0000 | |
| | `D10` (Nứt ngang) | 5 | 0.0520 | 0.0312 | Thấp hơn clip=2.0 |
| | `D20` (Nứt lưới/cá sấu) | 5 | 0.5700 | 0.1559 | Thấp hơn clip=2.0 |
| `E2_clip4_ca_on` | `D00` (Nứt dọc) | 6 | 0.0000 | 0.0000 | |
| | `D10` (Nứt ngang) | 5 | 0.0000 | 0.0000 | Bị nhiễu hạt xóa mất đặc trưng nứt ngang |
| | `D20` (Nứt lưới/cá sấu) | 5 | 0.3926 | 0.1622 | Giảm mạnh do sỏi đá bị đẩy tương phản quá mức |

---

## 3. Phân Tích Cơ Chế và Nhận Xét Khoa Học (Physical Mechanism Insights)

### 3.1. Hiện tượng suy giảm khi tắt khối Coordinate Attention (CA)
* Khi **CA OFF**, số lượng dự đoán giả (FP) của mô hình tăng vọt từ 1–2 hộp lên mức **50 đến 109 hộp** trên 18 ảnh, trong đó có từ **23 đến 32 FP xuất hiện trên các ảnh sạch (negative)**. Precision rớt xuống mức $2.6\% - 4.5\%$, khiến $mAP@0.5$ toàn cục giảm sâu về $0.021 - 0.035$.
* Ngược lại, khi **CA ON**, số lượng FP được khống chế ở mức rất thấp (1–2 hộp), Precision đạt $50.0\% - 66.7\%$.

### 3.2. Sự biến thiên theo tham số CLAHE `clip_limit`
* **`clip_limit = 1.0`:** Mức tăng tương phản nhẹ giúp giữ số lượng báo động giả ở mức 0 trên ảnh sạch, nhưng biên độ tương phản chưa đủ để mô hình phát hiện các vết nứt ở tầng Trung bình $\rightarrow mAP@0.5 = 0.2073$.
* **`clip_limit = 2.0`:** Đạt điểm cân bằng cục bộ trên tập quan sát, phát hiện thêm 1 TP ở tầng Trung bình, đưa $mAP@0.5$ lên $0.2300$ và F1 lên $0.2857$.
* **`clip_limit = 4.0`:** Tăng tương phản quá mức làm khuếch đại nhiễu hạt sỏi đá và bóng đổ tế vi của nền đường. Cạnh giả từ đá dăm làm mạng bỏ sót hoàn toàn vết nứt ngang D10 ($mAP50 = 0.0$), kéo $mAP@0.5$ giảm mạnh về $0.1309$.

### 3.3. Giới Hạn Phương Pháp Luận (Train-Inference Mismatch)
> [!IMPORTANT]
> **Giới hạn quan trọng về diễn giải kết quả:**
> * Checkpoint duy nhất của Phương pháp P trong thí nghiệm (`best.pt`) được **huấn luyện cố định với `clip_limit = 2.0` và `CA = ON`**.
> * Việc thay đổi `clip_limit` (sang 1.0 hoặc 4.0) hoặc tắt CA (`CA = OFF`) chỉ diễn ra ở pha **suy luận (inference-only ablation)**, không phải là các mô hình được huấn luyện lại độc lập (retrained) với từng bộ tham số đó.
> * Việc can thiệp tham số tiền xử lý hoặc tắt khối kiến trúc lúc suy luận tạo ra sự lệch phân bố giữa huấn luyện và kiểm thử (**train-test mismatch / covariate shift**). Do đó:
>   1. Số lượng False Positive tăng vọt khi tắt CA lúc suy luận **chưa đủ để chứng minh một cách độc lập cơ chế lọc hướng của CA**, mà chủ yếu phản ánh rằng mạng nơ-ron đã được huấn luyện phụ thuộc mật thiết vào phân bố đặc trưng do khối CA tạo ra.
>   2. Cấu hình `clip_limit = 2.0` đạt kết quả cao nhất **một phần đáng kể là vì trùng khớp với điều kiện tiền xử lý lúc huấn luyện**, không thể khẳng định thuần túy rằng giá trị 2.0 là tối ưu toàn diện cho mọi bối cảnh.
>   3. Theo tài liệu của TV3 (`TV3/README.md`), epoch tốt nhất của P được chọn bằng AP50 trên chính 18 ảnh inner-validation này. Do đó, con số $0.2300$ của cấu hình P đã khóa là một kết quả có phần lạc quan, và việc nó đạt mAP cao nhất trong E2 một phần do lựa chọn đó.
> * Giới hạn này tương đồng với bản chất của Thí nghiệm E3 (Ablation Study) và đã được nhóm ghi nhận chính thức trong tài liệu phản biện kỹ thuật (xem `TV2/docs/q02_defense_notes.md`, câu 21).

---

## 4. Minh Chứng Trực Quan (Visual Artifacts)

*(Lưu ý: Thư mục `TV4/results/` không được commit vào git repository để tránh phình dung lượng. Để tái tạo lại toàn bộ bảng số liệu CSV, biểu đồ và ảnh minh họa, chạy lệnh: `python TV4/run_e2_survey.py` từ thư mục gốc của repository).*

### 4.1. Ảnh Trung Gian Tiền Xử Lý CLAHE (Intermediate Sweep Images)
Các chuỗi so sánh trực quan từ ảnh gốc đến các mức clip 1, 2, 4 trên 3 ca tiêu biểu đại diện cho 3 tầng tương phản được lưu tại `TV4/results/e2_survey/intermediate_images/`:
* [`../results/e2_survey/intermediate_images/Japan_000070_clahe_sweep_comparison.jpg`](../results/e2_survey/intermediate_images/Japan_000070_clahe_sweep_comparison.jpg) — *Tầng Thấp: Minh họa trực quan ảnh Gốc vs clip 1.0 vs clip 2.0 vs clip 4.0.*
* [`../results/e2_survey/intermediate_images/Japan_000091_clahe_sweep_comparison.jpg`](../results/e2_survey/intermediate_images/Japan_000091_clahe_sweep_comparison.jpg) — *Tầng Trung bình: Minh họa vân nứt lưới.*
* [`../results/e2_survey/intermediate_images/Japan_001180_clahe_sweep_comparison.jpg`](../results/e2_survey/intermediate_images/Japan_001180_clahe_sweep_comparison.jpg) — *Tầng Cao: Mặt đường nhựa tiêu chuẩn.*

### 4.2. Biểu Đồ So Sánh Định Lượng Phân Tầng (Figures)
* [`../results/e2_survey/figures/stratified_map50_comparison.png`](../results/e2_survey/figures/stratified_map50_comparison.png) — *Biểu đồ cột nhóm so sánh mAP@0.5 giữa 6 cấu hình qua 3 tầng tương phản và toàn tập.*
* [`../results/e2_survey/figures/stratified_f1_comparison.png`](../results/e2_survey/figures/stratified_f1_comparison.png) — *Biểu đồ cột nhóm so sánh F1-Score.*

### 4.3. Bảng Dữ Liệu Tái Lập (CSV Artifacts)
* [`../results/e2_survey/comparison_summary.csv`](../results/e2_survey/comparison_summary.csv) — Bảng chỉ số chi tiết từng tầng và toàn tập.
* [`../results/e2_survey/comparison_by_class.csv`](../results/e2_survey/comparison_by_class.csv) — Bảng chỉ số chi tiết theo 3 lớp mục tiêu D00, D10, D20.
* [`../results/e2_survey/survey_clip_limit_ca_on/survey_clip_limit_ca_on.csv`](../results/e2_survey/survey_clip_limit_ca_on/survey_clip_limit_ca_on.csv) — Bảng khảo sát đơn biến clip_limit khi bật CA.
* [`../results/e2_survey/survey_clip_limit_ca_off/survey_clip_limit_ca_off.csv`](../results/e2_survey/survey_clip_limit_ca_off/survey_clip_limit_ca_off.csv) — Bảng khảo sát đơn biến clip_limit khi tắt CA.

---

## 5. Kết Luận và Phân Tích Độ Nhạy Tham Số (Sensitivity Analysis)

1. **Tuân thủ quy trình kiểm thử và quyết định nhóm:**
   * Theo quyết định chính thức của nhóm tại [issue #9](https://github.com/KatoPan625/Computer_Vision_41/issues/9), cấu hình Phương pháp P (`clip_limit = 2.0`, `Coordinate Attention = ON`, `reduction = 8`, `imgsz = 640`, $\tau_{conf} = 0.30$) đã được **khóa chính thức từ ngày 13/11/2026 trước khi thực hiện E2**.
   * **Thí nghiệm E2 không dùng để chọn hay khóa cấu hình P.** Điều này nhằm bảo đảm tính toàn vẹn khoa học: vì Thí nghiệm E1 đã mở và đánh giá trên tập Evaluation (27 ảnh) vào ngày 09/11/2026, nên nếu dùng E2 để điều chỉnh hoặc lựa chọn lại cấu hình P sẽ biến tập Evaluation thành tập chọn mô hình, vi phạm nguyên tắc chống rò rỉ dữ liệu (data leakage).
2. **Đánh giá thống kê trên tập Development:**
   * **Trên 18 ảnh Development, cấu hình P đã khóa (clip 2, CA ON) cho mAP50 cao nhất; vì chỉ có 16 GT, chênh lệch 1 TP giữa các cấu hình chưa đủ để kết luận tối ưu.**
   * Khảo sát E2 đóng vai trò xác thực độ nhạy (Sensitivity Analysis): cho thấy mô hình P vận hành ổn định trong lân cận tham số thiết kế gốc (`clip_limit = 2.0`), nhưng hiệu năng suy giảm rõ rệt nếu tiền xử lý quá mức (`clip_limit = 4.0`) hoặc nếu gỡ bỏ khối tập trung không gian lúc suy luận.
3. **Bàn giao phục vụ báo cáo:**
   * Đạt (TV1) và TV5 sử dụng các bảng số liệu, biểu đồ và phân tích độ nhạy trong báo cáo này để đưa vào mục thảo luận thực nghiệm E2 và chuẩn bị cơ sở đối chiếu cho Thí nghiệm E3 (Ablation Study).
