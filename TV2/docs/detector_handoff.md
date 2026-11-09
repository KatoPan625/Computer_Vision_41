# Bàn giao detector TV2 — Development

> Cập nhật sau E1 ngày 09/11: đã chấm xong 27 ảnh theo quyền của An, có audit, 3 ca lỗi và Word/slide mới. Xem [trạng thái hiện hành](TV2_E1_RESULTS_2026-11-09.md). Phần Development và các trạng thái chờ E1 bên dưới giữ để giải thích luồng trước lượt chấm; không thay kết quả E1 hiện tại.

> Chạy các lệnh thực nghiệm từ **gốc repo** `Computer_Vision_41`. Code/config ở `TV2/`; dữ liệu, weights, results, derived và `.venv` ở gốc repo. Riêng test dùng `Push-Location TV2` như ví dụ bên dưới.

A/B/C có code và checkpoint fine-tune thật. Đây là bàn giao công cụ và kết quả phát triển; **chưa phải E1 hoặc nghiệm thu toàn bộ TV2**. Source nhóm đã cập nhật tới main `aac0eb9`; bundle/log/source train P đã nhận và kiểm độc lập trên Development. Phần tích hợp TV2 ở nhánh local `tv2/tv3-integration`, chưa commit/push. Theo [xác nhận An chuyển lại ngày 09/11](TEAM_CONFIRMATIONS_2026-11-09.md), nhóm dùng runner An, Khôi xác nhận checkpoint đã nhận và Đạt xác nhận tầng/XML; TV2 giữ ngưỡng P=.30 theo cấu hình runner hiện tại. Evaluation vẫn đóng. Protocol ở [detector_protocol.md](detector_protocol.md), lịch sử tích hợp ở [review05/11](TV3_INTEGRATION_REVIEW_2026-11-05.md), kiểm chứng nhận P ở [biên bản08/11](P_HANDOFF_RECEIPT_2026-11-08.md), bước chuẩn bị ở [pre-E1](TV2_PRE_E1_2026-11-09.md).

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

## Tiếp nhận checkpoint P

CLI hỗ trợ `evaluate --model P --checkpoint <bundle-P>`; đã chạy hai lượt đủ 63 ảnh Development bằng bundle epoch 20. P=.30 được giữ theo quyết định dùng runner An. Config/cache lịch sử vẫn có tên/nhãn đề xuất trước xác nhận, không sửa các file này hồi tố. Chưa chạy E1. `train` chỉ hỗ trợ A/B/C. Lệnh đã chạy và đường checkpoint thật ở [biên bản nhận P](P_HANDOFF_RECEIPT_2026-11-08.md); output khi tái chạy phải mới.

Runner gọi `TV3.src.proposed_method.detector.load_checkpoint`, truyền ảnh raw BGR cho `predict`, không áp CLAHE bên TV2. Từ chối checkpoint `technical_only`; nhận split từ `training_metadata.inner_split` hoặc `split_ids` khớp45train/18validation, khai báo `evaluation_used` hoặc `evaluation_content_read` đúng boolean `false`; nếu có cả hai thì mọi trường phải nhất quán, và master/CLAHE/CA đều bật. Metadata ghi cấu hình P thực tế, hash bốn file `detector.py`/`preprocessing.py`/`attention.py`/`clahe.py`, checkpoint và dự đoán; `training_provenance_verified=false` là trạng thái tự động của loader, không bị sửa sau audit; đối chiếu log/source thực tế nằm riêng trong receipt. P AP50 validation=.230040, AP50–95=.073770; tại cutoff .30 có F1=.285714. Đã kiểm suy luận/tái lập; quyết định dùng runner/checkpoint không tự nghiệm thu toàn bộ B04/M03 hoặc E2/P04.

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
- Bộ chấm đã kiểm chứng: `TV2/src/detector_metrics.py`, API `evaluate_detections(samples, predictions, confidence_threshold, iou_threshold, max_dets)`. Nhóm đã chọn runner An theo phản hồi được chuyển lại; việc này không tự đánh dấu M02/M03 trên Sheet đã nghiệm thu.
- Khôi nhận ảnh BGR uint8, xuất `boxes/class_ids/scores`; runner thêm `image_id`. Class chuẩn D00/D10/D20=0/1/2, box XYXY trên ảnh gốc. Không truyền GT vào model.
- Source, bundle fine-tuned, nguồn pretrained, config/log/history, archive source train và ảnh trung gian P đã nhận/đối chiếu. An giữ receipt và outputs để Tiến nghiệm thu B04; không triển khai Coordinate Attention hoặc train P thay Khôi.
- API metric chấm được JSON theo contract khi caller cung cấp đủ prediction records. CLI `score` chấm cache Development A/B/C/P với provenance/checkpoint/hash và cùng bộ xuất; `evaluate` đã có đường tiếp nhận source P. **Đã có checkpoint P fine-tuned và kiểm suy luận lặp đủ 63 ảnh; checkpoint được Khôi xác nhận qua An.** [Executor E1 riêng](E1_EXECUTOR_2026-11-09.md) đã kiểm bằng dữ liệu tổng hợp; còn mốc khóa được cho chạy và quyền mở dữ liệu thật. Chi tiết [hợp đồng bàn giao P](p_handoff_contract.md).

## Chấm lại cache mà không suy luận model

```powershell
& '.\.venv\Scripts\python.exe' -B TV2\run_detectors.py --config TV2\configs\detector_A.json score --model A --predictions results\detector_development\A_calibrated01\predictions.json --provenance results\detector_development\A_calibrated01\run_config.json --output results\detector_development\A_cache_new
```

Output phải mới. B/C dùng config/cache tương ứng. Runner kiểm đầy đủ config baseline, ID/class/score/cap, checkpoint hash, giữ hash bytes lúc đọc và từ chối nguồn thay đổi trong khi xuất. Với P cần hash dự đoán tường minh và gói thật của Khôi; không lấy A đổi tên thành P. Metadata ghi `source_mode=cached_predictions`, `inference_performed=false`.

Xem [bản bàn giao hiện hành](TV2_DELIVERY.md) và [kế hoạch E1](e1_run_plan.md) cho bước khóa source/config/weights tương ứng. `TV2/freeze_tv2.py create/verify` cũ chỉ bao phủ ABC, không tự khóa P hoặc executor E1; snapshot không chứng minh hồi tố code lúc train.

Weights khởi tạo ở `weights/pretrained/`, weights fine-tune và hash ở `results/detector_training/`. Khi đóng gói/chuyển máy cần kèm weights hợp lệ hoặc liên kết/hướng dẫn tải cùng SHA256; không chỉ gửi code rồi trông chờ máy kia đã có cache. `TV2/requirements-detectors.txt` pin phiên bản đã dùng; `.venv` hiện tại kế thừa system-site-packages, chưa thử cài sạch.

B04 đã kiểm kỹ thuật nhận/nạp/suy luận P và có quyết định dùng runner An/checkpoint P; nghiệm thu B04/M03 ghi riêng. B05 đã có executor E1 qua kiểm thử tổng hợp; còn mốc khóa được cho chạy và quyền mở Evaluation. B06/Q02 cần cập nhật theo E1 sau đó. Các ca Development hiện tại không thay ca thất bại Evaluation chính thức.
