# Khảo sát baseline detector trên Development — chưa phải E1 chính thức

> Cập nhật sau E1 ngày 09/11: đã chấm xong 27 ảnh theo quyền của An, có audit, 3 ca lỗi và Word/slide mới. Xem [trạng thái hiện hành](TV2_E1_RESULTS_2026-11-09.md). Phần Development và các trạng thái chờ E1 bên dưới giữ để giải thích luồng trước lượt chấm; không thay kết quả E1 hiện tại.

Đã huấn luyện và chạy ba baseline theo xác nhận nhóm: **A=YOLOv8-n ảnh gốc**, **B=YOLOv8-n+CLAHE**, **C=Faster R-CNN ResNet-50-FPN**. Các số bên dưới là kết quả thật trên **18 ảnh validation nội bộ**, không phải 27 ảnh Evaluation. A được giữ làm baseline E1 chính; B/C là các mốc bổ sung. Đã nhận và kiểm bundle P trained: hai lượt đủ63ảnh khớp raw predictions; số P ở phần bổ sung dưới đây. An chuyển lại quyết định dùng runner An/checkpoint P và xác nhận tầng/XML trong [biên bản nhóm 09/11](TEAM_CONFIRMATIONS_2026-11-09.md). Evaluation chưa chạy và TV2 chưa nghiệm thu toàn bộ. Lịch sử kiểm chứng ở [biên bản nhận P](P_HANDOFF_RECEIPT_2026-11-08.md) và [chuẩn bị E1](TV2_PRE_E1_2026-11-09.md).

## Dữ liệu, huấn luyện và chọn checkpoint

- Giữ nguyên 63 Development và 27 Evaluation của nhóm. Chỉ bên trong Development tạo manifest 45 ảnh train/18 ảnh validation, seed 42, mỗi tầng validation 6 ảnh; không sửa XML hoặc phân tầng gốc.
- Đạt xác nhận ba tầng được chia thủ công theo độ sáng/màu và độ rõ ranh giới vết nứt: thấp gần màu nền/khó nhận biết, trung bình nhìn thấy nhưng chưa nổi bật, cao nổi bật rõ. Mỗi tầng 30 ảnh trong bộ 90 ảnh; chưa có ngưỡng tương phản định lượng, nên phân tích theo tầng có yếu tố chủ quan. XML dùng VOC 1-based inclusive, đổi một lần bằng `(xmin-1,ymin-1,xmax,ymax)` sang half-open.
- Validation có 16 GT, 10 ảnh dương và 8 ảnh âm. Theo thấp/trung/cao: GT=3/9/4, dương=2/5/3, âm=4/1/3.
- Khởi tạo từ weights COCO rồi fine-tune ba lớp D00/D10/D20. A/B chạy 20 epoch, AdamW lr0=0,001, freeze 10, ảnh 640, batch 4; C chạy 8 epoch, SGD lr=0,005, backbone đóng băng, batch 2, resize min640/max1024. Cùng CPU, 4 thread, không augmentation đã cấu hình.
- B dùng CLAHE LAB, kênh L, clip limit 2, tile grid 8×8 trong cả train và inference. A/B cùng khởi tạo và chính sách huấn luyện tương ứng; không nhận CLAHE baseline là toàn bộ phương pháp P.
- Chọn checkpoint bằng **AP50 của cùng bộ COCO evaluator** trên validation: A epoch12, B epoch5, C epoch3. Chọn sớm nhất khi hòa; không dùng checkpoint native `best.pt` của YOLO thay tiêu chí chung. Nguồn: `results/detector_training/{A,B,C}_run01/training_config.json` và lịch sử validation.

Validation đã được dùng chọn checkpoint và confidence, vì thế điểm này có thiên lệch lựa chọn và chưa phải ước lượng kiểm thử độc lập. Thư mục `all_development` chấm đủ 63 ảnh có cả 45 ảnh train, chỉ phục vụ chẩn đoán; không dùng điểm đó để tuyên bố khả năng tổng quát hóa.

## Protocol và kết quả

Cùng COCO bbox evaluator cho A/B/C: ba lớp, IoU 0,50:0,95 bước 0,05, 101 mức recall; score floor=0,001, NMS IoU=0,5, tối đa100 dự đoán xuất/ảnh. AP dùng toàn bộ score đã xuất; P/R/F1 dùng ghép đúng class, score giảm dần, IoU≥0,5 và confidence cố định cho từng model sau chọn trên validation. Không lấy trung bình AP từng ảnh hay mAP ba tầng làm mAP tổng.

| Mô hình | AP50 | AP50–95 | Confidence chọn | TP | FP | FN | P | R | F1 | F1 conf0,25 | FP ảnh âm |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A — YOLOv8-n raw | 0.253881 | 0.085471 | 0.15 | 3 | 1 | 13 | 0.750000 | 0.187500 | 0.300000 | 0.210526 | 0 |
| B — YOLOv8-n CLAHE | 0.096671 | 0.019011 | 0.05 | 5 | 70 | 11 | 0.066667 | 0.312500 | 0.109890 | 0.066667 | 27 |
| C — Faster R-CNN | 0.168588 | 0.106915 | 0.10 | 4 | 22 | 12 | 0.153846 | 0.250000 | 0.190476 | 0.000000 | 8 |

AP/P/R/F1 đều ở thang [0,1]. Việc chọn lại confidence chỉ đổi P/R/F1; script tổng hợp xác nhận **hash checkpoint, hash predictions và AP không đổi** giữa lượt `*_run01` (confidence0,25) và `*_calibrated01`. Ngưỡng được chọn trên cùng validation nhỏ, không gọi F1 sau chọn ngưỡng là hiệu năng kiểm thử độc lập.

| Tầng validation | N | GT D00/D10/D20 | AP50 A | AP50 B | AP50 C |
|---|---:|---|---:|---:|---:|
| Thấp | 6 | 0/3/0 | 0.112211 | 0.016832 | 0.000000 |
| Trung bình | 6 | 5/2/2 | 0.461877 | 0.205431 | 0.234323 |
| Cao | 6 | 1/0/3 | 0.084541 | 0.058797 | 0.332927 |
| Toàn validation | 18 | 6/5/5 | 0.253881 | 0.096671 | 0.168588 |

Tầng thấp chỉ có D10; tầng cao không có D10. AP lớp không có GT là **N/A**, không tự thay bằng 0. Bảng theo class và mẫu số nằm trong [validation_by_class.csv](../reports/tv2_development/validation_by_class.csv). Thành phần lớp, số ảnh âm, tỷ lệ mục tiêu và cảnh nền khác nhau nên đường AP theo tầng chưa tách riêng tác động tương phản.

![AP50 theo tầng](../reports/tv2_development/validation_ap50.png)

![Đường chọn checkpoint](../reports/tv2_development/training_curves.png)

## Bổ sung P sau nhận bàn giao08/11

P20epoch/epoch20 đã strict-load và chấm bằng cùng backend trên18validation: AP50=.23004002527912368, AP50–95=.07376989978633122. Tại cutoff .30: P=.6, R=.1875, F1=.2857142857142857, TP3/FP2/FN13. TV2 giữ .30 khi áp dụng quyết định dùng runner An ngày 09/11; các file kết quả cũ còn nhãn đề xuất được giữ nguyên tại thời điểm tạo. Tầng thấp TP0/FP0/FN3, AP50=.112211; D00 AP50=0. P chưa vượt A ở metric chính trong lượt này; khác scale n/s và cách train nên không tách riêng hiệu ứng CLAHE/CA.

Checkpoint được train bằng OpenCV CLAHE; inference hiện dùng NumPy CLAHE. Kiểm lại63ảnh tại clip2/grid8 cho pixel khớp tuyệt đối và hai lượt inference khớp. Các bảng/PNG A/B/C phía trên giữ nguyên từ bản baseline; nguồn P đầy đủ ở `results/tv2_p_handoff_20261108/`, xem [biên bản](P_HANDOFF_RECEIPT_2026-11-08.md).

## Ba ca thất bại A trên validation nội bộ

Các GT được đọc từ XML gốc. Phân tích là chẩn đoán Development; không thay ít nhất ba ca Evaluation thật của E1. [case_diagnostics.csv](../reports/tv2_development/case_diagnostics.csv) lưu best IoU đúng lớp trên mọi score, score tương ứng, kết quả sau confidence và trạng thái ghép 0,25/0,15.

**Japan_000070 — tầng thấp, hai D10, TP/FP/FN=0/0/2.** Nét nứt mảnh gần vạch sơn. GT0 có ứng viên đúng lớp IoU=0,648758 nhưng score=0,002748; GT1 best IoU đúng lớp chỉ0,036332. Như vậy một GT có vấn đề confidence, GT còn lại chưa có hình học box đúng lớp tốt; không thể gọi cả hai là đơn thuần “không thấy nét nứt vì tương phản”.

[Ảnh gốc](../reports/tv2_development/cases/Japan_000070_original.png) · [GT/pred](../reports/tv2_development/cases/Japan_000070_overlay.png)

**Japan_000091 — tầng trung bình, một D00, TP/FP/FN=0/0/1.** Nét nứt nhỏ/ngắn theo góc nhìn. Có ứng viên đúng lớp IoU=0,677122 nhưng score=0,013368, dưới cả0,25 và0,15. Việc bị bỏ sót ở operating point này liên quan confidence; kích thước/góc nhìn vẫn là yếu tố nhiễu.

[Ảnh gốc](../reports/tv2_development/cases/Japan_000091_original.png) · [GT/pred](../reports/tv2_development/cases/Japan_000091_overlay.png)

**Japan_001180 — tầng cao, một D20, TP/FP/FN=0/1/1.** GT D20 rộng có ứng viên đúng lớp IoU=0,875084 nhưng score=0,097759, thấp hơn ngưỡng0,15. Dự đoán qua ngưỡng là D00 score=0,396662, box nhỏ với IoU chỉ0,039135 đối với GT. Có cả confidence, class và định vị; sửa tên lớp của box D00 đó cũng chưa làm nó khớp GT.

[Ảnh gốc](../reports/tv2_development/cases/Japan_001180_original.png) · [GT/pred](../reports/tv2_development/cases/Japan_001180_overlay.png)

Không tiếp tục hạ confidence riêng cho ba ca để làm đẹp số. Đây là bằng chứng mô hình không ổn định ở một số mẫu, chưa phải can thiệp kiểm soát chứng minh C là nguyên nhân độc lập.

## Kết luận trong phạm vi đã đo

A cao nhất về AP50 trong ba cấu hình; C cao hơn A về AP50–95, nên không nói A thắng mọi metric. B thấp hơn A với cấu hình CLAHE đã thử, không chứng minh mọi CLAHE đều vô ích. A/B20 epoch còn C8 epoch, optimizer và kiến trúc khác: không kết luận mô hình nào tối ưu toàn cục hoặc thắng trong ngân sách công bằng. Chỉ một seed và18 ảnh tuning làm kết quả nhạy với mẫu/checkpoint/ngưỡng.

Độ tin cậy cao đối với số liệu/prediction đã lưu và truy vết ngưỡng/lớp/tọa độ; chưa đủ bằng chứng quy riêng cho tương phản thấp. P đã có kết quả Development nhưng chưa có E3/E1 độc lập để khẳng định giải pháp đã xử lý C.

## Artifact và tái lập

- [Báo cáo tự sinh](../reports/tv2_development/report.md), [model_summary.csv](../reports/tv2_development/model_summary.csv), [bảng theo tầng](../reports/tv2_development/validation_comparison.csv), manifest nguồn trong `results/detector_summary/final01/manifest.json` (gói artifact đầy đủ, không kèm Git).
- Kết quả nguồn: `results/detector_training/{A,B,C}_run01/`, `results/detector_development/{A,B,C}_run01/` và `{A,B,C}_calibrated01/`.

```powershell
Set-Location 'D:\Projects\XLAVTGMT\Computer_Vision_41'
& '.\.venv\Scripts\python.exe' -B TV2\build_detector_report.py --output results\detector_summary\report_recheck_01
```

Lệnh tổng hợp chỉ đọc artifact/GT Development, xác nhận đủ18/63 bản ghi, split45/18, checkpoint tốt nhất, hash predictions và AP fixed/calibrated; xuất CSV, PNG và Markdown trong output mới. Không nạp model hay chạy inference, không đọc Evaluation. Lệnh chạy lại detector/huấn luyện theo tài liệu và config thực tế của TV2; báo cáo này không tự thay bước chạy mô hình.

Phần còn thiếu để hoàn thành toàn bộ TV2: ghi nghiệm thu B04/M03 riêng, kiểm executor E1 bằng dữ liệu tổng hợp, khóa source/config/weights tương ứng rồi An cho phép mở Evaluation, chạy E1 chính thức và diễn tập. Quyết định dùng runner/checkpoint không tự xác nhận E2/P04 hoàn thành. Không đánh dấu TV2 đã nghiệm thu từ báo cáo Development này.
