# TV5 — Công Trình Liên Quan, Thiết Kế E4 và Tính Tái Lập Toàn Diện

**Người phụ trách:** TV5 — Trần Gia Huy  
**Môn học:** Xử lý ảnh và Thị giác máy tính (121036) — Nhóm 41  
**Đề tài:** Phát hiện vết nứt có độ tương phản thấp trên mặt đường nhựa (Lớp D00, D10, D20)  
**Nhánh làm việc:** `tv5/r03-e4-experiment`

---

## 1. Cấu trúc thư mục `TV5/`

```text
TV5/
├── deliverables/
│   └── e4/                            # Kết quả E4 thực đo (CSV tổng, CSV theo tầng, PNG, manifest, predictions)
├── docs/
│   ├── related_work/
│   │   └── R01_related_work.md        # [R01] Khảo sát ≥3 công trình IEEE, cơ chế, giới hạn và đối sánh với P
│   └── e4_failure_stress/
│       └── R02_e4_design.md           # [R02] Thiết kế thực nghiệm E4, mô hình hóa C và tiêu chí điểm gãy (alpha*)
├── reports/
│   └── e4_failure_stress/
│       └── R03_e4_report.md           # [R03] Báo cáo kết quả thực nghiệm E4 thực đo và phân tích giới hạn
├── scripts/
│   ├── stress_contrast.py             # Module sinh ảnh biến thể nén tương phản L_alpha (LAB) và tính metric
│   ├── run_e4_experiment.py           # Pipeline E4: stress 18 ảnh val -> suy luận A/B/P -> chấm TV4 -> xuất CSV/PNG/manifest
│   └── generate_e4_docx.py            # Biên dịch Word R03 từ TV5/deliverables/e4/
├── tests/
│   ├── test_stress_contrast.py        # Unit tests cho stress_contrast.py
│   └── test_e4_experiment.py          # Unit tests logic tìm alpha*, guard Evaluation và luồng export
└── README.md                          # Tài liệu tổng quan và hướng dẫn sử dụng TV5
```

---

## 2. Tiến độ đầu việc của TV5

| Mã việc | Nhiệm vụ | Hạn chót | Trạng thái | Minh chứng / Tài liệu |
| :---: | :--- | :---: | :---: | :--- |
| **R01** | Đọc và phân tích $\ge 3$ công trình liên quan | **08/11/2026** | **Đã hoàn thành** | [`docs/related_work/R01_related_work.md`](docs/related_work/R01_related_work.md) (4 công trình IEEE/CVPR, phân tích cơ chế, giới hạn, kế thừa/làm khác). |
| **R02** | Thiết kế E4 và tiêu chí thất bại / điểm gãy | **15/11/2026** | **Đã hoàn thành** | [`docs/e4_failure_stress/R02_e4_design.md`](docs/e4_failure_stress/R02_e4_design.md) (Chuẩn hóa công thức nén $L_\alpha$, xác lập tiêu chí $M(\alpha^*) < 0.5 M(1)$). |
| **R03** | Chạy E4 và đối chiếu điểm gãy | 23/11/2026 | **Đã hoàn thành** | [`reports/e4_failure_stress/R03_e4_report.md`](reports/e4_failure_stress/R03_e4_report.md), [`deliverables/e4/e4_breakdown_summary.csv`](deliverables/e4/e4_breakdown_summary.csv), [`deliverables/e4/e4_by_stratum.csv`](deliverables/e4/e4_by_stratum.csv), [`deliverables/e4/manifest.json`](deliverables/e4/manifest.json). |
| **R04** | Hoàn thiện tổng quan và nguồn IEEE ($\ge 5$ nguồn) | 23/11/2026 | Đã có dự thảo | Đã tổng hợp 6 nguồn chuẩn IEEE có DOI tại Mục 4 của `R01_related_work.md`. |
| **R05** | Viết README và kiểm tra chạy lại toàn bộ | 26/11/2026 | Đang thực hiện | Kiểm thử tự động pipeline E4 + hướng dẫn tái lập đầy đủ. |
| **Q05** | Diễn tập và trả lời Q&A phần E4 & liên quan | 28/11/2026 | Chưa bắt đầu | Chuẩn bị slide và kịch bản bảo vệ. |

---

## 3. Hướng dẫn chạy kiểm thử và công cụ của TV5

### Chạy kiểm thử tự động (Unit Tests)
```powershell
py -m pytest TV5/tests/
```

### Chạy công cụ tạo ảnh biến thể nén tương phản cho E4
```powershell
py TV5/scripts/stress_contrast.py --input <duong_dan_anh_hoac_thu_muc> --output-dir results/e4_stress_samples --alphas 1.0 0.75 0.5 0.25 0.125 0.0
```

### Chạy thực nghiệm E4 hoặc chấm lại từ predictions đã lưu
```powershell
# Chạy đầy đủ (khi có dữ liệu Development và checkpoint A/B/P)
py -B TV5/scripts/run_e4_experiment.py `
  --data-root TV1/Du_lieu_thu_nghiem `
  --checkpoint-a results/detector_training/A_run01/best_common_map50.pt `
  --checkpoint-b results/detector_training/B_run01/best_common_map50.pt `
  --checkpoint-p TV3/results/p02_finetune/20261107T184550+0700/training/best.pt `
  --output-dir results/e4

# Chấm lại từ bộ predictions thật đã bàn giao
py -B TV5/scripts/run_e4_experiment.py `
  --data-root TV1/Du_lieu_thu_nghiem `
  --predictions-dir TV5/deliverables/e4/predictions `
  --output-dir results/e4_recheck

# Xuất báo cáo Word từ TV5/deliverables/e4/
py -B TV5/scripts/generate_e4_docx.py
```
