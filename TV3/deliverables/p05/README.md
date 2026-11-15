# Gói nội dung P05

## Bản hiện hành — 15/11/2026

**Phần kỹ thuật P05 sẵn chuyển review/ghép báo cáo; chưa có nghiệm thu chính thức.** Bản hiện hành có lý thuyết/phương pháp, sơ đồ, ảnh trung gian và bảng E1/E3 có nguồn. Sáu run E2 Development đã xuất thật; chưa có metric chất lượng, checkpoint r4/r16 hoặc kết quả E4 đã xác nhận.

Production theo [P_LOCK](../../docs/proposed_method/P_LOCK.md): **clip2/grid8/r8/input640, Full ON, cutoff 0.30**, checkpoint SHA256 `972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e`. Issue #9 do KatoPan625 tạo 13/11/2026 12:39:07 +07 (`2026-11-13T05:39:07Z`); ngày khóa có hiệu lực: **13/11/2026**, theo [leader xác nhận](https://github.com/KatoPan625/Computer_Vision_41/issues/11#issuecomment-6879378184). **Khóa sau E1, không chọn lại theo Evaluation.** Cấu hình/cutoff không còn chờ chọn lại M04.

| Sản phẩm hiện hành | Nội dung / cách nhận |
|---|---|
| [DOCX](TV3_P05_method.docx) | Phần phương pháp, công thức native, pipeline, cặp ảnh L/P3 thật, E1/E3 và giới hạn có nguồn |
| [PPTX](TV3_P05_slides.pptx) | Đúng sáu slide 16:9, sơ đồ/table native và speaker notes; slide 5 là hai bảng E1/E3, slide 6 là khóa/giới hạn |
| [Markdown phương pháp](../../reports/proposed_method/method_section.md), [outline slide](../../docs/proposed_method/slide_outline.md), [Q&A](../../docs/proposed_method/qna.md) | Nguồn biên tập, kết quả và lời trình bày; Q&A chưa là Q03 đã diễn tập |
| [Nguồn](../../reports/proposed_method/references.md), [danh mục hình](../../reports/proposed_method/figures_manifest.md), [quan sát](../../reports/proposed_method/development_observations.md), [phân tích lỗi](../../reports/proposed_method/failure_analysis.md) | Phân biệt cơ chế, giả thuyết và kết quả; năm nguồn sơ cấp không tự hoàn thành tổng quan ≥3 công trình của TV5 |
| [Checklist](checklist_acceptance.md), [inventory](evidence_inventory.json) | Kiểm hiện hành ngày 14/11 và phần còn chờ; biên bản/snapshot 09/11 giữ riêng như lịch sử |

E1 AP50 của P=0.03265594, thấp hơn A=0.04293917 và B=0.07837485. E3 CLAHE OFF AP50=0.06911711 cao hơn Full=0.03265594 nhưng P/R/F1 tại cutoff 0.30 đều bằng 0. AP dùng thứ hạng scores qua nhiều mức, khác một điểm vận hành. Bảng đủ và đường CSV/manifest ở method_section; không chọn lại P/cutoff theo các số này.

### Nhận ảnh và source có thể truy cập

Office nhúng ảnh để mở độc lập. [assets/](assets/) giữ tám PNG P03 cũ nguyên byte, thêm metadata nguyên byte, năm PNG Japan_000345 và NPZ excerpt thật; tổng 13 PNG P03 và hai sơ đồ SVG/PNG. Metadata giữ đường nguồn máy cũ và danh sách 30 artifact; gói nhỏ chỉ có tập con ánh xạ trong [verification bàn giao](../TV3_to_TV2_20261108_verification.json). Excerpt giữ full gates và một số lát cắt, không thay full tensor NPZ. Bảy asset bổ sung đã được commit trong PR #20; người nhận cần lấy nhánh PR hoặc commit bàn giao để có đầy đủ file.

[Nguồn train P02 portable](../p02_training_source_20261107/) gồm 11 file nguyên byte (tám source và ba metadata), cùng chỉ mục trong verification bàn giao. Run 07/11 dùng OpenCV CLAHE, production/preview NumPy được kiểm tương thích trên Development; không đổi provenance hoặc khẳng định đã tái lập training sạch trên máy nhận. Full tensor/log/dataset chưa nằm hết trong gói nhỏ; nhận riêng khi cần theo [bàn giao P02/P03](../TV3_to_TV2_20261108_BAN_GIAO.md). Dùng API `load_checkpoint/predict`, không dùng builder P05 để chạy P.

### Phần còn chờ và cách cập nhật

M04/E2 chờ Tiến xử lý fallback runner R1/R2 và chấm Development đúng protocol; chưa có weights r4/r16 hoặc khảo sát train/inference nhất quán. E4 chờ Huy/Tiến/Đạt xác nhận rubric C, ΔL, phép tạo mức/lưới và quy tắc gãy trước run. An/người phụ trách xác nhận tiếp nhận và nghiệm thu B04/P01–P05/YC06 riêng. Nguồn Git P01 chỉ chứng minh có trước training 07/11, chưa chứng minh trước viết code; không sửa dự đoán/hash/timestamp để lấp khoảng trống.

Sheet live được rà soát ngày 14/11 ghi P01/P02/P03 hoàn thành, P04 đang làm, P05 chưa bắt đầu (Khôi, hạn 23/11), tất cả Duyệt=false. Gói kỹ thuật không thay Sheet hay nghiệm thu người kiểm tra. Windows native 315 passed, 0 failed/skipped/warnings chỉ thuộc commit `63a382d8032e40a712004cad1807a012f4a72cc2`, run `43591100828`, job `132435801271`; chưa kiểm các cập nhật hiện tại.

Lượt cập nhật ngày 15/11 chỉ đối chiếu kết quả lưu sẵn và đóng gói/render Office, không chạy training hoặc Evaluation. Theo yêu cầu của Khôi, bản sửa được đưa lên PR #20 để kiểm CI/review và bàn giao cho Đạt qua Issue #11; không đóng Issue hay tự xác nhận nghiệm thu. Tái xuất theo hướng dẫn lịch sử bên dưới rồi render lại toàn bộ; môi trường xuất Office khác môi trường P. Không dùng verification/checksum 09/11 cho binary mới.

### Bản cập nhật ngày khóa và bàn giao 15/11/2026

Đã đồng bộ ngày khóa có hiệu lực **13/11/2026** theo comment của leader trong Markdown, Word và slide 6/notes. DOCX tám trang và PPTX sáu slide đã xuất lại, render và xem từng trang/slide; kiểm package/layout PPTX không có finding hoặc warning. Chưa kiểm bằng Microsoft Office desktop. Hash và phạm vi kiểm mới nằm ở `current_review_20261115` trong [inventory](evidence_inventory.json); hồ sơ 09/11 và 14/11 giữ nguyên để truy vết.

Đạt nhận DOCX/PPTX ở bảng sản phẩm phía trên, nguồn Markdown trong `TV3/reports/proposed_method/`, outline/Q&A trong `TV3/docs/proposed_method/` và hình/sơ đồ trong `assets/`. Nhờ xác nhận đã nhận, mở được hai file Office và dùng được để ghép báo cáo. Trạng thái bàn giao/nghiệm thu cập nhật trong [Issue #11](https://github.com/KatoPan625/Computer_Vision_41/issues/11); nhận gói không tự đồng nghĩa nghiệm thu. Các phần còn chờ E2/E4 và xác nhận nhóm được liệt kê riêng phía trên.

## Hồ sơ gói và kiểm lịch sử ngày 09/11/2026

Các mô tả sáu trang, bảy PNG trong PPTX, chưa có E1/E3 hoặc còn chờ khóa bên dưới chỉ thuộc phiên bản 09/11. Bản hiện hành và điều kiện còn chờ được nêu ở trên; giữ lịch sử để truy vết.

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
