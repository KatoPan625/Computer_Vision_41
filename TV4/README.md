# TV4 — Tiến: Bộ Chấm (Evaluator), Runner Chung và Thí Nghiệm E2

Phần phụ trách của **Tiến** trong đề tài "Phát hiện vết nứt có độ tương phản thấp trên mặt đường nhựa" (Computer Vision 41).

---

## 1. Trạng Thái Bàn Giao

| Hạng mục | Tên nhiệm vụ | Kết quả đạt được | Trạng thái |
| :--- | :--- | :--- | :---: |
| **Thực hiện 1** | **Chốt cách đánh giá và ghép nhãn** | Metric phù hợp Box vs Mask; quy tắc phân loại TP/FP/FN; cơ chế trừng phạt dự đoán trùng lặp (Duplicate Detection); quy định bắt buộc giữ 100% ảnh không có mục tiêu (Zero-target / Negative image). | **HOÀN THÀNH** |
| **Thực hiện 2** | **Viết và kiểm tra bộ tính điểm** | Cung cấp module metric dùng chung (`TV4/src/metrics.py`); kiểm tra toàn diện bằng đáp án biết trước (tính tay chuẩn xác AP $R_{101}$), trường hợp rỗng (dataset rỗng, prediction rỗng, negative images, missing class) và dự đoán trùng. | **HOÀN THÀNH** |
| **Thực hiện 3** | **Tạo runner và mẫu bảng/biểu đồ** | Runner đa cấu hình (`TV4/src/runner.py`) chạy batch nhiều model; tự động xuất CSV phân tầng (`comparison_summary.csv`, `summary_by_stratum.csv`), CSV từng ảnh (`per_image.csv`), và sinh biểu đồ cột/ảnh lỗi overlay (`figures/`, `cases/`) để Đạt (TV1) và TV5 tái dùng. | **HOÀN THÀNH** |
| **Thực hiện 4** | **Chạy E2 và phân tích độ nhạy tham số trên Development** | Khảo sát tham số tiền xử lý CLAHE (`clip_limit` 1/2/4 $\ge 3$ giá trị) và Coordinate Attention (CA ON/OFF) trên 18 ảnh inner-validation với checkpoint đã khóa và cutoff $0.30$. Xuất đầy đủ CSV, biểu đồ phân tầng, ảnh trung gian CLAHE và báo cáo phân tích độ nhạy (P đã khóa từ 13/11 theo issue #9, E2 làm rõ tính phụ thuộc lúc suy luận). | **HOÀN THÀNH** |
| **Thực hiện 5** | **Bàn giao thiết lập/E2 và slide** | Đóng gói toàn diện bàn giao cho Đạt (TV1) và TV5: Phần viết báo cáo phân hệ & E2 (`.docx` và `.md`), file cấu hình khóa chính thức (`p_locked_config.json`), số liệu CSV & đồ thị phân tầng (`artifacts/`), giải trình cách tính điểm COCO chuẩn, bài thuyết trình slide 16:9 (`.pptx`) kèm kịch bản thuyết trình (`TV4_slide_script.md`). Mọi liên kết đều sử dụng đường dẫn tương đối, bảo đảm mở được trên mọi máy tính. | **HOÀN THÀNH** |

---

## 2. Cấu Trúc Thư Mục `TV4/`

```text
TV4/
├── README.md                                   # Tài liệu hướng dẫn phân hệ TV4
├── run_e2_survey.py                            # Script 1-click chạy E2 và xuất báo cáo/đồ thị/CSV
├── docs/
│   ├── evaluation_and_matching_protocol.md     # Văn bản đặc tả chuẩn hóa giao thức đánh giá & ghép nhãn
│   ├── shared_metrics_specification.md         # Đặc tả kỹ thuật bộ tính điểm dùng chung & ca kiểm thử
│   ├── runner_and_visualization_guide.md       # Hướng dẫn sử dụng runner đa cấu hình và khai thác đồ thị/bảng
│   └── e2_parameter_survey_report.md           # Báo cáo phân tích độ nhạy tham số E2 (CLAHE & CA)
├── deliverables/
│   └── e2_and_tv4_handoff/                     # Gói bàn giao đầy đủ cho Đạt (TV1) và TV5
│       ├── README.md                           # Mục lục và hướng dẫn tích hợp gói bàn giao
│       ├── p_locked_config.json                # Cấu hình khóa chính thức của mô hình P
│       ├── TV4_bao_cao_phan_he_va_E2.docx      # Báo cáo đầy đủ phân hệ & E2 định dạng Word
│       ├── TV4_noi_dung_bao_cao.md             # Nội dung báo cáo đầy đủ dạng Markdown
│       ├── TV4_slide_script.md                 # Kịch bản thuyết trình chi tiết & giải đáp Q&A
│       ├── slides/
│       │   └── TV4_slides.pptx                 # Bài thuyết trình chuyên nghiệp 16:9 (6 slides)
│       └── artifacts/                          # CSVs, đồ thị và ảnh trung gian CLAHE đi kèm
├── scripts/
│   └── build_tv4_deliverables.py               # Tool tự động đóng gói toàn bộ gói bàn giao
├── src/
│   ├── __init__.py                             # Export toàn bộ giao diện runner, evaluator, visualizer
│   ├── matcher.py                              # Thuật toán greedy 1-1, phân loại TP/FP/FN, xử lý duplicate & negative images
│   ├── evaluator.py                            # TV4Evaluator cốt lõi hỗ trợ phân tầng (mAP50, mAP50-95, P/R/F1, per-class, per-image)
│   ├── metrics.py                              # Entrypoint evaluate_detections(...) & xuất báo cáo CSV/JSON
│   ├── visualizer.py                           # Vẽ biểu đồ cột mAP/F1 phân tầng và ảnh overlay chẩn đoán lỗi
│   └── runner.py                               # UnifiedRunner đa cấu hình, calibration tự động, khảo sát E2
└── tests/
    ├── __init__.py
    ├── test_matching_rules.py                  # Unit tests kiểm chứng 9 quy tắc ghép nhãn
    ├── test_shared_metrics.py                  # Unit tests kiểm chứng 12 ca bộ tính điểm dùng chung
    └── test_runner_and_visualizer.py           # Unit tests kiểm chứng runner đa cấu hình, CSVs và sinh đồ thị
```

---

## 3. Cách Sử Dụng Runner Đa Cấu Hình (`TV4/src/runner.py`)

### 3.1. Gọi qua Python script (Khuyến nghị cho Đạt E3 và TV5 E4)

```python
from TV4.src.runner import UnifiedRunner, load_dataset_samples

# Nạp 63 mẫu Development
samples = load_dataset_samples("Du_lieu_thu_nghiem", split="Development")

# Định nghĩa các cấu hình thí nghiệm so sánh song song
configs = [
    {"config_id": "Baseline_A_Raw", "predictions": "results/baseline_A/predictions.json", "confidence_threshold": 0.15},
    {"config_id": "Baseline_B_CLAHE", "predictions": "results/baseline_B/predictions.json", "confidence_threshold": 0.05},
    {"config_id": "Proposed_P_Full", "predictions": "results/proposed_P/predictions.json", "confidence_threshold": "auto"},
    {"config_id": "P_Ablation_NoCLAHE", "predictions": "results/e3/no_clahe.json", "confidence_threshold": 0.20},
]

runner = UnifiedRunner("Du_lieu_thu_nghiem", "results/benchmark_runs")
res = runner.run_multi_configuration(samples, configs, generate_plots=True, export_overlays=True)

# Toàn bộ bảng tổng hợp so sánh được lưu tại: results/benchmark_runs/comparison_summary.csv
```

### 3.2. Gọi qua dòng lệnh (CLI)

```powershell
python -m TV4.src.runner --data-root Du_lieu_thu_nghiem --batch-config configs/batch_models.json --output results/batch_output
```

---

## 4. Danh Mục Dữ Liệu và Hình Ảnh Sinh Ra Cho TV1/TV5 Tái Dùng

Thư mục kết quả tự động chứa đầy đủ tài nguyên cho báo cáo và slide:

1. **`comparison_summary.csv`**: Bảng so sánh tổng hợp các cấu hình qua 3 tầng tương phản (Thấp, Trung bình, Cao) và Toàn tập (chứa mAP50, mAP50-95, P, R, F1, TP, FP, FN, FP trên ảnh âm). Đạt (TV1) dùng để làm **Bảng 1 & Bảng 2** trong báo cáo Word.
2. **`comparison_by_class.csv`**: Bảng so sánh hiệu năng theo 3 lớp nứt: D00, D10, D20.
3. **`figures/stratified_map50_comparison.png`**: Biểu đồ cột nhóm so sánh mAP@0.5 giữa các cấu hình qua từng tầng độ tương phản (chuẩn xuất bản khoa học, có nhãn số rõ ràng).
4. **`figures/stratified_f1_comparison.png`**: Biểu đồ cột nhóm so sánh F1-Score qua các tầng.
5. **`<config_id>/per_image.csv`**: Số liệu chi tiết từng ảnh (63 dòng) để lọc ra các ca cải thiện / ca lỗi nặng nhất.
6. **`<config_id>/cases/<stratum>/<image_id>_overlay.png`**: Ảnh minh họa trực quan vẽ bounding box có mã màu chẩn đoán:
   * **Xanh lá cây (Green):** Ground Truth (`GT:Dxx`).
   * **Xanh dương (Blue):** True Positive (`TP:Dxx score`).
   * **Đỏ (Red):** False Positive (`FP:Dxx score`).  
   Dùng trực tiếp làm hình minh họa "3 ca thất bại tiêu biểu" cho Thí nghiệm E1 và E2.

---

## 5. Kiểm Thử Hệ Thống Phân Hệ TV4

Toàn bộ hệ thống được bảo chứng bằng bộ **27 unit tests** tự động:
* `test_matching_rules.py` (9 tests): Kiểm chứng 100% quy tắc matching 1-1, duplicate, negative images, out-of-scope labels.
* `test_shared_metrics.py` (13 tests): Kiểm chứng tính toán giải tích chuẩn xác 101 điểm PR curve, trường hợp rỗng, yêu cầu pycocotools 2.0.11 và tính toàn vẹn dữ liệu.
* `test_runner_and_visualizer.py` (5 tests): Kiểm chứng chạy đa cấu hình, khóa cutoff cố định E1/E3/E4, khảo sát tham số E2 với predictions_by_value, xuất CSVs, sinh biểu đồ cột và ảnh overlay chẩn đoán.

### Lệnh chạy kiểm thử:

```powershell
python -m unittest discover -s TV4/tests -v
```

Kết quả: **27/27 tests PASS 100%**.

---

## 6. Gói Bàn Giao Cho Báo Cáo Tổng (Đạt - TV1) và Thí Nghiệm E4 (TV5)

Toàn bộ gói bàn giao nằm tại thư mục [deliverables/e2_and_tv4_handoff/](file:///d:/X%E1%BB%AD%20l%C3%BD%20h%C3%ACnh%20%E1%BA%A3nh/BT%20lon/Computer_Vision_41/TV4/deliverables/e2_and_tv4_handoff/README.md), bao gồm:

1. **Văn bản báo cáo phân hệ & E2**:
   * Định dạng Word: [TV4_bao_cao_phan_he_va_E2.docx](file:///d:/X%E1%BB%AD%20l%C3%BD%20h%C3%ACnh%20%E1%BA%A3nh/BT%20lon/Computer_Vision_41/TV4/deliverables/e2_and_tv4_handoff/TV4_bao_cao_phan_he_va_E2.docx)
   * Định dạng Markdown: [TV4_noi_dung_bao_cao.md](file:///d:/X%E1%BB%AD%20l%C3%BD%20h%C3%ACnh%20%E1%BA%A3nh/BT%20lon/Computer_Vision_41/TV4/deliverables/e2_and_tv4_handoff/TV4_noi_dung_bao_cao.md)
2. **Cấu hình khóa chính thức của mô hình P**:
   * File JSON: [p_locked_config.json](file:///d:/X%E1%BB%AD%20l%C3%BD%20h%C3%ACnh%20%E1%BA%A3nh/BT%20lon/Computer_Vision_41/TV4/deliverables/e2_and_tv4_handoff/p_locked_config.json)
   * Tham số: `clip_limit=2.0`, `tile_grid_size=[8, 8]`, `Coordinate Attention=ON`, `reduction=8`, `confidence_cutoff=0.30`, `iou_threshold=0.50`.
3. **Số liệu CSV & Đồ thị phân tầng**:
   * Lưu trữ tại: `TV4/deliverables/e2_and_tv4_handoff/artifacts/`
   * Bảng tổng hợp: `comparison_summary.csv`, `comparison_by_class.csv`, `survey_clip_limit_ca_on.csv`, `survey_clip_limit_ca_off.csv`.
   * Đồ thị phân tầng: `stratified_map50_comparison.png`, `stratified_f1_comparison.png`.
   * Ảnh trung gian CLAHE: `Japan_000070_...`, `Japan_000091_...`, `Japan_001180_...`.
4. **Chuẩn đánh giá & tính điểm (Scoring Standard)**:
   * COCO Bbox mAP@0.5 (chỉ số chính) và mAP@0.5:0.95 (chỉ số phụ), nội suy 101 điểm qua thư viện chính thức `pycocotools 2.0.11`.
   * Ghép cặp tham lam (greedy 1-1 matching) theo confidence giảm dần; phạt dự đoán trùng lặp làm FP; giữ nguyên 100% ảnh âm.
5. **Slide thuyết trình & Kịch bản**:
   * File PowerPoint 16:9: [TV4_slides.pptx](file:///d:/X%E1%BB%AD%20l%C3%BD%20h%C3%ACnh%20%E1%BA%A3nh/BT%20lon/Computer_Vision_41/TV4/deliverables/e2_and_tv4_handoff/slides/TV4_slides.pptx)
   * Kịch bản trình bày & Q&A: [TV4_slide_script.md](file:///d:/X%E1%BB%AD%20l%C3%BD%20h%C3%ACnh%20%E1%BA%A3nh/BT%20lon/Computer_Vision_41/TV4/deliverables/e2_and_tv4_handoff/TV4_slide_script.md)

> [!NOTE]
> Mọi đường dẫn trong tài liệu báo cáo và slide đều dùng đường dẫn tương đối, bảo đảm hoạt động thông suốt trên tất cả các máy trong nhóm khi clone hoặc di chuyển thư mục dự án.
