# Gói chuẩn bị E1 — chỉ để review

**Chưa mở Evaluation, chưa khóa protocol/P cuối, chưa có executor E1 được nghiệm thu.** Gói này giúp nhóm xem xét chính xác các đầu vào đang có trước bước đó.

- `candidate_protocol.json`:4model, đường config/checkpoint và SHA256, các cutoff đang dùng; P=.30 vẫn là đề xuất. Các xác nhận chưa nhận được giữ null.
- `e1_result_template.csv`: chỉ header để nhận metric thật sau E1; chưa có số liệu Evaluation.
- `e1_by_class_template.csv`, `e1_per_image_template.csv`: header theo schema evaluator, tách AP từng lớp với chẩn đoán từng ảnh; ô lớp không có GT sẽ để N/A khi xuất thật.
- `e1_failure_case_template.csv`: chỉ header để phân tích ít nhất3ca lỗi thật; chưa có ảnh/ID Evaluation.
- Inventory review: `results/tv2_e1_candidate_20261109/inventory.json`, source TV2 nhỏ trong `snapshot/`. Hash hiện tại để truy vết, không phải freeze cuối hay gói tự chứa weights/dataset.

Đã có trained checkpoint A/B/C/P, dữ liệu Development chung và kiểm kỹ thuật P. Tiến cần xác nhận backend/cutoff, nghiệm thu B04/M03; nhóm khóa P sau E2/P04; Đạt xác nhận dữ liệu/tầng/XML. Sau khi executor E1 được chuẩn bị/kiểm bằng fixture và snapshot cuối được khóa, mới xin An mở Evaluation rõ ràng.

Giữ pycocotools2.0.11 bắt buộc cho số hiện tại, không tự dùng fallback TV4. A/B/C confidence=.15/.05/.10; P đề xuất=.30, không chỉnh ngưỡng theo tầng. Source train P07/11 và source inference NumPy hiện tại phải được ghi riêng.

Nguồn kỹ thuật: [biên bản P](../../docs/P_HANDOFF_RECEIPT_2026-11-08.md), [review Tiến](../../docs/TV4_REVIEW_2026-11-09.md), [kế hoạch E1](../../docs/e1_run_plan.md). Bốn CSV trống sẽ được điền từ kết quả thật; không dùng số Development lấp vào đó.

Các file trong results/ và weights không có trên Git. Code TV2 mới đang local/chưa commit/push; nhóm cần cùng phiên bản source và artifact khi tái kiểm. Không chạy lệnh Evaluation từ gói này.
