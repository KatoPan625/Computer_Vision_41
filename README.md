# Computer Vision 41 — TV2: baseline và E1

Phát hiện khung bao ba lớp D00/D10/D20 trên mặt đường nhựa. Các tuyến hiện hành: **A=YOLOv8-n ảnh gốc; B=YOLOv8-n+CLAHE; C=Faster R-CNN ResNet50-FPN**. P do Khôi bàn giao, hiện chưa có. Chỉ dùng Development; E1 Evaluation chưa chạy.

## Bản chia sẻ GitHub

Repo gồm phần TV2: code, test, config, tài liệu, Word/PowerPoint cuối và [báo cáo Development xem trực tiếp](reports/tv2_development/report.md). Các ảnh trong báo cáo chỉ là ba ca Development minh họa. Dữ liệu63ảnh đầy đủ, checkpoint, dự đoán trung gian, môi trường ảo, cache, bản QA/receipt trên máy An và archive lịch sử được giữ ngoài Git.

Sau khi clone, mở terminal tại thư mục repo, tạo môi trường Python3.13 rồi chạy:

```powershell
git clone https://github.com/KatoPan625/Computer_Vision_41.git
Set-Location Computer_Vision_41
python -m venv .venv
& '.\.venv\Scripts\python.exe' -m pip install -r requirements-detectors.txt
& '.\.venv\Scripts\python.exe' -B -m unittest discover -s tests -q
```

Test hiện hành dùng fixture, không cần tải dữ liệu/weights thật. Cách cài sạch trên máy khác vẫn cần kiểm chứng; không lấy việc clone thành công làm bằng chứng đã tái lập huấn luyện.

Để chạy `prepare`, train/inference hoặc tạo lại báo cáo từ artifact đầy đủ, nhận gói dữ liệu/weights/kết quả từ An/Đạt theo [hướng dẫn bàn giao GitHub](docs/GITHUB_HANDOFF.md). Nguồn weights COCO và hash nằm trong [pretrained_sources.json](reports/tv2_development/pretrained_sources.json); checkpoint fine-tune RDD của An là file riêng, không thay bằng weights COCO. Repo chưa có link tải gói nội bộ vì chưa được cung cấp.

Các lệnh/đường dẫn `D:\Projects\...`, `results/`, `archive/` và snapshot trong tài liệu là cấu trúc của bản project đầy đủ trên máy An. Chúng không tự xuất hiện khi clone. Bên dưới mô tả bản đầy đủ đó; sau clone thay `Set-Location` bằng đường dẫn thực tế của bạn.

## Bắt đầu

```powershell
Set-Location 'D:\Projects\XLAVTGMT\Computer_Vision_41'
& '.\.venv\Scripts\python.exe' -B -m unittest discover -s tests -q
& '.\.venv\Scripts\python.exe' -B run_detectors.py prepare
```

Bản đã dọn ngày 04/11/2026: **68 test hiện hành đạt**. Code/test Otsu cũ đã lưu trữ; dữ liệu, weights và mọi kết quả thí nghiệm được giữ nguyên. Chi tiết trong [biên bản dọn project](docs/CLEANUP_2026-11-04.md).

## Chạy lại kết quả

Suy luận thật từ checkpoint A đã chọn, luôn dùng thư mục output mới:

```powershell
& '.\.venv\Scripts\python.exe' -B run_detectors.py --config configs\detector_A.json evaluate --model A --checkpoint results\detector_training\A_run01\best_common_map50.pt --output results\detector_development\A_recheck_new
```

Chấm cache đã có, không suy luận hoặc huấn luyện lại:

```powershell
& '.\.venv\Scripts\python.exe' -B run_detectors.py --config configs\detector_A.json score --model A --predictions results\detector_development\A_calibrated01\predictions.json --provenance results\detector_development\A_calibrated01\run_config.json --output results\detector_development\A_cache_new
```

Tạo lại báo cáo từ kết quả lưu:

```powershell
& '.\.venv\Scripts\python.exe' -B build_detector_report.py --output results\detector_summary\report_new
```

Các lệnh B/C, train và calibration: [detector_handoff.md](docs/detector_handoff.md). CLI chỉ hỗ trợ Development, không có đường thực thi Evaluation. Không dùng ảnh nhãn để crop đầu vào hoặc chọn dự đoán.

## Kết quả Development

Validation nội bộ: 18 ảnh, 16 GT; đã dùng chọn checkpoint và confidence, **không phải E1 độc lập**. Toàn bộ 63 Development chứa 45 ảnh train, chỉ dùng chẩn đoán.

| Tuyến | Epoch chọn | AP50 | AP50–95 | Cutoff P/R/F1 | F1 |
|---|---:|---:|---:|---:|---:|
| A raw | 12 | 0.253881 | 0.085471 | 0.15 | 0.300000 |
| B CLAHE | 5 | 0.096671 | 0.019011 | 0.05 | 0.109890 |
| C Faster R-CNN | 3 | 0.168588 | 0.106915 | 0.10 | 0.190476 |

A/B 20 epoch, C 8 epoch, backbone đóng băng. Tầng thấp chỉ 3 GT đều D10; cả ba tuyến TP=0 tại cutoff đã chọn. Chưa chứng minh khắc phục tốt tương phản thấp; không kết luận CLAHE luôn có hại hoặc kiến trúc nào tối ưu toàn cục.

- [Báo cáo Development và hình minh chứng](reports/tv2_development/report.md)
- [Phân tích theo tầng/class và ba ca lỗi](docs/baseline_development.md)
- [Protocol và quy ước metric](docs/detector_protocol.md)

## Bàn giao và đầu việc còn lại

- [Trạng thái B01–B06/Q02 và lệnh kiểm chứng](docs/TV2_DELIVERY.md)
- [Gói P cần nhận từ Khôi](docs/p_handoff_contract.md)
- [Điều kiện chạy E1](docs/e1_run_plan.md)
- [Phần viết Word](deliverables/tv2_20261104/TV2_bao_cao_Development.docx)
- [PowerPoint 7 slide](deliverables/tv2_20261104/slides/TV2_baseline_Development.pptx)
- [Lời trình bày và Q&A](docs/TV2_presentation_notes.md)

B01–B03 có sản phẩm kỹ thuật. B04 chờ P thật và runner chung; B05 chờ khóa cấu hình/quyền mở Evaluation; B06 mới có phần Development; Q02 còn diễn tập. Không đánh dấu toàn bộ TV2 hoàn thành.

## Cấu trúc hiện hành

| Vị trí | Nội dung |
|---|---|
| `run_detectors.py` | Prepare, train, inference, chấm cache, calibration Development |
| `build_detector_report.py`, `freeze_tv2.py` | Tổng hợp báo cáo, tạo/kiểm snapshot |
| `src/` | Dataset, CLAHE, detector adapters, COCO metric, I/O và IoU dùng chung |
| `configs/`, `tests/` | Cấu hình detector và test hiện hành |
| `docs/`, `deliverables/` | Protocol, bàn giao, báo cáo, slide và QA |
| `results/`, `weights/`, `derived/` | Minh chứng thí nghiệm, checkpoint, dữ liệu dẫn xuất |
| `archive/` | Code/tài liệu Otsu và draft cũ đã sao lưu kèm hash |

## Môi trường và bảo toàn dữ liệu

Môi trường đã dùng: Python 3.13.15, CPU bốn thread. `.venv` hiện kế thừa system-site-packages; chưa kiểm tra cài sạch trên máy khác. Khi cài lại, dùng Python 3.13 và `python -m pip install -r requirements-detectors.txt`. Các phiên bản chính đã pin; nguồn/hash weights ở `weights/pretrained/sources.json`.

Dữ liệu đặt tại `Du_lieu_thu_nghiem`, giữ nguyên split Development/Evaluation 63/27, XML và tầng. Chỉ bộ đọc Development được dùng trong luồng hiện hành. Khi chuyển máy cần kèm dữ liệu/weights và xử lý đường tuyệt đối trong YAML/manifest theo hướng dẫn bàn giao. Không chạy lại script chia dữ liệu gốc.

Snapshot sau dọn: `results/tv2_freeze_clean_20261104/`. Verify bằng:

```powershell
& '.\.venv\Scripts\python.exe' -B freeze_tv2.py verify --manifest results\tv2_freeze_clean_20261104\manifest.json
```

Các snapshot cũ giữ trạng thái trước dọn; việc di chuyển code làm chúng khác cây làm việc hiện tại. Không sửa manifest cũ để che khác biệt. Code/tài liệu bị đưa khỏi luồng hiện hành được giữ nguyên byte trong `archive/legacy_20261104.zip`.
