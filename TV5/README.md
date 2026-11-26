# TV5 — Công Trình Liên Quan, Thiết Kế & Thực Nghiệm E4 và Tính Tái Lập

**Người phụ trách:** TV5 — Trần Gia Huy  
**Môn học:** Xử lý ảnh và Thị giác máy tính (121036) — Nhóm 41  
**Đề tài:** Phát hiện vết nứt có độ tương phản thấp trên mặt đường nhựa (Lớp D00, D10, D20)

---

## 1. Cấu trúc thư mục `TV5/`

```text
TV5/
├── deliverables/
│   ├── e4/                                       # [R03] Kết quả E4 chạy thật (CSV tổng, CSV theo tầng, PNG, manifest, predictions)
│   └── TV5_R03_Bao_Cao_Thuc_Nghiem_E4.docx       # [R03] Báo cáo Word biên dịch trực tiếp từ TV5/deliverables/e4/
├── docs/
│   ├── defense/
│   │   └── Q05_defense_qa_script.md              # [Q05] Kịch bản thuyết trình & 10 câu hỏi Q&A bảo vệ đồ án
│   ├── e4_failure_stress/
│   │   └── R02_e4_design.md                      # [R02] Thiết kế thực nghiệm E4, mô hình hóa C và tiêu chí điểm gãy (alpha*)
│   ├── references/
│   │   ├── R04_ieee_references.md                # [R04] Danh mục 6 tài liệu tham khảo chuẩn IEEE kèm DOI
│   │   └── references.bib                        # [R04] Tệp trích dẫn BibTeX chuẩn hóa
│   └── related_work/
│       └── R01_related_work.md                   # [R01] Khảo sát ≥3 công trình IEEE, cơ chế, giới hạn và đối sánh với P
├── reports/
│   └── e4_failure_stress/
│       └── R03_e4_report.md                      # [R03] Báo cáo kết quả thực nghiệm E4 thực đo và phân tích giới hạn
├── scripts/
│   ├── generate_docx.py                          # Script biên dịch Word R01 (tùy chọn xuất nội bộ, bỏ qua trên Git)
│   ├── generate_e4_docx.py                       # Script biên dịch Word R03 từ TV5/deliverables/e4/
│   ├── run_e4_experiment.py                      # [R03] Pipeline E4: stress 18 ảnh val -> suy luận A/B/P -> chấm TV4 -> xuất CSV/PNG/manifest
│   └── stress_contrast.py                        # [R02] Module sinh biến thể nén tương phản L_alpha (LAB) và tính metric
├── tests/
│   ├── test_stress_contrast.py                   # Unit tests cho stress_contrast.py (5 tests)
│   └── test_e4_experiment.py                     # Unit tests logic tìm alpha*, guard Evaluation và luồng export (11 tests)
└── README.md                                     # [R05] Tài liệu tổng quan và hướng dẫn tái lập toàn diện TV5
```

---

## 2. Tiến độ đầu việc của TV5

| Mã việc | Nhiệm vụ | Hạn chót | Trạng thái | Minh chứng / Tài liệu |
| :---: | :--- | :---: | :---: | :--- |
| **R01** | Đọc và phân tích $\ge 3$ công trình liên quan | 08/11/2026 | **Đã hoàn thành** | [`docs/related_work/R01_related_work.md`](docs/related_work/R01_related_work.md) (4 công trình phân tích chi tiết, 6 nguồn IEEE). |
| **R02** | Thiết kế E4 và tiêu chí thất bại / điểm gãy | 15/11/2026 | **Đã hoàn thành** | [`docs/e4_failure_stress/R02_e4_design.md`](docs/e4_failure_stress/R02_e4_design.md) & [`scripts/stress_contrast.py`](scripts/stress_contrast.py). |
| **R03** | Chạy E4 và đối chiếu điểm gãy | 23/11/2026 | **Đã hoàn thành** | [`reports/e4_failure_stress/R03_e4_report.md`](reports/e4_failure_stress/R03_e4_report.md), [`deliverables/e4/`](deliverables/e4/), [`deliverables/TV5_R03_Bao_Cao_Thuc_Nghiem_E4.docx`](deliverables/TV5_R03_Bao_Cao_Thuc_Nghiem_E4.docx). |
| **R04** | Hoàn thiện tổng quan và nguồn IEEE ($\ge 5$ nguồn) | 23/11/2026 | **Đã hoàn thành** | [`docs/references/R04_ieee_references.md`](docs/references/R04_ieee_references.md) & [`docs/references/references.bib`](docs/references/references.bib). |
| **R05** | Viết README và kiểm tra chạy lại toàn bộ | 26/11/2026 | **Đã hoàn thành** | [`README.md`](README.md) cùng bộ unit tests `16/16` PASS. |
| **Q05** | Diễn tập và trả lời Q&A phần E4 & liên quan | 28/11/2026 | **Đã hoàn thành** | [`docs/defense/Q05_defense_qa_script.md`](docs/defense/Q05_defense_qa_script.md) (kịch bản 3 slide + 10 câu hỏi vấn đáp đồng bộ số liệu thật E1–E4). |

---

## 3. Tóm tắt kết quả thực đo E4 (`TV5/deliverables/e4/`)

Thực thi trên **18 ảnh inner-validation Development** (`TV2/reports/tv2_development/split.json`, `16 GT`), cutoff cố định `A = 0.15`, `B = 0.05`, `P = 0.30`, chấm bằng `TV4.src.metrics.evaluate_detections` (`pycocotools 2.0.11`):

- **Điểm gãy $\alpha^*$ thực đo:** `A = 0.25`, `B = 0.75`, `P = 0.25` (`M(1.0)` khớp B04: `A = 0.2539`, `B = 0.0967`, `P = 0.2300`).
- **Kết luận trung thực:** Phương pháp P giữ `mAP@0.5` nhỉnh hơn A ở $\alpha = 0.75$ (`0.2238` vs `0.2213`) và $\alpha = 0.5$ (`0.1871` vs `0.1657`), nhưng **gãy cùng mức $\alpha^* = 0.25$ với A** (riêng P từ $\alpha \le 0.25$ trở xuống không còn TP nào, trong khi A vẫn còn `TP=1` tại `0.25` và `TP=2` tại `0.0`). Giả thuyết P đẩy điểm gãy xuống thấp hơn A **không được ủng hộ**; Tuyến B dao động mạnh trên mẫu nhỏ và gãy sớm tại `0.75` do baseline thấp và nhiễu FP lớn.

---

## 4. Hướng dẫn chạy kiểm thử và tái tạo (Reproduction Guide)

### 4.1. Cài đặt phụ thuộc tối thiểu
- Chạy unit tests, chấm lại predictions và vẽ biểu đồ cần: `numpy`, `opencv-python`, `matplotlib`, `pytest`, `python-docx`, `pycocotools==2.0.11`.
- Chạy lại suy luận trực tiếp A, B, P cần thêm bộ thư viện detector đầy đủ (`torch`, `torchvision`, `ultralytics`, `pyyaml` theo `TV2/requirements-detectors.txt` và `TV3/requirements.txt`), bộ ảnh `Development` và checkpoint A/B (`results/detector_training/{A,B}_run01/best_common_map50.pt`) + P (`TV3/results/p02_finetune/20261107T184550+0700/training/best.pt`).

### 4.2. Chạy toàn bộ unit tests TV5 (không cần dataset thật)
```powershell
py -3.12 -B -m pytest TV5/tests -v -p no:cacheprovider
```
Kết quả kỳ vọng: **`16 passed`** (5 tests cho `stress_contrast.py` + 11 tests cho `run_e4_experiment.py`).

### 4.3. Sinh ảnh biến thể nén tương phản cho E4
```powershell
py -3.12 -B TV5/scripts/stress_contrast.py --input <duong_dan_anh_hoac_thu_muc> --output-dir results/e4_stress_samples --alphas 1.0 0.75 0.5 0.25 0.125 0.0
```

### 4.4. Chạy lại hoặc chấm lại thực nghiệm E4
```powershell
# 1) Chạy suy luận & chấm điểm đầy đủ (khi có đủ Development data & checkpoint A/B/P)
py -3.12 -B TV5/scripts/run_e4_experiment.py `
  --data-root TV1/Du_lieu_thu_nghiem `
  --checkpoint-a results/detector_training/A_run01/best_common_map50.pt `
  --checkpoint-b results/detector_training/B_run01/best_common_map50.pt `
  --checkpoint-p TV3/results/p02_finetune/20261107T184550+0700/training/best.pt `
  --output-dir results/e4

# 2) Chấm lại trực tiếp từ bộ predictions thật đã lưu trong repo (khi có Development data)
py -3.12 -B TV5/scripts/run_e4_experiment.py `
  --data-root TV1/Du_lieu_thu_nghiem `
  --predictions-dir TV5/deliverables/e4/predictions `
  --output-dir results/e4_recheck

# 3) Vẽ lại đồ thị từ CSV tổng hợp thực đo
py -3.12 -B TV5/scripts/run_e4_experiment.py `
  --replot-from-csv TV5/deliverables/e4/e4_breakdown_summary.csv `
  --output-dir TV5/deliverables/e4

# 4) Biên dịch lại file báo cáo Word E4 từ TV5/deliverables/e4/
py -3.12 -B TV5/scripts/generate_e4_docx.py
```
