# Gói nội dung P05

Khôi, TV3, 09/11/2026. **Bản nháp có kiểm chứng, sẵn chuyển biên tập phần phương pháp; chưa nghiệm thu bàn giao cuối P05.** Cấu hình cuối và kết luận thực nghiệm còn phụ thuộc P04/M04/B04 và protocol nhóm.

## Sản phẩm để nhận và ghép

- [Báo cáo Word](TV3_P05_method.docx): sáu trang, công thức native có thể chỉnh sửa, sơ đồ pipeline và cặp ảnh L/P3 thật. Có phần cơ chế, tham số, kế thừa/đóng góp, hạn chế và nguồn. Không có bảng xếp hạng P với baseline hay kết quả Evaluation.
- [Slide PowerPoint](TV3_P05_slides.pptx): sáu slide tổng cộng, khổ16:9, sơ đồ CA/pipeline và bảng ablation chỉnh sửa được, bảy PNG nhúng, có speaker notes và nguồn theo slide.
- [Nguồn Markdown báo cáo](../../reports/proposed_method/method_section.md), [nguồn slide và lời trình bày](../../docs/proposed_method/slide_outline.md), [gợi ý Q&A](../../docs/proposed_method/qna.md).
- [Nguồn tham khảo](../../reports/proposed_method/references.md), [danh mục hình/caption](../../reports/proposed_method/figures_manifest.md), [quan sát Development](../../reports/proposed_method/development_observations.md), [giả thuyết thất bại](../../reports/proposed_method/failure_analysis.md).
- [Checklist và việc chờ](checklist_acceptance.md), [inventory đầu vào](evidence_inventory.json), [snapshot Sheet09/11](sheet_snapshot_20261109.json), [biên bản kiểm P05 máy đọc được](verification_20261109.json).

Các ảnh đã nhúng trong DOCX/PPTX nên hai file Office mở độc lập, không cần cache hay checkpoint. `assets/` giữ tám PNG P03 nguyên byte và hai sơ đồ ở cả SVG/PNG để Đạt biên tập. Không kèm bộ dữ liệu, XML, weights hoặc bản sao checkpoint. SVG giữ text, PPTX giữ diagram/table native. Khi sửa Word/PowerPoint trực tiếp, cần kiểm lại caption/config để tránh lệch với Markdown nguồn.

## Phạm vi và nguồn gốc

Pipeline được mô tả theo source hiện tại: CLAHE NumPy trên LAB/L trước resize đúng một lần, YOLOv8-s nc3, CA22 lấy node15/P3, Detect23 nhận [22,18,21]; đường PAN15→16 giữ nguyên. Các giá trị clip2/grid8/reduction8/imgsz640 là cấu hình đã triển khai, chưa tối ưu M04.

Run train `20261107T184550+0700` dùng OpenCV CLAHE. Các PNG được chọn từ preview NumPy08/11 dùng checkpoint đã train đó. Giữ nguyên provenance cũ; bằng chứng tương đương trong Development không biến run cũ thành train bằng NumPy. Japan_000087 thuộc train, Japan_000070 và Japan_000345 thuộc inner-validation đã dùng chọn epoch. Chúng chỉ minh họa stage full ON, không phải mẫu Evaluation hoặc ca lỗi P đã xác định qua matching.

Không sửa P01/marker dự đoán, algorithm/config/checkpoint hoặc artifact lịch sử. Không chạy training, inference, evaluator, full dataset audit hay E1–E4 trong P05. Không cập nhật Sheet, commit hoặc push. Các thay đổi `.gitignore` từ phiên trước giữ nguyên.

## Cách ghép cho Đạt

Ghép phần lý thuyết/phương pháp và chọn hình theo quỹ trang báo cáo chung, đánh lại số hình/citation thống nhất cùng TV5. Không đưa toàn bộ nội dung kiểm/manifest vào thân báo cáo. Slide đã gồm slide bài toán đầu tiên, không cộng thêm một cover khi tính sáu slide. Speaker notes chứa giải thích dài và nguồn; chữ trên slide giữ ngắn.

Khi chưa có đầu ra chủ nhiệm xác nhận, giữ các câu “cấu hình xuất phát”, “giả thuyết”, “Development” và “chưa có kết luận hiệu quả”. Sau M04/P04, cập nhật cấu hình/phiên bản/cutoff từ run có nguồn. Sau E1/E3/E4, chỉ dùng số liệu và ảnh matching do tác giả xác nhận, ghi đúng split và hash theo checklist. Nội dung hỗ trợ Q&A chưa chứng minh Q03 đã diễn tập.

## Tái xuất tài liệu P05

Công cụ đóng gói này chỉ đọc nội dung Markdown/PNG; không import hay chạy model P. Môi trường tạo file: managed artifact Python3.12.14 với python-docx1.2.0, Node24.22.1 với Artifact Tool2.8.134. Đây là môi trường xuất tài liệu, khác môi trường P Python3.13 ghi trong báo cáo.

Tại máy đã có managed runtime như phiên này, từ repo root:

```bash
/home/khoi/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python \
  TV3/scripts/proposed_method/build_p05_report.py --output /tmp/P05_method_review.docx
/home/khoi/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node \
  TV3/scripts/proposed_method/build_p05_slides.mjs
```

Lệnh report từ chối ghi đè nếu không có `--overwrite`; dùng output mới khi review. Builder slide tạo staging/receipt mới và cập nhật bản public bằng byte của output đã qua finalizer. Script slide đọc ảnh từ `assets/` trong gói, không cần cache riêng; cache chỉ còn được nhắc trong notes như đường provenance gốc. Script dùng các path managed runtime của máy tạo; trên máy khác cần cấu hình đúng đường runtime/skill, không sửa source P để xuất slide. Hai file Office cuối không phụ thuộc các path này để xem.

Mỗi lần tái xuất phải render lại toàn bộ. DOCX dùng `render_docx.py` của skill Documents với managed Python; nếu dùng LibreOffice chỉ được dùng bundled binary `/home/khoi/.cache/codex-runtimes/codex-primary-runtime/dependencies/bin/override/soffice`, không dùng LibreOffice desktop/system. PPTX render bằng Artifact Tool sau export/reimport; đã kiểm package/layout, chưa kiểm bằng PowerPoint desktop thật. `_build/` và `_qa/` là scratch render/validation, không phải sản phẩm cần ghép.

## Bàn giao kỹ thuật P vẫn theo P04

Đọc [P04_handoff](../../docs/proposed_method/P04_handoff.md), [biên bản TV3](../../reports/proposed_method/technical_acceptance_20261108.md) và [gói TV3→TV2](../TV3_to_TV2_20261108_BAN_GIAO.md) để nhận source/weights/môi trường. `load_checkpoint`/`predict` là API của P thật; không dùng builder P05 để tạo cache hay metric. P05 không thay B04/runner/evaluator và không tạo candidate P04 mới.
