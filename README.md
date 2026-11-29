# Computer Vision 41 — Phát hiện vết nứt có độ tương phản thấp trên mặt đường nhựa

Bài tập lớn môn Xử lý ảnh và Thị giác máy tính (121036), Nhóm 41.

- **Tác vụ:** phát hiện vết nứt bằng bounding box, 3 lớp D00 (nứt dọc), D10 (nứt ngang), D20 (nứt lưới/mai rùa).
- **Thách thức C:** độ tương phản thấp giữa vết nứt và nền nhựa (chiều khó "ánh sáng/độ tương phản").
- **Baseline:** A = YOLOv8-n ảnh thô, B = YOLOv8-n + CLAHE OpenCV, C = Faster R-CNN ResNet50-FPN (cấu hình huấn luyện ở [detector_protocol.md](TV2/docs/detector_protocol.md)).
- **Phương pháp P:** YOLOv8-s + CLAHE tự cài bằng NumPy trên kênh L (LAB) + Coordinate Attention tại nhánh P3.

## Cấu trúc thư mục

| Thư mục | Phụ trách | Nội dung chính | Hướng dẫn chi tiết |
|---|---|---|---|
| `TV1/` | Đạt | Hồ sơ dữ liệu, phân tầng, E3 (ablation) | [TV1/README.md](TV1/README.md) |
| `TV2/` | An | Baseline A/B/C, tích hợp P, E1 | [TV2/README.md](TV2/README.md) |
| `TV3/` | Khôi | Phương pháp P (CLAHE NumPy + CA), ảnh trung gian, E2 cho CA | [TV3/README.md](TV3/README.md) |
| `TV4/` | Tiến | Bộ chấm chung (pycocotools), runner, E2 cho CLAHE | [TV4/README.md](TV4/README.md) |
| `TV5/` | Huy | Công trình liên quan, E4 (điểm gãy), tài liệu tham khảo | [TV5/README.md](TV5/README.md) |

## 1. Cài đặt

Python 3.13, chạy từ thư mục gốc repo (Windows PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r TV2\requirements-report.txt pytest
```

`TV2/requirements-report.txt` kéo theo `requirements-detectors.txt` và `requirements.txt`: numpy, opencv-python, torch, torchvision, ultralytics 8.4.201, pycocotools 2.0.11, PyYAML, matplotlib. Bản khóa CPU cho Linux ở `TV3/requirements-lock-linux-cpu.txt`.

## 2. Dữ liệu và checkpoint

Dữ liệu ảnh và checkpoint baseline **không nằm trong Git** (để repo nhẹ và đúng giấy phép dữ liệu). Chúng được gửi kèm trong file nén nộp bài; giải nén vào thư mục gốc repo theo đúng cấu trúc:

```text
Computer_Vision_41/
├── Du_lieu_thu_nghiem/
│   └── Chia_tap_du_lieu/
│       ├── Development/                 # 63 ảnh: 45 train + 18 inner-validation
│       │   ├── Tuong_phan_thap/  Tuong_phan_trung_binh/  Tuong_phan_cao/
│       │   └── XML_tuong_ung/{Tuong_phan_thap,Tuong_phan_trung_binh,Tuong_phan_cao}/
│       └── Evaluation/                  # 27 ảnh, 42 GT (9 ảnh mỗi tầng)
│           ├── Tuong_phan_thap/  Tuong_phan_trung_binh/  Tuong_phan_cao/
│           └── XML_tuong_ung/{Tuong_phan_thap,Tuong_phan_trung_binh,Tuong_phan_cao}/
└── results/detector_training/
    ├── A_run01/best_common_map50.pt
    ├── B_run01/best_common_map50.pt
    └── C_run01/best.pt
```

- **Nguồn ảnh:** RDD2022 — The multi-national Road Damage Dataset (CRDDC 2022), phần ảnh Nhật Bản, annotation PASCAL VOC. Trang dữ liệu: <https://figshare.com/articles/dataset/RDD2022_-_The_multi-national_Road_Damage_Dataset_released_through_CRDDC_2022/21431547>; bài báo: D. Arya et al., *Geoscience Data Journal*, doi:10.1002/gdj3.260. Mô tả nguồn, nhãn và tiêu chí phân tầng: [TV1/DATA_DOCUMENTATION_TV1_revised.md](TV1/DATA_DOCUMENTATION_TV1_revised.md).
- **Tệp mô tả phân tầng:** danh sách Evaluation kèm tầng, số GT và SHA256 từng ảnh ở [evaluation_images.csv](TV2/deliverables/TV2_to_Dat_E3_20261109/evaluation_images.csv); chia Development 45 train / 18 inner-validation ở [split.json](TV2/reports/tv2_development/split.json) (SHA256 `751c98bc…1fb8`).
- **Development và Evaluation tách biệt.** Mọi tham số (cutoff, clip_limit, reduction) chọn trên Development; Evaluation chỉ dùng cho E1 và E3.

Checkpoint dùng trong các thí nghiệm (kiểm bằng `Get-FileHash -Algorithm SHA256 <file>`):

| Mô hình | Đường dẫn | SHA256 | Cutoff |
|---|---|---|---|
| A | `results/detector_training/A_run01/best_common_map50.pt` | `d87e3994df2b716efbd4fa9422caa9f458b389fdf44b2e6e698244fe952932be` | 0.15 |
| B | `results/detector_training/B_run01/best_common_map50.pt` | `1e60e9d15f223905a55af7608b71cbd455224455b93f0d039ce61296d5aef567` | 0.05 |
| C | `results/detector_training/C_run01/best.pt` | `c9a9a015b6e384a98cd48e6567b1162037889104905fc75545163f8e5cd68d24` | 0.10 |
| P (khóa 13/11) | `TV3/results/p02_finetune/20261107T184550+0700/training/best.pt` (có trong Git) | `972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e` | 0.30 |

## 3. Kiểm thử (không cần dữ liệu thật)

```powershell
Push-Location TV2; ..\.venv\Scripts\python.exe -B -m pytest tests -q; Pop-Location
.\.venv\Scripts\python.exe -B -m pytest TV3\tests -m unit -q
.\.venv\Scripts\python.exe -B -m pytest TV4\tests TV5\tests -q
```

Kết quả trên `main` ngày 29/11/2026: TV2 110 passed, TV3 296 passed / 31 skipped, TV4 27 passed, TV5 16 passed.

## 4. Tái tạo bốn thí nghiệm E1–E4

| Thí nghiệm | Tập dữ liệu | Lệnh (chạy từ thư mục gốc) | Kết quả đã công bố |
|---|---|---|---|
| **E1** — chứng cứ thách thức | Evaluation, 27 ảnh | Tính lại metric từ predictions đã lưu (không cần ảnh/checkpoint): `.\.venv\Scripts\python.exe -B TV2\replay_e1.py --output results\e1_replay_new`. Chạy lại suy luận đầy đủ: xem `executable_command` trong [authorized_protocol.json](TV2/deliverables/E1_authorized_20261109/authorized_protocol.json) | [TV2/reports/tv2_e1_20261109/](TV2/reports/tv2_e1_20261109/report.md) |
| **E2** — khảo sát CLAHE `clip_limit` ∈ {1, 2, 4} × CA on/off | Development, 18 ảnh inner-val | Suy luận: `TV3/scripts/proposed_method/run_e2_development.py` (vòng lặp ở [P04_handoff.md](TV3/docs/proposed_method/P04_handoff.md)); chấm: `.\.venv\Scripts\python.exe TV4\run_e2_survey.py` | [TV4/docs/e2_parameter_survey_report.md](TV4/docs/e2_parameter_survey_report.md) |
| **E2** — khảo sát CA `reduction r` ∈ {4, 8, 16} | Development, 18 ảnh inner-val | `.\.venv\Scripts\python.exe -B TV3\scripts\proposed_method\run_e2_ca_survey.py` (cần dữ liệu derived và trọng số pretrained YOLOv8-s, xem [TV3/README.md](TV3/README.md)) | [TV3/deliverables/e2_parameter_survey/](TV3/deliverables/e2_parameter_survey/) |
| **E3** — ablation CLAHE/CA lúc suy luận | Evaluation, 27 ảnh | `.\.venv\Scripts\python.exe TV1\run_e3_ablation.py` (script đọc dữ liệu tại `TV1/Du_lieu_thu_nghiem`; đặt bản sao hoặc liên kết thư mục dữ liệu vào đó) | [TV1/results/e3/evaluation/](TV1/results/e3/evaluation/e3_comparison.csv) |
| **E4** — nén tương phản α ∈ {1, 0.75, 0.5, 0.25, 0.125, 0} | Development, 18 ảnh inner-val | Chấm lại từ predictions đã lưu: `.\.venv\Scripts\python.exe -B TV5\scripts\run_e4_experiment.py --data-root Du_lieu_thu_nghiem --predictions-dir TV5\deliverables\e4\predictions --output-dir results\e4_recheck`. Chạy lại suy luận: bỏ `--predictions-dir`, thêm `--checkpoint-a/-b/-p` (xem [TV5/README.md](TV5/README.md)) | [TV5/deliverables/e4/](TV5/deliverables/e4/e4_breakdown_summary.csv) |

Ảnh trung gian từng bước của P (kênh L trước/sau CLAHE, đặc trưng P3 trước/sau CA, bản đồ chú ý): [TV3/deliverables/p05/](TV3/deliverables/p05/) và [TV3/deliverables/e2_parameter_survey/figures/](TV3/deliverables/e2_parameter_survey/figures/).

## 5. Tóm tắt kết quả

Bộ chấm chung: `TV4.src.metrics.evaluate_detections` (pycocotools 2.0.11, IoU 0.5, tối đa 100 dự đoán/ảnh).

| Thí nghiệm | Kết quả chính |
|---|---|
| E1 (Evaluation) | AP50 A / B / C / P = 0.0429 / 0.0784 / 0.0215 / 0.0327. P chưa vượt A/B. |
| E2 CLAHE (Development) | clip 1.0 / 2.0 / 4.0 → mAP50 0.2073 / 0.2300 / 0.1309 (CA bật, suy luận trên checkpoint khóa). |
| E2 CA (Development) | r = 4 / 8 / 16 → mAP50 0.2017 / 0.2300 / 0.1556. Chỉ mô tả độ nhạy: r = 8 là checkpoint khóa (train với CLAHE OpenCV), r = 4/16 train lại với CLAHE NumPy. |
| E3 (Evaluation) | AP50 full / tắt CLAHE / tắt CA / tắt cả hai = 0.0327 / 0.0691 / 0.0079 / 0.0087. |
| E4 (Development) | Điểm gãy α\*: A = 0.25, B = 0.75, P = 0.25. P giữ điểm tốt hơn A ở α = 0.75 và 0.5 nhưng gãy cùng mức với A. |

Các kết luận trên được báo cáo trung thực theo số liệu, kể cả khi P không vượt baseline.
