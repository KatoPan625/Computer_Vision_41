# Xác nhận nhóm cho TV2 — 09/11/2026

Nguồn: An chuyển lại quyết định của nhóm trong cuộc trò chuyện ngày 09/11/2026. TV2 chưa liên hệ độc lập với Tiến, Khôi hoặc Đạt; bản ghi này phân biệt nội dung được chuyển lại với cách áp dụng vào cấu hình hiện có.

## Runner và metric

An chuyển lại: **“phần của Tiến thì chốt theo runner của An”**. TV2 áp dụng quyết định này bằng cách giữ runner và cấu hình An đã kiểm trên Development:

| Hạng mục | Cấu hình áp dụng |
|---|---|
| Đầu ra | Bounding box ba lớp D00/D10/D20, toàn ảnh, giữ ảnh âm |
| Metric chính | COCO bbox mAP@0.5, pycocotools 2.0.11 |
| Metric phụ | mAP@0.5:0.95, Precision/Recall/F1; matching cùng lớp, IoU ≥ 0.5 |
| Suy luận | Score floor 0.001, NMS IoU 0.5, tối đa 100 dự đoán/ảnh |
| Confidence P/R/F1 | A=0.15, B=0.05, C=0.10, P=0.30; mỗi tuyến một ngưỡng cho mọi tầng |

Việc dùng P=0.30 là cách triển khai quyết định dùng cấu hình runner hiện tại của An; An không chuyển lại một câu xác nhận riêng của Tiến về con số này. Ngưỡng được chọn trên inner-validation trước Evaluation. Giữ pycocotools bắt buộc; không chuyển sang fallback TV4 đã ghi sai lệch trong [review TV4](TV4_REVIEW_2026-11-09.md).

Quyết định dùng runner không tự xác nhận nghiệm thu toàn bộ B04/M03 hoặc hoàn thành E2/P04. `run_detectors.py` vẫn là CLI Development; [executor E1 riêng](E1_EXECUTOR_2026-11-09.md) đã được kiểm bằng dữ liệu tổng hợp, chưa mở dữ liệu thật.

## Checkpoint P

An chuyển lại: **“Khôi xác nhận checkpoint P”**. TV2 ghi nhận cho checkpoint đã nhận và kiểm trong [biên bản P ngày 08/11](P_HANDOFF_RECEIPT_2026-11-08.md):

- `best.pt`, epoch 20, thuộc gói `TV3_to_TV2_20261108`.
- SHA256: `972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e`.
- Đường dẫn từ repo root: `results/tv2_p_handoff_20261108/bundle/TV3_to_TV2_20261108/TV3/results/p02_finetune/20261107T184550+0700/training/best.pt`.

Đây là checkpoint dùng cho bước chuẩn bị E1 hiện tại. Xác nhận này không có nội dung cho biết E2/P04 đã hoàn thành hoặc không còn biến thể P khác; nếu checkpoint/config thay đổi thì phải tạo mốc khóa mới trước khi mở Evaluation. Giữ bundle, source train lịch sử và kết quả Development nguyên byte.

## Tiêu chí tương phản do Đạt cung cấp

Nhóm phân loại thủ công dựa trên quan sát sự khác biệt độ sáng và màu sắc giữa vết nứt với mặt đường xung quanh:

- **Thấp:** vết nứt gần giống màu nền, ranh giới khó nhận biết.
- **Trung bình:** vết nứt nhìn thấy nhưng chưa nổi bật.
- **Cao:** vết nứt nổi bật rõ so với nền.

Theo hồ sơ Đạt cung cấp, mỗi nhóm có 30 ảnh, tổng cộng 90 ảnh. Chưa có chỉ số hoặc ngưỡng tương phản định lượng. Đây là nhãn tầng định tính theo quan sát, không phải ba khoảng đo khách quan; báo cáo cần nêu giới hạn này và tránh quy mọi chênh lệch metric cho riêng tương phản. Giữ nguyên tầng và split 63/27 hiện có, không chia lại sau khi nhìn điểm mô hình. Số liệu Evaluation chưa được TV2 mở kiểm lại.

## Quy ước XML do Đạt xác nhận

XML PASCAL VOC dùng tọa độ pixel tuyệt đối `(xmin, ymin, xmax, ymax)`, gốc ở góc trên bên trái, **1-based inclusive**. Chuyển một lần khi đọc sang **0-based half-open**:

```text
(x1, y1, x2, y2) = (xmin - 1, ymin - 1, xmax, ymax)
```

Đây là quy ước đang có trong loader TV2 và được giữ thống nhất giữa các tuyến/evaluator. Không sửa XML gốc, không trừ thêm ở `xmax/ymax`, không đổi nhãn/tầng để cải thiện kết quả.

## Trạng thái còn lại

Runner/config hiện có, checkpoint P, tiêu chí tầng và quy ước XML đã có quyết định hoặc nội dung xác nhận như trên. Thông tin nguồn/giấy phép, tiêu chí ảnh âm và tách biệt dữ liệu train không nằm trong phản hồi này; bản ghi không suy diễn chúng đã được xác nhận.

Evaluation thật vẫn đóng. Cần kiểm executor bằng dữ liệu tổng hợp, khóa source/config/weights tương ứng rồi có chỉ thị rõ ràng của An trước khi mở/chấm Evaluation. Các inventory và receipt trước phản hồi này là bản lưu lịch sử; không sửa hash/metadata của chúng để giả thành xác nhận mới. Inner-validation vẫn chỉ là kết quả phát triển, chưa phải E1.

## Quyền mở Evaluation bổ sung

Sau các bước xác nhận trên, An trả lời **“cho phép mở”** cho yêu cầu rõ ràng chạy E1 A/B/C/P trên 27 ảnh với cutoff .15/.05/.10/.30. Đã tạo protocol được cho chạy và chấm xong; [kết quả E1](TV2_E1_RESULTS_2026-11-09.md) ghi minh chứng. Các đoạn giữ Evaluation đóng phía trên mô tả thời điểm trước khi nhận quyền, không phải trạng thái hiện hành.
