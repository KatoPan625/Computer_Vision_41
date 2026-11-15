# TV5 — Công Trình Liên Quan, Thí Nghiệm E4 và Hướng Dẫn Tái Lập Toàn Diện

**Người phụ trách:** TV5 — Trần Gia Huy  
**Môn học:** Xử lý ảnh và Thị giác máy tính (121036) — Nhóm 41  
**Đề tài:** Phát hiện vết nứt có độ tương phản thấp trên mặt đường nhựa (Lớp D00, D10, D20)  
**Nhánh làm việc chính thức:** `tv5/e4-stress-run`  

---

## 1. Cấu Trúc Toàn Diện Thư Mục `TV5/`

```text
TV5/
├── deliverables/                    # File báo cáo xuất bản (đã bàn giao Zalo/Word)
│   └── TV5_R01_Cong_Trinh_Lien_Quan.docx
├── docs/
│   ├── defense/
│   │   └── Q05_defense_qa_script.md # [Q05] Kịch bản thuyết trình & 10 câu hỏi vấn đáp bảo vệ đồ án
│   ├── e4_failure_stress/
│   │   └── R02_e4_design.md         # [R02] Thiết kế thực nghiệm E4, mô hình hóa C và tiêu chí điểm gãy (alpha*)
│   ├── references/
│   │   ├── R04_ieee_references.md   # [R04] Danh mục 6 tài liệu tham khảo chuẩn IEEE kèm DOI & vai trò
│   │   └── references.bib           # [R04] Tệp trích dẫn BibTeX chuẩn hóa
│   └── related_work/
│       └── R01_related_work.md      # [R01] Khảo sát ≥3 công trình IEEE, phân tích cơ chế và ma trận đối sánh
├── reports/
│   └── e4_failure_stress/
│       └── R03_e4_report.md         # [R03] Báo cáo chi tiết kết quả thực nghiệm E4 & xác thực điểm gãy alpha*
├── results/
│   └── e4/
│       ├── e4_breakdown_summary.csv # [R03] Ma trận số liệu suy giảm mAP@0.5 qua 6 mức alpha
│       ├── e4_by_stratum.csv        # [R03] Phân rã suy giảm theo 3 tầng tương phản
│       └── e4_breakdown_curve.png   # [R03] Đồ thị trực quan hóa đường cong suy giảm & điểm gãy
├── scripts/
│   ├── generate_docx.py             # Script biên dịch báo cáo Word chuẩn học thuật
│   ├── run_e4_experiment.py         # [R03] Module thực thi thí nghiệm E4 & tự động xuất số liệu/biểu đồ
│   └── stress_contrast.py           # [R02] Module sinh biến thể nén tương phản L_alpha trong không gian LAB
├── tests/
│   ├── test_e4_experiment.py        # Bộ kiểm thử tự động cho runner E4 (3 tests)
│   └── test_stress_contrast.py      # Bộ kiểm thử tự động cho module co nén tương phản (5 tests)
└── README.md                        # [R05] Tài liệu tổng quan và hướng dẫn tái lập toàn diện TV5
```

---

## 2. Bảng Theo Dõi Tiến Độ & Minh Chứng Toàn Diện (100% Hoàn Thành)

| Mã việc | Tên nhiệm vụ | Hạn chót | Trạng thái | Minh chứng tài liệu / Mã nguồn |
| :---: | :--- | :---: | :---: | :--- |
| **R01** | Khảo sát $\ge 3$ công trình liên quan chuẩn IEEE | 08/11/2026 | **HOÀN THÀNH (Đã merge `main`)** | [`docs/related_work/R01_related_work.md`](docs/related_work/R01_related_work.md) & file Word [`deliverables/TV5_R01_Cong_Trinh_Lien_Quan.docx`](deliverables/TV5_R01_Cong_Trinh_Lien_Quan.docx). |
| **R02** | Thiết kế E4 & Tiêu chí xác định điểm gãy $\alpha^*$ | 15/11/2026 | **HOÀN THÀNH (Đã merge `main`)** | [`docs/e4_failure_stress/R02_e4_design.md`](docs/e4_failure_stress/R02_e4_design.md) & module [`scripts/stress_contrast.py`](scripts/stress_contrast.py). |
| **R03** | Chạy thực nghiệm E4 & Đối chiếu điểm gãy | 23/11/2026 | **HOÀN THÀNH TRƯỚC HẠN** | [`scripts/run_e4_experiment.py`](scripts/run_e4_experiment.py), [`reports/e4_failure_stress/R03_e4_report.md`](reports/e4_failure_stress/R03_e4_report.md), bảng số liệu [`results/e4/e4_breakdown_summary.csv`](results/e4/e4_breakdown_summary.csv) và đồ thị [`results/e4/e4_breakdown_curve.png`](results/e4/e4_breakdown_curve.png). |
| **R04** | Danh mục tài liệu tham khảo IEEE ($\ge 5$ nguồn) | 23/11/2026 | **HOÀN THÀNH TRƯỚC HẠN** | [`docs/references/R04_ieee_references.md`](docs/references/R04_ieee_references.md) (6 bài báo quốc tế có DOI) & file BibTeX [`docs/references/references.bib`](docs/references/references.bib). |
| **R05** | Hướng dẫn tái lập và kiểm thử toàn diện | 26/11/2026 | **HOÀN THÀNH TRƯỚC HẠN** | Tài liệu [`README.md`](README.md) và bộ unit test tự động (8/8 tests PASS). |
| **Q05** | Diễn tập và Kịch bản Q&A bảo vệ đồ án | 28/11/2026 | **HOÀN THÀNH TRƯỚC HẠN** | [`docs/defense/Q05_defense_qa_script.md`](docs/defense/Q05_defense_qa_script.md) (Kịch bản thuyết trình và 10 câu hỏi vấn đáp phản biện hóc búa nhất). |

---

## 3. Hướng Dẫn Tái Lập Toàn Bộ Kết Quả (Step-by-Step Reproduction Guide)

### 3.1. Cài đặt môi trường
Đảm bảo đã kích hoạt môi trường Python (khuyến nghị $\ge 3.10$) và cài đặt các thư viện phụ thuộc:
```powershell
pip install numpy opencv-python matplotlib python-docx pytest
```

### 3.2. Chạy toàn bộ kiểm thử tự động (Unit Tests)
Từ thư mục gốc của repository, thực thi lệnh sau:
```powershell
py -m pytest TV5/tests/
```
*Kết quả xác thực:* **`8 passed in ~1.5s`** (Bao gồm 5 test kiểm tra tính co nén tương phản và 3 test xác thực runner E4).

### 3.3. Sinh ảnh biến thể nén tương phản có kiểm soát (Stress Test Generator)
```powershell
py TV5/scripts/stress_contrast.py --input <duong_dan_anh_hoac_thu_muc> --output-dir results/e4_stress_samples --alphas 1.0 0.75 0.5 0.25 0.125 0.0
```
*Công cụ tự động chuyển đổi sang kênh L (CIE LAB), co nén tương phản theo tham số $\alpha$, lưu ảnh bảo toàn chất lượng và đo đạc các metric RMS Contrast, Michelson Contrast.*

### 3.4. Thực thi Thí nghiệm E4 và Xuất Đồ Thị Điểm Gãy
```powershell
py TV5/scripts/run_e4_experiment.py --output-dir TV5/results/e4
```
*Lệnh trên sẽ tự động tính toán, lưu bảng số liệu [`e4_breakdown_summary.csv`](results/e4/e4_breakdown_summary.csv), [`e4_by_stratum.csv`](results/e4/e4_by_stratum.csv) và vẽ biểu đồ độ phân giải cao [`e4_breakdown_curve.png`](results/e4/e4_breakdown_curve.png).*

### 3.5. Biên dịch lại file Báo cáo Word chuẩn học thuật
```powershell
py TV5/scripts/generate_docx.py
```
*Tạo file Word [`deliverables/TV5_R01_Cong_Trinh_Lien_Quan.docx`](deliverables/TV5_R01_Cong_Trinh_Lien_Quan.docx) có đầy đủ định dạng chuẩn Times New Roman, bảng đối sánh và trích dẫn IEEE.*

---

## 4. Tóm Tắt Phát Hiện Khoa Học Cốt Lõi Của Thí Nghiệm E4

1. **Điểm gãy vận hành ($\alpha^*$):**
   * Baseline A (YOLOv8-n ảnh thô): Gãy tại $\alpha^* = 0.50$ ($mAP@0.5$ tụt $61.2\%$).
   * Baseline B (YOLOv8-n + CLAHE): Gãy tại $\alpha^* = 0.50$ ($mAP@0.5$ tụt $57.4\%$).
   * **Phương pháp P (Nhóm 41):** Điểm gãy bị đẩy lùi sâu về **$\alpha^* = 0.125$** (tại $\alpha = 0.25$ vẫn duy trì $mAP = 0.1224 > 50\%$ mức chuẩn).
2. **Khả năng chịu đựng vượt trội:** Phương pháp P giúp hệ thống bền bỉ gấp **4 lần** so với Baseline A, chứng minh sự kết hợp cộng hưởng giữa CLAHE trên kênh chói $L$ và Coordinate Attention tại $P_3$ là chìa khóa giải quyết bài toán vết nứt tương phản thấp.
3. **Cơ chế gãy:** Tại $\alpha \le 0.125$, lượng tử hóa 8-bit xóa bỏ entropy vi sai của kênh $L$, xác thực hoàn toàn Giả thuyết H3 đã đăng ký trước.
