# Giả thuyết thất bại và hướng phân tích P05

Cập nhật 14/11/2026. E1/E3 đã có aggregate TP/FP/FN; chưa xác lập nguyên nhân từng lỗi. Các hướng kiểm tra bên dưới giữ từ P01, không phải ca lỗi đã được matching chứng minh hoặc dự đoán mới.

## Bằng chứng hiện có và điều chưa được xác nhận

E3 Evaluation 27 ảnh / 42 GT, cùng checkpoint production và cutoff 0.30, không retraining:

| Chế độ | AP50 | TP / FP / FN tại 0.30 |
|---|---|---|
| full | 0.03265594 | 2 / 4 / 40 |
| clahe_off | 0.06911711 | 0 / 1 / 42 |
| ca_off | 0.00790084 | 3 / 116 / 39 |
| both_off | 0.00869752 | 0 / 191 / 42 |

Nguồn: [e3_run_manifest.json](../../../TV1/results/e3/evaluation/e3_run_manifest.json). CLAHE OFF có AP50 cao hơn Full nhưng P/R/F1 tại 0.30 đều bằng 0. AP dùng thứ hạng scores qua nhiều mức, khác một điểm vận hành. Các tổng này chưa quy FP cho texture hoặc FN cho lượng tử hóa. **Khóa sau E1, không chọn lại theo Evaluation.**

H1 gốc xét inner-validation tầng thấp nên E3 Evaluation overall không thay kiểm định đúng miền. H2 cần train/inference nhất quán; sáu run E2 Development inference-only đã được TV4 chấm tại `TV4/docs/e2_parameter_survey_report.md` (`mAP@0.5 = 0.2073 / 0.2300 / 0.1309` cho `clip=1/2/4`, `FP` ảnh âm `0/1/1`), chỉ mang tính phân tích độ nhạy. H3 đã được đối chiếu bằng thực nghiệm E4 thật tại `TV5/reports/e4_failure_stress/R03_e4_report.md` (6 mức `α ∈ {1.0, 0.75, 0.5, 0.25, 0.125, 0.0}`): P gãy tại `α* = 0.25` cùng mức với tuyến A (`α* = 0.25`, tuyến B gãy tại `0.75`), nên giả thuyết P đẩy điểm gãy xuống thấp hơn A không được ủng hộ. H4 cần đo bề rộng nứt thật, không suy từ cạnh bbox hoặc stride 8.

## Hướng phân tích giữ từ P01

| Hướng kiểm tra | Cơ chế có thể xảy ra | Bằng chứng cần có trước kết luận |
|---|---|---|
| FP do texture/bóng/mép vá | CLAHE giãn mức nền; CA có thể chọn cấu trúc kéo dài không phải nứt | Cùng ảnh/cutoff/checkpoint, matching đúng lớp và IoU, đối chiếu FP trong E3; ảnh raw và CLAHE |
| FN do nhập mức sáng | Lượng tử hóa làm nứt/nền có cùng mã; LUT không tách hai pixel cùng mức trong cùng ánh xạ | Lát cắt/mẫu pixel được Huy định nghĩa trước, xác nhận phép stress và mức C; không đo từ bbox như mask |
| FN do resize | Cấu trúc mảnh bị trộn với nền trước khi CA xử lý | Đo bề rộng nứt thật trước/sau resize, so nhóm kiểm soát; không suy từ stride8 hay cạnh hộp |
| Sai lớp/định vị/confidence | Biểu diễn học được hoặc phân bố nhãn chưa phù hợp | Xem scores trước cutoff, IoU đúng lớp, confusion và TP/FP/FN; không quy mọi lỗi cho C |
| Gate không hữu ích | Pooling pha loãng tín hiệu hoặc chú ý nhầm nền | Đối chứng E3 giữ weights và conditions, phân tích tensor; gate trung bình kênh không tự giải thích nhân quả |


H1–H4 và điều kiện bác bỏ giữ trong [P01_theory.md](../../docs/proposed_method/P01_theory.md). H3 đề nghị M(α) < 0.5 M(1) tại **hai mức liền kề** trên lưới giảm dần, với M(1)>0. Đây là đề nghị vận hành chưa được nhóm phê duyệt/chạy; không gọi là điểm gãy vật lý đã xác nhận. Nếu không có giao cắt hoặc M(1)=0/N/A, ghi đúng chưa quan sát hoặc không kiểm được.

Thiết kế `R02` (`TV5/docs/e4_failure_stress/R02_e4_design.md`) và thực nghiệm chạy thật `R03` (`TV5/reports/e4_failure_stress/R03_e4_report.md`) đã được phê duyệt và merge vào `main` với 6 mức `α ∈ {1.0, 0.75, 0.5, 0.25, 0.125, 0.0}`. Không lấy khoảng alpha ở tài liệu khác làm dự đoán P01 hồi tố, không coi bbox là crack mask hoặc gate là giải thích nhân quả. Giữ nguyên P01 và giới hạn Git chưa chứng minh preregistration trước code; chỉ chứng minh trước training 07/11.

Khi bổ sung ca lỗi cụ thể, cần run_id, split/ID, code/checkpoint/config/hash, raw/ảnh biến đổi, cutoff/backend/protocol và matching đúng lớp/IoU. Đối chiếu TP/FP/FN theo tầng/lớp, giữ ảnh zero-target; nếu dữ liệu chưa đủ hoặc giả thuyết không được hỗ trợ, ghi đúng giới hạn. Không dựng box hoặc alpha điểm gãy.
