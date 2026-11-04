# Computer Vision 41 — Project nhóm

**Đề tài:** Phát hiện vết nứt có độ tương phản thấp trên mặt đường nhựa. Phạm vi D00/D10/D20, đầu ra bounding box.

## Phần của từng thành viên

| Thư mục | Phụ trách | Nội dung |
|---|---|---|
| [TV1](TV1/README.md) | Đạt | Hồ sơ dữ liệu, E3, biên tập báo cáo/slide |
| [TV2](TV2/README.md) | An | Baseline A/B/C, khảo sát Development, chuẩn bị E1 |
| [TV3](TV3/README.md) | Khôi | Phương pháp P, ảnh trung gian, công tắc ablation |
| [TV4](TV4/README.md) | Tiến | Bộ chấm, runner chung, E2 |
| [TV5](TV5/README.md) | TV5 | Công trình liên quan, E4, hướng dẫn tái lập |

Hiện repo có phần TV2 đã kiểm chứng; các thư mục còn lại là nơi nhận bài của thành viên, không phải mã đã hoàn thành.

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
- [Phần viết Word](TV2/deliverables/tv2_20261104/TV2_bao_cao_Development.docx)
- [Slide của An](TV2/deliverables/tv2_20261104/slides/TV2_baseline_Development.pptx)
- [Protocol để Khôi/Tiến tích hợp](TV2/docs/detector_protocol.md)

Code/test/config của TV2 nằm trong `TV2/`. Dữ liệu, checkpoint, kết quả chạy đầy đủ và môi trường ảo nằm ở repo root trên máy người chạy và được Git bỏ qua. Không chuyển hoặc chia lại dữ liệu gốc khi pull phiên bản mới.

P chưa được Khôi bàn giao; kết quả hiện có là Development, chưa phải E1 Evaluation. Chỉ chạy Evaluation sau khi nhóm khóa protocol và An cho phép rõ ràng.
