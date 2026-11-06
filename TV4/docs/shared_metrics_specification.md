# Đặc Tả Bộ Tính Điểm Dùng Chung — Phân Hệ TV4
**Người thực hiện:** TV4 (Tiến — Phụ trách Bộ chấm, Runner chung và Thí nghiệm E2)  
**Phạm vi:** Đề tài "Phát hiện vết nứt có độ tương phản thấp trên mặt đường nhựa" (Computer Vision 41)  
**Mục tiêu:** Thực hiện 2 — Cung cấp bộ tính điểm dùng chung (`TV4/src/metrics.py`), chuẩn hóa công thức, kiểm tra bằng đáp án biết trước, các trường hợp rỗng và dự đoán trùng.

---

## 1. Giao Diện Nhập/Xuất Dùng Chung (Shared I/O Interface)

Bộ chấm TV4 cung cấp hàm giao diện chính:

```python
evaluate_detections(
    samples: Sequence[Any],
    predictions: Sequence[dict[str, Any]],
    confidence_threshold: float = 0.25,
    iou_threshold: float = 0.5,
    max_dets: int = 100
) -> dict[str, Any]
```

### 1.1. Cấu trúc đầu vào `samples`
Mỗi phần tử đại diện cho một ảnh trong tập đánh giá (có thể là dataclass `Sample` hoặc `dict`):
* `image_id` (str): Mã định danh duy nhất của ảnh (ví dụ: `"Japan_000001"`).
* `stratum` (str): Tầng độ tương phản (`"Tuong_phan_thap"`, `"Tuong_phan_trung_binh"`, `"Tuong_phan_cao"`).
* `width` (int), `height` (int): Kích thước ảnh gốc (ví dụ: 600, 600).
* `boxes` (Sequence[[x1, y1, x2, y2]]): Tọa độ bounding box dạng số thực half-open $[0, \text{dim}]$.
* `labels` (Sequence[str]): Danh sách nhãn chuỗi thuộc tập `("D00", "D10", "D20")`.

### 1.2. Cấu trúc đầu vào `predictions`
Mỗi phần tử là một dictionary tương ứng với một ảnh (bắt buộc phải có đủ bản ghi cho mọi `image_id`, kể cả khi mô hình không phát hiện được gì):
* `image_id` (str): Khớp chính xác với `sample.image_id`.
* `boxes` (Sequence[[x1, y1, x2, y2]]): Danh sách hộp dự đoán trên kích thước ảnh gốc.
* `class_ids` (Sequence[int]): Mã lớp số nguyên: `0` (`D00`), `1` (`D10`), `2` (`D20`).
* `scores` (Sequence[float]): Điểm tin cậy trong khoảng $[0.0, 1.0]$.

### 1.3. Cấu trúc kết quả đầu ra
Trả về dictionary gồm 4 trường tiêu chuẩn:
1. **`overall`**: Thống kê toàn tập gồm: `images`, `positive_images`, `negative_images`, `gt_count`, `pred_count`, `pred_count_all_scores`, `tp`, `fp`, `fn`, `precision`, `recall`, `f1`, `fp_on_negative_images`, `map50`, `map50_95`.
2. **`by_stratum`**: Danh sách kết quả tóm tắt cho từng tầng (`Tuong_phan_thap`, `Tuong_phan_trung_binh`, `Tuong_phan_cao`).
3. **`by_class`**: Bảng chỉ số AP50 và AP50-95 theo từng lớp của từng tầng.
4. **`per_image`**: Bảng dữ liệu chẩn đoán chi tiết của từng ảnh kèm danh sách trạng thái từng box (TP/FP, lý do lỗi, IoU, GT được ghép).

---

## 2. Công Thức Toán Học và Quy Trình Tính Toán

### 2.1. Điểm cắt vận hành (Precision, Recall, F1)
Tại ngưỡng $\tau_{\text{conf}}$ và $\tau_{\text{IoU}} = 0.5$:
$$\text{Precision} = \frac{TP}{TP + FP}, \quad \text{Recall} = \frac{TP}{TP + FN}, \quad F1 = \frac{2 \cdot TP}{2 \cdot TP + FP + FN}$$
Nếu $TP + FP = 0$, $\text{Precision} = 0.0$. Nếu $TP + FN = 0$, $\text{Recall} = 0.0$.

### 2.2. Xếp hạng đa ngưỡng (mAP theo chuẩn COCO $R_{101}$)
Với mỗi lớp $c \in \{0, 1, 2\}$, toàn bộ dự đoán trên tập ảnh được gộp chung và sắp xếp theo $\text{score} \downarrow$. Đường cong Precision-Recall được tính lũy tích:
$$\text{AP} = \frac{1}{101} \sum_{r \in \{0.00, 0.01, \dots, 1.00\}} \max_{\tilde{r} \ge r} P(\tilde{r})$$
* **$mAP@0.5$**: Tính tại $\text{IoU} = 0.50$.
* **$mAP@0.5:0.95$**: Trung bình cộng của 10 giá trị AP tại các mức $\text{IoU} \in \{0.50, 0.55, \dots, 0.95\}$.
* **Lớp không có GT:** Trả về `None` (hoặc N/A) và **không tính vào mẫu số** khi tính mean mAP của tầng đó.

---

## 3. Các Ca Kiểm Thử Nghiệm Thu (Validation Scenarios)

### 3.1. Kiểm tra bằng đáp án biết trước (Known Ground Truth Toy Cases)

#### Ca A: Detector hoàn hảo (Perfect Predictions)
* **Dữ liệu:** 2 ảnh (1 tầng thấp, 1 tầng cao), mỗi ảnh có 1 GT.
* **Dự đoán:** 2 dự đoán trùng khớp $100\%$ tọa độ và nhãn, score $> 0.9$.
* **Đáp án giải tích:**
  $$TP = 2, \quad FP = 0, \quad FN = 0$$
  $$\text{Precision} = 1.0, \quad \text{Recall} = 1.0, \quad F1 = 1.0$$
  $$mAP@0.5 = 1.0, \quad mAP@0.5:0.95 = 1.0$$

#### Ca B: Tính toán giải tích chính xác đường cong PR 101 điểm
* **Dữ liệu:** 1 ảnh, 2 GT lớp D00.
* **Dự đoán:** 4 box lớp D00 theo thứ tự điểm:
  1. Box 1: Score 0.9, khớp GT 1 $\implies$ **TP** ($R = 1/2 = 0.5, P = 1/1 = 1.0$).
  2. Box 2: Score 0.8, trùng GT 1 $\implies$ **Duplicate FP** ($R = 1/2 = 0.5, P = 1/2 = 0.5$).
  3. Box 3: Score 0.7, khớp GT 2 $\implies$ **TP** ($R = 2/2 = 1.0, P = 2/3 \approx 0.6667$).
  4. Box 4: Score 0.6, không khớp GT nào $\implies$ **FP** ($R = 2/2 = 1.0, P = 2/4 = 0.5$).
* **Nội suy $R_{101}$:**
  * Tại $r \in [0.00, 0.50]$ (51 điểm): $\max P = 1.0$.
  * Tại $r \in [0.51, 1.00]$ (50 điểm): $\max P = 2/3$.
* **Đáp án giải tích:**
  $$\text{AP} = \frac{51 \times 1.0 + 50 \times \frac{2}{3}}{101} = \frac{51 + 33.333333}{101} = \frac{84.333333}{101} \approx \mathbf{0.8349835}$$

#### Ca C: Dự đoán đúng tọa độ nhưng sai lớp (Right Box, Wrong Class)
* **Dữ liệu:** 1 GT lớp D00.
* **Dự đoán:** 1 box trùng khít tọa độ nhưng class_id = 1 (D10).
* **Đáp án giải tích:** Do bảo toàn lớp, không ghép chéo lớp $\implies TP = 0, FP = 1, FN = 1, \text{AP} = 0.0$.

---

### 3.2. Kiểm tra các trường hợp rỗng (Empty Cases & Boundary Conditions)

#### Ca D: Dữ liệu rỗng (`samples = []`, `predictions = []`)
* Bộ chấm trả về an toàn: $images = 0$, $mAP50 = \text{None}$, $mAP50-95 = \text{None}$, không gây crash.

#### Ca E: Dự đoán rỗng (Mô hình không phát hiện được gì)
* Dữ liệu có 3 GT, mô hình trả về mảng rỗng `boxes = []`.
* Bộ chấm xử lý an toàn: $TP = 0, FP = 0, FN = 3, \text{Precision} = 0.0, \text{Recall} = 0.0, mAP50 = 0.0, mAP50-95 = 0.0$.

#### Ca F: Ảnh không có mục tiêu (Zero-Target / Negative Images)
* Trường hợp không có dự đoán: $TP = 0, FP = 0, FN = 0$ (True Negative hoàn hảo).
* Trường hợp có dự đoán giả: Mọi dự đoán đều bị phạt là FP, $TP = 0, FN = 0$, ghi nhận chính xác vào `fp_on_negative_images`.

#### Ca G: Lớp khuyết thiếu trong tập dữ liệu (Missing Class)
* Toàn bộ dữ liệu chỉ có nhãn D00 và D10, hoàn toàn không có D20.
* AP của D20 được trả về `None`, $gt\_count = 0$. Mean mAP chỉ tính trên D00 và D10, không bị kéo giảm bởi lớp không tồn tại.

---

### 3.3. Kiểm tra dự đoán trùng lặp (Duplicate Predictions)

#### Ca H: Đa dự đoán đè lên cùng một vết nứt
* 1 GT và 3 dự đoán cùng bao phủ vết nứt đó với điểm tin cậy: $0.92, 0.75, 0.45$.
* Cơ chế xử lý:
  * Dự đoán $0.92$ được gán **TP**.
  * Hai dự đoán $0.75$ và $0.45$ bị phạt **FP** với lý do rõ ràng: `Duplicate detection on GT (already matched with higher score)`.
  * Kết quả: $TP = 1, FP = 2, FN = 0$.

#### Ca I: Dự đoán trùng dưới ngưỡng tin cậy
* Dự đoán có điểm $< \tau_{\text{conf}}$ bị loại trước khi ghép, không tham gia tranh ghép hay tạo FP ở điểm vận hành.

---

## 4. Kiểm Thử và Nghiệm Thu
Toàn bộ các ca thử nghiệm nêu trên được tự động hóa tại [TV4/tests/test_shared_metrics.py](../tests/test_shared_metrics.py).
Mọi mô hình của nhóm (Baseline A/B/C của An và Phương pháp P của Khôi) đều bắt buộc sử dụng giao thức này để bảo đảm tính nhất quán và công bằng khoa học.
