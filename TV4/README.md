# TV4 — Tiến: Bộ Chấm (Evaluator), Runner Chung và Thí Nghiệm E2

Phần phụ trách của **Tiến** trong đề tài "Phát hiện vết nứt có độ tương phản thấp trên mặt đường nhựa" (Computer Vision 41).

---

## 1. Trạng Thái Bàn Giao

| Hạng mục | Tên nhiệm vụ | Kết quả đạt được | Trạng thái |
| :--- | :--- | :--- | :---: |
| **Thực hiện 1** | **Chốt cách đánh giá và ghép nhãn** | Metric phù hợp Box vs Mask; quy tắc phân loại TP/FP/FN; cơ chế trừng phạt dự đoán trùng lặp (Duplicate Detection); quy định bắt buộc giữ 100% ảnh không có mục tiêu (Zero-target / Negative image). | **HOÀN THÀNH** |
| **Thực hiện 2** | **Viết và kiểm tra bộ tính điểm** | Cung cấp module metric dùng chung (`TV4/src/metrics.py`); kiểm tra toàn diện bằng đáp án biết trước (tính tay chuẩn xác AP $R_{101}$), trường hợp rỗng (dataset rỗng, prediction rỗng, negative images, missing class) và dự đoán trùng. | **HOÀN THÀNH** |
| **Thực hiện 3** | Thí nghiệm E2 (Khảo sát tham số) | Khảo sát các tham số trọng yếu của P kèm phân tích ảnh trung gian. | Kế tiếp |

---

## 2. Cấu Trúc Thư Mục `TV4/`

```text
TV4/
├── README.md                                   # Tài liệu hướng dẫn phân hệ TV4
├── docs/
│   ├── evaluation_and_matching_protocol.md     # Văn bản đặc tả chuẩn hóa giao thức đánh giá & ghép nhãn
│   └── shared_metrics_specification.md         # Đặc tả kỹ thuật bộ tính điểm dùng chung & ca kiểm thử
├── src/
│   ├── __init__.py                             # Export giao diện dùng chung
│   ├── matcher.py                              # Thuật toán greedy 1-1, phân loại TP/FP/FN, xử lý duplicate & negative images
│   ├── evaluator.py                            # TV4Evaluator cốt lõi hỗ trợ phân tầng (mAP50, mAP50-95, P/R/F1, per-class, per-image)
│   └── metrics.py                              # Entrypoint evaluate_detections(...) & xuất báo cáo CSV/JSON
└── tests/
    ├── __init__.py
    ├── test_matching_rules.py                  # Unit tests kiểm chứng 9 quy tắc ghép nhãn
    └── test_shared_metrics.py                  # Unit tests kiểm chứng 12 ca bộ tính điểm dùng chung (đáp án biết trước, rỗng, trùng)
```

---

## 3. Bộ Tính Điểm Dùng Chung (`TV4/src/metrics.py`)

### 3.1. Giao diện chuẩn cho toàn repo

```python
from TV4.src.metrics import evaluate_detections, export_evaluation_csvs

results = evaluate_detections(
    samples=samples,                  # Danh sách Sample hoặc dict
    predictions=predictions,          # Danh sách dict có image_id, boxes, class_ids, scores
    confidence_threshold=0.25,        # Điểm cắt confidence cho P/R/F1
    iou_threshold=0.5,                # Ngưỡng IoU matching
    max_dets=100                      # Cap detections cho COCO AP
)

# Xuất báo cáo bảng biểu phục vụ báo cáo E1/E2
export_evaluation_csvs(results, output_directory="results/evaluation_run01")
```

### 3.2. Cấu trúc kết quả đầu ra
* **`overall`**: Thống kê toàn diện (images, pos/neg images, gt_count, pred_count, tp, fp, fn, precision, recall, f1, fp_on_negative_images, map50, map50_95).
* **`by_stratum`**: Thống kê riêng cho từng tầng độ tương phản: `Tuong_phan_thap`, `Tuong_phan_trung_binh`, `Tuong_phan_cao`.
* **`by_class`**: Thống kê AP50 và AP50-95 chi tiết cho 3 lớp `D00`, `D10`, `D20` trong từng tầng.
* **`per_image`**: Dữ liệu chẩn đoán chi tiết từng ảnh (phục vụ trích xuất ca lỗi cho E1 và vẽ biểu đồ sai số).

---

## 4. Kiểm Thử Nghiệm Thu (Unit & Regression Tests)

Bộ kiểm thử của TV4 gồm **21 tests** tự động kiểm chứng 100% các tiêu chí khắt khe:

1. **Đáp án biết trước (Known Ground Truth):**
   * Detector hoàn hảo: đạt đúng $TP=N, FP=0, FN=0, P=1.0, R=1.0, F1=1.0, mAP50=1.0, mAP50\text{-}95=1.0$.
   * Tích phân đường cong PR giải tích: trùng khớp chính xác trị số tính tay $\text{AP} = 0.8349835$ trên chuẩn 101 điểm nội suy COCO $R_{101}$.
   * Đúng hộp sai lớp: nhận diện chính xác $TP=0, FP=1, FN=1, \text{AP}=0.0$.
2. **Các trường hợp rỗng (Empty Cases):**
   * Dữ liệu rỗng: trả về an toàn $images=0, mAP50=\text{None}$, không gây crash.
   * Dự đoán rỗng (mô hình không tìm thấy vết nứt): $TP=0, FP=0, FN=N_{GT}, \text{Recall}=0.0, \text{AP}=0.0$, không lỗi index.
   * Ảnh sạch không có mục tiêu (Zero-target): nhận diện đúng ảnh sạch ($TP=0, FP=0, FN=0$), ảnh có báo động giả đếm chính xác vào `fp_on_negative_images`.
   * Lớp khuyết thiếu: lớp vắng mặt trả về `None`, không làm pha loãng mẫu số khi tính mean mAP.
3. **Dự đoán trùng lặp (Duplicate Predictions):**
   * Đa dự đoán đè lên cùng 1 GT: box có điểm cao nhất ăn TP, các box còn lại bị phạt FP với lý do rõ ràng `Duplicate detection`.
   * Dự đoán dưới ngưỡng confidence: lọc sạch trước khi tính P/R/F1.

### Lệnh chạy kiểm thử:

```powershell
python -m unittest discover -s TV4/tests -v
```

Kết quả: **21/21 tests PASS 100%**.
