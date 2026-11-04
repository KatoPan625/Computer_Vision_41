# Protocol detector TV2 — Development, chưa phải E1 chính thức

Ngày 03/11/2026. A/B/C đã huấn luyện và kiểm tra trên Development. Chưa có code/checkpoint P được bàn giao, chưa chạy Evaluation và chưa xác nhận nghiệm thu toàn bộ TV2.

## Dữ liệu và tác vụ

- Phát hiện ba lớp D00/D10/D20 riêng biệt bằng bounding box; suy luận trên toàn ảnh, không crop theo GT.
- Giữ nguyên split gốc Development/Evaluation 63/27, XML và tầng. Development có 63 ảnh; manifest dẫn xuất chia 45 train/18 validation, mỗi tầng 15/6, seed 42.
- Chọn split theo nhãn và tầng, có lớp ở hai phần khi khả thi và có ảnh âm trong validation mỗi tầng có ảnh âm; không chọn theo điểm detector. Validation thực tế có 10 ảnh dương, 8 ảnh âm, 16 GT.
- Nguồn duy nhất được mở bởi `TV2/run_detectors.py` là Development. Dữ liệu dẫn xuất ở `derived/detection/development_v1/`; `manifest.json` và `split.json` lưu ID/hash. Bộ chạy kiểm tra lại split, nhãn, YAML, pixel raw/CLAHE và nguồn.
- Quy ước XML kế thừa loader: VOC 1-based inclusive → box 0-based half-open. Đây là giả định đã công bố, cần Đạt/Tiến xác nhận với quy ước nguồn; không sửa XML để khớp code.

## Giao diện chung

Hàm suy luận nhận ảnh BGR uint8, không nhận XML. Kết quả mỗi ảnh có `image_id`, `boxes` XYXY float trên kích thước gốc, `class_ids` và `scores`; ba danh sách cùng độ dài. Ảnh không dự đoán vẫn có bản ghi rỗng.

| Lớp | Class chuẩn/YOLO | Class trong Torchvision |
|---|---:|---:|
| D00 | 0 | 1 |
| D10 | 1 | 2 |
| D20 | 2 | 3 |

Torchvision dành 0 cho background; head C có 4 đầu ra gồm background. Adapter xuất lại 0/1/2. Box sai biên, class không hợp lệ, score không hữu hạn, ID thiếu/trùng hoặc độ dài không khớp bị từ chối.

## Các tuyến đã thực hiện

| Tuyến | Cấu hình | Huấn luyện và chọn checkpoint |
|---|---|---|
| A | YOLOv8-n, ảnh gốc | 20 epoch, 640, batch 4, AdamW lr 0.001, freeze 10; chọn epoch 12 |
| B | YOLOv8-n + CLAHE | Như A, cùng khởi tạo/seed/split/ngân sách; chọn epoch 5 |
| C | Faster R-CNN ResNet50-FPN | 8 epoch, batch 2, SGD lr 0.005; backbone đóng băng, min/max 640/1024; chọn epoch 3 |
| P | YOLOv8-s + CLAHE + Coordinate Attention | Do Khôi bàn giao; chưa triển khai hoặc suy luận trong lượt này |

B dùng CLAHE ở cả train và inference: LAB, kênh L, clip 2.0, grid 8×8; áp đúng một lần trước tiền xử lý model. Không tăng cường ảnh ngẫu nhiên trong A/B; mọi tầng cùng tham số. C không có augmentation. Ngân sách C khác A/B nên kết quả không tách riêng tác động của kiến trúc.

Khởi tạo từ COCO chính thức, không dùng weights đã fine-tune RDD không rõ lịch sử; nguồn/SHA256 ở `weights/pretrained/sources.json`. Chỉ 45 ảnh inner-train được fine-tune. Model chọn bằng **COCO AP50 chung cao nhất trên 18 ảnh inner-validation**, hòa điểm chọn epoch sớm nhất; native `best.pt` của Ultralytics không phải checkpoint được bàn giao. Chi tiết đầy đủ ở `training_config.json` từng tuyến.

## Metric và confidence

- Backend chung: pycocotools 2.0.11, COCO bbox, 101 điểm recall, IoU 0.50:0.05:0.95. Chính: mAP@0.5; phụ: mAP@0.5:0.95.
- AP dùng toàn bộ dự đoán sau score floor 0.001, NMS IoU 0.5 và tối đa 100 dự đoán toàn ảnh từ adapter. COCO áp cap 100 mỗi ảnh/category; cap toàn ảnh của adapter đã chặt hơn.
- Tính AP trên tập ảnh/tầng gộp lại, không trung bình AP từng ảnh; overall tính lại toàn tập, không trung bình ba mAP tầng. Lớp không có GT trả `None`/N/A và không đóng góp vào mean AP.
- P/R/F1 phụ: matching cùng lớp, confidence giảm dần, một-một, IoU≥0.5; ảnh âm được giữ và dự đoán trùng là FP.
- Lượt gốc `*_run01` dùng confidence 0.25 chung. Sau đó calibration trên đúng 18 ảnh validation, chọn micro-F1 lớn nhất, hòa điểm lấy cutoff cao hơn: **A=0.15, B=0.05, C=0.10**. Mỗi model dùng cùng cutoff cho mọi tầng.
- Thử nghiệm cutoff và ID nằm ở `results/detector_calibration/run01/thresholds.csv`, `selection.json`; cấu hình chốt trong `TV2/configs/detector_A.json`, `detector_B.json`, `detector_C.json`. Calibration không đổi weights hoặc AP.

Validation được dùng cho cả chọn checkpoint và confidence nên các con số đó là **tuning diagnostics**, không phải ước lượng E1 độc lập. `all_development` có 45 ảnh đã dùng train; luôn báo riêng `inner_train` và `inner_validation`.

## Giới hạn và khóa trước E1

A là mốc ảnh gốc chính để chẩn đoán; B/C giữ làm các baseline so sánh nhóm yêu cầu. Kết quả validation hiện A AP50=0.253881, B=0.096671, C=0.168588. B thấp hơn A trong cấu hình/ngân sách này; không suy rộng rằng CLAHE luôn hại hoặc C đã được chứng minh.

CPU bốn threads; yêu cầu cài đặt ở `TV2/requirements-detectors.txt`. Chưa kiểm tra cài sạch trên máy khác. Trước E1 cần nhóm xác nhận protocol/nguồn dữ liệu, freeze code/config/hash weights và An cho chạy rõ ràng. So A(n) với P(s) không phải ablation sạch; Khôi/Đạt phải giữ YOLOv8-s khi tách CLAHE và attention.
