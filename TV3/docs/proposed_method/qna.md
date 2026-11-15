# Gợi ý trình bày và trả lời P05

Cập nhật 14/11/2026. Chuẩn bị nội dung, chưa phải Q03 đã diễn tập.

**P khác baseline ở đâu?** P dùng YOLOv8-s, CLAHE trên L và một CA nhánh P3. A/B của TV2 dùng scale n. Vì vậy P so A/B không tách riêng tác động khối C; E3 phải giữ nguyên scale s và checkpoint.

**Vì sao dùng CLAHE?** Histogram cục bộ có thể giãn chênh mức còn tồn tại dưới chiếu sáng không đều. Clipping hạn chế tăng quá mạnh, nội suy giảm gián đoạn giữa các ô. Texture/nhiễu cũng có thể được giãn, nên không bảo đảm tăng SNR hoặc accuracy.

**Nhóm tự làm gì?** Tự triển khai histogram/cap/redistribution/CDF/LUT/interpolation bằng NumPy, tích hợp một lần trước resize và CA vào nhánh P3, tạo toggle/metadata/test. Nhóm kế thừa thuật toán CLAHE, CA và YOLOv8; chưa nhận phát minh mới hay tự nghiệm thu YC06.

**Có dùng OpenCV CLAHE trong P không?** Production hiện tại không gọi CLAHE đóng gói; OpenCV vẫn đổi màu/đọc ảnh/resize và làm oracle ở test. Checkpoint lịch sử 07/11 thực sự được train bằng CLAHE OpenCV. Kiểm tương đương 08/11 cho phép mô tả tính tương thích trong miền đã kiểm, không đổi nguồn gốc run.

**CA có tăng biên ảnh không?** CA tác động feature, không sửa histogram. Hai gate sigmoid nhân với feature, đổi độ nổi tương đối; không bảo đảm tăng biên, phục hồi mất mức hoặc chọn đúng nứt.

**Vì sao P3?** Độ phân giải feature cao hơn P4/P5 ở input 640 phù hợp giả thuyết tín hiệu mảnh. Đây là lựa chọn thiết kế chưa chứng minh tối ưu. CA22 lấy node15, Detect23 nhận [22,18,21], đường PAN15→16 giữ nguyên.

**P00 có phải baseline A?** Không. P00 bypass CLAHE/CA trong cùng graph/weights YOLOv8-s, còn A là YOLOv8-n. Ablation inference có thể lệch phân bố vì model train ON; chưa là so sánh bốn model train độc lập.

**clip2 và r8 đã tối ưu chưa?** Chưa. Đây là cấu hình production đã khóa, không phải kết luận tối ưu. Issue #11 cung cấp CLI Development clip1/2/4 × CA ON/OFF với cùng weights; đó là ablation inference-only. Khảo sát P01 train/inference nhất quán vẫn gồm năm cấu hình clip/r; đổi r cần checkpoint tương thích. Xem [lệnh E2](P04_handoff.md#e2-development-inference-only).

**Các ảnh chứng minh P tốt hơn không?** Không. Chúng là preview Development full ON có nguồn và hash, không có accuracy/matching. Feature mean-absolute cùng thang không phải mask hoặc bản giải thích nhân quả. Japan_000087 thuộc train, hai ID còn lại thuộc inner-validation đã dùng chọn epoch.

**P đã train và khóa chưa?** Có bundle 20 epoch / 240 optimizer steps; leader đã khóa checkpoint SHA256 `972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e`, clip2/grid8/r8/input 640, full ON, cutoff 0.30 theo [P_LOCK](P_LOCK.md). **Khóa sau E1, không chọn lại theo Evaluation.** Ngày khóa: **13/11/2026**, theo [leader xác nhận](https://github.com/KatoPan625/Computer_Vision_41/issues/11#issuecomment-6879378184); hạn 15/11 không phải ngày khóa. Nghiệm thu toàn P04/M04/B04 vẫn cần xác nhận riêng. Candidate tool tiếp tục chặn source drift lịch sử đúng chủ đích, không đổi snapshot để ép PASS.

**Điểm gãy là bao nhiêu?** Chưa xác nhận alpha cụ thể. P01 đề xuất stress L và tiêu chí vận hành, còn chờ Huy/nhóm duyệt trước chạy. Không suy AP=0 tại alpha=0 vì a,b và prior mô hình vẫn còn.

**P01 có chứng minh đăng ký trước-code không?** Chưa. Git hiện chỉ chứng minh P01 và source P02 nằm cùng commit 05/11 trước run 07/11. Không đổi timestamp/hash để lấp khoảng trống này.

**Khi nào cập nhật kết luận?** Khi chủ nhiệm xác nhận run/metric và nghiệm thu phần báo cáo tương ứng. Production P đã khóa theo P_LOCK; khóa không tự xác nhận kết luận khoa học. Ghi đúng Development/Evaluation, nguồn số, config, hash và phiên bản; không đưa diagnostic chọn epoch vào kết luận Evaluation.

**E1/E3 đã có gì?** E1 ALL 27 ảnh / 42 GT có AP50 A/B/C/P = 0.04293917 / 0.07837485 / 0.02147457 / 0.03265594. P chưa vượt A/B trong run này. E3 full/clahe_off/ca_off/both_off có AP50 = 0.03265594 / 0.06911711 / 0.00790084 / 0.00869752, cùng checkpoint và cutoff 0.30, không train lại. CLAHE OFF AP50 cao hơn Full nhưng P/R/F1 tại cutoff đều bằng 0. AP xếp hạng scores qua nhiều mức, khác một điểm cutoff. Bảng đủ và nguồn CSV/manifest trong [method_section](../../reports/proposed_method/method_section.md).

**E2 xong chưa?** Đã xuất sáu JSON Development `clip{1,2,4}_ca_{on,off}.json`, mỗi run 18 inner-validation, cùng weights, inference-only, không scoring/chọn mô hình/training hoặc đọc Evaluation. Sáu output khác nhau; clip2/CA ON khớp cache cũ. Tổng box ở floor 0.001 không phải metric chất lượng. Chưa tính metric vì fallback TV4 R1/R2 cần Tiến xử lý; checkpoint r4/r16 chưa có. Vì vậy chưa gọi M04/E2 khoa học hoàn tất hay dùng E2 đổi production.

**E4/H3 còn thiếu gì?** Huy, Tiến và Đạt cần xác nhận rubric C, phép stress, lát cắt đo ΔL, ánh xạ tầng, lưới mức và tiêu chí gãy trước run. P01 đề nghị M(α) < 0.5 M(1) ở hai mức liền kề với M(1)>0; chưa có alpha số đã xác nhận. Không dùng bbox như mask nứt hoặc lấy khoảng alpha từ tài liệu khác làm dự đoán P01 hồi tố.

**P03 có thể nhận ngoài cache chưa?** Tám PNG cũ và bảy asset bổ sung đã nằm trong gói `TV3/deliverables/p05/assets/`, gồm metadata nguyên byte, năm PNG Japan_000345 và tensor excerpt thật. Bộ file đã được commit trong PR #20; người nhận cần lấy đúng nhánh/commit bàn giao. Metadata vẫn giữ đường máy xuất và danh sách đầy đủ cũ; đọc ánh xạ file thật/hash trong [verification bàn giao](../../deliverables/TV3_to_TV2_20261108_verification.json). Excerpt không thay full tensor NPZ; source training 07/11 có snapshot chia sẻ riêng trong gói P02.

**P05 đã nghiệm thu chưa?** Phần kỹ thuật sẵn bàn giao review, với E1/E3 có nguồn và sản phẩm Office đồng bộ. Sheet live đọc 14/11 vẫn ghi P05 Khôi, hạn 23/11, Chưa bắt đầu, Duyệt=false; P01/P02/P03 hoàn thành nhưng chưa duyệt, P04 đang làm. Người kiểm tra xác nhận riêng. Windows native 315 passed, 0 failed/skipped/warnings ở commit `63a382d8032e40a712004cad1807a012f4a72cc2`, run `43591100828`, job `132435801271` chỉ chứng minh commit đó, chưa kiểm cập nhật P05 hiện tại.
