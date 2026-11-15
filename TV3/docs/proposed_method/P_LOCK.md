# Bản khóa production P

Nguồn quyết định chính thức là [Issue #9 — Quyết định của leader](https://github.com/KatoPan625/Computer_Vision_41/issues/9), do **KatoPan625** tạo: khóa checkpoint P hiện tại làm bản cuối, SHA256 `972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e`, cutoff **0.30**. [Issue #11](https://github.com/KatoPan625/Computer_Vision_41/issues/11) là nhiệm vụ triển khai hồ sơ và hỗ trợ TV3. Quyết định khóa không tự nghiệm thu toàn bộ P04, M04, B04 hoặc E2–E4.

**Khóa sau E1, không chọn lại theo Evaluation.**

## Nguồn quyết định và các mốc thời gian

Đã đối chiếu tác giả và timestamp qua [GitHub REST API của Issue #9](https://api.github.com/repos/KatoPan625/Computer_Vision_41/issues/9):

| Mốc | Giá trị xác minh |
|---|---|
| Tạo/công bố Issue #9 (`created_at`) | **13/11/2026 12:39:07 UTC+07:00** (`Asia/Ho_Chi_Minh`); giá trị API gốc `2026-11-13T05:39:07Z` |
| Cập nhật Issue #9 (`updated_at`) | 13/11/2026 12:42:15 UTC+07:00; giá trị API gốc `2026-11-13T05:42:15Z` |
| Ngày khóa có hiệu lực | **13/11/2026**, theo [leader xác nhận](https://github.com/KatoPan625/Computer_Vision_41/issues/11#issuecomment-6879378184) |

Leader **KatoPan625** xác nhận trực tiếp ngày khóa có hiệu lực là **13/11/2026** trong [leader xác nhận](https://github.com/KatoPan625/Computer_Vision_41/issues/11#issuecomment-6879378184) tại Issue #11, theo quyết định Issue #9. Đây là bằng chứng cho mốc hiệu lực; `created_at` và `updated_at` ở bảng trên chỉ là metadata công bố/cập nhật issue. Không suy ngày khóa từ ngày run, hồ sơ E1/E3 hoặc hạn 15/11.

Theo quyết định tại Issue #9:

- **E1, E3, E4 phải dùng cùng checkpoint P và cutoff 0.30** nêu trên. Phạm vi E4 là chỉ đạo sử dụng bản khóa, không phải xác nhận E4 đã chạy.
- **E2 chỉ khảo sát trên Development**, báo cáo độ nhạy tham số; không dùng để chọn lại P. Tham số tốt hơn chỉ ghi vào hướng cải tiến, không đổi P hoặc chạy lại E1.
- Evaluation đã được mở để chạy E1 ngày **09/11/2026**. Đây là mốc mở Evaluation, không phải ngày khóa P có hiệu lực; không dùng kết quả Evaluation để chọn lại mô hình/cutoff.

## Checkpoint và config cố định

| Thuộc tính | Giá trị khóa |
|---|---|
| Checkpoint | `TV3/results/p02_finetune/20261107T184550+0700/training/best.pt` |
| SHA256 | `972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e` |
| Kích thước | 44,774,115 bytes |
| Bundle | `tv3-yolov8s-ca-p3-v1`, trạng thái `trained` |
| Kiến trúc | YOLOv8-s; CA tại P3/node15→CA22, Detect23 nhận `[22,18,21]` |
| Lớp | `0=D00`, `1=D10`, `2=D20` |
| CLAHE | LAB/L, `clip_limit=2.0`, `tile_grid_size=[8,8]`, áp một lần trước resize |
| CA / input | `reduction=8`, `imgsz=640` |
| Cờ production | `enable_c_block=true`, `enable_clahe=true`, `enable_ca=true` |
| Cutoff P/R/F1 | **0.30**, giữ chung các tầng và các mode E3; E1/E3/E4 dùng bản khóa theo Issue #9 |
| Inference | score floor **0.001**, NMS class-aware IoU **0.5**, tối đa **100** box/ảnh |
| Box output | XYXY 0-based half-open trên ảnh gốc |

Cutoff 0.30 khác score floor 0.001: prediction API giữ score thấp để tính AP; người score áp cutoff khóa khi tính P/R/F1. Không chọn lại cutoff bằng Evaluation.

Nguồn checkpoint là [run P02 ngày 07/11](../../reports/proposed_method/P02_finetune_20261107.md): fine-tune 20 epoch/240 optimizer step, seed42, Development 45 train/18 validation, best epoch20. Run gốc dùng CLAHE OpenCV; production hiện tại dùng CLAHE NumPy đã đối chiếu tương thích trên Development. Điều này không đổi provenance của checkpoint và không biến source hiện tại thành source training lịch sử. Hash/kích thước được tính từ file thực tế; config được đối chiếu bằng đọc bundle `torch.load(..., weights_only=True)`.

## Đối chiếu hồ sơ E1/E3

- [E1 authorized protocol](../../../TV2/deliverables/E1_authorized_20261109/authorized_protocol.json): `models[model_id=P]` và `confirmations.P_checkpoint` ghi đúng SHA256 trên; confidence P `0.30`, selected epoch20; inference floor/NMS/max box khớp. Đường checkpoint của TV2 là bản bàn giao cùng hash. `E2_P04_completion_asserted=false` không phải trạng thái phủ nhận quyết định khóa production hiện tại.
- [E3 run manifest](../../../TV1/results/e3/evaluation/e3_run_manifest.json): cùng SHA256 và `threshold=0.30`; bốn mode dùng cùng checkpoint, không train lại. Chỉ đối chiếu định danh/protocol đã lưu; không dùng metric Evaluation để chọn lại tham số.
- [P config của E1](../../../TV2/deliverables/E1_confirmed_20261109/P_config.json) ghi clip2/grid8, input640, cutoff0.30 và điều kiện inference. Config đầy đủ của bundle ở bảng trên.

Các hồ sơ này chứng minh checkpoint/cutoff đang được tích hợp E1/E3; ngày công bố nguồn quyết định được xác minh riêng bằng metadata Issue #9. Ngày khóa có hiệu lực được xác nhận riêng bằng comment của leader nêu trên; các hồ sơ E1/E3 không chứng minh E4 đã chạy.

Đối chiếu [PR #5](https://github.com/KatoPan625/Computer_Vision_41/pull/5) ngày14/11: PR đã merge; mô tả B04 ghi hai lượt load/inference P khớp, E1 dùng cùng checkpoint/cutoff. Lượt TV3 hiện tại kiểm lại18 predictions Development mặc định clip2/CA ON khớp cache bàn giao09/11. Đây là đối chiếu kỹ thuật trong repository, chưa phải review/biên nhận công khai của Khôi hoặc nghiệm thu B04/P02/P03 trên Sheet. Không tự đăng review hoặc thay người kiểm tra đánh dấu.

## Nhận file và kiểm checksum

`best.pt` đã được Git theo dõi và có tại commit đã kiểm `11ea173`; clone repository có quyền truy cập sẽ chứa file này. Vị trí nhận đã đối chiếu với Git tree: [checkpoint trong repository tại 11ea173](https://github.com/KatoPan625/Computer_Vision_41/blob/11ea173/TV3/results/p02_finetune/20261107T184550%2B0700/training/best.pt). Dùng chức năng tải file của GitHub nếu cần; repository riêng tư yêu cầu đăng nhập có quyền. Không có mirror/release tải ngoài nào được xác minh.

Từ repository root:

```bash
sha256sum TV3/results/p02_finetune/20261107T184550+0700/training/best.pt
```

PowerShell:

```powershell
Get-FileHash -Algorithm SHA256 'TV3/results/p02_finetune/20261107T184550+0700/training/best.pt'
```

Hash phải khớp đầy đủ trước khi load qua `TV3.src.proposed_method.detector.load_checkpoint`; không dùng `YOLO(best.pt)` trực tiếp. Không sửa, thay thế, train lại hoặc xóa checkpoint khóa.

## Phạm vi sau khóa

[CLI E2 Development](P04_handoff.md#e2-development-inference-only) chỉ tạo ablation inference trong output mới. Clip khác 2 hoặc CA OFF là cấu hình thí nghiệm, không thay production P; không được dùng kết quả để mở khóa/chọn lại P. Thay reduction cần checkpoint kiến trúc tương thích và quy trình khảo sát riêng đã duyệt.

Ngày14/11 đã xác minh sáu lượt CLI thật clip1/2/4 × CA ON/OFF, mỗi lượt18 Development inner-validation; [predictions/provenance bàn giao](../../deliverables/e2_development_20261114/) và SHA từng file được ghi trong hướng dẫn P04. Không tính metric/chọn cấu hình, không train, không thay checkpoint/P01/manifest. Chưa có checkpoint trained r4/r16, chưa đóng M04/E4 thay Tiến/Huy.

[Source training nguyên byte](../../deliverables/p02_training_source_20261107/) khớp8/8 hash đã ghi trước run; Git revision nền riêng lẻ chỉ khớp5/8. [Index bàn giao](../../deliverables/TV3_to_TV2_20261108_verification.json) giữ hash/source/provenance và chuỗi P03 chia sẻ. P01 vẫn giữ toàn-file SHA `29a9ba3aa80a88a88c00c0a90c84c02133024edb53ede6d86931d077fa2fd6fc`; trạng thái tiêu chí hiện tại ghi trong README, không viết lại H1–H4 hoặc đổi hash để tạo bằng chứng trước-code.

`p04_handoff.py create/verify` là công cụ candidate/provenance cũ. Nó tiếp tục từ chối source drift so với training snapshot; không đổi hash/snapshot và không nới guard để ép PASS. `scientific_freeze=false`/`p04_complete=false` trong artifact candidate lịch sử không thay quyết định leader ghi trong hồ sơ này. Nghiệm thu P03/B04/M04, protocol E4 và kết luận khoa học vẫn do chủ nhiệm xác nhận riêng.

Root `.gitignore` chặn `*.pt`; ngoại lệ TV3 chỉ giữ `best.pt` đã theo dõi. Ignore không chặn `git add -f`: [CI TV3](../../../.github/workflows/tv3-unit.yml) kiểm các commit PR và từ chối đường `.pt` mới, vẫn cho checkpoint đã tồn tại. Không thêm weights/output thử nghiệm vào Git.
