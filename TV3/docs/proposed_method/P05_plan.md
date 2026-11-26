# Kế hoạch bàn giao P05

Cập nhật 15/11/2026, nhánh TV3. Phạm vi theo yêu cầu hoàn thiện P01–P05 của Khôi trong phiên này. **Phần kỹ thuật P05 sẵn chuyển review; nghiệm thu chính thức còn chờ người phụ trách.** Không chờ đến hạn 23/11 để hoàn thiện các phần đã có bằng chứng.

## Cấu hình và kết quả dùng trong bản hiện hành

- Dùng bản production tại [P_LOCK](P_LOCK.md): checkpoint SHA256 `972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e`, clip2/grid8/r8/input640, Full ON, cutoff **0.30**. **Khóa sau E1, không chọn lại theo Evaluation.**
- Issue #9 do KatoPan625 tạo `2026-11-13T05:39:07Z`, tức 13/11/2026 12:39:07 +07. Ngày khóa có hiệu lực: **13/11/2026**, theo [leader xác nhận](https://github.com/KatoPan625/Computer_Vision_41/issues/11#issuecomment-6879378184); ngày công bố không thay mốc hiệu lực.
- Bảng E1/E3 lấy từ CSV/manifest đã xuất, có nguồn trong [method_section](../../reports/proposed_method/method_section.md). P chưa vượt A/B ở E1. CLAHE OFF có AP50 cao hơn Full ở E3 nhưng P/R/F1 tại 0.30 đều bằng 0.
- Sáu run E2 Development inference-only đã được TV4 chấm tại `TV4/docs/e2_parameter_survey_report.md` (`clip 1/2/4`), kèm khảo sát độ nhạy 3 mức `r ∈ {4, 8, 16}` của TV3 tại `TV3/deliverables/e2_parameter_survey/` (lưu ý khác điều kiện CLAHE lúc train giữa `r=8` và `r=4/16`). E4 thực đo đã hoàn tất trên `main` (`TV5/reports/e4_failure_stress/R03_e4_report.md`, 6 mức `α ∈ {1.0, 0.75, 0.5, 0.25, 0.125, 0.0}`, P gãy tại `α* = 0.25` cùng tuyến A).

## Sản phẩm và cách thực hiện

Markdown là nguồn biên tập phần lý thuyết/phương pháp để Đạt ghép báo cáo. DOCX có công thức OMML, pipeline, ảnh trung gian P03 và hình khảo sát độ nhạy E2. PPTX gồm **tám slide 16:9** (xuất bằng `build_p05_slides.py` dùng `python-pptx` chuẩn): bài toán, CLAHE, CA, pipeline, E2 CLAHE 3 mức, E2 CA 3 mức, E1/E3 và khóa/giới hạn/E4. Sơ đồ có bản chỉnh sửa được; ảnh thực nghiệm không dùng AI tạo.

| Công việc | Trạng thái kỹ thuật | Bằng chứng / giới hạn |
|---|---|---|
| Đối chiếu lý thuyết, source/config và P01–P04 | Đã thực hiện | [README TV3](../../README.md), P_LOCK, P04 handoff và method_section; giữ P01 nguyên byte |
| Hoàn thiện phương pháp, nguồn, quan sát và phân tích lỗi | Đã thực hiện | Năm Markdown trong `reports/proposed_method/`; phân biệt cơ chế, giả thuyết và kết quả |
| Hoàn thiện sáu slide và Q&A | Đã thực hiện | [slide_outline](slide_outline.md), [qna](qna.md); Q&A chưa là Q03 đã diễn tập |
| Cập nhật DOCX/PPTX, render và kiểm gói hiện hành | Theo kiểm hiện hành | [checklist](../../deliverables/p05/checklist_acceptance.md) và `evidence_inventory.json`; biên bản 09/11 giữ riêng như lịch sử |
| Nhận nghiệm thu P05 | CHỜ XÁC NHẬN | Khôi, Đạt và người kiểm tra; không tự tick Duyệt trên Sheet |

## Ràng buộc và kiểm cuối

Theo yêu cầu cập nhật ngày 15/11, đưa bản sửa lên PR #20, kiểm CI/review trước tích hợp và bàn giao P05 cho Đạt qua Issue #11. Không đóng Issue hoặc tự nghiệm thu. Không sửa thành viên khác, P01/marker dự đoán, checkpoint/cutoff hay archive lịch sử. Không train lại, chọn lại P hoặc chạy Evaluation. Phần E2 do P04 xuất trên Development, không phải thí nghiệm P05 mới. Kiểm cần thiết của lượt sửa tài liệu này là nội dung, link, hash, đóng gói và render Office; CI kiểm đúng commit đưa lên PR.

Kiểm CLAHE trên L đúng một lần trước resize; CA riêng nhánh P3; giữ cùng checkpoint trong E3. Phân biệt score floor 0.001 với cutoff 0.30; box count không phải metric chất lượng; gate/feature không là crack mask hay giải thích nhân quả. Run 07/11 dùng CLAHE OpenCV; preview 08/11 và production hiện tại dùng NumPy, không đổi nguồn gốc run.

Giữ [snapshot Sheet 09/11](../../deliverables/p05/sheet_snapshot_20261109.json) và [verification 09/11](../../deliverables/p05/verification_20261109.json) nguyên trạng. Sheet live được lượt rà soát 14/11 đọc ghi P01/P02/P03 hoàn thành, P04 đang làm, P05 chưa bắt đầu; tất cả Duyệt=false. Trạng thái kỹ thuật trong gói này không tự thay trạng thái quản lý nhóm.
