# Nhật ký hoàn thiện TV2 — 04/11/2026

> Bố cục mới: source/tài liệu hiện ở `TV2/`; dữ liệu, weights, results, archive và `.venv` vẫn ở gốc repo. Các đường/lệnh bên dưới ghi lại lượt thực hiện trước khi đổi bố cục, không phải lệnh hiện hành. Dùng [hướng dẫn bàn giao](GITHUB_HANDOFF.md) cho cách chạy mới.

> Nhật ký các lượt trước cleanup; các con số112 test bên dưới là lịch sử trước khi lưu trữ Otsu. Bản hiện hành sau dọn có68 test, xem `CLEANUP_2026-11-04.md`, README và snapshot `tv2_freeze_clean_20261104`. Các file lịch sử được nêu bên dưới có thể đã nằm trong archive, không phải bị mất.

Yêu cầu An: “tiếp hoàn thiện toàn bộ bài TV2”; vẫn hỏi nếu cần bỏ qua ràng buộc. An xác nhận **Khôi chưa bàn giao P** trong lượt này. Tiếp từ kết quả03/11, không huấn luyện lại hoặc chạy Evaluation.

## Quyết định và phạm vi

- Ruling: hoàn thiện phần TV2 có thể làm độc lập, tạo giao diện nhận cache P thay vì viết Coordinate Attention/YOLOv8-s thay Khôi. Chi phí: chưa kiểm chứng tích hợp P thật; B04 không được đánh dấu xong.
- Ruling: giữ code inference/training/metric hiện có và toàn bộ kết quả cũ. Refactor phần xuất metric/overlay dùng chung với lệnh score; không thay dữ liệu, checkpoint, cutoff hoặc số liệu.
- Ruling: B05 vẫn chờ P04 và cấu hình cuối trên Development theo Sheet. Không mở sớm Evaluation để điền báo cáo; khi sẵn sàng phải xin An gỡ đúng ràng buộc gốc.
- Ruling: tạo Word/slide nội dung Development có thể chỉnh sửa, ghi rõ chỗ thiếu E1; không nhận đó là báo cáo6–15trang toàn nhóm hoặc slide E1 chính thức.

## Kiểm chứng trước khi sửa

Review sáng04/11:99 test đạt;644 tệp bảo toàn lịch sử/Development và163 đầu vào báo cáo cùng hash script đều khớp. Tính lại metric từ cache Development khớp kết quả A/B/C. Không có `ANTIGRAVITY_HANDOFF.md` hoặc nhật ký tiến độ Antigravity tại thời điểm review; lịch review một lần đã xóa sau khi hoàn tất.

Đã đọc lại PDF41 trang5,7–11 và Sheet `Công việc!A4:K37` ngày04/11. Sheet hiện nghiệm thu B01; B02–B06 chưa cập nhật. Chỉ đọc, không sửa Sheet. Dữ liệu/phân tầng và đóng góp C phải có hồ sơ; baseline đóng gói không tự tính là đóng góp giải quyết C. E1 cần tập đánh giá phân tầng và≥3 ca lỗi thật; thất bại được phép nếu chẩn đoán có cơ chế.

## Code mới và review

- `run_detectors.py score`: chấm cache A/B/C/P từ predictions+provenance; chỉ Development, giữ ảnh âm/ID và backend COCO chung. P chỉ là nhận output khi được bàn giao, không load/infer P.
- `export_predictions`: dùng chung xuất ba tập chẩn đoán, overlay/case và kiểm lại nguồn. Metadata cache ghi rõ không thực hiện inference.
- `tests/test_detector_cache.py`:7 test; có chu trình RED→GREEN cho schema/ID/class/score/nguồn, hash P bắt buộc và hai lỗi review dưới đây. Fixture P là dữ liệu giả kiểm contract, không phải kết quả P thực nghiệm.
- `freeze_tv2.py`, `tests/test_freeze_tv2.py`:6 test RED→GREEN; snapshot code/tests/config/requirements, hash-only nguồn Development/weights/artifact; từ chối Evaluation/traversal/ghi đè. Snapshot chỉ chứng minh trạng thái as-of04/11, không hồi tố code lúc train.
- Review độc lập phát hiện cache có thể khai CLAHE/resize khác config, làm ảnh trung gian sai; đã thêm test A/B/C và kiểm toàn bộ config baseline.
- Review phát hiện cache đổi trong khi export có thể làm hash không khớp bytes đã chấm; đã thêm test tái hiện, giữ hash bytes lúc load và kiểm nguồn không đổi trước khi ghi complete. Nếu nguồn đổi, báo lỗi, output dở dang không có run_config complete.

## Kết quả kiểm chứng

- `& '.\.venv\Scripts\python.exe' -B -m unittest discover -s tests -q`: **112 test đạt**, exit0 sau các sửa lỗi review.
- Replays A/B/C từ cache gốc, không train/infer: predictions và9 dict metrics (3model×train/val/all) khớp. Lượt01 giữ nguyên; lượt02 là kiểm chứng cuối sau guard mới. Không suy diễn replay là huấn luyện tái lập.
- Inner-validation AP50 A/B/C giữ0.2538810936618574/0.09667143052029682/0.16858824040298764. AP không đổi theo cutoff. Không có điểm P hoặc Evaluation.

- Word4trang và PPTX7slide editable đã tạo ở `deliverables/tv2_20261104/`; xem toàn bộ4trang/7slide sau render. Word dùng Word16 COM export PDF; PPTX finalizer structural/layout/import pass,0finding. Có3 bảng native,3 ảnh nhúng và7 speaker notes; chưa mở bằng PowerPoint native. Receipt/hash ở `artifact_validation.json`.
- Root xem đối chiếu trang1 Word và slide4/6; số liệu, font tiếng Việt và bố cục rõ. Không dùng ảnh Evaluation.
- Cấu hình/cache guard cuối đã chạy lại thành `A/B/C_cache_replay02`, cùng112 test đạt. Bản01 được giữ nguyên. Snapshot cuối dùng `freeze_tv2.py create --output results/tv2_freeze_20261104`, sau đó `verify`; xem manifest/README và kết quả trả về khi chạy, không suy từ số test rằng train đã tái lập.
- Đã tạo file bàn giao Antigravity thực sự nhưng chưa gửi vào app. Không tạo `ANTIGRAVITY_PROGRESS.md` giả. An hiện giao Codex tiếp tục nên không tự mở/gửi app khác.

`.venv` vẫn kế thừa system-site-packages; chưa kiểm tra cài sạch hoặc train trọn lần2. Snapshot khóa code/config/test, nguồn Development, checkpoint, tài liệu và các kết quả đã liệt kê tại thời điểm tạo; mọi thay đổi sau cần snapshot mới, không sửa manifest để giấu mismatch.

## Trạng thái chưa hoàn thành

Khôi chưa bàn giao P; Tiến chưa nghiệm thu evaluator/chốt P sau E2; hồ sơ tiêu chí C/quy ước XML/nguồn dữ liệu cần Đạt cung cấp qua kênh nhóm. B04 chỉ sẵn phần tiếp nhận; B05 chưa có quyền/lượt Evaluation; B06 chưa có E1 để cập nhật; Q02 cần An luyện/trình bày thật. Không tự đổi chúng thành trạng thái hoàn thành.
