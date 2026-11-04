# Sắp xếp repo nhóm — 04/11/2026

An yêu cầu gom phần TV2 để các thành viên dễ push/pull. Bố cục hiện tại có root README/CONTRIBUTING và các thư mục TV1–TV5; code/test/config/docs/reports/Word/PPTX của An ở `TV2/`. Các thư mục thành viên khác chỉ có README tiếp nhận, không ghi nhận đã có phương pháp/kết quả mới.

## Phạm vi thay đổi

- Di chuyển63 file tracked vào TV2, đối chiếu hash ngay sau chuyển; giữ `.gitignore` dùng chung. Không di chuyển dữ liệu/XML/derived/weights/results/.venv/cache/archive/QA lịch sử.
- Tách đường code/config của module với workspace chứa dữ liệu/runtime. Lệnh thực nghiệm chạy từ repo root bằng `python TV2/...`; test chạy trong TV2 bằng Python của root `.venv`.
- Freeze chỉ khóa source TV2 cùng hướng dẫn chung; không quét source của các thành viên khác. Snapshot trước đó giữ nguyên để truy vết; snapshot mới ở `results/tv2_freeze_layout_20261104/` trên máy An, ngoài Git.
- README hướng dẫn mỗi người làm trên nhánh riêng, push nhánh và mở pull request vào main. Không đổi quyền GitHub hoặc bật tính năng có phí.

## Bằng chứng kiểm tra

- 71 test hiện hành đạt, gồm3 test mới về default data/derived sau di chuyển và phạm vi snapshot TV2. Không bỏ test detector.
- `TV2/run_detectors.py prepare` từ root vẫn nhận45train/18validation, nguồn Development không đổi.
- Cache A sau sắp xếp xuất metric khớp kết quả gốc. Report chạy lại ở `results/detector_summary/layout_20261104/`; đối chiếu bốn CSV với bản trước sắp xếp.
- Suy luận thật A trên4ảnh Development `Japan_000006`, `Japan_000018`, `Japan_000013`, `Japan_000087` khớp class/box/score dự đoán đã lưu; gồm ảnh1024×1024. Không train hoặc chạy Evaluation.
- Review độc lập kiểm đường runtime,58 link Markdown ban đầu, source parse và phạm vi snapshot; không thấy lỗi quan trọng. Kiểm tra cuối dùng toàn bộ link sau khi bổ sung biên bản này.

## Điều cần biết sau pull

Các đường cũ như `run_detectors.py`, `docs/` và `configs/` ở root nay thành `TV2/run_detectors.py`, `TV2/docs/`, `TV2/configs/`. Đường `results/`, `weights/`, `derived/` và dữ liệu gốc vẫn tính từ repo root. Những README/nhật ký cũ đã được chú thích khi mô tả đường dẫn lịch sử.

Chưa kiểm tra cài sạch trên máy khác, chưa có P thật hoặc E1. Việc sắp xếp không đổi số liệu, checkpoint hay protocol khoa học; các phần còn thiếu giữ nguyên.
