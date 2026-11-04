# Bàn giao TV2 — An — 04/11/2026

> Chạy các lệnh thực nghiệm từ **gốc repo** `Computer_Vision_41`. Code/config ở `TV2/`; dữ liệu, weights, results, derived và `.venv` ở gốc repo. Riêng test dùng `Push-Location TV2` như ví dụ bên dưới.

Đây là bản hiện hành của phần TV2. A/B/C đã có code, weights và kết quả Development thật. **Chưa phải nghiệm thu toàn bộ TV2**: Khôi xác nhận qua An chưa bàn giao P; E1 Evaluation chưa được phép chạy và chưa chạy. Không thay kết quả Development thành E1.

Sau dọn code04/11: code/test Otsu, tài liệu đã thay thế và draft cũ nằm trong `archive/legacy_20261104.zip`, có manifest/hash. Lượt cleanup có68 test đạt; sau sắp xếp repo hiện có71 test đạt, gồm3 test mới bảo vệ đường dẫn/phạm vi thành viên. 51 test thuộc luồng cũ được lưu trữ cùng luồng đó; các test I/O/IoU còn cần được giữ ở module dùng chung. Xem `CLEANUP_2026-11-04.md`.

## Sản phẩm hiện có

- Phần viết Word4 trang: `TV2/deliverables/tv2_20261104/TV2_bao_cao_Development.docx`.
- PowerPoint7 slide: `TV2/deliverables/tv2_20261104/slides/TV2_baseline_Development.pptx`, có3 bảng editable,3 ảnh lỗi nhúng và speaker notes.
- Lời trình bày khoảng6phút và10 câu hỏi: `TV2/docs/TV2_presentation_notes.md`.
- Biên bản kiểm chứng lượt trước chỉ có trên máy An: `deliverables/tv2_20261104/artifact_validation.json` ở gốc repo, giữ nguyên bản ghi cũ. Word/PPTX hiện ở `TV2/deliverables/`; lượt kiểm chứng đã render bằng Word và xem đủ4trang/7slide, package/layout/import đạt. Chưa mở PPTX bằng ứng dụng PowerPoint native.

| Đầu việc của An | Minh chứng | Trạng thái thực tế |
|---|---|---|
| B01: baseline và giao diện | `detector_protocol.md`, configs A/B/C, nguồn/hash weights | Sheet đã đánh dấu nghiệm thu; protocol chi tiết cần phối hợp Tiến/Đạt trước E1 |
| B02: cài baseline, đọc/ghi | `TV2/run_detectors.py`, `TV2/src/{detector_data,yolo_baseline,faster_rcnn_baseline}.py` | Hoàn thành trên Development; đã tick Sheet theo yêu cầu An sau kiểm chứng cleanup |
| B03: khảo sát Development | `baseline_development.md`, `results/detector_summary/clean_20261104/` | Đã tick Sheet: có bảng theo tầng/class và ba ca lỗi; Tiến còn đối chiếu evaluator chung trước E1 |
| B04: lệnh baseline/P | `TV2/run_detectors.py score`, `p_handoff_contract.md` | Baseline và luồng nhận cache đã kiểm chứng; **chưa tích hợp/suy luận P thật** |
| B05: E1 chính thức | `e1_run_plan.md` | **Chưa chạy**; còn P/E2/protocol cuối và quyền mở Evaluation |
| B06: phần viết, hình, slide | `TV2/deliverables/tv2_20261104/`, `e1_detector_draft.md` | Có tài liệu Development để ghép; chờ thay/bổ sung phần E1 bằng số thật |
| Q02: bảo vệ | `q02_defense_notes.md`, `TV2_presentation_notes.md` | Có nội dung luyện tập; chưa thể nhận An đã diễn tập/được nhóm nghiệm thu |

Phân công đã đọc lại từ `Công việc!A4:K37` ngày 04/11: B04 phụ thuộc P02/M03; B05 phụ thuộc B04/P04; B06 phụ thuộc B05. Không làm P hoặc E2–E4 thay tác giả, không tự đổi phân công.

## Kết quả được phép dùng ngay

Chỉ 18 ảnh inner-validation thuộc Development, 16 GT, 10 ảnh dương/8 ảnh âm. Split gốc 63/27 giữ nguyên; bản dẫn xuất seed42 gồm 45 train/18 validation, mỗi tầng15/6. Validation dùng chọn cả checkpoint và cutoff; đây là kết quả phát triển có thiên lệch lựa chọn.

| Tuyến | Checkpoint | AP50 | AP50–95 | Cutoff | TP/FP/FN | F1 |
|---|---:|---:|---:|---:|---|---:|
| A: YOLOv8-n raw | epoch12 | 0.253881 | 0.085471 | 0.15 | 3/1/13 | 0.300000 |
| B: YOLOv8-n + CLAHE | epoch5 | 0.096671 | 0.019011 | 0.05 | 5/70/11 | 0.109890 |
| C: Faster R-CNN ResNet50-FPN | epoch3 | 0.168588 | 0.106915 | 0.10 | 4/22/12 | 0.190476 |

Các giá trị ở thang[0,1]. Mỗi model dùng một cutoff chung mọi tầng. AP dùng toàn bộ score sau floor.001, không cắt ở cutoff P/R/F1. Tầng thấp của validation chỉ có6 ảnh/2 ảnh dương/3GT đềuD10; A/B/C đều TP=0 tại các cutoff đã khóa. Chưa đủ chứng cứ giải quyết tốt C hay quy lỗi riêng cho tương phản. C có AP50 D00=D10=0; AP tổng do D20. Không suy B kém ⇒ CLAHE luôn có hại, hoặc P chắc chắn tốt hơn.

Nguồn: `results/detector_development/{A,B,C}_calibrated01/inner_validation/metrics.json`. Bảng/biểu đồ/case cụ thể ở `results/detector_summary/final01/`. `all_development` chứa45 ảnh train, không dùng làm điểm tổng quát hóa.

## Chạy và kiểm chứng

```powershell
Set-Location 'D:\Projects\XLAVTGMT\Computer_Vision_41'
Push-Location TV2
& '..\.venv\Scripts\python.exe' -B -m unittest discover -s tests -q
Pop-Location
& '.\.venv\Scripts\python.exe' -B TV2\run_detectors.py prepare
```

Tính lại metric/ảnh đối chiếu từ cache A đã có, **không huấn luyện hoặc suy luận model**:

```powershell
& '.\.venv\Scripts\python.exe' -B TV2\run_detectors.py --config TV2\configs\detector_A.json score --model A --predictions results\detector_development\A_calibrated01\predictions.json --provenance results\detector_development\A_calibrated01\run_config.json --output results\tv2_cache_check_new
```

Output luôn phải mới. B/C thay model/config và hai đường nguồn tương ứng. Ba lượt đã kiểm chứng ở `results/tv2_integration_20261104/{A,B,C}_cache_replay02/`: predictions và cả9 dict metric train/validation/all khớp bản gốc. `source_mode=cached_predictions`, `inference_performed=false` trong metadata phân biệt với lần inference gốc. Không nhận replay cache là huấn luyện hay suy luận lặp lại.

Muốn suy luận thật từ checkpoint, dùng các lệnh `evaluate` trong `detector_handoff.md`; chúng vẫn chỉ chạy Development. Không cần huấn luyện lại để làm tài liệu/bàn giao. Không dùng Otsu lịch sử thay detector A/B/C.

Snapshot code/config/tests và hash artifact tại thời điểm chốt:

```powershell
& '.\.venv\Scripts\python.exe' -B TV2\freeze_tv2.py create --output results\tv2_freeze_layout_20261104
& '.\.venv\Scripts\python.exe' -B TV2\freeze_tv2.py verify --manifest results\tv2_freeze_layout_20261104\manifest.json
```

Lệnh create chỉ chạy khi thư mục đó chưa tồn tại; nếu đã có, chỉ verify hoặc chọn tên mới. Đây là snapshot **as-of04/11**, không chứng minh hồi tố code đã dùng lúc train; verify hash không thay kiểm tra cài sạch hoặc train tái lập. Bản sao code nhỏ ở `snapshot/`; dữ liệu và weights là hash-only, cần giữ project gốc kèm theo.

Snapshot trước cleanup giữ nguyên ở `results/tv2_freeze_20261104/`; bản `results/tv2_freeze_clean_20261104/` ghi trạng thái sau dọn và trước khi chuyển code vào `TV2/`. Cả hai là bản lịch sử, không phải manifest để verify trực tiếp bố cục mới. Bản `layout` dùng cho bố cục mới sau khi được tạo; đọc kết quả lệnh thật trước khi nhận snapshot đã hoàn tất. Báo cáo `results/detector_summary/clean_20261104/` có cùng số liệu với final01 và được bảo toàn.

## Việc còn cần nhận để hoàn thành thật

1. **Khôi:** code/weights P, nguồn train, mapping class, CLAHE/Coordinate Attention, cách gọi, ảnh trung gian và công tắc ablation theo `p_handoff_contract.md`. An kiểm tra suy luận P thật trên Development, sau đó chấm chung; cache giả hoặc chỉ khai tên P không đủ.
2. **Tiến:** nghiệm thu evaluator/runner chung, cấu hình và checkpoint P được khóa sau E2. Các test metric hiện có là bằng chứng kỹ thuật, không thay xác nhận của người chủ trì.
3. **Đạt:** hồ sơ tiêu chí phân tầng C, nguồn/giấy phép và quy ước tọa độ XML. Giữ giả định VOC1-based đã công bố, không tự sửa XML/tầng vì model dự đoán kém.
4. **An:** khi các đầu vào trên đã khóa, cho phép rõ việc mở/chấm Evaluation. File yêu cầu gốc hiện cấm bước này; yêu cầu làm tự chủ không tự gỡ ràng buộc đó.
5. **Sau E1:** bổ sung bảng27 ảnh theo tầng/class/tổng và ≥3 ảnh lỗi Evaluation thật, cập nhật phần viết/slide, diễn tập Q02. Nếu chưa tách được C với các nhiễu thì kết luận đúng mức chứng cứ, không tạo kết quả mong muốn.

## Khi gửi phần TV2 cho nhóm

Gửi code/test/config/requirements, checkpoint đã chọn cùng nguồn/hash, bảng CSV/predictions/biểu đồ/case, tài liệu và slide. Giữ cấu trúc project hoặc ghi cách khôi phục đường dẫn; YAML/manifest hiện có đường tuyệt đối. Cần dữ liệu Development đầy đủ khi kiểm chứng63 ảnh; liên kết dữ liệu và hồ sơ phân tầng do Đạt cung cấp, không tự đưa Evaluation vào gói này.

Môi trường hiện dùng `.venv` Python3.13.15 kế thừa system-site-packages; đã pin phiên bản detector, chưa kiểm tra cài sạch trên máy khác. Các kết quả yếu không làm bài tự động không đạt; đề41 trang9 yêu cầu chẩn đoán trung thực khi không vượt baseline.
