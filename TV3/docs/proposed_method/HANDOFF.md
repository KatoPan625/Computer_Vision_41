# HANDOFF — Tài Liệu Bàn Giao Kỹ Thuật `TV3/` (Computer Vision 41)

- **Phạm vi bàn giao:** Toàn bộ phần công việc của **Khôi (`TV3/`)** — Phương pháp đề xuất **P** (*YOLOv8-s + CLAHE tự cài bằng NumPy trên kênh LAB/L + Coordinate Attention tại nhánh P3*) cho đề tài *Phát hiện vết nứt có độ tương phản thấp trên mặt đường nhựa*.
- **Nhánh Git & Theo dõi:** Nhánh `handoff/fix-issue` (PR #28 vào `main`), theo dõi tiến độ và nghiệm thu qua GitHub Issues/PR của nhóm.
- **Ngày cập nhật:** `26/11/2026`.

---

## 1. Trạng thái bất biến (KHÔNG ĐƯỢC THAY ĐỔI)

Các tài sản sau đã được nhóm khóa và dùng chung qua E1 (`TV2`), E2 (`TV4`), E3 (`TV1`):
1. **Checkpoint khóa `best.pt`:** `TV3/results/p02_finetune/20261107T184550+0700/training/best.pt` (`44,774,115` bytes, SHA256 `972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e`, train ngày 07/11/2026 bằng OpenCV CLAHE theo `TV3/docs/proposed_method/P_LOCK.md`).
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
| Khảo sát độ nhạy E2 (CLAHE & CA) | `TV3/scripts/proposed_method/run_e2_ca_survey.py` | Huấn luyện bổ sung `r = 4` và `r = 16` bằng pipeline NumPy CLAHE hiện tại (`clip=2.0`, `seed=42`, `20 epochs`), đối chiếu độ nhạy với `r = 8` (`best.pt` khóa ngày 07/11) qua `TV4.src.metrics.evaluate_detections`, xuất CSV/JSON và 7 hình trung gian song song vào `TV3/deliverables/e2_parameter_survey/`. |
| Cầu nối suy luận E4 cho `TV5` | `TV3/scripts/proposed_method/run_p_inference_e4.py` | Nạp `best.pt` kiểm SHA256, chạy suy luận thật trên thư mục ảnh suy giảm tương phản α hoặc dict mảng BGR trong RAM (`predict_bgr_batch`), tránh bị `dataset_guard` chặn. |
| Xác minh khóa & Xuất Office | `TV3/scripts/proposed_method/p04_handoff.py`, `build_p05_report.py`, `build_p05_slides.py` | `p04_handoff.py verify-locked` xác minh khóa production + archive nguồn train `07/11`; `build_p05_report.py` (`python-docx`) & `build_p05_slides.py` (`python-pptx`) tái xuất độc lập Word/Slide bằng thư viện Python chuẩn. |

---

## 3. Tóm tắt kết quả thực nghiệm (đã đồng bộ với `main`)

### 3.1. Thực nghiệm E2 — Phân tích độ nhạy tham số trên Development (18 ảnh inner-val, 16 GT, cutoff `0.30`, `TV4Evaluator`)

**Kỹ thuật 1 — CLAHE `clip_limit ∈ {1.0, 2.0, 4.0}` (`CA=ON`, inference-only trên `best.pt`, nguồn `TV4/docs/e2_parameter_survey_report.md`):**
| `clip_limit` | `mAP@0.5` | `mAP@0.5:0.95` | `Precision` | `Recall` | `F1 (0.30)` | `TP / FP / FN` |
|---:|---:|---:|---:|---:|---:|---|
| `1.0` | `0.2073` | `0.0624` | `0.6667` | `0.1250` | `0.2105` | `2 / 1 / 14` |
| `2.0` (khóa) | `0.2300` | `0.0738` | `0.6000` | `0.1875` | `0.2857` | `3 / 2 / 13` |
| `4.0` | `0.1309` | `0.0541` | `0.5000` | `0.1250` | `0.2000` | `2 / 2 / 14` |

**Kỹ thuật 2 — Coordinate Attention `reduction r ∈ {4, 8, 16}` (`clip=2.0`, 20 epochs trên 45 ảnh train, nguồn `TV3/deliverables/e2_parameter_survey/`):**
| `reduction r` (`m`) | Nguồn checkpoint / CLAHE lúc train | `mAP@0.5` | `mAP@0.5:0.95` | `Precision` | `Recall` | `F1 (0.30)` | `TP / FP / FN` |
|---|---|---:|---:|---:|---:|---:|---|
| `r = 4` (`m = 32`) | Train bổ sung (`run_e2_ca_survey.py`, NumPy CLAHE) | `0.2017` | `0.0787` | `0.5000` | `0.0625` | `0.1111` | `1 / 1 / 15` |
| `r = 8` (`m = 16`, khóa) | `best.pt` khóa (07/11/2026, OpenCV CLAHE) | `0.2300` | `0.0738` | `0.6000` | `0.1875` | `0.2857` | `3 / 2 / 13` |
| `r = 16` (`m = 8`) | Train bổ sung (`run_e2_ca_survey.py`, NumPy CLAHE) | `0.1556` | `0.0332` | `0.0000` | `0.0000` | `0.0000` | `0 / 0 / 16` |

> **Giới hạn phương pháp luận bắt buộc lưu ý (CA `r ∈ {4, 8, 16}`):** Mức `r = 8` dùng lại checkpoint khóa `best.pt` (train ngày 07/11 với OpenCV CLAHE theo `P_LOCK.md` dòng 44), còn `r = 4` và `r = 16` được huấn luyện bổ sung trong `run_e2_ca_survey.py` bằng pipeline NumPy CLAHE hiện tại trên môi trường hiện tại. Do đó ba mức không hoàn toàn cùng điều kiện huấn luyện; sự khác biệt có thể lẫn cả ảnh hưởng của pipeline CLAHE và môi trường train bên cạnh tham số `r`. Kết quả này chỉ dùng để **mô tả độ nhạy** trên 18 ảnh Development, **không dùng để kết luận `r = 8` là tối ưu hay tốt nhất**.

### 3.2. Thực nghiệm E1 (`TV2`) và E3 (`TV1`) trên Evaluation (27 ảnh, 42 GT)
- **E1 (`TV2/reports/tv2_e1_20261109/e1_results.csv`):** `AP50` của `A / B / C / P` = `0.0429 / 0.0784 / 0.0215 / 0.0327` (cutoff `0.15 / 0.05 / 0.10 / 0.30`). P chưa vượt A/B.
- **E3 (`TV1/results/e3/evaluation/e3_run_manifest.json`):** `full / clahe_off / ca_off / both_off` có `AP50 = 0.0327 / 0.0691 / 0.0079 / 0.0087` và `F1 (0.30) = 0.0833 / 0.0000 / 0.0373 / 0.0000`.
- **E4 (`TV5/reports/e4_failure_stress/R03_e4_report.md`, `TV5/deliverables/e4/e4_breakdown_summary.csv`):** Đã chạy suy luận thật trên 18 ảnh Development inner-validation qua 6 mức $\alpha \in \{1.0, 0.75, 0.5, 0.25, 0.125, 0.0\}$; `P` đạt `mAP@0.5 = 0.2300 / 0.2238 / 0.1871 / 0.0218 / 0.0191 / 0.0244`, **gãy tại $\alpha^*_P = 0.25$ cùng mức với tuyến A ($\alpha^*_A = 0.25$; tuyến B gãy tại $0.75$)** — giả thuyết P đẩy điểm gãy xuống thấp hơn A không được ủng hộ.

---

## 4. Môi trường và các lệnh chạy chính

- **Python lõi P:** `Python 3.13.18` trong `TV3/.venv` (`TV3/requirements-lock-linux-cpu.txt`: `torch 2.15.0+cpu`, `ultralytics 8.4.201`, `numpy 2.5.3`, `opencv-python 5.0.0.93`, `pycocotools 2.0.11`, `pytest 9.2.0`).
- **Python xuất Office:** Môi trường Python chuẩn cài thêm `python-docx`, `python-pptx` và `Pillow`.

```bash
# 1. Chạy bộ unit test chuẩn CI (Linux & Windows)
TV3/.venv/bin/python -B -m pytest TV3/tests -m unit -q -rs -p no:cacheprovider

# 2. Kiểm tra gate không lọt trọng số .pt mới và xác minh gói production khóa
TV3/.venv/bin/python TV3/scripts/check_new_weights.py --base main --head HEAD
TV3/.venv/bin/python TV3/scripts/proposed_method/p04_handoff.py verify-locked

# 3. Hướng dẫn cho TV5 (Huy) chạy suy luận E4 thật từ best.pt
TV3/.venv/bin/python -B TV3/scripts/proposed_method/run_p_inference_e4.py \
  --image-dir <thu_muc_anh_suy_giam_alpha> \
  --output <duong_dan_predictions_alpha.json> \
  --split-val-only

# 4. Tái xuất báo cáo Word & Slide P05 (cần python-docx, python-pptx)
python TV3/scripts/proposed_method/build_p05_report.py --overwrite
python TV3/scripts/proposed_method/build_p05_slides.py
```
