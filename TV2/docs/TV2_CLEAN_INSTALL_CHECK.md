# Kiểm cài sạch TV2 (bộ detector đầy đủ) — 10/11/2026

Việc còn treo của B02: kiểm cài từ GitHub vào môi trường mới, không dùng thư viện toàn máy.

**Kết quả:** cài đủ `requirements-detectors.txt` không lỗi, `pip check` sạch, **110/110 test TV2 đạt**, `replay_e1.py` exit 0 và ba CSV E1 khớp bản công bố.

## Cách kiểm

- Clone mới từ `https://github.com/KatoPan625/Computer_Vision_41.git`, nhánh `tv2/tv3-integration`, commit `09b71dd` (bản đã push; các commit sau chỉ đổi tài liệu và ghép TV4 từ main).
- Thư mục tạm riêng trên máy An (Windows 11), không sao chép `.venv`, `.cache/`, dữ liệu hay weights.
- Python 3.13.15; venv mới với `include-system-site-packages = false`.

Lệnh đã chạy, từ repo root của bản clone:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r TV2\requirements-detectors.txt
.\.venv\Scripts\python.exe -m pip check
Push-Location TV2
..\.venv\Scripts\python.exe -B -m unittest discover -s tests
Pop-Location
.\.venv\Scripts\python.exe -B TV2\replay_e1.py --output results\e1_replay_clean
```

## Phiên bản đã cài (theo `pip freeze`)

| Gói | Phiên bản |
|---|---|
| torch | 2.15.0 |
| torchvision | 0.29.2 |
| ultralytics | 8.4.201 |
| pycocotools | 2.0.11 |
| numpy | 2.5.3 |
| opencv-python | 5.0.0.93 |
| PyYAML | 6.0.3 |

Ultralytics kéo thêm matplotlib 3.11.2 làm phụ thuộc gián tiếp.

## Kết quả

| Bước | Kết quả |
|---|---|
| `pip install -r TV2/requirements-detectors.txt` | Exit 0 |
| `pip check` | `No broken requirements found.` |
| Test TV2 (unittest) | 110/110 đạt |
| `replay_e1.py` | Exit 0; A/B/C/P, 27 ảnh; `published_CSVs_match: true`; `source_inputs_unchanged: true` |
| Suy luận mô hình / đọc dataset gốc | Không / Không |

Manifest replay SHA256 `0136e19a29de39e120948a2f55282b448ac2dd2d531c5222a5c7fda59c378156`, trùng biên bản [replay môi trường sạch 09/11](TV2_REPLAY_CLEAN_ENV_2026-11-09.md). Replay chỉ dùng predictions/GT JSON đã công bố trong `TV2/reports/tv2_e1_20261109/`; không mở ảnh/XML Evaluation gốc, không chạy model, không đổi cấu hình.

## Lỗi gặp phải

Không có lỗi cài đặt hay test. Pip chỉ in thông báo có bản pip mới (26.2.1 → 26.3); không cần nâng cấp.

## Bước README còn thiếu hoặc nên bổ sung

1. `TV2/README.md` chưa ghi lệnh `replay_e1.py`; lệnh chỉ có trong `GITHUB_HANDOFF.md`. Nên thêm một dòng ở mục cài/chạy test.
2. README chưa nói phải chạy `replay_e1.py` từ repo root và `--output` là bắt buộc.
3. README chưa nêu dung lượng/thời gian tải torch (vài GB) và rằng mặc định pip cài bản torch theo PyPI; chưa kiểm GPU/CUDA.
4. Test TV4 phải chạy từ repo root (`python -m unittest discover -s TV4/tests`); chạy trong `TV4/` sẽ lỗi `No module named 'TV4'`. Đây là hướng dẫn của TV4, chỉ ghi lại để tham khảo.

## Giới hạn

- Cùng một máy Windows của An, chỉ khác môi trường Python; chưa kiểm trên máy thành viên khác, macOS/Linux hoặc GPU.
- Không chạy lại huấn luyện, không suy luận weights thật (weights không nằm trong Git).
- Log runtime nằm trong thư mục tạm của phiên làm việc, không commit.
