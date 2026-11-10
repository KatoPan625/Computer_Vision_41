# Giả thuyết thất bại và hướng phân tích P05

Ngày09/11/2026. Đây là hướng phân tích và tiêu chí từ P01, không phải danh sách lỗi P đã chứng minh bằng matching. Không dựng box, metric hoặc ngưỡng gãy để lấp phần còn thiếu.

| Hướng kiểm tra | Cơ chế có thể xảy ra | Bằng chứng cần có trước kết luận |
|---|---|---|
| FP do texture/bóng/mép vá | CLAHE giãn mức nền; CA có thể chọn cấu trúc kéo dài không phải nứt | Cùng ảnh/cutoff/checkpoint, matching đúng lớp và IoU, đối chiếu FP trong E3; ảnh raw và CLAHE |
| FN do nhập mức sáng | Lượng tử hóa làm nứt/nền có cùng mã; LUT không tách hai pixel cùng mức trong cùng ánh xạ | Lát cắt/mẫu pixel được Huy định nghĩa trước, xác nhận phép stress và mức C; không đo từ bbox như mask |
| FN do resize | Cấu trúc mảnh bị trộn với nền trước khi CA xử lý | Đo bề rộng nứt thật trước/sau resize, so nhóm kiểm soát; không suy từ stride8 hay cạnh hộp |
| Sai lớp/định vị/confidence | Biểu diễn học được hoặc phân bố nhãn chưa phù hợp | Xem scores trước cutoff, IoU đúng lớp, confusion và TP/FP/FN; không quy mọi lỗi cho C |
| Gate không hữu ích | Pooling pha loãng tín hiệu hoặc chú ý nhầm nền | Đối chứng E3 giữ weights và conditions, phân tích tensor; gate trung bình kênh không tự giải thích nhân quả |

H1–H4 và điều kiện bác bỏ giữ trong `docs/proposed_method/P01_theory.md:225` trở đi. H3 chưa có alpha gãy được xác nhận. Tiêu chí giảm dưới một nửa AP mốc ở hai mức liên tiếp là đề nghị vận hành trong P01, chưa được phê duyệt/chạy; không gọi nó là điểm gãy vật lý đã dự đoán. H4 có thể chưa kiểm được nếu không có phép đo bề rộng và nhóm so sánh phù hợp.

Sau M04/P04, cập nhật bằng run_id thật và để tác giả xác nhận: split/ID, code/checkpoint/config/hash, ảnh raw/biến đổi, protocol/cutoff/metric/backend, TP/FP/FN theo tầng/lớp và nguyên nhân quan sát được. Nếu giả thuyết không được hỗ trợ hoặc dữ liệu chưa đủ, ghi đúng trạng thái đó, giữ nguyên dự đoán gốc.
