# NHÁP TV2 — baseline detector và khảo sát Development

An cần hiểu và sửa trước khi ghép báo cáo. Các số đã có chỉ thuộc **Development**, không phải E1 trên Evaluation. Không nộp bản nháp này như E1 hoàn chỉnh.

## Tác vụ và các tuyến

Phát hiện box ba lớp D00/D10/D20 trên ảnh mặt đường nhựa ban ngày, toàn ảnh. Nhóm chốt A=YOLOv8-n raw; B=YOLOv8-n+CLAHE; C=Faster R-CNN ResNet50; P=YOLOv8-s+CLAHE+Coordinate Attention. TV2 đã cài/chạy A/B/C. P thuộc Khôi, chưa bàn giao; không có số P hoặc Evaluation trong lượt này. Otsu giữ làm khảo sát phụ, không đổi tên thành A/B/C hay so trực tiếp F1 hợp lớp cũ với mAP theo lớp mới.

Theo đề 41 trang 7–8, baseline vừa giúp chẩn đoán tương phản thấp C vừa là mốc so sánh P. Baseline sai chưa tự chứng minh nguyên nhân là C.

## Dữ liệu và chọn checkpoint

Giữ nguyên split 63 Development/27 Evaluation của Đạt. Chỉ đọc Development và tạo bản dẫn xuất raw/CLAHE, không sửa ảnh, XML hoặc tầng. Seed42 chia nội bộ 45 train/18 validation, mỗi tầng 15/6. Train có 60 GT; validation có 16 GT (D00=6, D10=5, D20=5), 10 ảnh dương và 8 ảnh âm. ID/hash ở `derived/detection/development_v1/manifest.json`, `split.json`.

Validation không dùng backprop nhưng dùng chọn checkpoint/confidence; điểm này là **kết quả phát triển có chọn tham số**, không phải đánh giá độc lập. Báo riêng `inner_train`, `inner_validation`, `all_development`; mục cuối chứa 45 ảnh đã train, không gọi là kết quả tổng quát hóa.

Khởi tạo từ COCO chính thức; không dùng weights RDD không rõ lịch sử. Nguồn/hash ở `weights/pretrained/sources.json`. Chạy CPU bốn threads, torch2.15.0+cpu, torchvision0.29.2+cpu, Ultralytics8.4.201, pycocotools2.0.11. Đây là fine-tune đóng băng backbone, chưa khảo sát hội tụ dài hạn hoặc nhiều seed.

## Pipeline và cấu hình

- **A:** YOLOv8-n ba lớp; ảnh gốc; 20 epoch, input640, batch4, AdamW lr0=0.001, freeze10; tắt augmentation màu/hình học trong lượt đối chứng.
- **B:** cùng khởi tạo, seed và ngân sách với A; CLAHE trên L của LAB, clip2.0, grid8×8 ở cả train và inference. Ảnh train dẫn xuất đã CLAHE; inference từ ảnh gốc chỉ áp một lần. Không đổi tham số theo tầng.
- **C:** `fasterrcnn_resnet50_fpn`, nạp COCO rồi thay head4 gồm background, đóng băng backbone, train RPN/ROI heads8 epoch, batch2, SGD lr0.005, min_size640/max_size1024. Nhãn model1/2/3 đổi về class chuẩn0/1/2.

A/B được so theo hai pipeline raw/CLAHE với cùng ngân sách. C khác kiến trúc, optimizer và ngân sách, nên chưa tách riêng ảnh hưởng kiến trúc hoặc chứng minh mô hình tối ưu khi hội tụ.

Chọn checkpoint bằng COCO AP50 chung trên 18 ảnh validation mỗi epoch, hòa điểm lấy epoch sớm nhất; native YOLO `best.pt` không thay quy tắc này. Checkpoint được chọn: A epoch12, B epoch5, C epoch3. Weights/metadata ở `results/detector_training/{A,B,C}_run01/`.

## Protocol đo

Output: box float XYXY half-open ở kích thước ảnh gốc, class và confidence; D00=0, D10=1, D20=2. Giữ giả định XML VOC1-based inclusive→half-open của loader; Đạt/Tiến cần xác nhận quy ước bản dữ liệu khi nghiệm thu chung.

Một backend pycocotools COCO bbox cho A/B/C: AP50, AP50–95, 101 điểm recall, giữ ảnh âm, lớp không GT trả N/A. AP tính lại theo tập ảnh/tầng, không trung bình AP từng ảnh hoặc ba mAP tầng. Score floor0.001, NMS IoU0.5, tối đa100 dự đoán/ảnh. AP dùng mọi score đã xuất, không cắt theo cutoff P/R/F1.

P/R/F1 ghép cùng lớp theo confidence giảm dần, một-một, IoU≥0.5. Giữ lượt confidence0.25 làm đối chứng. Sau khảo sát 12 ngưỡng trên cùng validation, khóa cutoff riêng theo model, chung mọi tầng: A0.15, B0.05, C0.10; chọn micro-F1 lớn nhất, hòa điểm chọn cutoff cao hơn. Lưới/ID ở `results/detector_calibration/run01/`; bước chọn này cũng làm F1 validation lạc quan, phải công bố. Không dùng Evaluation.

## Kết quả validation nội bộ thật

Nguồn: `results/detector_development/{A,B,C}_calibrated01/inner_validation/metrics.json`. Mỗi tuyến 18 ảnh/16 GT; thang điểm [0,1].

| Tuyến | Epoch | AP50 | AP50–95 | Cutoff | TP | FP | FN | Precision | Recall | F1 | FP ảnh âm |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A raw | 12 | 0.253881 | 0.085471 | 0.15 | 3 | 1 | 13 | 0.750000 | 0.187500 | 0.300000 | 0 |
| B CLAHE | 5 | 0.096671 | 0.019011 | 0.05 | 5 | 70 | 11 | 0.066667 | 0.312500 | 0.109890 | 27 |
| C Faster R-CNN | 3 | 0.168588 | 0.106915 | 0.10 | 4 | 22 | 12 | 0.153846 | 0.250000 | 0.190476 | 8 |

A cao nhất theo metric chính AP50; C có AP50–95 cao hơn A. B chưa cải thiện so với A ở cấu hình/ngân sách này. Không suy ra CLAHE luôn có hại, P sẽ tốt hơn hay kiến trúc nào tối ưu toàn cục. Bảng theo tầng/class và biểu đồ ở `results/detector_summary/final01/`, tái tạo bằng `TV2/build_detector_report.py`.

Ở cutoff0.25 ban đầu, F1 A=0.210526, B=0.066667, C=0. Với C, AP vẫn >0 vì xét thứ hạng score thấp; điều này không mâu thuẫn với F1=0 tại cutoff cao. Calibration không đổi AP hoặc weights.

## Ba ca lỗi trên validation Development

Chỉ dùng cho B03; không thay ba ca Evaluation bắt buộc của E1. Xem overlay A_calibrated01 và `results/detector_summary/final01/case_diagnostics.csv`.

1. **Japan_000070, thấp:** hai D10 bỏ sót ở cutoff0.15. Một GT có ứng viên đúng lớp IoU≈0.648758 nhưng score≈0.002748; GT còn lại best đúng lớp IoU≈0.036332. Có cả vấn đề confidence và hình học; không thể chỉ quy C.
2. **Japan_000091, trung bình:** một D00 nhỏ/xa, FN=1. Có box đúng lớp IoU≈0.677122 nhưng score≈0.013368 dưới cutoff. Tỷ lệ/phối cảnh và mức tin cậy là nhiễu cần phân biệt với tương phản.
3. **Japan_001180, cao:** D20 rộng, một ứng viên D20 IoU≈0.875084 nhưng score≈0.097759 dưới cutoff. Box D00 nhìn thấy có score≈0.396662, IoU≈0.039135 với GT, nên FP=1/FN=1. Lỗi class/định vị xảy ra ở tầng cao, không chứng minh riêng C thấp.

Không suy luận XML/tầng sai chỉ vì model dự đoán khác. Tiêu chí tương phản cần hồ sơ Đạt/Tiến; loại nứt, số GT, ảnh âm và nền giữa tầng vẫn gây nhiễu. Không biến vùng rectangle XML thành mask-GT nét nứt.

## E1 chính thức và giới hạn

- Quyền chạy, snapshot code/weights/protocol: **[CHỜ E1 CHÍNH THỨC]**.
- Đối chiếu số ảnh/GT/tầng Evaluation và bảng kết quả: **[CHỜ E1 CHÍNH THỨC]**.
- ≥3 ca lỗi Evaluation và lập luận C so với nhiễu: **[CHỜ E1 CHÍNH THỨC]**.
- P và tích hợp sau Khôi bàn giao: **[CHỜ P THẬT]**.

`TV2/run_detectors.py evaluate` hiện chỉ chấm Development, chưa có CLI Evaluation. Giao làm tự chủ hoặc chuyển Antigravity không tự gỡ ràng buộc cấm Evaluation. Chỉ bổ sung/chạy E1 sau quyền rõ ràng của An.

Validation nhỏ và đã dùng chọn tham số; chưa có thí nghiệm độc lập xác định C chi phối. Backbones đóng băng, ngân sách ngắn/khác giữa YOLO và Faster; mới kiểm tra nạp lại/suy luận lặp lại, chưa huấn luyện lại trọn lần hai hoặc cài sạch trên máy khác. Chưa có P, E1 hoặc nghiệm thu nhóm; TV2 chưa hoàn thành toàn bộ.

Nguồn cần đưa vào báo cáo chung: Ultralytics YOLOv8, Torchvision Faster R-CNN ResNet50-FPN, OpenCV CLAHE, COCO evaluation và đề41 trang5,7–11. Không nhận detector đóng gói là đóng góp riêng xử lý C.
