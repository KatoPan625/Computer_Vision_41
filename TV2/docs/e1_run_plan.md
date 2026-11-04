# Kế hoạch E1 detector — CHƯA CHẠY EVALUATION

> Chạy các lệnh thực nghiệm từ **gốc repo** `Computer_Vision_41`. Code/config ở `TV2/`; dữ liệu, weights, results, derived và `.venv` ở gốc repo. Riêng test dùng `Push-Location TV2` như ví dụ bên dưới.

A/B/C đã có checkpoint và kết quả Development. **Evaluation vẫn chưa chạy; CLI hiện tại chỉ hỗ trợ Development.** Kế hoạch/lệnh Otsu trước đây không còn áp dụng cho phương án detector/mAP mới và được thay bằng tài liệu này.

Cập nhật04/11: Khôi chưa bàn giao P. Phần tiếp nhận cache và snapshot đã được triển khai, xem [TV2_DELIVERY](TV2_DELIVERY.md) và [hợp đồng P](p_handoff_contract.md). Chúng không thay nghiệm thu P/runner hay cấp quyền Evaluation. Theo Sheet, B05 còn phụ thuộc B04/P04, nên không chạy sớm chỉ để điền ô còn thiếu.

## Kiểm tra trước khi xin quyền chạy

- [ ] Nhóm xác nhận ba lớp D00/D10/D20, tọa độ XML/box, hồ sơ phân tầng và ảnh âm; Đạt xác nhận nguồn dữ liệu và sự tách biệt với dữ liệu train của checkpoint.
- [ ] Freeze code, `TV2/requirements-detectors.txt`, config A/B/C, hash weights và manifest Development; lưu ngày/người xác nhận.
- [ ] Dùng đúng checkpoint chọn trên inner-validation: A epoch 12 `best_common_map50.pt`, B epoch 5 `best_common_map50.pt`, C epoch 3 `best.pt`. Không thay bằng epoch cuối hoặc native best YOLO.
- [ ] Giữ score floor .001, NMS .5, cap 100, backend COCO bbox; cutoff P/R/F1 A=.15/B=.05/C=.10 đã chọn trên validation. Không chọn lại bằng đường cong Evaluation.
- [ ] Tiến xác nhận evaluator/runner chung; Khôi bàn giao P và cấu hình khi cần so sánh P. P hiện còn thiếu, nên B04 chưa tích hợp thật.
- [ ] An cho chạy Evaluation rõ ràng, đồng thời cho phép mở phạm vi ràng buộc “TUYỆT ĐỐI KHÔNG chạy trên tập Evaluation”. Đồng ý kế hoạch hoặc chọn model không tự cấp quyền này.

## Lệnh đang chạy được: Development

```powershell
Set-Location 'D:\Projects\XLAVTGMT\Computer_Vision_41'
Push-Location TV2
& '..\.venv\Scripts\python.exe' -B -m unittest discover -s tests -v
Pop-Location
& '.\.venv\Scripts\python.exe' -B TV2\run_detectors.py --config TV2\configs\detector_A.json evaluate --model A --checkpoint results\detector_training\A_run01\best_common_map50.pt --output results\detector_development\A_before_e1_recheck01
```

Các lệnh B/C tương ứng ở [detector_handoff.md](detector_handoff.md). Output phải mới. Lệnh `evaluate` ở trên chỉ chấm 63 ảnh Development rồi tách inner-train/inner-validation; **không phải lệnh Evaluation**. Không thêm `--split Evaluation`: parser hiện không hỗ trợ và sẽ từ chối.

## Sau khi được An cho chạy

1. Bổ sung đường thực thi Evaluation tường minh cùng Tiến, kiểm tra bảo vệ input/output và khóa snapshot; khi đó mới ghi lệnh chính xác đã kiểm tra vào kế hoạch. Hiện chưa có executor/lệnh Evaluation hoạt động, không dùng Python gọi loader thủ công để lách ràng buộc.
2. Đối chiếu số ảnh với 27 ảnh trong hồ sơ Đạt và các tầng đã khóa; không sửa XML/split/tầng hoặc bỏ ảnh khó/ảnh âm để nâng điểm.
3. Chạy đúng các tuyến đã chốt với cùng backend/class/protocol; lưu dự đoán, config/hash, mAP50, mAP50–95, P/R/F1, số ảnh/GT/âm, AP theo lớp và FP ảnh âm theo tầng/tổng.
4. Chọn ít nhất ba ca thất bại Evaluation thật cho E1, ưu tiên phủ các tầng nếu có; không bắt buộc ba ca mỗi tầng và không thay bằng ca Development/Otsu.
5. Mỗi ca có ảnh gốc, GT/pred class/score, ảnh tiền xử lý cần thiết, lỗi TP/FP/FN và lập luận C so với nền, loại nứt, ánh sáng, kích thước/phối cảnh. Nếu chưa tách được C, viết rõ.
6. Giữ nguyên cấu hình sau khi thấy điểm. Nếu phát hiện lỗi triển khai, giữ lần chạy cũ, báo sự cố và thống nhất xử lý trước; không thử nhiều phiên bản rồi lấy điểm đẹp.

Kết quả mong đợi: bảng từng tầng/tổng và lớp, metadata tái lập và ≥3 ca lỗi phân tích được; sau đó điền các chỗ `[CHỜ E1 CHÍNH THỨC]` trong bản nháp. Nếu baseline gần hoàn hảo, phải xem lại tuyên bố thách thức cùng nhóm, không tạo ca lỗi giả.

18 ảnh inner-validation đã dùng chọn cả checkpoint và confidence; đó là kết quả tuning, không thay đánh giá E1 độc lập. Chưa chạy hoặc kiểm chứng số liệu Evaluation, chưa có P, chưa thử cài sạch trên máy khác.
