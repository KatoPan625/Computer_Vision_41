# P04 — hỗ trợ và ghi phiên bản P, 08/11/2026

Nguồn chính: Google Sheet `BT lớn`, tab Công việc, hàng20; đã đọc trực tiếp.
Yêu cầu: giải thích tham số/biến thể, sửa lỗi trên dev, ghi phiên bản/cấu hình/
dự đoán trước đánh giá; phụ thuộc P03,M04. Sheet chưa ghi M04/M03/R02 hoàn tất.
Không tự chọn metric/cutoff, tham số tối ưu hoặc protocol E4 khi chưa được chốt.

## Thiết kế và giới hạn

Tái sử dụng PConfig/PTrainer/PDetector và CLI train/export. Registry cấu hình
theo miền P01 đã lưu: clip1/2/4, r4/8/16, bốn toggle inference. Không có runner
sweep/evaluator mới. Thêm snapshot bàn giao và verify bằng hash; có source,
config, checkpoint, manifest/split, P01, phiên bản môi trường và log/provenance.
Trạng thái chỉ `candidate_pending_dependencies`, không tự tuyên bố freeze cuối
hoặc nghiệm thu. Giữ source training gốc của checkpoint bằng bản sao đúng hash
trước khi bổ sung lựa chọn config cho launcher.

Chỉ ghi TV3; không đổi detector/CLAHE/CA/loss/optimizer/metric hoặc dữ liệu nhóm;
không mở Evaluation, không chạy E1–E4 chính thức, không sửa Sheet/commit/push.
Checkout hiện có được giữ nguyên vì giới hạn ghi chỉ TV3, không tạo worktree.

## Các bước

- [x] Đọc Sheet/contract/source; chụp trạng thái/hash; hỏi thông tin M04/E3/E4
  còn thiếu và audit độc lập các phần TV4/TV5.
- [x] Registry biến thể và test: mỗi survey chỉ đổi một tham số; E3 chỉ đổi
  toggle; clip/r khác cần fine-tune tương ứng, không tái dùng checkpoint sai.
- [x] Mở rộng launcher hiện có nhận PConfig tường minh, giữ nguyên mặc định và
  ngân sách; test RED→GREEN một lifecycle64/r4/clip1 trên Development.
- [x] Snapshot candidate độc quyền vào output mới + verify hash/package/source
  drift, nguồn training gốc và checkpoint strict; test chống ghi đè/path sai/
  đổi P01/config/checkpoint; không tạo metric hoặc trạng thái complete giả.
- [x] Test toàn TV3 (100 PASS), review độc lập, README và báo cáo; xuất candidate
  tại đường dẫn mới trong báo cáo và verify sau khi cố định tài liệu.

Các ô trên là tiến độ hỗ trợ kỹ thuật của lượt này, không phải nghiệm thu P04.
Phần khóa cuối/hoàn tất P04 vẫn BLOCKED theo các phụ thuộc dưới đây.

M04 chọn tham số, Tiến xác nhận evaluator/confidence, Đạt/Huy chốt protocol
E3/E4 và người kiểm tra nghiệm thu P03 là các đầu vào ngoài TV3. Nếu chưa có,
ghi BLOCKED phần khóa cuối; không chờ để bỏ dở phần hỗ trợ đã đủ thông tin.
