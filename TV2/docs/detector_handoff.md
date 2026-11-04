# Bàn giao detector TV2 — Development

> Chạy các lệnh thực nghiệm từ **gốc repo** `Computer_Vision_41`. Code/config ở `TV2/`; dữ liệu, weights, results, derived và `.venv` ở gốc repo. Riêng test dùng `Push-Location TV2` như ví dụ bên dưới.

A/B/C có code và checkpoint fine-tune thật. Đây là bàn giao công cụ và kết quả phát triển; **chưa phải E1 hoặc nghiệm thu toàn bộ TV2**. P chưa có code/weights để tích hợp thật. Protocol ở [detector_protocol.md](detector_protocol.md).

## Chạy trên máy hiện tại

```powershell
Set-Location 'D:\Projects\XLAVTGMT\Computer_Vision_41'
Push-Location TV2
& '..\.venv\Scripts\python.exe' -B -m unittest discover -s tests -v
Pop-Location
& '.\.venv\Scripts\python.exe' -B TV2\run_detectors.py prepare
```

`prepare` tạo dữ liệu dẫn xuất khi chưa có, hoặc kiểm tra lại dữ liệu đã tạo; không chia lại split gốc. CLI không có `--split`; lệnh `evaluate` dưới đây **vẫn chỉ chấm Development**. Mỗi output phải mới, ngoài dữ liệu nguồn/dẫn xuất.

## Tái chạy bằng checkpoint được chọn

```powershell
& '.\.venv\Scripts\python.exe' -B TV2\run_detectors.py --config TV2\configs\detector_A.json evaluate --model A --checkpoint results\detector_training\A_run01\best_common_map50.pt --output results\detector_development\A_recheck01
& '.\.venv\Scripts\python.exe' -B TV2\run_detectors.py --config TV2\configs\detector_B.json evaluate --model B --checkpoint results\detector_training\B_run01\best_common_map50.pt --output results\detector_development\B_recheck01
& '.\.venv\Scripts\python.exe' -B TV2\run_detectors.py --config TV2\configs\detector_C.json evaluate --model C --checkpoint results\detector_training\C_run01\best.pt --output results\detector_development\C_recheck01
```

Đặt `--config` trước subcommand, luôn truyền `--checkpoint`. Không dùng native `weights/best.pt` YOLO thay `best_common_map50.pt`. Các lượt đã chạy được lưu `A_run01/B_run01/C_run01` ở confidence 0.25; các lượt `*_calibrated01` dùng cutoff đã chọn trên validation. Giữ cả hai để đối chiếu.

Mỗi output có `predictions.json`, `run_config.json`, `overlays/`, `cases/`, `failure_candidates.csv` và ba phần `all_development/`, `inner_train/`, `inner_validation/`; mỗi phần có `by_stratum.csv`, `by_class.csv`, `per_image.csv`, `metrics.json`. Toàn Development không phải held-out vì gồm ảnh train.

## Huấn luyện lại khi cần kiểm chứng

```powershell
& '.\.venv\Scripts\python.exe' -B TV2\run_detectors.py train --model A --output results\detector_training\A_repeat01
& '.\.venv\Scripts\python.exe' -B TV2\run_detectors.py train --model B --output results\detector_training\B_repeat01
& '.\.venv\Scripts\python.exe' -B TV2\run_detectors.py train --model C --output results\detector_training\C_repeat01
```

Dùng config thí nghiệm mặc định cho ngân sách/seed gốc; không dùng Evaluation làm validation. A/B lưu `common_validation.csv`, C lưu `training_history.csv`; tất cả lưu `training_config.json` và `experiment.json`. Kiểm tra log và hash trước khi gọi một lần chạy là hoàn tất. Thời gian huấn luyện phụ thuộc máy; seed cố định không tự bảo đảm bitwise giống giữa mọi nền tảng.

Có thể tái lập chọn confidence từ cache gốc bằng `& '.\.venv\Scripts\python.exe' -B TV2\run_detectors.py calibrate --output results\detector_calibration\recheck01`. Nó dùng riêng inner-validation và không huấn luyện/inference lại; không dùng cache Evaluation.

## Các phần cần gửi Tiến và Khôi

- Module suy luận: `TV2/src/yolo_baseline.py`, `TV2/src/faster_rcnn_baseline.py`; dữ liệu/CLAHE: `TV2/src/detector_data.py`.
- Bộ chấm đã kiểm chứng: `TV2/src/detector_metrics.py`, API `evaluate_detections(samples, predictions, confidence_threshold, iou_threshold, max_dets)`. Tiến kiểm tra/tái dùng làm backend chung; việc này không tự đánh dấu M02/M03 trên Sheet đã nghiệm thu.
- Khôi nhận ảnh BGR uint8, xuất `boxes/class_ids/scores`; runner thêm `image_id`. Class chuẩn D00/D10/D20=0/1/2, box XYXY trên ảnh gốc. Không truyền GT vào model.
- Khôi bàn giao P kèm code, weights, class mapping, CLAHE, phiên bản, cách gọi và công tắc ablation. An mới ghép call thật khi có các đầu vào này; không triển khai Coordinate Attention thay Khôi.
- API metric chấm được JSON theo contract khi caller cung cấp đủ prediction records. Ngày04/11 đã có CLI `score` để chấm cache Development A/B/C/P với provenance/checkpoint/hash và cùng bộ xuất. Đây là phần tiếp nhận output P, **chưa có code/weights hoặc suy luận P thật**. Chi tiết [hợp đồng bàn giao P](p_handoff_contract.md).

## Chấm lại cache mà không suy luận model

```powershell
& '.\.venv\Scripts\python.exe' -B TV2\run_detectors.py --config TV2\configs\detector_A.json score --model A --predictions results\detector_development\A_calibrated01\predictions.json --provenance results\detector_development\A_calibrated01\run_config.json --output results\detector_development\A_cache_new
```

Output phải mới. B/C dùng config/cache tương ứng. Runner kiểm đầy đủ config baseline, ID/class/score/cap, checkpoint hash, giữ hash bytes lúc đọc và từ chối nguồn thay đổi trong khi xuất. Với P cần hash dự đoán tường minh và gói thật của Khôi; không lấy A đổi tên thành P. Metadata ghi `source_mode=cached_predictions`, `inference_performed=false`.

Xem [bản bàn giao hiện hành](TV2_DELIVERY.md) và `TV2/freeze_tv2.py create/verify` để khóa code/config/weights as-of trước E1; snapshot không chứng minh hồi tố code lúc train.

Weights khởi tạo ở `weights/pretrained/`, weights fine-tune và hash ở `results/detector_training/`. Khi đóng gói/chuyển máy cần kèm weights hợp lệ hoặc liên kết/hướng dẫn tải cùng SHA256; không chỉ gửi code rồi trông chờ máy kia đã có cache. `TV2/requirements-detectors.txt` pin phiên bản đã dùng; `.venv` hiện tại kế thừa system-site-packages, chưa thử cài sạch.

B04 còn thiếu tích hợp P thật; B05 còn thiếu quyền chạy và E1 Evaluation; B06/Q02 cần cập nhật theo E1 sau đó. Các ca Development hiện tại không thay ca thất bại Evaluation chính thức.
