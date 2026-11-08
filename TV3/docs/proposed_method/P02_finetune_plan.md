# P02 — fine-tune Development, 07/11/2026

Yêu cầu Khôi: huấn luyện thật và có checkpoint load/predict được; chỉ TV3,
không Evaluation, không E1–E4, không đổi dự đoán P01 hoặc kết quả cũ.

Tái sử dụng `PTrainer`/`PDataset`/`PModel`/`PDetector`. Thêm CLI mỏng và subclass
trainer để validation bằng API predict + bộ chấm COCO chung TV2 đã có, không
viết optimizer/loss/training loop/evaluator mới. Dùng EMA FP32 để chọn checkpoint.
Không dùng native best.pt hoặc native final_eval thay protocol chung.

Trước train chốt: YOLOv8-s COCO từ assets v8.4.0; CLAHE LAB/L clip2 grid8;
CA128 tại P3 r8; 45train/18val theo manifest nhóm; 640, batch4,20epoch,
AdamW lr0.001/lrf0.1/decay0.0005,freeze0,nbs=batch4 (không tích lũy16batch),
warmup3epoch theo scheduler native,seed42,CPU4threads,AMP OFF,
augmentation ngẫu nhiên OFF. Không đổi cấu hình theo kết quả. Bộ chọn là
COCO AP50 cao nhất trên18val, hòa lấy epoch sớm; chỉ tuning diagnostics,
chưa là metric chính thức được Tiến nghiệm thu. Không chọn cutoff P trong lượt này.

- [x] Kiểm hash toàn dữ liệu nguồn Development và derived, split/P01/môi trường.
- [x] Lấy pretrained chính thức, ghi URL/license/SHA, kiểm mọi tensor chuyển và CA riêng.
- [x] Test RED→GREEN cho entry point, dữ liệu/weights/hash và chọn epoch hòa điểm;
  kiểm end-to-end1epoch/64 trước, không dùng lượt nhỏ làm checkpoint bàn giao chính.
- [x] Train20epoch/640, lưu config trước train, loss/validation từng epoch,
  best/last bundle FP32 với provenance thật và optimizer steps.
- [x] Strict reload, kiểm graph/CA, predict lặp và contract trên Development,
  hash/check nguồn không đổi; chạy suite TV3/review; cập nhật README/bàn giao.

Output mỗi lượt là thư mục mới. Native trainer artifacts chỉ hỗ trợ chẩn đoán;
bundle P export mới là giao diện bàn giao. Không cam kết resume native optimizer.
Môi trường sandbox giữ nguyên checkout, không tạo worktree/commit vì chỉ ghi TV3.

Review phát hiện constructor tự reset threads thành7. Test quan sát optimizer
step tái hiện lỗi RED, sau khóa/assert4 trước train/step/validation đã GREEN.
Lượt đầu dừng sau10epoch, giữ log/ABORTED.json. Lượt chính chạy lại từ cùng
pretrained/seed, output mới `20261107T184550+0700`; không dùng kết quả lượt dở
dang để chọn checkpoint bàn giao. CA kiểm named_parameters; augmentation tùy
chọn dùng danh sách rỗng tường minh để không sinh CLAHE lần hai khi cài thêm
Albumentations.

Lượt chính đã hoàn tất20epoch/240step,8/8tham số CA đổi, bestepoch20;
best/last trained strict reload/predict đạt. Suite89PASS,0FAIL/SKIP;
126source/127derived/P01/sourcehash và79file ngoài TV3 không đổi.
Đã có checkpoint thật; nghiệm thu B04/metric/confidence vẫn chờ An/Tiến.
