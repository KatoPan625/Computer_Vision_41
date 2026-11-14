# Kiểm phần replay TV2 trong môi trường sạch — 09/11/2026

**Đạt:** cài mới bộ thư viện tối thiểu, 6/6 test replay và tính lại các bảng E1 A/B/C/P từ artifact đã công bố. Ba CSV tổng/tầng, theo lớp và từng ảnh khớp trong tolerance 1e-12; hash đầu vào được giữ nguyên.

## Môi trường và cách kiểm

- Windows, Python 3.13.15; venv mới có `include-system-site-packages = false`.
- Cài bằng pip: `numpy==2.5.3`, `opencv-python==5.0.0.93`, `pycocotools==2.0.11`. `pip check` không có xung đột.
- Kiểm vị trí các distribution: đều nằm trong venv mới. Không có torch, torchvision hoặc ultralytics.
- Chạy trên bản xuất Git tại `.cache/tv2_publish_checkout_20261109/`, không có thư mục ảnh gốc hoặc weights. Bản xuất dùng `core.autocrlf=true`; nội dung văn bản của các module replay đã đối chiếu với source hiện tại sau giải mã newline. Manifest replay kiểm byte/hash của nhãn, predictions và CSV.
- Không chạy model, huấn luyện, chọn ngưỡng hay đọc ảnh/XML Evaluation gốc. Nhãn JSON của 27 ảnh và predictions đã công bố được dùng để chấm lại; đây là cùng kết quả E1, không phải phép đánh giá mới độc lập.

## Kết quả

| Kiểm tra | Kết quả |
|---|---|
| `pip check` | Đạt |
| `test_e1_replay.py` | 6/6 đạt |
| CLI `replay_e1.py` | Exit 0, status complete |
| Mô hình / số ảnh trong cache | A/B/C/P / 27 |
| Ba bảng CSV so với bản công bố | Khớp |
| Dự đoán, nhãn, CSV đầu vào | Giữ hash |
| Suy luận mô hình / truy cập dataset gốc | Không / Không |

Manifest SHA256: `0136e19a29de39e120948a2f55282b448ac2dd2d531c5222a5c7fda59c378156`.

Lệnh cài và replay cho thành viên nằm trong [GITHUB_HANDOFF.md](GITHUB_HANDOFF.md). Để kiểm riêng sáu test bằng môi trường tối thiểu, từ repo root:

```powershell
Push-Location TV2
& '..\.venv\Scripts\python.exe' -B -m unittest discover -s tests -p test_e1_replay.py -v
Pop-Location
```

`.venv` trong ví dụ là môi trường riêng do thành viên tạo, không cần sao chép venv của An.

## Minh chứng và giới hạn

Trên máy An, `.cache/tv2_clean_replay_20261109/` lưu `verification.json`, `pip_check.log`, `replay_tests.log` và `published_replay.log`. Output replay nằm trong bản xuất Git tại `results/e1_clean_environment_20261109/verification.json`. Các thư mục runtime được Git ignore.

Đây là kiểm cài sạch **phần replay tối thiểu trên cùng máy Windows**. Chưa chứng minh cài sạch detector đầy đủ, chạy weights trên máy khác hoặc tái huấn luyện. Mốc 110/110 test toàn TV2 trước đó thuộc môi trường đầy đủ; lượt này chỉ chạy lại 6 test replay. Giữ các bản Word/slide/manifest E1 đã bàn giao nguyên byte. An còn diễn tập Q02 và nhóm còn ghép/nghiệm thu; lỗi runner TV4 không chặn việc sử dụng kết quả E1 đã kiểm của TV2.
