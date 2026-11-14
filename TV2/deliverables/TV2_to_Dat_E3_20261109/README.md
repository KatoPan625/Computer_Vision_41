# Bàn giao tích hợp P cho runner E3 của Đạt

An xác nhận đã nạp checkpoint trained P và chạy predict ở các chế độ ablation qua API TV3 hiện có. Đã chạy 18 lượt trên 3 ảnh Development, kiểm weights/ảnh gốc không đổi, full khớp cache đã lưu, master OFF khớp both OFF và bật lại full khớp ban đầu. Đây là kiểm tích hợp, chưa phải bảng kết quả E3.

## Giao diện và checkpoint

- Checkpoint `best.pt` epoch 20 trong gói `TV3_to_TV2_20261108` đã nhận từ Khôi; SHA256 `972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e`.
- `TV3.src.proposed_method.detector.load_checkpoint(path)` nạp strict bundle trained; không dùng native Ultralytics `YOLO(path)` để nạp bundle này.
- Hàm `predict` nhận **raw BGR uint8 H×W×3**. P tự áp CLAHE khi bật; không truyền ảnh đã CLAHE hoặc đổi RGB trước API.
- Output gồm `boxes` XYXY 0-based half-open trên ảnh gốc, `class_ids` D00/D10/D20=0/1/2, `scores`; giữ bản ghi rỗng nếu không có dự đoán.
- CLI Development/E1 của An giữ full P để bảo vệ phép so sánh A/B/C/P. Công tắc ablation là API `PDetector.set_ablation`; runner E3 của Đạt cần gọi API này.

```python
from TV3.src.proposed_method.detector import load_checkpoint

detector = load_checkpoint(checkpoint)
modes = {
    "full": (True, True),
    "clahe_off": (False, True),
    "ca_off": (True, False),
    "both_off": (False, False),
}
for mode, (clahe, ca) in modes.items():
    detector.set_ablation(enable_c_block=True, enable_clahe=clahe, enable_ca=ca)
    prediction = detector.predict(raw_bgr)
    # Lưu mode, ID ảnh và đầy đủ boxes/class_ids/scores trước khi chấm.
```

Mỗi chế độ đặt đủ cả ba cờ; không để trạng thái chế độ trước truyền sang chế độ sau. Giữ master `enable_c_block=True` cho bốn hàng chính. Master OFF chỉ dùng kiểm tương đương both OFF, không cần thêm làm hàng E3 thứ năm.

## Dữ liệu và thông số đề nghị giữ chung

`evaluation_images.csv` là **đúng 27 ảnh Evaluation đã dùng E1**, gồm 9 ảnh mỗi tầng, 20 ảnh dương/7 ảnh âm đối với D00/D10/D20, 42 GT. File ghi ID, tầng, đường dẫn tương đối, kích thước, số GT theo lớp và SHA256 ảnh/XML. Đây là đề nghị dùng cùng danh sách cho E3 để so sánh có kiểm soát; Đạt xác nhận thiết kế E3 của mình trước khi chạy. Tập này đã được mở E1 ngày 09/11/2026; không gọi là tập chưa từng xem khi báo cáo E3.

| Hạng mục | Giữ cố định cho cả bốn chế độ |
|---|---|
| Backbone và weights | Cùng YOLOv8-s + head ba lớp, cùng checkpoint P trên |
| Tiền xử lý P | LAB/L, clip=2.0, grid=8×8 khi CLAHE bật |
| CA | reduction=8, vị trí P3; OFF là identity |
| Resize | LetterBox 640, ánh xạ box về kích thước gốc |
| Suy luận | CPU 4 threads, score floor=0.001, NMS IoU=0.5, max 100/ảnh |
| P/R/F1 | Confidence=0.30 cho mọi mode/tầng; matching cùng lớp, IoU≥0.5 |
| AP | pycocotools 2.0.11 COCO bbox, AP50 chính, AP50–95 phụ; dùng score sau floor |
| Nhãn | XML VOC 1-based inclusive → `(xmin-1,ymin-1,xmax,ymax)`; giữ ảnh âm |

Tính lại AP theo từng tập ảnh/tầng và ALL; không trung bình AP từng ảnh/ba tầng. Lớp không GT là N/A (D20 tầng thấp không có GT). Ba tầng do nhóm gán thủ công, chưa có ngưỡng định lượng. Không chọn cutoff riêng cho từng mode hoặc tầng trên Evaluation.

Đây là **ablation lúc suy luận trên cùng checkpoint đã train full ON**. Việc tắt khối có thể gây lệch phân bố; bảng này chưa đo hiệu ứng huấn luyện lại khi bỏ CLAHE/CA. `both_off` vẫn dùng weights P đã học, không phải một YOLOv8-s raw được train độc lập. Không dùng A=YOLOv8-n thay cho `both_off`.

## Minh chứng và đầu ra E3

`integration_verification.json` là bản kiểm kỹ thuật 18 predict, không chứa điểm E3. Script/log/dự đoán kiểm tích hợp ở `results/tv2_e3_integration_20261109/`. Checkpoint và ảnh không nằm trong gói này; nhận weights từ Khôi và kiểm đúng SHA256.

Đạt xuất ít nhất bảng 4 mode × (ALL + 3 tầng), ghi số ảnh/GT, TP/FP/FN, P/R/F1, AP50/AP50–95, hash checkpoint/config/source, danh sách ảnh và cờ hiệu lực. Lưu predictions trước khi tính metric, kiểm hash nguồn/weights trước và sau. Kết quả full trên cùng danh sách/cấu hình cần đối chiếu E1 P: AP50=0.03265593967475221, AP50–95=0.016115874497074526, TP=2/FP=4/FN=40. Nếu lệch, tìm nguyên nhân kỹ thuật trước khi so ablation; không chỉnh tham số để khớp bằng tay.

TV2 chưa chạy E3 hoặc huấn luyện biến thể. Phần E3 và diễn giải đóng góp riêng của từng khối vẫn do Đạt thực hiện.
