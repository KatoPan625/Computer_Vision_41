# Hướng Dẫn Sử Dụng Runner Chung và Khai Thác Biểu Đồ/Bảng Biểu — TV4
**Người thực hiện:** TV4 (Tiến — Phụ trách Runner chung, Bộ chấm và Thí nghiệm E2)  
**Phục vụ:** Đạt (TV1 — Biên tập báo cáo, Slide, Thí nghiệm E3) và TV5 (Thí nghiệm E4, Hướng dẫn tái lập)  
**Mục tiêu:** Thực hiện 3 — Cung cấp Runner đa cấu hình, tự động xuất bảng số liệu CSV phân tầng/từng ảnh và sinh đồ thị/ảnh minh họa chuẩn IEEE.

---

## 1. Tổng Quan Kiến Trúc Runner Chung (`TV4/src/runner.py`)

Runner chung giải quyết bài toán cốt lõi của đề tài: **Chạy và so sánh song song nhiều cấu hình mô hình (Baseline A/B/C, Phương pháp P, các biến thể Ablation của E3 hoặc khảo sát tham số của E2) trên cùng một chuẩn đánh giá.**

```text
                               ┌───────────────────────────────────────────────┐
                               │  Tập dữ liệu Development (63 ảnh chuẩn hóa)   │
                               └──────────────────────┬────────────────────────┘
                                                      │
                       ┌──────────────────────────────┴──────────────────────────────┐
                       ▼                                                             ▼
         ┌───────────────────────────┐                                 ┌───────────────────────────┐
         │ Cấu hình 1 (Baseline A)   │                                 │ Cấu hình N (Phương pháp P)│
         └─────────────┬─────────────┘                                 └─────────────┬─────────────┘
                       │                                                             │
                       └──────────────────────────────┬──────────────────────────────┘
                                                      │
                                                      ▼
                                       ┌──────────────────────────────┐
                                       │ UnifiedRunner (TV4 Phụ trách)│
                                       └──────────────┬───────────────┘
                                                      │
                       ┌──────────────────────────────┼──────────────────────────────┐
                       ▼                              ▼                              ▼
          ┌─────────────────────────┐   ┌──────────────────────────┐   ┌──────────────────────────┐
          │   Bảng so sánh tổng hợp  │   │  Thư mục từng cấu hình   │   │  Biểu đồ & Ảnh trực quan │
          │  comparison_summary.csv │   │  - summary_by_stratum.csv│   │  figures/                │
          │  comparison_by_class.csv│   │  - summary_by_class.csv  │   │  - map50_comparison.png │
          │                         │   │  - per_image.csv         │   │  - f1_comparison.png     │
          │                         │   │  - evaluation_full.json  │   │  cases/ (ảnh lỗi overlay)│
          └─────────────────────────┘   └──────────────────────────┘   └──────────────────────────┘
```

---

## 2. Cách Sử Dụng Runner Trong Code Python

Đạt (TV1) và TV5 có thể gọi trực tiếp `UnifiedRunner` trong các script thí nghiệm của mình:

```python
from TV4.src.runner import UnifiedRunner, load_dataset_samples

# 1. Nạp danh sách 63 mẫu Development (tự động xử lý đường dẫn an toàn)
samples = load_dataset_samples(data_root="Du_lieu_thu_nghiem", split="Development")

# 2. Định nghĩa danh sách các cấu hình cần đo đạc và so sánh
# Lưu ý quan trọng: E1, E3 và E4 BẮT BUỘC dùng cutoff cố định (P = 0.30, A = 0.15, B = 0.05, C = 0.10).
# Chế độ "auto" bị cấm đối với E1, E3, E4 và chỉ cho phép khi truyền riêng 18 ID inner-validation hợp lệ.
configs = [
    {
        "config_id": "Baseline_A_Raw",
        "predictions": "results/baseline_A/predictions.json",
        "confidence_threshold": 0.15,
        "iou_threshold": 0.5
    },
    {
        "config_id": "Baseline_B_CLAHE",
        "predictions": "results/baseline_B/predictions.json",
        "confidence_threshold": 0.05,
        "iou_threshold": 0.5
    },
    {
        "config_id": "Proposed_P_Full",
        "predictions": "results/proposed_P/predictions.json",
        "confidence_threshold": 0.30,  # Khóa chính thức P = 0.30
        "iou_threshold": 0.5
    },
    {
        "config_id": "P_Ablation_NoCLAHE",
        "predictions": "results/e3_ablation/no_clahe_predictions.json",
        "confidence_threshold": 0.30,  # Khóa chung P = 0.30 cho cả 4 chế độ E3
        "iou_threshold": 0.5
    }
]

# 3. Khởi tạo runner và thực thi đánh giá toàn diện
runner = UnifiedRunner(data_root="Du_lieu_thu_nghiem", output_root="results/benchmark_runs")
results = runner.run_multi_configuration(
    samples=samples,
    configs=configs,
    generate_plots=True,    # Tự động vẽ đồ thị cột so sánh
    export_overlays=True    # Tự động xuất ảnh vẽ bounding box TP/FP cho từng ca
)

print("Đã hoàn tất! Bảng so sánh tổng hợp tại:", results["comparison_summary"])
```

---

## 3. Cách Sử Dụng Qua Giao Diện Dòng Lệnh (CLI)

TV4 cung cấp CLI để chạy batch từ file JSON cấu hình:

```powershell
python -m TV4.src.runner --data-root Du_lieu_thu_nghiem --batch-config configs/e3_experiments.json --output results/e3_ablation_output
```

---

## 4. Hướng Dẫn Đạt (TV1) & TV5 Khai Thác Sản Phẩm Đầu Ra

Khi Runner chạy xong, toàn bộ kết quả được tổ chức khoa học trong thư mục `--output`:

### 4.1. Khai thác các Bảng Số Liệu CSV
* **`comparison_summary.csv`**:
  * Chứa số liệu so sánh song song giữa các mô hình qua từng tầng: `Tuong_phan_thap`, `Tuong_phan_trung_binh`, `Tuong_phan_cao`, và `ALL`.
  * Các cột: `config_id`, `stratum`, `mAP50`, `mAP50-95`, `precision`, `recall`, `f1`, `tp`, `fp`, `fn`, `fp_on_negative_images`.
  * **Ứng dụng cho Đạt (TV1):** Dùng để lập **Bảng 1 (So sánh Baseline vs Đề xuất)** và **Bảng 2 (Ablation Study E3)** trong báo cáo Word và Slide thuyết trình.
* **`comparison_by_class.csv`**:
  * So sánh AP theo từng loại vết nứt: `D00` (Nứt dọc), `D10` (Nứt ngang), `D20` (Nứt lưới).
  * **Ứng dụng:** Giúp phân tích xem mô hình P cải thiện mạnh nhất trên loại vết nứt nào ở mặt đường tương phản thấp.
* **`<config_id>/per_image.csv`**:
  * Thống kê chi tiết trên từng ảnh (63 dòng).
  * **Ứng dụng:** Giúp Đạt và TV5 tìm ra chính xác các ảnh có lỗi nặng nhất ($FP + FN$ cao nhất) hoặc các ảnh mô hình P bắt được vết nứt mà Baseline A/B bỏ sót để đưa vào mục chẩn đoán ca thất bại.

### 4.2. Khai thác Đồ Thị & Hình Vẽ Chuẩn Xuất Bản
* **`figures/stratified_map50_comparison.png`**:
  * Biểu đồ cột nhóm so sánh chỉ số $mAP@0.5$ của các mô hình qua 3 tầng tương phản (Thấp, Trung bình, Cao) và Toàn tập.
  * Có nhãn số trực tiếp trên đỉnh cột, màu sắc phân biệt rõ ràng.
  * **Ứng dụng:** Chèn trực tiếp vào mục "8. Kết quả thực nghiệm" trong bài báo cáo Word và Slide chính.
* **`figures/stratified_f1_comparison.png`**:
  * Biểu đồ cột nhóm so sánh F1-Score tại điểm vận hành cố định qua 3 tầng.
* **`<config_id>/cases/<stratum>/<image_id>_overlay.png`**:
  * Ảnh vẽ bounding box trực quan với mã màu chuẩn đoán lỗi:
    * **Khung xanh lá cây (Green):** Nhãn thực tế Ground Truth (`GT:D00`, `GT:D10`, `GT:D20`).
    * **Khung xanh dương (Blue):** Dự đoán đúng `TP:Dxx score`.
    * **Khung đỏ (Red):** Cảnh báo giả `FP:Dxx score` (kèm lý do duplicate, sai lớp, hoặc trên nền đường sạch).
  * **Ứng dụng:** Đạt và TV5 lấy trực tiếp các ảnh này để làm hình minh họa "3 ca thất bại tiêu biểu" cho Thí nghiệm E1 và E2 mà không cần phải tự vẽ lại bằng tay.

---

## 5. Hỗ Trợ Thí Nghiệm E2 (Khảo Sát Tham Số)

Runner cung cấp hàm `run_parameter_survey_e2` chuyên trách cho thí nghiệm E2:
* **Khảo sát `confidence_threshold`:** Sử dụng `base_predictions` sẵn có, đánh giá trên các ngưỡng cắt khác nhau.
* **Khảo sát tham số tiền xử lý / mô hình (ví dụ `clip_limit=[1, 2, 4]`, `reduction=[4, 8, 16]`):** BẮT BUỘC truyền tham số `predictions_by_value` (dict ánh xạ `giá_trị -> predictions_đã_suy_luận_tương_ứng`). Tuyệt đối không được dùng `base_predictions` vì các tham số này đòi hỏi suy luận độc lập trên từng cấu hình.
* Tự động xuất bảng `survey_<param>.csv` ghi nhận sự biến thiên của $mAP50$, $mAP50-95$, Precision, Recall, F1 để đưa vào phân tích lý thuyết cơ chế E2.
