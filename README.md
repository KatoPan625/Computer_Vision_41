# Computer Vision 41 — Project nhóm

**Đề tài:** Phát hiện vết nứt có độ tương phản thấp trên mặt đường nhựa. Phạm vi D00/D10/D20, đầu ra bounding box.

## Phần của từng thành viên

| Thư mục | Phụ trách | Nội dung |
|---|---|---|
| [TV1](TV1/README.md) | Đạt | Hồ sơ dữ liệu, E3, biên tập báo cáo/slide |
| [TV2](TV2/README.md) | An | Baseline A/B/C, tích hợp P, E1 và báo cáo |
| [TV3](TV3/README.md) | Khôi | Phương pháp P, ảnh trung gian, công tắc ablation |
| [TV4](TV4/README.md) | Tiến | Bộ chấm, runner chung, E2 |
| [TV5](TV5/README.md) | TV5 | Công trình liên quan, E4, hướng dẫn tái lập |

Đã nhận TV3 mới (`cc6a7c8`) và bộ metric TV4 (`30b87f7`) từ `main` (`aac0eb9`). Đã nhận ZIP Khôi gửi, kiểm hash/log/source và chạy P thật trên63 ảnh Development; hai lượt suy luận khớp. Xem [biên bản nhận P](TV2/docs/P_HANDOFF_RECEIPT_2026-11-08.md). Adapter TV2 vẫn local/chưa commit/push; TV1/TV5 còn là nơi nhận bài. Xem [review08/11](TV2/docs/TV2_TEAM_UPDATE_2026-11-08.md).

## Clone và cập nhật

```powershell
git clone https://github.com/KatoPan625/Computer_Vision_41.git
Set-Location Computer_Vision_41
```

Các lần sau, khi đã lưu/commit việc đang làm trên nhánh riêng:

```powershell
git switch main
git pull --ff-only origin main
```

Mỗi người tạo nhánh riêng và gửi pull request vào `main`. Xem [hướng dẫn push/pull của nhóm](CONTRIBUTING.md). Tránh cùng sửa file ngoài thư mục mình khi chưa thống nhất với tác giả.

## Phần TV2 dùng ngay

- [Hướng dẫn cài và chạy TV2](TV2/README.md)
- [Báo cáo Development, CSV và ảnh lỗi](TV2/reports/tv2_development/report.md)
- [Phần viết Word E1](TV2/deliverables/tv2_e1_20261109/TV2_bao_cao_E1.docx)
- [Slide E1 của An](TV2/deliverables/tv2_e1_20261109/slides/TV2_E1.pptx)
- [Báo cáo E1 và 3 ca lỗi thật](TV2/reports/tv2_e1_20261109/report.md)
- [Gói tích hợp E3 cho Đạt](TV2/deliverables/TV2_to_Dat_E3_20261109/README.md)
- [Protocol để Khôi/Tiến tích hợp](TV2/docs/detector_protocol.md)
- [Review tích hợp source TV3 ngày05/11](TV2/docs/TV3_INTEGRATION_REVIEW_2026-11-05.md)
- [Review và cleanup TV2 ngày06/11](TV2/docs/TV2_REVIEW_2026-11-06.md)

Code/test/config của TV2 nằm trong `TV2/`. Dữ liệu, checkpoint, kết quả chạy đầy đủ và môi trường ảo nằm ở repo root trên máy người chạy và được Git bỏ qua. Không chuyển hoặc chia lại dữ liệu gốc khi pull phiên bản mới.

TV2 đã nhận/kiểm checkpoint P và chạy E1 ngày09/11 sau quyền của An: 27 ảnh, 42 GT; AP50 A/B/C/P=4.2939%/7.8375%/2.1475%/3.2656%. Có bảng, audit, 3 ca lỗi, Word và slide. [Trạng thái hiện hành](TV2/docs/TV2_E1_RESULTS_2026-11-09.md); Q02 và nghiệm thu/ghép nhóm ghi riêng, E2/E3/E4 do các chủ nhiệm thực hiện. Bản chia sẻ TV2 ở nhánh `tv2/tv3-integration`; xem hướng dẫn lấy nhánh trước khi PR được ghép vào `main`.
