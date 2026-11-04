# TV2 — An: baseline và E1

Phần của An trong repo nhóm: baseline A=YOLOv8-n ảnh gốc, B=YOLOv8-n+CLAHE, C=Faster R-CNN ResNet50-FPN; ba lớp D00/D10/D20 bằng bounding box. P do Khôi bàn giao, hiện chưa có; E1 Evaluation chưa chạy.

## Vị trí file và thư mục chạy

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

## Xem sản phẩm ngay trên GitHub

- [Báo cáo Development, CSV, biểu đồ và ba ca lỗi](reports/tv2_development/report.md)
- [Phần viết Word](deliverables/tv2_20261104/TV2_bao_cao_Development.docx)
- [PowerPoint7slide](deliverables/tv2_20261104/slides/TV2_baseline_Development.pptx)
- [Protocol](docs/detector_protocol.md), [trạng thái B01–B06/Q02](docs/TV2_DELIVERY.md)
- [Gói P cần nhận](docs/p_handoff_contract.md), [lời trình bày/Q&A](docs/TV2_presentation_notes.md)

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

## Tái lập và lịch sử

Snapshot sau sắp xếp nằm ngoài Git tại `results/tv2_freeze_layout_20261104/` trên máy An. Khi có gói đầy đủ, verify từ repo root:

```powershell
& '.\.venv\Scripts\python.exe' -B TV2\freeze_tv2.py verify --manifest results\tv2_freeze_layout_20261104\manifest.json
```

Snapshot cũ ghi nhận các cây trước cleanup/sắp xếp; không sửa manifest của chúng để che việc di chuyển file. Code Otsu/draft cũ ở root `archive/`; QA/receipt cũ ở root `deliverables/`; các thư mục này không được phát hành trong Git. Nội dung thực nghiệm/checkpoint cũ được giữ nguyên.

B01–B03 đã có sản phẩm và được tick trên Sheet. B04 còn P thật/runner chung, B05 còn khóa protocol và quyền mở Evaluation, B06 còn E1 cuối, Q02 còn diễn tập. Xem [kế hoạch E1](docs/e1_run_plan.md).
