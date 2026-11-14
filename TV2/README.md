# TV2 — An: baseline và E1

Cập nhật sau E1 ngày09/11: **đã chạy xong A/B/C/P trên27 ảnh Evaluation**, sau quyền rõ ràng của An và khóa cấu hình. Có [báo cáo/CSV/3ca lỗi](reports/tv2_e1_20261109/report.md), [Word6trang và slide9trang](deliverables/tv2_e1_20261109/README.md), 104test TV2 và audit độc lập. AP50 A/B/C/P=4.2939%/7.8375%/2.1475%/3.2656%; P chưa vượtA/B và cảbốnTP0/FN17 tầngthấp.

Xem [kết quả và trạng thái bàn giao](docs/TV2_E1_RESULTS_2026-11-09.md). [Gói cho Đạt làm E3](deliverables/TV2_to_Dat_E3_20261109/README.md) gồm APIablation đãkiểm18predict, manifest27ảnh vàthôngsố. E3chưa chạy bởiTV2. BảnWord/PPTX04/11 vàcác báo cáoDevelopment giữnguyên. TV2 đã ghép vào `main` qua PR #5 ngày 14/11; E3 do Đạt chạy, có trong `TV1/` (PR #14, #15). Q02 còn An diễn tập.

## Vị trí file và thư mục chạy

[Báo cáo xác nhận bàn giao cho từng thành viên](docs/TV2_HANDOFF_CONFIRMATIONS_2026-11-09.md) và [hướng dẫn lấy nhánh TV2, chạy replay E1](docs/GITHUB_HANDOFF.md) là hai điểm bắt đầu cho nhóm. Bản chia sẻ có 110 test TV2 đạt; các mốc 104 test trong biên bản E1 là kết quả trước khi thêm replay.

```text
Computer_Vision_41/
  TV2/                  # code/config/test/docs/reports/Word/PPTX của An
  Du_lieu_thu_nghiem/    # dữ liệu chung trên máy chạy, ngoài Git
  derived/              # bản dẫn xuất, ngoài Git
  weights/              # weights khởi tạo, ngoài Git
  results/              # checkpoint fine-tune và kết quả đầy đủ, ngoài Git
  .venv/                # môi trường chạy, ngoài Git
```

**Các lệnh thực nghiệm dưới đây chạy từ repo root `Computer_Vision_41`, không phải từ trong `TV2`.** Bộ test có hướng dẫn đổi thư mục riêng ở dưới. Xem [hướng dẫn nhóm](../CONTRIBUTING.md) trước khi push/pull.

## Cài và chạy test sau clone

Tại repo root, dùng Python3.13:

```powershell
python -m venv .venv
& '.\.venv\Scripts\python.exe' -m pip install -r TV2\requirements-detectors.txt
Push-Location TV2
& '..\.venv\Scripts\python.exe' -B -m unittest discover -s tests -q
Pop-Location
```

Test dùng fixture, không cần tải dataset hoặc checkpoint thật. Môi trường trên máy An hiện kế thừa system-site-packages; chưa kiểm chứng cài sạch trên máy khác. Việc chạy test từ bản source tách biệt không thay kiểm tra cài sạch.

**Nếu gặp `ModuleNotFoundError: No module named 'torch'` khi thu thập test:** Python đang chạy test chưa có dependency detector. `requirements.txt` chỉ đủ cho luồng dữ liệu/replay; toàn bộ test cần `requirements-detectors.txt`. Cài và chạy test bằng cùng executable `.venv\Scripts\python.exe` như lệnh trên, thay vì cài bằng một `pip` rồi chạy bằng `python` của môi trường khác. Không bỏ qua các test YOLO/Faster R-CNN. Xem [cách xử lý khi đang ở trong TV2](docs/GITHUB_HANDOFF.md#loi-thieu-torch-khi-chay-test).

## Tính lại metric E1 (replay)

Chạy từ repo root; `--output` là bắt buộc và phải là thư mục con **chưa tồn tại** trong `results/`:

```powershell
& '.\.venv\Scripts\python.exe' -B TV2\replay_e1.py --output results\e1_replay_new
```

Replay chỉ đọc predictions/GT JSON đã công bố trong `TV2/reports/tv2_e1_20261109/`, không mở ảnh/XML Evaluation, không chạy model. Kết quả đạt khi manifest ghi `published_CSVs_match: true` và `source_inputs_unchanged: true`. Xem [biên bản cài sạch](docs/TV2_CLEAN_INSTALL_CHECK.md).

## Xem sản phẩm ngay trên GitHub

- [Báo cáo Development, CSV, biểu đồ và ba ca lỗi](reports/tv2_development/report.md)
- [Phần viết Word](deliverables/tv2_20261104/TV2_bao_cao_Development.docx)
- [PowerPoint7slide](deliverables/tv2_20261104/slides/TV2_baseline_Development.pptx)
- [Protocol](docs/detector_protocol.md), [trạng thái B01–B06/Q02](docs/TV2_DELIVERY.md)
- [Gói P cần nhận](docs/p_handoff_contract.md), [lời trình bày/Q&A](docs/TV2_presentation_notes.md)
- [Review tích hợp TV3 ngày05/11](docs/TV3_INTEGRATION_REVIEW_2026-11-05.md)
- [Review và cleanup TV2 ngày06/11](docs/TV2_REVIEW_2026-11-06.md)

Validation18ảnh/16GT đã dùng chọn checkpoint và confidence, không phải E1 độc lập:

| Tuyến | Epoch chọn | AP50 | AP50–95 | Cutoff P/R/F1 | F1 |
|---|---:|---:|---:|---:|---:|
| A raw | 12 | 0.253881 | 0.085471 | 0.15 | 0.300000 |
| B CLAHE | 5 | 0.096671 | 0.019011 | 0.05 | 0.109890 |
| C Faster R-CNN | 3 | 0.168588 | 0.106915 | 0.10 | 0.190476 |

A/B20epoch, C8epoch, backbone đóng băng. Tầng thấp có3GT đềuD10; cả ba TP=0 tại cutoff đã chọn. Chưa chứng minh khắc phục tốt tương phản thấp. Toàn63Development chứa45ảnh train, chỉ dùng chẩn đoán.

## Chuẩn bị dữ liệu và chạy baseline

Nhận đúng63ảnh/XML và checkpoint theo [hướng dẫn bàn giao](docs/GITHUB_HANDOFF.md). Chưa có link Drive nội bộ; file model lớn không nằm trong Git. Tạo lại derived trên máy nhận để YAML/manifest khớp đường thực:

```powershell
& '.\.venv\Scripts\python.exe' -B TV2\run_detectors.py prepare
& '.\.venv\Scripts\python.exe' -B TV2\run_detectors.py --config TV2\configs\detector_A.json evaluate --model A --checkpoint results\detector_training\A_run01\best_common_map50.pt --output results\detector_development\A_recheck_new
```

Chấm cache có sẵn, không inference/train lại:

```powershell
& '.\.venv\Scripts\python.exe' -B TV2\run_detectors.py --config TV2\configs\detector_A.json score --model A --predictions results\detector_development\A_calibrated01\predictions.json --provenance results\detector_development\A_calibrated01\run_config.json --output results\detector_development\A_cache_new
& '.\.venv\Scripts\python.exe' -B TV2\build_detector_report.py --output results\detector_summary\report_new
```

Các output luôn phải mới. Lệnh B/C, train và calibration ở [detector_handoff.md](docs/detector_handoff.md). CLI vẫn chỉ hỗ trợ Development. Các script mặc định dùng dữ liệu/weights/results tại repo root; không cần chuyển hoặc chia lại dữ liệu gốc khi pull bản sắp xếp này.

## Tiếp nhận P từ TV3

`evaluate --model P --checkpoint <checkpoint-P-đã-train>` đã có đường gọi source TV3; `train` chỉ nhận A/B/C. Runner truyền raw BGR để P tự áp CLAHE đúng một lần. Checkpoint `technical_only` bị từ chối; metadata train P phải có `inner_split` hoặc `split_ids` khớp 45/18, `evaluation_used` hoặc `evaluation_content_read` là boolean `false` và bật đủ master/CLAHE/CA. Mọi alias hiện diện phải nhất quán.

Metadata hiện lưu cấu hình P thực tế, hash bốn source detector/preprocessing/attention/clahe, checkpoint và dự đoán. `training_provenance_verified=false` là trạng thái tự động của loader; audit thủ công log/nguồn weights và hai lượt suy luận P đã được ghi riêng trong [biên bản nhận P](docs/P_HANDOFF_RECEIPT_2026-11-08.md), chưa phải tái huấn luyện độc lập. Lượt tích hợp 05/11 có 77 test TV2 đạt; bộ test TV3 trên Windows với UTF-8 khi đó có 66 passed, 4 failed, 2 deselected, 0 warning, chưa nghiệm thu toàn bộ.

## Tái lập và lịch sử

Snapshot sau sắp xếp nằm ngoài Git tại `results/tv2_freeze_layout_20261104/` trên máy An. Khi có gói đầy đủ, verify từ repo root:

```powershell
& '.\.venv\Scripts\python.exe' -B TV2\freeze_tv2.py verify --manifest results\tv2_freeze_layout_20261104\manifest.json
```

Snapshot cũ ghi nhận các cây trước cleanup/sắp xếp; không sửa manifest của chúng để che việc di chuyển file. Code Otsu/draft cũ ở root `archive/`; QA/receipt cũ ở root `deliverables/`; các thư mục này không được phát hành trong Git. Nội dung thực nghiệm/checkpoint cũ được giữ nguyên.

B01–B03 đã có sản phẩm và được tick trên Sheet. B04 đã nhận checkpoint/log và kiểm kỹ thuật suy luận P; An chuyển lại quyết định dùng runner An và checkpoint P. Việc này chưa tự nghiệm thu toàn bộ B04/M03. B05 đã chạy E1 có audit và 3 ca lỗi thật; B06 đã có Word/slide E1, Q02 còn An diễn tập. Xem [kế hoạch E1](docs/e1_run_plan.md).
