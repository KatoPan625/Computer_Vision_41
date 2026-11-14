# Bàn giao TV2 — An — cập nhật09/11/2026

> Chạy các lệnh thực nghiệm từ **gốc repo** `Computer_Vision_41`. Code/config ở `TV2/`; dữ liệu, weights, results, derived và `.venv` ở gốc repo. Riêng test dùng `Push-Location TV2` như ví dụ bên dưới.

Đây là bản hiện hành sau E1 ngày 09/11/2026. An đã cho phép mở Evaluation; A/B/C/P đã chạy xong trên 27 ảnh, giữ cấu hình đã khóa. Có bảng tổng/tầng/lớp/từng ảnh, audit độc lập, 3 ca lỗi thật, Word 6 trang và slide 9 trang. Xem [kết quả và minh chứng](TV2_E1_RESULTS_2026-11-09.md), [bộ bàn giao E1](../deliverables/tv2_e1_20261109/README.md) và [gói tích hợp E3 cho Đạt](../deliverables/TV2_to_Dat_E3_20261109/README.md). Cập nhật 14/11: TV2 đã ghép vào `main` qua PR #5; lấy bản mới bằng `git pull` trên `main`. Diễn tập Q02 và nghiệm thu/ghép nhóm được ghi riêng; E2/E3/E4 vẫn thuộc chủ nhiệm tương ứng. Các đoạn dưới ghi lịch sử Development và snapshot cũ.

Sau dọn code04/11: code/test Otsu, tài liệu đã thay thế và draft cũ nằm trong `archive/legacy_20261104.zip`, có manifest/hash. Lượt cleanup có68 test đạt; sau sắp xếp repo04/11 có71 test đạt, gồm3 test mới bảo vệ đường dẫn/phạm vi thành viên. 51 test thuộc luồng cũ được lưu trữ cùng luồng đó; các test I/O/IoU còn cần được giữ ở module dùng chung. Xem `CLEANUP_2026-11-04.md`.

Lượt tích hợp05/11 có77 test TV2 đạt, gồm kiểm tra đường tiếp nhận P; bộ test TV3 trên Windows với UTF-8 có66 passed,4 failed,2 deselected,0 warning, chưa nghiệm thu toàn bộ. Các mốc68/71 phía trên là kết quả lịch sử04/11. Kết quả kiểm chứng lượt mới xem [review06/11](TV2_REVIEW_2026-11-06.md).

Lượt06/11:85/85 test TV2 đạt. Đã sửa kiểm hash checkpoint trong lúc inference/export và dùng chung kiểm tra provenance cho calibration/score. Replay cả ba cache giữ nguyên9 bộ metric; calibration giữ đúng cutoff A=.15/B=.05/C=.10. Chưa có checkpoint P mới hoặc E1.

Lượt08/11:87/87 test TV2 đạt;21/21 test TV4 đạt và9bộ metric Development khớp với backend pycocotools. TV3 unit trên Windows có176pass/40fail/9deselected; xem phân loại lỗi và gói cần nhận ở [review08/11](TV2_TEAM_UPDATE_2026-11-08.md). Chưa đổi backend hoặc kiểm bundle trained thật.

Sau khi nhận Downloads/deliverables.zip: P AP50=.230040, AP50–95=.073770; đề xuất confidence.30 có F1=.285714. Hai lượt raw predictions đủ63ảnh khớp chính xác; CLAHE NumPy/OpenCV khớp pixel ở default trên63ảnh; parity P với TV4 pycocotools cũng khớp. Xem [biên bản nhận P](P_HANDOFF_RECEIPT_2026-11-08.md). Các dòng trước là mốc trước khi nhận artifact.

## Sản phẩm hiện có

Sản phẩm hiện hành: [Word và PowerPoint E1](../deliverables/tv2_e1_20261109/README.md), [bảng/ca lỗi](../reports/tv2_e1_20261109/report.md). Các file ngày 04/11 dưới đây giữ làm bản Development lịch sử.

- Phần viết Word4 trang: `TV2/deliverables/tv2_20261104/TV2_bao_cao_Development.docx` (snapshot04/11, chưa có P hoặc E1).
- PowerPoint7 slide: `TV2/deliverables/tv2_20261104/slides/TV2_baseline_Development.pptx`, có3 bảng editable,3 ảnh lỗi nhúng và speaker notes; giữ snapshot04/11, chưa cập nhật P/E1 trong file deck.
- Lời trình bày khoảng6phút và10 câu hỏi: `TV2/docs/TV2_presentation_notes.md`.
- Biên bản kiểm chứng lượt trước chỉ có trên máy An: `deliverables/tv2_20261104/artifact_validation.json` ở gốc repo, giữ nguyên bản ghi cũ. Word/PPTX hiện ở `TV2/deliverables/`; lượt kiểm chứng đã render bằng Word và xem đủ4trang/7slide, package/layout/import đạt. Chưa mở PPTX bằng ứng dụng PowerPoint native.

| Đầu việc của An | Minh chứng | Trạng thái thực tế |
|---|---|---|
| B01: baseline và giao diện | `detector_protocol.md`, configs A/B/C, nguồn/hash weights | Sheet đã đánh dấu nghiệm thu; runner, XML và tiêu chí tầng đã có phản hồi ngày 09/11 |
| B02: cài baseline, đọc/ghi | `TV2/run_detectors.py`, `TV2/src/{detector_data,yolo_baseline,faster_rcnn_baseline}.py` | Hoàn thành trên Development; đã tick Sheet theo yêu cầu An sau kiểm chứng cleanup |
| B03: khảo sát Development | `baseline_development.md`, `results/detector_summary/clean_20261104/` | Đã tick Sheet: có bảng theo tầng/class và ba ca lỗi; pycocotools chung đã đối chiếu, nhóm chọn runner An |
| B04: lệnh baseline/P | `TV2/run_detectors.py evaluate/score`, `p_handoff_contract.md` | Đã nhận checkpoint/log, strict-load và suy luận lặp đủ 63 ảnh; An chuyển lại quyết định dùng runner An/checkpoint P, chưa tự nghiệm thu toàn bộ B04/M03 |
| B05: E1 chính thức | `TV2_E1_RESULTS_2026-11-09.md` | **Đã chạy** 27 ảnh, có audit và 3 ca lỗi thật, giữ nguyên cấu hình |
| B06: phần viết, hình, slide | `TV2/deliverables/tv2_e1_20261109/` | Đã có Word 6 trang, slide 9 trang, bảng/hình/ca lỗi E1, đã lên `main` (PR #5); chờ Đạt ghép vào báo cáo chung (D05) |
| Q02: bảo vệ | `q02_defense_notes.md`, `TV2_presentation_notes.md` | Có nội dung luyện tập; chưa thể nhận An đã diễn tập/được nhóm nghiệm thu |

Phân công đã đọc lại từ `Công việc!A4:K37` ngày 04/11: B04 phụ thuộc P02/M03; B05 phụ thuộc B04/P04; B06 phụ thuộc B05. Không làm P hoặc E2–E4 thay tác giả, không tự đổi phân công.

## Kết quả được phép dùng ngay

Chỉ 18 ảnh inner-validation thuộc Development, 16 GT, 10 ảnh dương/8 ảnh âm. Split gốc 63/27 giữ nguyên; bản dẫn xuất seed42 gồm 45 train/18 validation, mỗi tầng15/6. Validation dùng chọn cả checkpoint và cutoff; đây là kết quả phát triển có thiên lệch lựa chọn.

| Tuyến | Checkpoint | AP50 | AP50–95 | Cutoff | TP/FP/FN | F1 |
|---|---:|---:|---:|---:|---|---:|
| A: YOLOv8-n raw | epoch12 | 0.253881 | 0.085471 | 0.15 | 3/1/13 | 0.300000 |
| B: YOLOv8-n + CLAHE | epoch5 | 0.096671 | 0.019011 | 0.05 | 5/70/11 | 0.109890 |
| C: Faster R-CNN ResNet50-FPN | epoch3 | 0.168588 | 0.106915 | 0.10 | 4/22/12 | 0.190476 |
| P: YOLOv8-s + CLAHE + CA | epoch20 | 0.230040 | 0.073770 | 0.30 theo runner An | 3/2/13 | 0.285714 |

Các giá trị ở thang[0,1]. Mỗi model dùng một cutoff chung mọi tầng. AP dùng toàn bộ score sau floor.001, không cắt ở cutoff P/R/F1. Tầng thấp của validation chỉ có6 ảnh/2 ảnh dương/3GT đềuD10; A/B/C đều TP=0 tại các cutoff đã khóa. Chưa đủ chứng cứ giải quyết tốt C hay quy lỗi riêng cho tương phản. C có AP50 D00=D10=0; AP tổng do D20. Không suy B kém ⇒ CLAHE luôn có hại, hoặc P chắc chắn tốt hơn.

Nguồn A/B/C: `results/detector_development/{A,B,C}_calibrated01/inner_validation/metrics.json`; P: `results/tv2_p_handoff_20261108/P_proposed030_repeat/inner_validation/metrics.json`. Ngưỡng P=0.30 được giữ khi áp dụng quyết định dùng runner An; tên file và metadata đề xuất lịch sử được giữ nguyên. Tầng thấp P TP0/FP0/FN3, AP50=.112211; D00 AP50=0. Chưa có bằng chứng P vượt A theo metric chính ở lượt này. Bảng/biểu đồ/case cụ thể ở `results/detector_summary/final01/`. `all_development` chứa45 ảnh train, không dùng làm điểm tổng quát hóa.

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

Các snapshot04/11 cũng là mốc lịch sử sau những sửa đổi05–06/11. Verify với source hiện hành sẽ báo khác source như dự kiến; giữ bản gốc để truy vết. Chọn thư mục snapshot mới khi khóa code/protocol ở mốc tiếp theo; freeze TV2 hiện tại không bao gồm source/checkpoint của các thành viên khác hoặc thay việc khóa P cuối.

## Phần còn lại sau E1

Tiến đã bổ sung M03 trong PR #4 sau bản review trước. [Review tích hợp M03](TV4_M03_REVIEW_2026-11-09.md) ghi 25 test đạt và ba lỗi tái hiện bằng dữ liệu tổng hợp; giữ cutoff P=0.30, chưa dùng auto-calibration hoặc khảo sát CLAHE của runner mới cho kết quả chính thức.

1. An đọc, diễn tập Q02 và ghép phần TV2 vào báo cáo nhóm. Các file không tự xác nhận đã diễn tập hoặc nghiệm thu.
2. Nhóm ghi nghiệm thu B04/M03 và trạng thái E2/P04 theo chủ nhiệm; E1 đã có nên không tiếp tục chờ quyền mở Evaluation.
3. Đạt triển khai runner E3 bằng API đã kiểm. Giữ cùng checkpoint, dữ liệu và ngưỡng khi thống nhất thiết kế; [gói E3](../deliverables/TV2_to_Dat_E3_20261109/README.md) có 27 ID/hash và thông số đề nghị.
4. Bổ sung hồ sơ nguồn/giấy phép hoặc quy tắc dữ liệu chung khi nhóm có; phản hồi Đạt đã xác nhận tầng thủ công và quy ước XML. Không sửa dữ liệu theo điểm mô hình.

Môi trường detector hiện dùng `.venv` Python 3.13.15 kế thừa system-site-packages. Bổ sung ngày 09/11: [phần replay tối thiểu đã cài sạch và kiểm đạt](TV2_REPLAY_CLEAN_ENV_2026-11-09.md) trong venv riêng không dùng thư viện toàn máy; 6/6 test replay đạt, ba CSV E1 khớp trên bản xuất Git không có ảnh/weights. Chưa kiểm cài sạch detector đầy đủ hoặc huấn luyện tái lập lần hai. P chưa vượt A/B ở E1; báo cáo giữ kết quả yếu và phân tích trung thực. Source/weights/split E1 đã khóa; thí nghiệm cải tiến sau khi Evaluation đã mở cần công bố việc này và thiết kế đánh giá phù hợp.
