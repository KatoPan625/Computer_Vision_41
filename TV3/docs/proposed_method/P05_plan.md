# Kế hoạch bàn giao P05

Ngày 09/11/2026, nhánh TV3. Đặc tả thực hiện là yêu cầu P05 của Khôi trong phiên này và Phase 5 trong `TV3/Codex_Dac_ta_Khoi_CV41.md`.

**Mục tiêu:** tạo phần báo cáo có thể ghép, sáu slide, sơ đồ, nguồn và checklist từ bằng chứng hiện có. Bản phương pháp bàn giao được để biên tập; cấu hình và kết luận thực nghiệm cuối còn chờ P04.

**Cách thực hiện:** viết Markdown làm nguồn nội dung, xuất DOCX/PPTX cục bộ nếu runtime hỗ trợ. Tái sử dụng preview Development đã có, kiểm hash và giữ nguồn ảnh. Sơ đồ mô tả đúng graph hiện tại và có bản chỉnh sửa được. Chỉ thêm tài liệu/công cụ đóng gói P05 trong TV3, giữ nguyên source/config/checkpoint và dự đoán P01.

**Lựa chọn biên soạn:** dùng phần phương pháp độc lập để Đạt ghép trực tiếp; không ghép thành toàn bộ báo cáo nhóm. Dùng sáu slide theo đề nghị của Khôi, gồm slide bài toán đầu tiên, không thêm trang bìa riêng. Dùng sơ đồ kỹ thuật và ảnh thực, không tạo ảnh thực nghiệm bằng AI.

## Ràng buộc

- Làm tại checkout TV3 người dùng chỉ định; không tạo nhánh/worktree, commit hoặc push.
- Không đổi thuật toán, pipeline, checkpoint, cấu hình, dữ liệu, split hoặc marker/hash P01.
- Không đọc/chạy Evaluation, train, chạy sweep E2–E4 hoặc viết evaluator/runner mới.
- Không sao chép bộ dữ liệu. Chỉ nhúng ảnh preview đã xuất vào tài liệu, không gọi chúng là ground truth hay kết quả chất lượng.
- Giữ riêng source NumPy hiện tại và run 07/11 dùng OpenCV. Không thay lịch sử bằng hash mới.
- Không điền cutoff, tham số tối ưu, điểm gãy hoặc metric còn thiếu bằng số giả.
- Không cập nhật Sheet hay tự tick Duyệt.

## Công việc và kiểm chứng

- [x] 1. Khảo sát P01–P04, code/config, giao diện TV2/TV4, checkpoint và preview. Ghi inventory và đối chiếu trạng thái Sheet mới, tách khỏi snapshot lịch sử.
- [x] 2. Soạn `reports/proposed_method/method_section.md`, `references.md`, `development_observations.md`, `failure_analysis.md` và `figures_manifest.md`. Dùng công thức CLAHE/CA, tham số thật và phân biệt giả thuyết/kết quả.
- [x] 3. Soạn `docs/proposed_method/slide_outline.md`, `qna.md`; tạo sơ đồ và gói `deliverables/p05/` có DOCX, PPTX, README và checklist.
- [x] 4. Kiểm link, nguồn, hash hình/checkpoint, nội dung so với code; chạy unit test phù hợp và render từng trang/slide. Review độc lập, sửa sai sót trong P05.
- [x] 5. Ghi kết quả nghiệm thu, danh sách file và việc còn chờ. Kết luận bản nháp có kiểm chứng, không nghiệm thu thay P04.

## Điểm review

Kiểm thứ tự CLAHE trước resize và đúng một lần; CA chỉ nhánh P3; bảng E3 giữ cùng weights; tham số khảo sát chưa là kết quả M04; feature/gate preview không là mask/giải thích nhân quả. Kiểm ngày/nguồn của mọi số và tình trạng P01/B04/P04 trên tài liệu gốc.

Tiến độ chi tiết và bằng chứng kiểm tra được cập nhật ở `TV3/deliverables/p05/checklist_acceptance.md` khi hoàn thành.
