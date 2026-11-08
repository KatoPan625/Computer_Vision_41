# P03 — kế hoạch triển khai ngày 07/11/2026

**Mục tiêu:** bổ sung minh chứng P02 và ảnh/công tắc P03 theo yêu cầu Khôi;
không chạy E1–E4, không suy luận chất lượng từ weights technical.

**Thiết kế:** tái sử dụng `preprocess`, `PConfig`, `PDetector.set_ablation` và
graph CA22 → Detect23. Thêm hàm lấy các bước CLAHE mà `preprocess` cũng dùng,
công cụ export Development có kiểm hash, và quan sát feature/gate bằng hook
trên forward thật. Không dựng runner E3 hoặc bộ chấm.

**Ràng buộc:** chỉ ghi TV3; giữ nguyên toàn P01, source P02 đúng và kết quả cũ;
không đọc Evaluation. Không thay backbone/weights/resize/NMS giữa các toggle.
Giữ checkout hiện tại vì phạm vi ghi chỉ TV3; không tạo worktree, commit, push,
merge hoặc cập nhật Sheet. Dùng môi trường hiện có, không cài thêm dependency.

## Các bước và kiểm chứng

- [x] Audit source, contract TV2, Sheet; chụp hash P01 và file ngoài TV3;
  inventory checkpoint và chạy suite TV3 làm mốc.
- [x] Viết test RED cho ảnh từng bước khớp pipeline, bypass nguyên byte,
  xuất metadata/hash, từ chối sai split/ID/hash/ghi đè; triển khai tối thiểu.
- [x] Viết test RED cho gate/feature thật, 4 toggle và master OFF trên cùng
  checkpoint; xác nhận state_dict, P3/P4/P5/Detect, thứ tự tiền xử lý/NMS giữ
  nguyên. Kiểm strict reload, sai reduction và checkpoint technical bị chặn.
- [x] Xuất minh chứng từ hai ảnh Development 600 và 1024 cùng ảnh âm; ghi rõ
  phần technical và phần bị BLOCKED bởi checkpoint, không xuất predictions.
- [x] Chạy full TV3, pip check, CLI help; kiểm hash nguồn/P01/phạm vi; cập nhật
  README và báo cáo bàn giao A–F. Review riêng toàn diff trước kết luận.

## Điểm cần review

Path/symlink không được thoát Development hoặc ghi vùng dữ liệu; output phải
mới; pixel trung gian phải là pixel pipeline thật; hook không sửa forward/BN;
mọi toggle phải giữ weights và restore config sau export. `trained` metadata
không tự chứng minh chất lượng. Các miền khảo sát chỉ là mô tả, không chạy sweep.

## Tiến độ

Thiết kế theo phạm vi và thứ tự đã được Khôi yêu cầu; tiếp tục thực hiện trực
tiếp, không mở thêm vòng phê duyệt cho các lựa chọn triển khai có thể đảo ngược.

Hoàn tất phần triển khai: baseline72 PASS → full85 PASS, gồm13 test P03.
`--config` được bổ sung guard qua một test RED→GREEN. Review độc lập không có
Critical/Important; minor oracle tensor pixel được ghi để sau trong báo cáo.
Không commit/worktree vì phạm vi ghi chỉ TV3, không cần thay Git để review.
Checkpoint fine-tuned/accuracy/B04 vẫn BLOCKED, không đánh dấu phần này hoàn tất.
