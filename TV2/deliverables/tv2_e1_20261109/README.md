# Sản phẩm E1 của An TV2

Đây là bộ phần viết và trình bày sau lượt E1 được An cho phép ngày 09/11/2026. Giữ nguyên các bản Development ngày 04/11 làm lịch sử.

- [Báo cáo Word 6 trang](TV2_bao_cao_E1.docx).
- [PowerPoint 9 slide](slides/TV2_E1.pptx), 4 bảng editable và notes từng slide.
- [Bảng, CSV, hình và hồ sơ 3 ca lỗi thật](../../reports/tv2_e1_20261109/report.md).
- [Ghi chú trình bày](../../docs/TV2_presentation_notes.md), [Q&A](../../docs/q02_defense_notes.md).
- [Hướng dẫn tích hợp E3 cho Đạt](../TV2_to_Dat_E3_20261109/README.md).

E1 có 27 ảnh, 42 GT; AP50 A/B/C/P lần lượt 4.2939%/7.8375%/2.1475%/3.2656%. P chưa cải thiện so với A/B; cả bốn tuyến bỏ sót 17 GT tầng thấp tại cutoff đã khóa. Không dùng điểm inner-validation cao hơn để thay số E1 này.

104 test TV2 đạt trước E1; audit độc lập đối chiếu 1.948 metric, kiểm hash nguồn/checkpoint/dữ liệu. Word đã xuất bằng Word COM chỉ đọc và xem đủ 6 trang; deck đã kiểm package/layout/font/import và xem đủ 9 slide PNG. Chưa kiểm chỉnh sửa deck trong PowerPoint native, cài sạch hoặc huấn luyện lại.

Weights, ảnh và kết quả chạy đầy đủ ở `results/tv2_e1_20261109/` trên máy chạy, ngoài Git. `artifact_manifest.json` ghi SHA256 các file bàn giao. Tài liệu/notes hỗ trợ An luyện tập, không thay diễn tập Q02 hoặc nghiệm thu nhóm; E2/E3/E4 không thuộc lượt làm này.
