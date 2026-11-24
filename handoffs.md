# HANDOFFS — Tài Liệu Bàn Giao Kỹ Thuật `TV3/` (Computer Vision 41)

- **Phạm vi bàn giao:** Toàn bộ phần công việc của **Khôi (`TV3/`)** — Phương pháp đề xuất **P** (*YOLOv8-s + CLAHE tự cài bằng NumPy trên kênh LAB/L + Coordinate Attention tại nhánh P3*) cho đề tài *Phát hiện vết nứt có độ tương phản thấp trên mặt đường nhựa*.
- **Nhánh Git bàn giao:** `handoff/fix-issue` (tách từ `main` tại commit `5bb23c1` — sau PR #27 của `TV4`). Chưa commit/push tự động để Khôi kiểm tra trước khi commit/tạo PR.
- **Ngày cập nhật:** `25/11/2026`.

---

## 1. Trạng thái bất biến (KHÔNG ĐƯỢC THAY ĐỔI)

Ba tài sản sau đã được nhóm khóa và dùng chung qua E1 (`TV2`), E2 (`TV4`), E3 (`TV1`):
1. **Checkpoint khóa `best.pt`:** `TV3/results/p02_finetune/20261107T184550+0700/training/best.pt` (`44,774,115` bytes, SHA256 `972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e`).
2. **Bản đăng ký lý thuyết & giả thuyết gốc:** `TV3/docs/proposed_method/P01_theory.md` (SHA256 `29a9ba3aa80a88a88c00c0a90c84c02133024edb53ede6d86931d077fa2fd6fc`, khối preregistration SHA256 `3bb333040e5cee4e9316f424fe8b31d59af90f52ff4a31b7a3fa48f56af29b1a`).
3. **Sáu file JSON E2 gốc:** `TV3/deliverables/e2_development_20261114/clip{1,2,4}_ca_{on,off}.json`.
4. **Quy tắc trọng số Git:** Không commit thêm bất kỳ file `.pt`/`.pth`/`.onnx` mới nào (gate `TV3/scripts/check_new_weights.py` chạy tự động trên GitHub Actions CI).

---

## 2. Kiến trúc mã nguồn `TV3/` và điểm bắt đầu

| Thành phần | Đường dẫn | Vai trò |
|---|---|---|
| Tiền xử lý CLAHE NumPy | `TV3/src/proposed_method/clahe.py`, `preprocessing.py` | Tự cài histogram/clipping/redistribution/CDF/LUT/nội suy song tuyến bằng NumPy trên kênh LAB/L (`clip_limit=2.0`, `tile_grid_size=(8,8)`), áp đúng 1 lần trước `LetterBox` (không gọi `cv2.createCLAHE`). |
| Coordinate Attention | `TV3/src/proposed_method/attention.py` | Gộp trung bình 1D theo H và W, `Conv1x1 -> BN -> Hardswish` ($m=\max(8, \lfloor C/r \rfloor)$), hai nhánh `Conv1x1 -> Sigmoid` tạo $Y_c(i,j)=X_c(i,j)a_c^h(i)a_c^w(j)$. Tắt CA trả identity `X`. |
| Detector & API tích hợp | `TV3/src/proposed_method/detector.py` | Chèn CA vào tầng `22` nhận `P3` (node `15`, `128×80×80`), dời `Detect` thành tầng `23` nhận `[22, 18, 21]`, giữ nguyên PAN `15→16`. API chính thức: `load_checkpoint(path)` và `detector.predict(raw_bgr)` + `set_ablation(...)`. |
| Huấn luyện & Bảo vệ dữ liệu | `TV3/src/proposed_method/training.py`, `dataset_guard.py`, `inspection.py` | `PTrainer` / `PDataset` gắn CLAHE trước resize, khóa chặn đường dẫn `Evaluation`, hook lấy ảnh/tensor trung gian P03. |
| Khảo sát E2 đủ 3 giá trị (CLAHE + CA) | `TV3/scripts/proposed_method/run_e2_ca_survey.py` | Train & chấm đủ 3 mức `r ∈ {4, 8, 16}` (`clip=2.0`, `seed=42`, `20 epochs`) bằng `TV4.src.metrics.evaluate_detections`, xuất CSV/JSON và 7 hình trung gian song song vào `TV3/deliverables/e2_parameter_survey/`. |
| Cầu nối suy luận E4 cho `TV5` | `TV3/scripts/proposed_method/run_p_inference_e4.py` | Nạp `best.pt` kiểm SHA256, chạy suy luận thật trên thư mục ảnh suy giảm tương phản α hoặc dict mảng BGR trong RAM (`predict_bgr_batch`), tránh bị `dataset_guard` chặn. |
| Xác minh khóa & Xuất Office | `TV3/scripts/proposed_method/p04_handoff.py`, `build_p05_report.py`, `build_p05_slides.py` | `p04_handoff.py verify-locked` xác minh khóa production + archive nguồn train `07/11`; `build_p05_report.py` (`python-docx`) & `build_p05_slides.py` (`python-pptx`) tái xuất độc lập Word/Slide không cần cache Codex. |

---

## 3. Tóm tắt kết quả thực nghiệm chính thức (đã đồng bộ với `main`)

### 3.1. Thực nghiệm E2 — Khảo sát tham số trên Development (18 ảnh inner-val, 16 GT, cutoff `0.30`, `TV4Evaluator`)

**Kỹ thuật 1 — CLAHE `clip_limit ∈ {1.0, 2.0, 4.0}` (`CA=ON`, nguồn `TV4/docs/e2_parameter_survey_report.md`):**
| `clip_limit` | `mAP@0.5` | `mAP@0.5:0.95` | `Precision` | `Recall` | `F1 (0.30)` | `TP / FP / FN` |
|---:|---:|---:|---:|---:|---:|---|
| `1.0` | `0.2073` | `0.0624` | `0.6667` | `0.1250` | `0.2105` | `2 / 1 / 14` |
| `2.0` (khóa) | **`0.2300`** | **`0.0738`** | `0.6000` | **`0.1875`** | **`0.2857`** | `3 / 2 / 13` |
| `4.0` | `0.1309` | `0.0541` | `0.5000` | `0.1250` | `0.2000` | `2 / 2 / 14` |

**Kỹ thuật 2 — Coordinate Attention `reduction r ∈ {4, 8, 16}` (`clip=2.0`, huấn luyện nhất quán 20 epochs, `TV3/deliverables/e2_parameter_survey/`):**
| `reduction r` (`m`) | `mAP@0.5` | `mAP@0.5:0.95` | `Precision` | `Recall` | `F1 (0.30)` | `TP / FP / FN` |
|---|---:|---:|---:|---:|---:|---|
| `r = 4` (`m = 32`) | `0.2017` | **`0.0787`** | `0.5000` | `0.0625` | `0.1111` | `1 / 1 / 15` |
| `r = 8` (`m = 16`, khóa) | **`0.2300`** | `0.0738` | **`0.6000`** | **`0.1875`** | **`0.2857`** | `3 / 2 / 13` |
| `r = 16` (`m = 8`) | `0.1556` | `0.0332` | `0.0000` | `0.0000` | `0.0000` | `0 / 0 / 16` |

### 3.2. Thực nghiệm E1 (`TV2`) và E3 (`TV1`) trên Evaluation (27 ảnh, 42 GT)
- **E1 (`TV2/reports/tv2_e1_20261109/e1_results.csv`):** `AP50` của `A / B / C / P` = `0.0429 / 0.0784 / 0.0215 / 0.0327` (cutoff `0.15 / 0.05 / 0.10 / 0.30`). P chưa vượt A/B.
- **E3 (`TV1/results/e3/evaluation/e3_run_manifest.json`):** `full / clahe_off / ca_off / both_off` có `AP50 = 0.0327 / 0.0691 / 0.0079 / 0.0087` và `F1 (0.30) = 0.0833 / 0.0000 / 0.0373 / 0.0000`.
- **Lưu ý E4 (`TV5` PR #23):** PR #23 đang bị nhóm trưởng chặn vì gán cứng số liệu mô phỏng. Tuyệt đối **không trích dẫn** PR #23 cho tới khi `TV5` chạy lại bằng `run_p_inference_e4.py`.

---

## 4. Môi trường và các lệnh chạy chính

- **Python lõi P:** `Python 3.13.18` trong `TV3/.venv` (`TV3/requirements-lock-linux-cpu.txt`: `torch 2.15.0+cpu`, `ultralytics 8.4.201`, `numpy 2.5.3`, `opencv-python 5.0.0.93`, `pycocotools 2.0.11`, `pytest 9.2.0`).
- **Python xuất Office:** Môi trường có `python-docx` + `python-pptx` + `Pillow` (tại máy hiện tại nằm ở `TV3/.cache/office_python/bin/python`).

```bash
# 1. Chạy toàn bộ unit & integration tests TV3
TV3/.venv/bin/python -m pytest TV3/tests -q

# 2. Kiểm tra gate không lọt trọng số .pt mới và xác minh gói production khóa
TV3/.venv/bin/python TV3/scripts/check_new_weights.py
TV3/.venv/bin/python TV3/scripts/proposed_method/p04_handoff.py verify-locked

# 3. Hướng dẫn cho TV5 (Huy) chạy suy luận E4 thật từ best.pt
TV3/.venv/bin/python -B TV3/scripts/proposed_method/run_p_inference_e4.py \
  --image-dir <thu_muc_anh_suy_giam_alpha> \
  --output <duong_dan_predictions_alpha.json> \
  --split-val-only

# 4. Tái xuất báo cáo Word & Slide P05 (cần python-docx, python-pptx)
TV3/.cache/office_python/bin/python TV3/scripts/proposed_method/build_p05_report.py --overwrite
TV3/.cache/office_python/bin/python TV3/scripts/proposed_method/build_p05_slides.py
```

---

## 5. Nội dung soạn sẵn để Khôi dán lên Google Sheets (`Công việc` & `Yêu cầu 41`)

- **Dòng `P04` (Đổi trạng thái sang `Đã hoàn thành`):**
  > Đã khóa production P ngày 13/11/2026 theo Issue #9 (`TV3/docs/proposed_method/P_LOCK.md`, SHA256 `972fb4ac...`, cutoff 0.30). Hoàn tất khảo sát E2 đủ 3 giá trị cho cả CLAHE (`clip 1/2/4`, TV4 đã chấm ở PR #27) và CA (`r=4/8/16` tại `TV3/deliverables/e2_parameter_survey/`). Đã cung cấp script `TV3/scripts/proposed_method/run_p_inference_e4.py` hỗ trợ TV5 chạy suy luận E4 thật và lệnh `p04_handoff.py verify-locked` (PASS).
- **Dòng `P05` (Đổi trạng thái sang `Đã hoàn thành`):**
  > Đã bàn giao gói P05 hoàn chỉnh và đồng bộ với `main` tại `TV3/deliverables/p05/`: Word (`TV3_P05_method.docx`), Slide 8 trang (`TV3_P05_slides.pptx`, xuất bằng `build_p05_slides.py` chuẩn Python), đủ bảng điểm & ảnh trung gian E2 (CLAHE 3 mức + CA 3 mức), bảng E1/E3 và bộ Q&A (`TV3/docs/proposed_method/qna.md`).
- **Dòng `YC06` (Tab `Yêu cầu 41` — Ô Minh chứng):**
  > Tự cài đặt 100% CLAHE bằng NumPy (`TV3/src/proposed_method/clahe.py`, không gọi `cv2.createCLAHE`, có AST test) và Coordinate Attention bằng PyTorch (`TV3/src/proposed_method/attention.py`); tách bạch rõ phần kế thừa YOLOv8-s/CLAHE/CA và đóng góp TV3 trong `TV3/reports/proposed_method/method_section.md` mục 8 và `TV3/deliverables/p05/TV3_P05_method.docx`.
