> Bản xem trên GitHub: chỉ Development. Số liệu giữ nguyên từ clean_20261104; các link ảnh/XML đã chuyển sang mẫu kèm repo. Lệnh tái tạo cuối bài cần gói artifact đầy đủ được bàn giao riêng; xem ../../docs/GITHUB_HANDOFF.md.

# Kết quả baseline detector — Development, chưa phải E1 chính thức

Đây là số liệu thực từ A/B/C đã huấn luyện trên 45 ảnh và chọn checkpoint trên 18 ảnh validation nội bộ của Development. Cùng 18 ảnh còn được dùng chọn confidence P/R/F1, nên đây là kết quả phục vụ phát triển, không phải ước lượng kiểm thử độc lập. Không chạy Evaluation hoặc P trong bộ báo cáo này.

## Protocol và nguồn

A: YOLOv8-n ảnh gốc; B: YOLOv8-n với CLAHE LAB/L (clip=2, ô 8×8) ở cả train và inference; C: Faster R-CNN ResNet-50-FPN ảnh gốc. Ba lớp D00/D10/D20; cùng COCO bbox evaluator, IoU 0,50:0,95 bước 0,05, 101 mức recall; lớp không GT được ghi N/A. AP dùng mọi dự đoán đã xuất (score floor 0,001); P/R/F1 dùng IoU≥0,5 và confidence được ghi ở bảng. Các lần fixed/calibrated giữ nguyên hash checkpoint, hash dự đoán và AP; chỉ ngưỡng tính P/R/F1 thay đổi.

| Mô hình | Epoch tốt nhất/ngân sách | AP50 | AP50–95 | Confidence | TP/FP/FN | P | R | F1 | F1 conf=0,25 | FP ảnh âm |
|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|
| A | 12/20 | 0.253881 | 0.085471 | 0.15 | 3/1/13 | 0.750000 | 0.187500 | 0.300000 | 0.210526 | 0 |
| B | 5/20 | 0.096671 | 0.019011 | 0.05 | 5/70/11 | 0.066667 | 0.312500 | 0.109890 | 0.066667 | 27 |
| C | 3/8 | 0.168588 | 0.106915 | 0.10 | 4/22/12 | 0.153846 | 0.250000 | 0.190476 | 0.000000 | 8 |

Mẫu số validation: 18 ảnh, 10 ảnh có nhãn mục tiêu, 8 ảnh âm, 16 box; mỗi tầng 6 ảnh. Không lấy trung bình AP từng ảnh/tầng làm AP tổng. Các kết quả 63 ảnh nằm trong thư mục all_development bao gồm 45 ảnh train; không dùng làm độ tổng quát hóa.

![AP50 theo tầng](validation_ap50.png)

![Đường chọn checkpoint](training_curves.png)

## Theo tầng và lớp

| Tầng | N | GT | D00/D10/D20 | AP50 A | AP50 B | AP50 C |
|---|---:|---:|---|---:|---:|---:|
| Tuong_phan_thap | 6 | 3 | 0/3/0 | 0.112211 | 0.016832 | 0.000000 |
| Tuong_phan_trung_binh | 6 | 9 | 5/2/2 | 0.461877 | 0.205431 | 0.234323 |
| Tuong_phan_cao | 6 | 4 | 1/0/3 | 0.084541 | 0.058797 | 0.332927 |
| ALL | 18 | 16 | 6/5/5 | 0.253881 | 0.096671 | 0.168588 |

Tầng thấp chỉ có D10 trong validation, tầng cao không có D10; vì thế AP từng tầng có thành phần lớp khác nhau. Không diễn giải khác biệt AP là riêng tác động của tương phản. Xem validation_by_class.csv: ô trống nghĩa là N/A do không có GT, không phải AP=0.

## Ba ca thất bại A trên validation nội bộ

Chọn một ca mỗi tầng để chẩn đoán, không phải ca E1 Evaluation. GT được đọc từ XML gốc bằng loader Development. case_diagnostics.csv ghi best IoU đúng lớp trên mọi score, sau confidence, cùng trạng thái ghép ở 0,25 và ngưỡng A đã chọn.

### Japan_000070 — Tuong_phan_thap

GT=2, TP/FP/FN=0/0/2. Hai D10 mảnh gần vạch sơn; cả hai bị bỏ sót ở ngưỡng A đã chọn. Cần phân biệt score thấp, hình học box và kết cấu/vạch sơn với C.

[Ảnh gốc](<cases/Japan_000070_original.png>), [box nhãn và dự đoán](<cases/Japan_000070_overlay.png>), [XML gốc](<cases/Japan_000070.xml>).

- GT 0 (D10): best IoU đúng lớp mọi score=0.648758 (score=0.002748); sau confidence=0.000000; ghép ở 0,25/0.15=False/False.
- GT 1 (D10): best IoU đúng lớp mọi score=0.036332 (score=0.002433); sau confidence=0.000000; ghép ở 0,25/0.15=False/False.

### Japan_000091 — Tuong_phan_trung_binh

GT=1, TP/FP/FN=0/0/1. Một D00 ngắn/nhỏ theo góc nhìn, bị bỏ sót. Kích thước và khoảng cách là yếu tố nhiễu cần nêu, không quy mọi lỗi cho tương phản.

[Ảnh gốc](<cases/Japan_000091_original.png>), [box nhãn và dự đoán](<cases/Japan_000091_overlay.png>), [XML gốc](<cases/Japan_000091.xml>).

- GT 0 (D00): best IoU đúng lớp mọi score=0.677122 (score=0.013368); sau confidence=0.000000; ghép ở 0,25/0.15=False/False.

### Japan_001180 — Tuong_phan_cao

GT=1, TP/FP/FN=0/1/1. GT D20 rộng nhưng dự đoán hiển thị là D00 nhỏ hơn. Có vấn đề lớp/định vị; không giả định sửa nhãn lớp là đủ ghép đúng khi IoU vẫn thấp.

[Ảnh gốc](<cases/Japan_001180_original.png>), [box nhãn và dự đoán](<cases/Japan_001180_overlay.png>), [XML gốc](<cases/Japan_001180.xml>).

- GT 0 (D20): best IoU đúng lớp mọi score=0.875084 (score=0.097759); sau confidence=0.000000; ghép ở 0,25/0.15=False/False.

## Nhận xét và giới hạn

A là mốc E1 chính được dùng để phát triển pipeline. A có AP50 cao nhất trong ba cấu hình đã đo, nhưng C có AP50–95 cao hơn A; không gọi A thắng mọi tiêu chí. B thấp hơn A ở cấu hình CLAHE đã thử; đây không chứng minh CLAHE nói chung vô ích. Chưa khảo sát đầy đủ tham số CLAHE và chưa triển khai P/Coordinate Attention.

A/B cùng 20 epoch, cùng khởi tạo và ngân sách tương ứng; C chạy 8 epoch, kiến trúc/optimizer khác và backbone được đóng băng. Đây là so sánh các cấu hình khả thi trên CPU, không phải thí nghiệm công bằng để kết luận kiến trúc nào tối ưu. Checkpoint và confidence đều chọn trên validation nhỏ; chỉ một seed, mất cân bằng lớp và ảnh âm, góc nhìn/nền/vạch sơn còn nhiễu. Các ảnh lỗi và bảng cho biết pipeline chưa giải quyết được mọi trường hợp, chưa chứng minh nhân quả riêng của C.

Các phần còn thiếu để nghiệm thu TV2: tích hợp P do Khôi bàn giao, thống nhất protocol cuối với Tiến/Đạt, quyền chạy Evaluation của An, E1 chính thức và diễn tập. Không coi báo cáo này là E1 hoặc toàn bộ TV2 đã hoàn thành.

## Tái lập báo cáo

```powershell
& '.\.venv\Scripts\python.exe' -B TV2\build_detector_report.py --output results\detector_summary\report_recheck_01
```

Lệnh chỉ đọc artifact Development đã lưu, kiểm tra hash/chọn checkpoint và tạo CSV/PNG/Markdown trong output mới; không nạp model, train hoặc đọc Evaluation. Để tái lập dự đoán/huấn luyện, dùng lệnh detector đã ghi trong tài liệu TV2 và các run_config/training_config tương ứng.
