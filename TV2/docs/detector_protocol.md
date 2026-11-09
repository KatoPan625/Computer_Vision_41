# Protocol detector TV2 cho Development và E1

Protocol gốc 03/11, cập nhật trạng thái 09/11/2026. A/B/C và bundle P trained của Khôi đã được kiểm trên Development; P suy luận hai lượt đủ 63 ảnh khớp chính xác. Source nhóm từ main `aac0eb9`, adapter TV2 mới còn local/chưa commit/push. An chuyển lại quyết định dùng runner An, checkpoint P và xác nhận tầng/XML của Đạt; cách áp dụng confidence P=0.30 ghi trong [biên bản nhóm](TEAM_CONFIRMATIONS_2026-11-09.md). E1 đã chạy sau quyền rõ ràng của An; xem [kết quả và audit](TV2_E1_RESULTS_2026-11-09.md). Xem [biên bản nhận P](P_HANDOFF_RECEIPT_2026-11-08.md) và [chuẩn bị E1](TV2_PRE_E1_2026-11-09.md).

## Dữ liệu và tác vụ

- Phát hiện ba lớp D00/D10/D20 riêng biệt bằng bounding box; suy luận trên toàn ảnh, không crop theo GT.
- Giữ nguyên split gốc Development/Evaluation 63/27, XML và tầng. Development có 63 ảnh; manifest dẫn xuất chia 45 train/18 validation, mỗi tầng 15/6, seed 42.
- Chọn split theo nhãn và tầng, có lớp ở hai phần khi khả thi và có ảnh âm trong validation mỗi tầng có ảnh âm; không chọn theo điểm detector. Validation thực tế có 10 ảnh dương, 8 ảnh âm, 16 GT.
- Nguồn duy nhất được mở bởi `TV2/run_detectors.py` là Development. Dữ liệu dẫn xuất ở `derived/detection/development_v1/`; `manifest.json` và `split.json` lưu ID/hash. Bộ chạy kiểm tra lại split, nhãn, YAML, pixel raw/CLAHE và nguồn.
- Đạt đã xác nhận XML PASCAL VOC dùng pixel tuyệt đối, gốc trên trái, 1-based inclusive. Loader đổi một lần sang 0-based half-open: `(x1,y1,x2,y2)=(xmin-1,ymin-1,xmax,ymax)`; giữ chung giữa các tuyến/evaluator và giữ nguyên XML gốc.
- Theo Đạt, ba tầng được phân loại thủ công bằng độ khác biệt sáng/màu và độ rõ của vết nứt so với nền: thấp gần màu nền/khó thấy ranh giới, trung bình thấy nhưng chưa nổi bật, cao nổi bật rõ. Mỗi tầng 30 ảnh trong bộ 90 ảnh; chưa có ngưỡng tương phản định lượng. Báo cáo theo tầng là phân tích định tính; không diễn giải tầng như khoảng đo khách quan.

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
| P | YOLOv8-s + CLAHE + Coordinate Attention | Đã nhận/kiểm bundle epoch 20 sau 20 epoch, cùng 45/18; Khôi xác nhận checkpoint đã nhận, áp dụng cutoff 0.30 theo runner An |

B dùng CLAHE ở cả train và inference: LAB, kênh L, clip 2.0, grid 8×8; áp đúng một lần trước tiền xử lý model. Không tăng cường ảnh ngẫu nhiên trong A/B; mọi tầng cùng tham số. C không có augmentation. Ngân sách C khác A/B nên kết quả không tách riêng tác động của kiến trúc.

P nhận raw BGR và tự áp CLAHE LAB/L clip2/grid8 đúng một lần trước LetterBox. Checkpoint07/11 được train với OpenCV CLAHE; source hiện tại dùng NumPy CLAHE, đã đối chiếu pixel63ảnh default bằng nhau. Giữ archive source train riêng. Native metadata `split_ids`/`evaluation_content_read:false` và alias cũ `inner_split`/`evaluation_used:false` đều được nhận; mọi trường hiện diện phải nhất quán, boolean false đúng kiểu. Fingerprint inference gồm detector/preprocessing/attention/clahe, không thay bằng chứng source lúc train.

Khởi tạo từ COCO chính thức, không dùng weights đã fine-tune RDD không rõ lịch sử; nguồn/SHA256 A/B/C ở `weights/pretrained/sources.json`, P ở provenance gói Khôi và [biên bản nhận P](P_HANDOFF_RECEIPT_2026-11-08.md). Chỉ 45 ảnh inner-train được fine-tune. Model chọn bằng **COCO AP50 chung cao nhất trên 18 ảnh inner-validation**, hòa điểm chọn epoch sớm nhất; native `best.pt` của Ultralytics không phải checkpoint được bàn giao. Chi tiết đầy đủ ở `training_config.json` từng tuyến.

## Metric và confidence

- Backend chung: pycocotools 2.0.11, COCO bbox, 101 điểm recall, IoU 0.50:0.05:0.95. Chính: mAP@0.5; phụ: mAP@0.5:0.95.
- AP dùng toàn bộ dự đoán sau score floor 0.001, NMS IoU 0.5 và tối đa 100 dự đoán toàn ảnh từ adapter. COCO áp cap 100 mỗi ảnh/category; cap toàn ảnh của adapter đã chặt hơn.
- Tính AP trên tập ảnh/tầng gộp lại, không trung bình AP từng ảnh; overall tính lại toàn tập, không trung bình ba mAP tầng. Lớp không có GT trả `None`/N/A và không đóng góp vào mean AP.
- P/R/F1 phụ: matching cùng lớp, confidence giảm dần, một-một, IoU≥0.5; ảnh âm được giữ và dự đoán trùng là FP.
- Lượt gốc `*_run01` dùng confidence 0.25 chung. Sau đó calibration trên đúng 18 ảnh validation, chọn micro-F1 lớn nhất, hòa điểm lấy cutoff cao hơn: **A=0.15, B=0.05, C=0.10**. Mỗi model dùng cùng cutoff cho mọi tầng.
- Thử nghiệm cutoff và ID nằm ở `results/detector_calibration/run01/thresholds.csv`, `selection.json`; cấu hình chốt trong `TV2/configs/detector_A.json`, `detector_B.json`, `detector_C.json`. Calibration không đổi weights hoặc AP.

Calibration dùng config gốc khớp metadata của các lượt `A_run01/B_run01/C_run01` (mặc định confidence0.25), rồi khảo sát cutoff trên inner-validation. Từ06/11, luồng này dùng chung kiểm tra cache/model/config/split/checkpoint hash với `score`; cả hai kiểm lại checkpoint, predictions và provenance trước khi ghi kết quả hoàn tất. Checkpoint thay trong lúc inference/export cũng bị từ chối. CLI chặn đường dẫn Evaluation trước khi nạp input. Giữ metadata/cache cũ hợp lệ không có prediction hash tường minh cho A/B/C; hash được tính lúc đọc. P vẫn cần hash dự đoán tường minh theo hợp đồng.

P đã thử cùng 12 ngưỡng và quy tắc trên 18 ảnh validation, chọn 0.30: TP=3/FP=2/FN=13, F1=0.285714, AP50=0.230040/AP50–95=0.073770. Sau phản hồi ngày 09/11, TV2 giữ ngưỡng này khi áp dụng quyết định dùng cấu hình runner An; file config/cache cũ vẫn giữ nhãn đề xuất tại thời điểm tạo. Tầng thấp P vẫn TP=0/FN=3. Quy tắc chọn không dùng Evaluation hoặc ngưỡng riêng từng tầng.

Validation được dùng cho cả chọn checkpoint và confidence nên các con số đó là **tuning diagnostics**, không phải ước lượng E1 độc lập. `all_development` có 45 ảnh đã dùng train; luôn báo riêng `inner_train` và `inner_validation`.

## Giới hạn và khóa trước E1

A là mốc ảnh gốc chính để chẩn đoán; B/C giữ làm các baseline so sánh nhóm yêu cầu. Kết quả validation hiện A AP50=0.253881, B=0.096671, C=0.168588. B thấp hơn A trong cấu hình/ngân sách này; không suy rộng rằng CLAHE luôn hại hoặc C đã được chứng minh.

CPU bốn threads; yêu cầu cài đặt ở `TV2/requirements-detectors.txt`. Chưa kiểm tra cài sạch trên máy khác. [Executor E1 riêng](E1_EXECUTOR_2026-11-09.md) đã kiểm bằng dữ liệu tổng hợp và chạy E1 với mốc khóa/giấy phép đã lưu. Quyết định hiện tại không tự xác nhận E2/P04 hoàn thành. So A(n) với P(s) không phải ablation sạch; Khôi/Đạt phải giữ YOLOv8-s khi tách CLAHE và attention.
