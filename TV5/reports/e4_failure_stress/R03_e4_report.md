# R03 — Báo Cáo Kết Quả Thực Nghiệm E4: Khảo Sát Điểm Gãy Suy Giảm Tương Phản (Failure & Stress Breakdown Analysis)

**Người thực hiện:** TV5 (Trần Gia Huy), phối hợp chạy thực nghiệm cùng TV2 (An)  
**Môn học:** Xử lý ảnh và Thị giác máy tính (121036) — Nhóm 41  
**Đề tài:** Phát hiện vết nứt có độ tương phản thấp trên mặt đường nhựa (Lớp D00, D10, D20)  
**Ngày hoàn thành chạy thực nghiệm:** 26/11/2026  
**Mã đầu việc liên quan:** R02, R03, P01, M03, E4, YC10  
**Đối tượng bàn giao:** Đạt (TV1 — Tích hợp Báo cáo tổng thể và Slide bảo vệ)  

---

## 1. Thiết Lập Thực Nghiệm và Nguồn Dữ Liệu

Thực nghiệm **E4 (Failure & Stress Analysis)** được thực thi trên tập **18 ảnh inner-validation Development** (`TV2/reports/tv2_development/split.json`, SHA256 `751c98bc9a442635c9257f818a13a8908157f687fbbc9f450bd5759e1d881fb8`), gồm **16 ground-truth (GT)** phân bố qua 3 tầng (`Tuong_phan_cao`: 6 ảnh / 4 GT, `Tuong_phan_trung_binh`: 6 ảnh / 9 GT, `Tuong_phan_thap`: 6 ảnh / 3 GT). Tập `Evaluation` không được sử dụng.

- **Biến đổi suy giảm tương phản:** Nén affine kênh $L$ (CIE LAB) qua 6 mức $\alpha \in \{1.0, 0.75, 0.5, 0.25, 0.125, 0.0\}$ bằng [`TV5/scripts/stress_contrast.py`](../../scripts/stress_contrast.py) (tại $\alpha = 1.0$ giữ nguyên ảnh gốc để không phát sinh sai số round-trip `BGR->LAB->BGR`).
- **Ba tuyến mô hình và cutoff cố định (không dùng `auto`):**
  - **Tuyến A (YOLOv8-n ảnh thô):** checkpoint `A_run01/best_common_map50.pt` (SHA256 `d87e3994...`), cutoff **`0.15`**.
  - **Tuyến B (YOLOv8-n + CLAHE):** checkpoint `B_run01/best_common_map50.pt` (SHA256 `1e60e9d1...`), cutoff **`0.05`**.
  - **Phương pháp P (YOLOv8-s + CLAHE + Coordinate Attention):** checkpoint khóa TV3 `best.pt` (SHA256 `972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e`), cutoff **`0.30`**.
- **Bộ chấm chuẩn:** `TV4.src.metrics.evaluate_detections` (`pycocotools 2.0.11`, `iou_threshold=0.5`, `max_dets=100`).
- **Minh chứng đầu ra & tái tạo:** [`TV5/deliverables/e4/e4_breakdown_summary.csv`](../../deliverables/e4/e4_breakdown_summary.csv), [`TV5/deliverables/e4/e4_by_stratum.csv`](../../deliverables/e4/e4_by_stratum.csv), [`TV5/deliverables/e4/e4_breakdown_curve.png`](../../deliverables/e4/e4_breakdown_curve.png), [`TV5/deliverables/e4/manifest.json`](../../deliverables/e4/manifest.json) và thư mục [`TV5/deliverables/e4/predictions/`](../../deliverables/e4/predictions/).

---

## 2. Kết Luận Trung Thực Từ Số Liệu Thực Đo

1. **Phương pháp P giữ ổn định hơn A ở mức suy giảm nhẹ–vừa ($\alpha = 0.75, 0.5$), nhưng gãy tại cùng mốc $\alpha^* = 0.25$ với A:**
   - Tại $\alpha = 0.75$, P giữ được **`97.30%`** mức chuẩn ($mAP@0.5 = 0.2238$ so với $0.2300$), nhỉnh hơn Tuyến A ($0.2213$, còn `87.18%`).
   - Tại $\alpha = 0.5$, P giữ **`81.33%`** mức chuẩn ($mAP@0.5 = 0.1871$, `TP=2, FP=0`), cao hơn Tuyến A ($0.1657$, còn `65.25%`, `TP=2, FP=6`).
   - Tuy nhiên khi nén xuống **$\alpha \le 0.25$**, cả A và P đều vượt ngưỡng suy giảm $> 50\%$ và chạm điểm gãy tại **$\alpha^*_A = \alpha^*_P = 0.25$**. Riêng P từ $\alpha = 0.25$ trở xuống (`0.25`, `0.125`, `0.0`) **không còn bất kỳ TP nào** ở cutoff `0.30` (`TP=0, FP=0, FN=16`; `mAP@0.5` chỉ còn `0.0218`, `0.0191`, `0.0244`).
2. **Giả thuyết "P đẩy điểm gãy $\alpha^*$ xuống thấp hơn A" không được ủng hộ:**
   - Trên tập 18 ảnh inner-validation này, P không dời được điểm gãy vận hành xuống thấp hơn Tuyến A ($\alpha^*_P = \alpha^*_A = 0.25$).
3. **Tuyến B dao động mạnh và gãy ngay tại $\alpha^*_B = 0.75$:**
   - Mốc gốc của B tại $\alpha = 1.0$ vốn đã thấp ($mAP@0.5 = 0.0967$) kèm rất nhiều báo nhầm (`TP=5, FP=70` tại cutoff `0.05`).
   - Tại $\alpha = 0.75$ và $\alpha = 0.5$, $mAP@0.5$ của B giảm còn `0.0447` (`46.22%`) và `0.0369` (`38.13%`), kích hoạt điều kiện gãy $\alpha^*_B = 0.75$.
   - Tại $\alpha = 0.25$, $mAP@0.5$ của B bất ngờ vọt lên `0.1447` (`149.68%` mức gốc) dù số TP thực tế giảm từ `5` xuống `2` và vẫn có `51` FP — phản ánh sự bất ổn của đường cong AP khi mẫu ít và nền nhiễu CLAHE lớn.

---

## 3. Bảng Số Liệu Tổng Hợp Qua 6 Mức $\alpha$

Nguồn: [`TV5/deliverables/e4/e4_breakdown_summary.csv`](../../deliverables/e4/e4_breakdown_summary.csv). Mốc chuẩn $\alpha = 1.0$ khớp chính xác với bảng đối chiếu `ABCP_inner_validation.csv` của gói B04 (`A=0.2539`, `B=0.0967`, `P=0.2300`).

| $\alpha$ | Tuyến A (`cutoff=0.15`) mAP@0.5 (Tỷ lệ / TP / FP) | Tuyến B (`cutoff=0.05`) mAP@0.5 (Tỷ lệ / TP / FP) | Phương pháp P (`cutoff=0.30`) mAP@0.5 (Tỷ lệ / TP / FP) |
| :---: | :---: | :---: | :---: |
| **$1.000$** | $0.2539$ ($100.00\%$ / 3 / 1) | $0.0967$ ($100.00\%$ / 5 / 70) | $0.2300$ ($100.00\%$ / 3 / 2) |
| **$0.750$** | $0.2213$ ($87.18\%$ / 3 / 7) | **$0.0447$** ($46.22\%$ / 4 / 65) *(GÃY $\alpha^*_B$)* | $0.2238$ ($97.30\%$ / 3 / 1) |
| **$0.500$** | $0.1657$ ($65.25\%$ / 2 / 6) | $0.0369$ ($38.13\%$ / 3 / 62) | $0.1871$ ($81.33\%$ / 2 / 0) |
| **$0.250$** | **$0.0798$** ($31.42\%$ / 1 / 3) *(GÃY $\alpha^*_A$)* | $0.1447$ ($149.68\%$ / 2 / 51) | **$0.0218$** ($9.46\%$ / 0 / 0) *(GÃY $\alpha^*_P$)* |
| **$0.125$** | $0.0201$ ($7.92\%$ / 0 / 2) | $0.0439$ ($45.42\%$ / 1 / 45) | $0.0191$ ($8.30\%$ / 0 / 0) |
| **$0.000$** | $0.0613$ ($24.15\%$ / 2 / 14) | $0.0035$ ($3.61\%$ / 1 / 100) | $0.0244$ ($10.59\%$ / 0 / 0) |
| **$\alpha^*$** | **$0.25$** | **$0.75$** | **$0.25$** |

![Đồ thị đường cong suy giảm E4](../../deliverables/e4/e4_breakdown_curve.png)

---

## 4. Phân Tích Theo 3 Tầng Tương Phản (`e4_by_stratum.csv`)

Nguồn: [`TV5/deliverables/e4/e4_by_stratum.csv`](../../deliverables/e4/e4_by_stratum.csv).

### 4.1. Tầng Tương Phản Cao (`Tuong_phan_cao`: 6 ảnh, 4 GT)

| $\alpha$ | A mAP@0.5 (TP/FP) | B mAP@0.5 (TP/FP) | P mAP@0.5 (TP/FP) |
| :---: | :---: | :---: | :---: |
| `1.000` | $0.0845$ (0/1) | $0.0588$ (2/26) | $0.3317$ (2/2) |
| `0.750` | $0.1205$ (0/5) | $0.0532$ (2/27) | $0.3317$ (2/1) |
| `0.500` | $0.0710$ (0/2) | $0.0390$ (1/28) | $0.2500$ (1/0) |
| `0.250` | $0.0369$ (0/3) | $0.1789$ (1/18) | $0.0529$ (0/0) |
| `0.125` | $0.0088$ (0/2) | $0.1935$ (1/14) | $0.0229$ (0/0) |
| `0.000` | $0.1093$ (1/4) | $0.0070$ (0/39) | $0.0349$ (0/0) |

### 4.2. Tầng Tương Phản Trung Bình (`Tuong_phan_trung_binh`: 6 ảnh, 9 GT)

| $\alpha$ | A mAP@0.5 (TP/FP) | B mAP@0.5 (TP/FP) | P mAP@0.5 (TP/FP) |
| :---: | :---: | :---: | :---: |
| `1.000` | $0.4619$ (3/0) | $0.2054$ (3/25) | $0.1903$ (1/0) |
| `0.750` | $0.4002$ (3/2) | $0.1114$ (2/23) | $0.1848$ (1/0) |
| `0.500` | $0.3641$ (2/2) | $0.1028$ (2/21) | $0.1840$ (1/0) |
| `0.250` | $0.3462$ (1/0) | $0.2031$ (1/20) | $0.0259$ (0/0) |
| `0.125` | $0.2249$ (0/0) | $0.0144$ (0/20) | $0.0444$ (0/0) |
| `0.000` | $0.0767$ (1/4) | $0.0112$ (1/42) | $0.0755$ (0/0) |

### 4.3. Tầng Tương Phản Thấp (`Tuong_phan_thap`: 6 ảnh, 3 GT)

| $\alpha$ | A mAP@0.5 (TP/FP) | B mAP@0.5 (TP/FP) | P mAP@0.5 (TP/FP) |
| :---: | :---: | :---: | :---: |
| `1.000` | $0.1122$ (0/0) | $0.0168$ (0/19) | $0.1122$ (0/0) |
| `0.750` | $0.0091$ (0/0) | $0.0072$ (0/15) | $0.1683$ (0/0) |
| `0.500` | $0.0000$ (0/2) | $0.0025$ (0/13) | $0.1122$ (0/0) |
| `0.250` | $0.0000$ (0/0) | $0.0000$ (0/13) | $0.0000$ (0/0) |
| `0.125` | $0.0000$ (0/0) | $0.0000$ (0/11) | $0.0000$ (0/0) |
| `0.000` | $0.0000$ (0/6) | $0.0000$ (0/19) | $0.0000$ (0/0) |

*Nhận xét theo tầng:*
- Ở `Tuong_phan_thap` (3 GT), **cả A, B và P đều có `TP = 0` tại cutoff vận hành trên mọi mức $\alpha$**; các giá trị `mAP@0.5` $> 0$ ở $\alpha \ge 0.5$ của P (`0.1122`–`0.1683`) đến từ các dự đoán có điểm tin cậy thấp hơn cutoff `0.30` (nhưng trên ngưỡng sàn `0.001`), và rơi hẳn về `0.0000` từ $\alpha \le 0.25$.
- Ở `Tuong_phan_cao`, P đạt `mAP@0.5` cao hơn A tại $\alpha \in \{1.0, 0.75, 0.5\}$ (`0.3317`–`0.2500` so với `0.0845`–`0.0710`), nhưng ở `Tuong_phan_trung_binh`, A lại đạt `mAP@0.5` cao hơn P ở mọi mức $\alpha$.

---

## 5. Giới Hạn Thực Nghiệm & Giải Thích Cơ Chế

1. **Kích thước mẫu nhỏ (18 ảnh / 16 GT):** Chỉ một thay đổi nhỏ ở **1 TP** (hoặc thứ hạng confidence của một box) đã làm `mAP@0.5` toàn tập biến động lớn. Điều này lý giải hiện tượng $mAP@0.5$ của Tuyến B tăng vọt từ `0.0369` ($\alpha=0.5$) lên `0.1447` ($\alpha=0.25$) dù TP giảm từ `3` xuống `2`.
2. **Mức $\alpha = 0.0$ chỉ còn thông tin sắc độ $(a, b)$:** Khi $\alpha = 0.0$, kênh độ chói $L$ bị san phẳng hoàn toàn thành hằng số $\mu_L$. Do đó, các TP xuất hiện ở mức này (A có `TP=2` nhưng kèm `FP=14`, B có `TP=1` kèm `FP=100`) chỉ mang tính ngẫu nhiên/nhiễu nền, không phản ánh khả năng nhận diện cấu trúc vết nứt.
3. **Liên hệ cơ chế lượng tử hóa 8-bit và cutoff `0.30`:**
   - Theo $\Delta L_\alpha = \alpha \cdot \Delta L_0$, với tầng **tương phản thấp** ($\Delta L_0 \le 8$), khi nén về $\alpha = 0.125$ độ chênh lý thuyết chỉ còn $\Delta L_\alpha \le 1.0$ LSB (rơi vào vùng bão hòa lượng tử hóa 8-bit), còn tại $\alpha = 0.25$ chỉ còn $\le 2$ mức xám nên xếp hạng AP của P cũng rớt về `0.0000`.
   - Với tầng **trung bình/cao** ($\Delta L_0 \approx 15\text{--}30$), tại $\alpha = 0.25$ và $0.125$ độ chênh lý thuyết vẫn còn khoảng $3.8\text{--}7.5$ LSB và $1.9\text{--}3.75$ LSB; việc P tụt về `TP=0` từ $\alpha = 0.25$ cho thấy khi độ tương phản suy giảm, điểm tin cậy dự đoán của P rơi xuống dưới cutoff vận hành `0.30` trước khi chạm ngưỡng mất thông tin 1 LSB.

---

## 6. Lệnh Tái Tạo & Chấm Lại

Để chấm lại từ bộ predictions thật đã lưu trong [`TV5/deliverables/e4/predictions/`](../../deliverables/e4/predictions/) (khi máy có `TV1/Du_lieu_thu_nghiem` và `pycocotools==2.0.11`):

```powershell
python -B TV5/scripts/run_e4_experiment.py `
  --data-root TV1/Du_lieu_thu_nghiem `
  --predictions-dir TV5/deliverables/e4/predictions `
  --output-dir results/e4_recheck
```

Biên dịch lại file Word báo cáo E4 từ các artifact thực đo:

```powershell
python -B TV5/scripts/generate_e4_docx.py
```
