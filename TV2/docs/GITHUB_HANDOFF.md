# Nhận phần TV2 từ GitHub

Repo private: https://github.com/KatoPan625/Computer_Vision_41. Thành viên cần được chủ repo mời và chấp nhận lời mời trước khi clone/xem code.

## Có trong repo

Phần của An nằm trong `TV2/`. Chạy lệnh từ **gốc repo** `Computer_Vision_41`; các thư mục dữ liệu/runtime bên dưới cũng được đặt ở gốc, không nằm trong `TV2/`. README chung ở [ngoài cùng](../../README.md), hướng dẫn chi tiết TV2 ở [TV2/README.md](../README.md).

- Source hiện hành A/B/C, CLAHE, loader XML, metric COCO, runner và71 test fixture sau sắp xếp thư mục.
- Config detector, requirements, protocol và hợp đồng nhận P.
- `TV2/reports/tv2_development/`: báo cáo, CSV, biểu đồ, ba ca lỗi Development và danh sách split nội bộ.
- Word/PPTX cuối trong `TV2/deliverables/tv2_20261104/`. Các ảnh của ba ca lỗi là mẫu để xem báo cáo, không phải bộ63ảnh để train.

Chưa có P hoặc E1 Evaluation. Không dùng báo cáo validation có tuning làm kết quả E1 độc lập.

## Các file nhận riêng từ An/Đạt

1. **Dữ liệu Development:** đúng63 ảnh và XML trong ba tầng đã chốt, đặt dưới `Du_lieu_thu_nghiem/Chia_tap_du_lieu/Development/`. Đạt cung cấp nguồn/giấy phép và hồ sơ phân tầng. Không cần chuyển Evaluation để chạy test hoặc chuẩn bị baseline.
2. **Khởi tạo COCO:** hai file theo `TV2/reports/tv2_development/pretrained_sources.json`, đặt tại `weights/pretrained/`, giữ metadata `sources.json` khi dùng luồng train/snapshot đầy đủ.
3. **Checkpoint fine-tune:** A/B `best_common_map50.pt`, C `best.pt` tại các thư mục `results/detector_training/{A,B,C}_run01/`. ID, hash, kích thước và epoch có trong `TV2/reports/tv2_development/assets_required.json`. Chỉ có code/tên model không thay checkpoint đã huấn luyện.
4. **Khi cần chấm cache hoặc tổng hợp lại đầy đủ:** nhận các thư mục `results/detector_training/`, `results/detector_development/`, `results/detector_calibration/run01/` và metadata nguồn. Xem `detector_handoff.md`. Các bản CSV/ảnh nhỏ trong repo dùng để đọc kết quả, không chứa toàn bộ prediction cache/log gốc.

Link Drive nội bộ chưa được cung cấp; xin gói từ người giữ file, không dùng link giả. Không upload `.venv`, cache, token hoặc checkpoint lớn vào Git thông thường.

## Chạy trên máy nhận

Từ gốc thư mục clone, cài Python3.13, tạo môi trường và chạy test:

```powershell
python -m venv .venv
& '.\.venv\Scripts\python.exe' -m pip install -r TV2\requirements-detectors.txt
Push-Location TV2
& '..\.venv\Scripts\python.exe' -B -m unittest discover -s tests -q
Pop-Location
```

Test dùng fixture; không cần dữ liệu/weights thật. Khi đã có đủ63 ảnh/XML, vẫn ở gốc repo và chạy:

```powershell
& '.\.venv\Scripts\python.exe' -B TV2\run_detectors.py prepare
```

Lệnh tạo lại dữ liệu dẫn xuất/YAML theo đường máy nhận; split seed42 phải khớp `TV2/reports/tv2_development/split.json`. Khi chạy lệnh thực nghiệm khác, dùng script `TV2/...`, config `TV2/configs/...`, nhưng giữ input/output `results/...`, `weights/...` và `derived/...` ở gốc repo.

Không chép nguyên `derived/` từ máy An rồi coi đường tuyệt đối trong manifest/YAML đã đúng ở máy mới. Luồng inference nhận checkpoint bằng tham số; cache/provenance và script tổng hợp có thể chứa đường gốc của máy An, nên phải đối chiếu/chuyển sang bản metadata mới khi tái tạo trên máy nhận, giữ bản gốc để truy vết. Chưa kiểm chứng tự động việc chuyển toàn bộ project sang mọi máy.

## Phối hợp nhóm

- Khôi dùng loader/CLAHE/contract để bàn giao P; không đổi class hoặc split mà không ghi rõ.
- Tiến đối chiếu evaluator/runner trước khi dùng làm bản chung.
- Đạt/TV5 dùng CSV, hình, Word/PPTX và README; không đổi chữ Development thành Evaluation.
- Code chung ở nhánh `main`; mỗi bạn tạo nhánh riêng và mở pull request khi muốn ghép thay đổi. Chưa cấp quyền/mời ai tự động; chủ repo mời tài khoản GitHub của các bạn trong Settings → Collaborators.
