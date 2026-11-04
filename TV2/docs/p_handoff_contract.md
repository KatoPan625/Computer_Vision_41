# Hợp đồng nhận P cho B04 — chưa có P thật

Ngày04/11/2026, An xác nhận Khôi chưa bàn giao. Tài liệu này chuẩn bị phần tiếp nhận của TV2, không triển khai YOLOv8-s/Coordinate Attention và không tự nhận B04 hoàn tất.

## Gói Khôi cần bàn giao

- Source kiến trúc/module attention, hàm load/predict và phiên bản thư viện; checkpoint thật cùng SHA256, nguồn khởi tạo, cấu hình train và quy tắc chọn epoch.
- ID dữ liệu train/validation, seed, các phép tăng cường, xác nhận không dùng Evaluation để train/chọn tham số. Chỉ ghi khai báo thì chưa phải chứng minh provenance; đối chiếu metadata/log của tác giả.
- Cách áp CLAHE: không gian màu, kênh, clip/grid, thứ tự resize; chỉ áp một lần. Chỉ rõ Coordinate Attention chèn ở đâu, phần nhóm kế thừa/sửa và nguồn tham khảo.
- Hàm `predict(image_bgr)` nhận BGR uint8, không nhận XML/GT; trả `boxes`, `class_ids`, `scores`. Box float XYXY half-open trên ảnh gốc; D00/D10/D20=0/1/2; score[0,1]. Không dự đoán thì ba list rỗng.
- Tham số suy luận đã thống nhất: score floor.001, NMS IoU.5, tối đa100box/ảnh. Nếu P có khác biệt, thống nhất trước trên Development, không âm thầm gọi là đối chứng cùng điều kiện.
- Ảnh trung gian/điểm chèn và công tắc E3 giữ cùng backbone YOLOv8-s khi tắt CLAHE/attention. A(n) so với P(s) không phải ablation sạch.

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
