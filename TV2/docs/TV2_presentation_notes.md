# Ghi chú thuyết trình của An

Bộ slide: `TV2/deliverables/tv2_20261104/slides/TV2_baseline_Development.pptx`. Phần viết để ghép báo cáo: `TV2/deliverables/tv2_20261104/TV2_bao_cao_Development.docx`.

Đây là phần Development của TV2, chưa phải E1. Khôi chưa bàn giao P; không trình bày B04, B05 hoặc toàn bộ TV2 như đã nghiệm thu. Nội dung số liệu nguồn nằm trong `results/detector_summary/final01/`.

## Slide 1 Baseline phát hiện vết nứt mặt đường

Khoảng 30 giây. Tôi phụ trách baseline và E1. Đầu ra đã chốt là khung bao ba lớp D00, D10, D20, kèm confidence trên ảnh toàn cảnh. A/B/C đã có code và checkpoint thật. Tôi trình bày kết quả phát triển nội bộ để kiểm tra pipeline; chưa có số P hoặc Evaluation.

## Slide 2 Dữ liệu và cách chọn cấu hình

Khoảng 45 giây. Giữ nguyên split 63/27 của Đạt. Bên trong Development, seed 42 chia 45 train/18 validation, mỗi tầng 15/6. Validation có 10 ảnh dương, 8 âm và 16 GT: D00=6, D10=5, D20=5. Dùng validation để chọn epoch và confidence, vì vậy điểm có thiên lệch lựa chọn. Chấm trên toàn 63 Development sẽ chứa ảnh train và chỉ dùng chẩn đoán.

## Slide 3 Ba baseline đã chạy

Khoảng 60 giây. A và B cùng YOLOv8-n, khởi tạo COCO, seed và ngân sách 20 epoch. B chỉ khác CLAHE Lab L clip 2, grid 8×8 ở train và inference, áp đúng một lần. C là Faster R-CNN ResNet50-FPN, train 8 epoch trên CPU và đóng băng backbone. Checkpoint chọn bằng cùng COCO AP50: A12/B5/C3. Không dùng epoch cuối hoặc native YOLO best thay quy tắc chung. C khác ngân sách và optimizer nên chưa kết luận kiến trúc tối ưu khi hội tụ.

## Slide 4 Kết quả trên 18 ảnh validation

Khoảng 60 giây. Các điểm ở thang [0,1]. A cao nhất AP50=0,253881; C cao nhất AP50–95=0,106915. B chưa cải thiện trong cấu hình này. P/R/F1 được đo tại confidence A=0,15, B=0,05, C=0,10; chọn bằng micro-F1 trên validation và dùng chung ngưỡng cho mọi tầng của từng model. AP dùng các score đã xuất, không cắt tại ngưỡng P/R/F1; vì thế có thể có AP>0 nhưng F1=0 ở ngưỡng cao. Giữ ảnh âm để tính báo nhầm.

## Slide 5 Ba ca bỏ sót của baseline A

Khoảng 90 giây. Xanh lá là GT, đỏ là prediction qua ngưỡng A=0,15. Chỉ rõ ID ảnh khi trình bày:

- `Japan_000070`: hai D10 bị bỏ sót. Một GT có box đúng lớp IoU 0,648758 nhưng score 0,002748; GT còn lại best IoU 0,036332. Có cả confidence và định vị.
- `Japan_000091`: D00 nhỏ theo phối cảnh có IoU 0,677122 nhưng score 0,013368. Kích thước và confidence là yếu tố nhiễu.
- `Japan_001180`: ứng viên D20 có IoU 0,875084 nhưng score 0,097759; box D00 qua ngưỡng chỉ có IoU 0,039135 với GT. Sai class và định vị cũng có ở tầng cao.

Ba ca này thuộc validation Development và chỉ phục vụ B03. Chúng không thay ba ca lỗi Evaluation thật của E1. Không hạ cutoff riêng cho từng ca để làm đẹp số.

## Slide 6 Tương phản thấp vẫn là điểm yếu

Khoảng 45 giây. Tầng thấp có sáu ảnh nhưng chỉ hai ảnh dương, ba GT đều D10. Tại cutoff đã chọn, cả ba tuyến TP=0: A FP0/FN3, B FP19/FN3, C FP6/FN3. AP của A/B còn dương vì tính cả dự đoán score thấp. Tầng cao không có D10, nên chênh lệch mAP theo tầng chưa tách riêng tác động tương phản. Chưa có bằng chứng giải quyết tốt thách thức C.

## Slide 7 Phần đã có và bước hoàn tất E1

Khoảng 45 giây. TV2 đã có A/B/C, evaluator, checkpoint, dữ liệu dẫn xuất và khảo sát Development. Cần P thật từ Khôi để tích hợp, khóa snapshot và quyền mở Evaluation rõ ràng từ An. Sau E1 phải thêm bảng theo tầng/lớp và ít nhất ba ca lỗi Evaluation, cập nhật phần viết và slide. Khi đã xem Evaluation thì không chọn lại cấu hình để nâng điểm. An cần luyện trình bày; file ghi chú không thay việc diễn tập.

## Câu hỏi cần trả lời được

1. **Vì sao box thay vì mask?** Nhãn XML là bounding box; không có mask nét nứt để chấm segmentation trung thực.
2. **AP50 và F1 khác nhau thế nào?** AP tổng hợp thứ hạng score theo recall; F1 ứng với một cutoff và một quy tắc matching cụ thể.
3. **Vì sao B kém A?** Đây là kết quả của cấu hình, dữ liệu và ngân sách đã chạy; chưa đủ thí nghiệm kiểm soát để chỉ ra nguyên nhân hoặc kết luận mọi CLAHE đều có hại.
4. **Vì sao AP tầng thấp A>0 trong khi TP=0?** Những box score thấp còn tham gia AP nhưng không vượt cutoff P/R/F1=0,15.
5. **Vì sao không chấm 63 ảnh rồi gọi là E1?** 45 ảnh trong đó đã dùng train; 18 ảnh còn lại dùng chọn tham số. E1 chính thức cần tập Evaluation giữ kín.
6. **Vì sao không dùng CLAHE có sẵn của Đạt?** Baseline cần tiền xử lý có tham số tái lập; CLAHE được tạo từ ảnh gốc và kiểm tra không áp hai lần.
7. **C khác A/B ở đâu?** Kiến trúc, optimizer, cách resize và ngân sách khác. Đây là baseline so sánh, chưa phải ablation sạch của một thành phần.
8. **Có chứng minh C gây lỗi chưa?** Chưa. Còn nhiễu bởi lớp, nền, kích thước/phối cảnh và confidence; cũng có lỗi ở tầng cao.
9. **P đã được tích hợp chưa?** Chưa; Khôi chưa bàn giao. Chuẩn bị contract/cache scoring không tương đương chạy P thật.
10. **Tiêu chí hoàn thành TV2 là gì?** Có baseline tái lập, tích hợp P thật, E1 đúng protocol với bảng và ca lỗi, phần viết/slide hoàn chỉnh và An giải thích được kết quả. Số test hoặc số model không tự chứng minh hoàn thành.

## Nguồn để kiểm tra khi bảo vệ

- Bảng: `results/detector_summary/final01/model_summary.csv`, `validation_comparison.csv`, `validation_by_class.csv`.
- Ca lỗi: `results/detector_summary/final01/case_diagnostics.csv`; hình trong `results/detector_development/A_calibrated01/overlays/`.
- Checkpoint và histories: `results/detector_training/{A,B,C}_run01/`.
- Lệnh chạy/protocol: `TV2/docs/detector_handoff.md`, `TV2/docs/detector_protocol.md`, `TV2/docs/e1_run_plan.md`.

Không có kết quả P/Evaluation trong tài liệu này. Chưa thử cài sạch hoặc huấn luyện lại toàn bộ trên máy khác.
