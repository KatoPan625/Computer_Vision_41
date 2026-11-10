# Gợi ý trình bày và trả lời P05

Ngày09/11/2026. Chuẩn bị nội dung, chưa phải Q03 đã diễn tập.

**P khác baseline ở đâu?** P dùng YOLOv8-s, CLAHE trên L và một CA nhánh P3. A/B của TV2 dùng scale n. Vì vậy P so A/B không tách riêng tác động khối C; E3 phải giữ nguyên scale s và checkpoint.

**Vì sao dùng CLAHE?** Histogram cục bộ có thể giãn chênh mức còn tồn tại dưới chiếu sáng không đều. Clipping hạn chế tăng quá mạnh, nội suy giảm gián đoạn giữa các ô. Texture/nhiễu cũng có thể được giãn, nên không bảo đảm tăng SNR hoặc accuracy.

**Nhóm tự làm gì?** Tự triển khai histogram/cap/redistribution/CDF/LUT/interpolation bằng NumPy, tích hợp một lần trước resize và CA vào nhánh P3, tạo toggle/metadata/test. Nhóm kế thừa thuật toán CLAHE, CA và YOLOv8; chưa nhận phát minh mới hay tự nghiệm thu YC06.

**Có dùng OpenCV CLAHE trong P không?** Production hiện tại không gọi CLAHE đóng gói; OpenCV vẫn đổi màu/đọc ảnh/resize và làm oracle ở test. Checkpoint lịch sử07/11 thực sự được train bằng CLAHE OpenCV. Kiểm tương đương08/11 cho phép mô tả tính tương thích trong miền đã kiểm, không đổi nguồn gốc run.

**CA có tăng biên ảnh không?** CA tác động feature, không sửa histogram. Hai gate sigmoid nhân với feature, đổi độ nổi tương đối; không bảo đảm tăng biên, phục hồi mất mức hoặc chọn đúng nứt.

**Vì sao P3?** Độ phân giải feature cao hơn P4/P5 ở input640 phù hợp giả thuyết tín hiệu mảnh. Đây là lựa chọn thiết kế chưa chứng minh tối ưu. CA22 lấy node15, Detect23 nhận22/18/21, đường PAN15→16 giữ nguyên.

**P00 có phải baseline A?** Không. P00 bypass CLAHE/CA trong cùng graph/weights YOLOv8-s, còn A là YOLOv8-n. Ablation inference có thể lệch phân bố vì model train ON; chưa là so sánh bốn model train độc lập.

**clip2 và r8 đã tối ưu chưa?** Chưa. Đây là cấu hình đã triển khai. E2 dự kiến clip1/2/4 và r4/8/16, năm cấu hình duy nhất. Đổi clip E2 cần train/inference nhất quán, đổi r cần checkpoint tương thích; M04 chưa hoàn tất.

**Các ảnh chứng minh P tốt hơn không?** Không. Chúng là preview Development full ON có nguồn và hash, không có accuracy/matching. Feature mean-absolute cùng thang không phải mask hoặc bản giải thích nhân quả. Japan_000087 thuộc train, hai ID còn lại thuộc inner-validation đã dùng chọn epoch.

**P đã train chưa và vì sao chưa khóa P04?** Có bundle20epoch/240steps. Khóa cuối còn cần M04/B04/protocol/cutoff/evaluator và xử lý provenance source khác run cũ; candidate tool hiện chặn source drift đúng chủ đích.

**Điểm gãy là bao nhiêu?** Chưa xác nhận alpha cụ thể. P01 đề xuất stress L và tiêu chí vận hành, còn chờ Huy/nhóm duyệt trước chạy. Không suy AP=0 tại alpha0 vì a,b và prior mô hình vẫn còn.

**P01 có chứng minh đăng ký trước-code không?** Chưa. Git hiện chỉ chứng minh P01 và source P02 nằm cùng commit05/11 trước run07/11. Không đổi timestamp/hash để lấp khoảng trống này.

**Khi nào cập nhật kết luận?** Khi chủ nhiệm xác nhận run/metric và P04 khóa phiên bản. Ghi đúng Development/Evaluation, nguồn số, config, hash và phiên bản; không đưa diagnostic chọn epoch vào kết luận Evaluation.
