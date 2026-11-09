# Cách làm việc chung

Repo private; chủ repo cần mời tài khoản GitHub của thành viên và thành viên chấp nhận lời mời trước khi push/pull.

## Mỗi người một thư mục và nhánh

| Người | Thư mục | Ví dụ nhánh |
|---|---|---|
| Đạt | `TV1/` | `tv1/data-ablation` |
| An | `TV2/` | `tv2/baseline` |
| Khôi | `TV3/` | `tv3/phuong-phap-p` |
| Tiến | `TV4/` | `tv4/metrics-runner` |
| TV5 | `TV5/` | `tv5/related-work-e4` |

Đây là quy ước phối hợp, không phải giới hạn quyền GitHub theo thư mục. Khi sửa giao diện dùng chung hoặc file của người khác, trao đổi và nhờ tác giả review trước khi ghép.

## Lần đầu bắt đầu một việc

Ví dụ Khôi làm phần P, chạy từ repo root:

```powershell
git status
git switch main
git pull --ff-only origin main
git switch -c tv3/phuong-phap-p
```

Sau khi thêm/sửa code trong `TV3/`, chạy kiểm tra phù hợp rồi:

```powershell
git add TV3/
git diff --cached --stat
git commit -m "TV3: them phuong phap P"
git push -u origin tv3/phuong-phap-p
```

Mở GitHub và tạo pull request từ nhánh vừa push vào `main`, ghi đã làm gì, cách chạy và kết quả kiểm tra. Nhờ người nhận phần tích hợp review rồi mới merge. An và các bạn khác thay đúng thư mục/tên nhánh của mình.

## Lấy bản mới sau khi ghép

Trước khi đổi nhánh/pull, commit các thay đổi cần giữ trên nhánh riêng; không dùng lệnh reset/xóa để bỏ qua xung đột.

```powershell
git switch main
git pull --ff-only origin main
```

Nếu `--ff-only` báo không thể cập nhật, dừng và xem lịch sử/xung đột cùng người phụ trách; không force push. Nhánh làm việc tiếp theo tạo từ `main` đã cập nhật.

## Những gì đưa lên repo

- Code, test, config, README từng phần, CSV/biểu đồ và mẫu minh chứng cần thiết.
- Ghi rõ phiên bản thư viện, input/output, đường dữ liệu và lệnh tái tạo.
- Dataset lớn, weights/checkpoint, `.venv`, cache và log đầy đủ chia sẻ riêng; đặt link/hướng dẫn trong README khi có. Gitignore đã chặn các thư mục này và các file model `.pt/.pth/.onnx`.
- Không commit token, mật khẩu hoặc `.env`. Chỉ thêm file mình đã xem bằng `git add <thư-mục/file>` và kiểm tra `git diff --cached --stat` trước commit.

## Quy ước thực nghiệm

Giữ split gốc 63/27 và tầng; không sửa XML gốc. TV2 giữ bản dẫn xuất 45 train/18 validation của Development. Nhóm đã chọn runner An; E1 A/B/C/P được An cho phép mở Evaluation và đã chạy ngày 09/11/2026 với cấu hình khóa trước khi chấm. Tập này đã được xem; thí nghiệm sau phải công bố việc đó, thống nhất protocol/mốc chạy mới và lưu output mới, không ghi đè hoặc chọn lại ngưỡng theo điểm Evaluation. Chấm lại predictions đã lưu không phải một lượt đánh giá độc lập mới.

Source TV2 ở `TV2/`, nhưng các lệnh thực nghiệm trong hướng dẫn TV2 chạy từ repo root để dùng đúng `results/`, `weights/` và dữ liệu chung. Mỗi phần cần ghi thư mục làm việc rõ ràng để các bạn chạy lại được.
