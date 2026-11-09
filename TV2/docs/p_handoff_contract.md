# Hợp đồng nhận P cho B04 — đã nhận và kiểm kỹ thuật

Cập nhật08/11/2026: đã nhận source TV3 mới (`cc6a7c8`, trong main `aac0eb9`). Khôi công bố P đã train20 epoch, bundle SHA256 `972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e`; Sau cập nhật GitHub, An đã nhận `D:\Downloads\deliverables.zip`: checksum, bundle, log, split và source lịch sử khớp; P đã chạy hai lượt đủ63ảnh Development. AP50val khớp record train; xem [biên bản nhận P](P_HANDOFF_RECEIPT_2026-11-08.md). B04 đã kiểm phần kỹ thuật, còn xác nhận cutoff/evaluator và khóa nhóm cuối. Xem [review08/11](TV2_TEAM_UPDATE_2026-11-08.md); [review05/11](TV3_INTEGRATION_REVIEW_2026-11-05.md) giữ mốc lịch sử.

## Gói Khôi cần bàn giao

- Source kiến trúc/module attention, hàm load/predict và phiên bản thư viện; checkpoint thật cùng SHA256, nguồn khởi tạo, cấu hình train và quy tắc chọn epoch.
- ID dữ liệu train/validation, seed, các phép tăng cường, xác nhận không dùng Evaluation để train/chọn tham số. Chỉ ghi khai báo thì chưa phải chứng minh provenance; đối chiếu metadata/log của tác giả.
- Cách áp CLAHE: không gian màu, kênh, clip/grid, thứ tự resize; chỉ áp một lần. Chỉ rõ Coordinate Attention chèn ở đâu, phần nhóm kế thừa/sửa và nguồn tham khảo.
- Hàm `predict(image_bgr)` nhận BGR uint8, không nhận XML/GT; trả `boxes`, `class_ids`, `scores`. Box float XYXY half-open trên ảnh gốc; D00/D10/D20=0/1/2; score[0,1]. Không dự đoán thì ba list rỗng.
- Tham số suy luận đã thống nhất: score floor.001, NMS IoU.5, tối đa100box/ảnh. Nếu P có khác biệt, thống nhất trước trên Development, không âm thầm gọi là đối chứng cùng điều kiện.
- Ảnh trung gian/điểm chèn và công tắc E3 giữ cùng backbone YOLOv8-s khi tắt CLAHE/attention. A(n) so với P(s) không phải ablation sạch.

Gói ưu tiên để Khôi gửi riêng: `best.pt`, `training_config.json`, `training_result.json`, `history.jsonl`, `dataset_manifest.json`, lệnh/log train và provenance weights khởi tạo. Kèm archive source lúc train và bằng chứng so sánh OpenCV–NumPy/P03 vì checkpoint07/11 được train trước khi CLAHE đổi implementation. `last.pt` không bắt buộc để suy luận nếu `best.pt` đã đủ. URL+hash pretrained có thể thay việc gửi thêm file COCO lớn. Không gửi Evaluation. `p04_sheet_snapshot_20261108.json` và artifact P04 có thể gửi bổ sung để tái kiểm inventory/đóng gói; chưa cần chúng cho raw inference TV2.

## Checkpoint cho đường suy luận TV2

`evaluate --model P --checkpoint <bundle-P-đã-train>` dùng bundle do `TV3.src.proposed_method.detector.save_checkpoint` lưu, không dùng trực tiếp native Ultralytics `.pt`. Đường `train` của TV2 chỉ nhận A/B/C. Runner từ chối `technical_only` và P tắt CLAHE/CA; công tắc OFF thuộc E3 do tác giả tổ chức riêng.

`training_metadata` phải là dict có thể ghi thành JSON hữu hạn, có:

- Split có thể là `inner_split` theo contract cũ hoặc `split_ids` do launcher TV3 mới xuất: nguyên dict `split_ids` của manifest TV2, gồm đúng danh sách45 train/18 val đã khóa, giữ cả thứ tự.
- Khai báo có thể là `evaluation_used: false` theo contract cũ hoặc `evaluation_content_read: false` của TV3 mới; phải đúng boolean, không dùng số0 hoặc chuỗi. Hai tên trường mang khai báo khác nhau, không tự biến một khai báo thành bằng chứng đã kiểm lịch sử dùng dữ liệu.
- Nếu có cả hai bộ tên, mọi split phải giống manifest và mọi khai báo Evaluation phải là boolean `false`; trường mâu thuẫn bị từ chối. Nếu có `split`, giá trị phải là `Development`. Giữ bundle nguyên bytes/hash; TV2 đọc schema có sẵn, không đổi tên trường bằng cách sửa weights.
- Cấu hình/lệnh/log train, nguồn weights khởi tạo, seed/augmentation và quy tắc chọn checkpoint để An/Tiến đối chiếu. Hai trường đầu là điều kiện tối thiểu do runner kiểm, không thay các bằng chứng này.

TV2 truyền ảnh raw BGR uint8 trực tiếp cho `PDetector.predict`; TV3 tự áp CLAHE một lần trước LetterBox. Cấu hình P thật được ghi ở `run_config.json.method.config`, kèm metadata train, hash bốn source inference (`detector.py`, `preprocessing.py`, `attention.py`, `clahe.py`) và checkpoint/predictions. Hash này mô tả source inference hiện tại; source lúc train nằm riêng trong metadata/archive của Khôi. Trường `config.clahe/yolo` của runner phục vụ baseline/kiểm dữ liệu dẫn xuất, không ghi đè `method.config` của P. `training_provenance_verified=false` nghĩa là loader mới kiểm khai báo, chưa chứng minh lịch sử huấn luyện.

Sau tiếp nhận, đã khảo sát cùng12ngưỡng và quy tắc A/B/C trên18inner-validation; đề xuất cutoff P=.30, chờ Tiến xác nhận. Giá trị0.25 trong config mặc định vẫn chỉ là ngưỡng chẩn đoán, không phải cấu hình P cuối đã khóa. AP dùng score floor.001. Không chạy chấm chất lượng cho random bundle kể cả khi sửa metadata thành `trained`.

## Cache dự đoán để Tiến/An chấm chung

`predictions.json` là list, đủ63 ID Development trong manifest chung, mỗi ID đúng một record. Ảnh âm vẫn giữ record. Ví dụ dưới đây chỉ là **schema**, không phải dự đoán thực nghiệm:

```json
[{"image_id":"ID_ẢNH_THẬT","boxes":[],"class_ids":[],"scores":[]}]
```

`provenance.json` ghi:

- `status`: `complete`; `split`: `Development`; `model_id`: `P`.
- `inner_split`: nguyên `split_ids` của `derived/detection/development_v1/manifest.json`.
- `checkpoint`: đường dẫn weights thật; `checkpoint_sha256`: hash file đó; `prediction_sha256`: hash bytes của predictions.json. CLI yêu cầu hash dự đoán tường minh cho P.
- `source_inputs_unchanged`: true chỉ khi tác giả thực sự kiểm nguồn không đổi.
- `config.classes`, `config.inference`, `config.metrics`: đúng protocol chấm đã chọn trên Development. `metrics` gồm confidence_threshold, iou_threshold.5, max_dets100. Confidence của P chưa được chọn; không lấy cutoff của A/B/C làm tối ưu của P.
- Cấu hình/nguồn phương pháp P thực tế và bản code/checkpoint để kiểm chứng; metadata không thay code/weights.

Khi có gói thật và cấu hình chấm P đã được Tiến chốt, dùng `TV2/run_detectors.py --config <config-chấm-P> score --model P --predictions <predictions-thật> --provenance <provenance-thật> --output <thư-mục-mới>`. Đây là cú pháp có placeholder, chưa phải lệnh P đã chạy. Config CLI dùng cùng cấu trúc protocol Development hiện hành; trường preprocessing của baseline trong config CLI không phải mô tả preprocessing P. Ghi đầy đủ preprocessing P thật trong provenance; luồng score không tự áp CLAHE lên đầu vào P.

Lệnh score chỉ kiểm contract/hash và tính metric/overlay từ cache; **không nạp hay chạy kiến trúc P, không chứng minh cache được tạo bởi mô hình được khai báo**. TV2 vẫn phải kiểm tra nạp weights và suy luận P thật khi Khôi bàn giao; lỗi bên trong P trả về Khôi.

## Tiêu chí An nghiệm thu B04

1. P nạp được từ nguồn/code/version đã bàn giao, chạy ảnh gốc không nhận nhãn, đúng màu/tọa độ/class; có cả ảnh âm và ảnh1024×1024.
2. Cùng danh sách Development, evaluator và protocol với baseline; không bỏ ảnh khó hoặc dự đoán rỗng. Đối chiếu ảnh trung gian để không áp CLAHE hai lần.
3. Suy luận lặp lại từ checkpoint tạo cache/metric khớp trong sai số đã ghi; output/metadata mang đúng model và hash. Có một bộ lệnh chạy được trên máy nhóm, không chỉ mẫu schema.
4. Tiến nghiệm thu metric chung; lưu phiên bản P cuối và config trước khi xin quyền E1. Chưa đủ bốn điều trên thì trạng thái là **sẵn phần tiếp nhận, chờ P**, không phải đã tích hợp.
