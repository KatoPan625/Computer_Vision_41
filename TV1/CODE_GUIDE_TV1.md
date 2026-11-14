# TV1 từ đầu: code E3 làm gì?

Tài liệu này dành cho người mới mở code TV1 lần đầu. Ta sẽ đi từ mục
tiêu thí nghiệm, giải nghĩa từ chuyên môn, rồi chạy từng bước. Các lệnh
được chạy từ thư mục gốc repository.

## 1. Hình dung bài toán

Hãy tưởng tượng ta có một “máy” nhìn ảnh đường và đoán vị trí vết nứt.
Máy đó là mô hình **P**. E3 đặt cùng một câu hỏi cho máy bốn lần:

> Nếu tắt CLAHE, hoặc tắt Coordinate Attention, kết quả có thay đổi
> không?

Để so sánh công bằng, cả bốn lần dùng cùng mô hình đã huấn luyện, cùng
27 ảnh Evaluation và cùng cutoff `0.30`. E3 chỉ bật/tắt một số thành
phần khi mô hình đang chạy; **không huấn luyện lại mô hình**.

## 2. Từ vựng cần biết

| Từ | Nói đơn giản là |
| --- | --- |
| Model / mô hình | Chương trình đã học cách tìm vết nứt trong ảnh. |
| Checkpoint / `best.pt` | “Bộ nhớ” đã học của mô hình. Không có file này thì không thể chạy đúng mô hình P. |
| Ảnh và XML | Ảnh là bài toán; XML ghi vị trí vết nứt đúng để máy tính biết đáp án khi chấm. |
| Dự đoán | Các vị trí mà mô hình cho rằng có vết nứt, kèm điểm tin cậy. |
| Inference / suy luận | Cho mô hình xem ảnh và lấy dự đoán; khác với việc huấn luyện mô hình. |
| Cutoff / ngưỡng tin cậy | Mức điểm tối thiểu để một dự đoán được tính là “máy đủ tự tin”. E3 cố định mức `0.30`. |
| Validation | Tập ảnh dùng để kiểm tra và chọn cutoff trước khi làm bài kiểm tra cuối. |
| Evaluation | Tập ảnh dùng để so sánh kết quả cuối; không dùng nó để chọn cutoff. |
| Ablation | Thử tắt từng thành phần để xem thành phần đó ảnh hưởng ra sao. |
| TP / FP / FN | Tìm đúng / báo nhầm / bỏ sót vết nứt. |
| Precision / Recall / F1 | Các cách nhìn về báo nhầm, bỏ sót và sự cân bằng giữa hai việc đó. |
| AP50 | Điểm tổng hợp khả năng tìm đúng hộp vết nứt ở mức khớp hộp IoU 0.5. |

`CLAHE` là bước tăng tương phản ảnh. `Coordinate Attention` (CA) là một
thành phần trong mô hình giúp nó chú ý đến thông tin theo vị trí. Không
cần hiểu chi tiết toán học của hai phần này để chạy thí nghiệm; E3 chỉ
cần bật hoặc tắt chúng theo đúng cấu hình.

## 3. Ai phụ trách phần nào?

- **TV1:** chạy các script và lưu bảng kết quả E3.
- **TV2:** cung cấp code đọc ảnh/XML và danh sách ảnh validation.
- **TV3:** cung cấp code mô hình P và checkpoint `best.pt`.
- **TV4:** chấm dự đoán và chọn cutoff từ validation.

Có thể hình dung luồng dữ liệu như sau:

```text
Ảnh + XML ──> TV2 đọc thành dữ liệu
                    │
Checkpoint TV3 ──> mô hình P dự đoán
                    │
                    └──> TV4 so dự đoán với XML, tính điểm
```

TV1 không chứa toàn bộ dữ liệu, không tạo mô hình và không huấn luyện.
Ảnh/XML và checkpoint được nhóm chia sẻ riêng, không đưa vào nhánh Git
này.

## 4. Chuẩn bị trước khi chạy

Mở terminal tại thư mục gốc repository. Cần có:

1. Dữ liệu trong
   `TV1/Du_lieu_thu_nghiem/Chia_tap_du_lieu/`, gồm các thư mục
   `Development/`, `Evaluation/` và XML tương ứng.
2. Split của TV2 tại
   `TV2/reports/tv2_development/split.json`. File này chỉ định đúng 18
   ảnh validation.
3. Source và checkpoint P của TV3. Script chỉ chấp nhận `best.pt` có
   SHA256
   `972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e`.
   Không thay checkpoint bằng weights khác.
4. Môi trường Python và thư viện theo hướng dẫn chung của dự án.

Script tự tìm gốc repository theo vị trí file, nên có thể dùng chính xác
các lệnh từ thư mục gốc như bên dưới.

## 5. Bước 1 — Cho mô hình làm bài validation

Chạy:

```bash
python TV1/run_p_inner_validation.py
```

Hiểu đơn giản, script này làm các việc sau:

1. Hỏi split TV2: “18 ảnh validation là ảnh nào?”
2. Tìm ảnh và XML của 18 ảnh đó. Script kiểm tra có 6 ảnh mỗi tầng
   tương phản.
3. Tìm đúng checkpoint P, bật đầy đủ thành phần mô hình và kiểm tra cấu
   hình có đúng thiết lập đã thống nhất không.
4. Đưa từng ảnh gốc qua mô hình để lấy dự đoán.
5. Lưu dự đoán và thông tin lần chạy vào `TV1/results/e3/`:
   - `predictions_p_val.json`: câu trả lời của mô hình trên 18 ảnh.
   - `predictions_p_val_run.json`: ghi lại checkpoint, split và cấu hình
     đã dùng.

File JSON dự đoán giống như tờ giấy ghi câu trả lời của mô hình. Nó chưa
chứa quyết định cutoff.

## 6. Bước 2 — Chọn cutoff trên validation

Tiếp theo chạy chương trình calibrator của TV4:

```bash
python TV4/calibrate_p.py --predictions TV1/results/e3/predictions_p_val.json --output TV1/results/e3 --data-root TV1/Du_lieu_thu_nghiem --split-json TV2/reports/tv2_development/split.json
```

Calibrator thử một danh sách cutoff trên chính 18 ảnh validation, tính
F1 rồi chọn cutoff có F1 cao nhất. Nếu nhiều cutoff bằng điểm, code ưu
tiên cutoff cao hơn. Nó lưu:

- `TV1/results/e3/thresholds.csv`: điểm ứng với từng cutoff đã thử.
- `TV1/results/e3/selection_p.json`: quyết định cutoff đã chọn và trạng
  thái `calibrated_and_locked`.

**Lưu ý:** quy trình E3 đã thống nhất cutoff `0.30`. Sau calibration,
mở `selection_p.json` kiểm tra `chosen_cutoff` có đúng `0.30` không.
Nếu khác, dừng lại để đối chiếu với nhóm; không tự sửa số hoặc chọn
cutoff dựa trên kết quả Evaluation.

## 7. Bước 3 — Chạy bốn phép thử E3

Chạy:

```bash
python TV1/run_e3_ablation.py
```

Trước khi chạy mô hình, script kiểm tra cutoff đã khóa, checkpoint đúng,
và Evaluation có đúng 27 ảnh — 9 ảnh mỗi tầng. Sau đó nó cho cùng một
mô hình xem cùng các ảnh theo bốn cách:

| Lần thử | CLAHE | Coordinate Attention |
| --- | --- | --- |
| `full` | Bật | Bật |
| `clahe_off` | Tắt | Bật |
| `ca_off` | Bật | Tắt |
| `both_off` | Tắt | Tắt |

Các thành phần khác, bao gồm C-block, vẫn giữ bật. Mỗi lần thử, script
đặt lại cờ rõ ràng để không vô tình giữ trạng thái từ lần trước. Ảnh
được đưa vào dưới dạng BGR gốc; không tiền xử lý CLAHE thêm lần nữa ở
bên ngoài mô hình.

TV4 so dự đoán với các hộp trong XML để tính điểm. Cutoff `0.30` dùng
cho các chỉ số tại một ngưỡng như Precision, Recall và F1. AP50 đo chất
lượng xếp hạng dự đoán qua nhiều mức tin cậy, nên AP50 có thể khác xu
hướng với Precision/Recall/F1 tại cutoff `0.30`. Nếu môi trường có
`pycocotools`, TV4 dùng thư viện đó tính AP; manifest ghi lại bộ chấm và
phiên bản đã dùng.

## 8. Đọc kết quả ở đâu?

Thư mục `TV1/results/e3/evaluation/` chứa kết quả E3:

- `e3_comparison.csv`: bảng ngắn để so sánh bốn lần thử.
- `e3_run_manifest.json`: ghi lại checkpoint, cutoff, số ảnh, cấu hình,
  bộ chấm điểm và các chỉ số.
- `predictions_<mode>.json`: dự đoán chi tiết của từng lần thử.
- `metrics_<mode>.json`: báo cáo chấm chi tiết của từng lần thử.

Để xem kết quả tóm tắt, mở `e3_comparison.csv`. Mỗi dòng là một mode;
cột `map50` là AP50, còn `precision`, `recall`, `f1` là các chỉ số tại
cutoff cố định. Giữ cùng checkpoint, ảnh và cutoff là điều giúp so sánh
có ý nghĩa.

## 9. Nếu chạy lỗi hoặc muốn chạy lại

- **Không tìm thấy dataset:** kiểm tra dữ liệu Drive được đặt đúng
  `TV1/Du_lieu_thu_nghiem/`.
- **Không tìm thấy split:** cần lấy file split đúng từ TV2; đừng tự tạo
  danh sách 18 ảnh khác.
- **Không tìm thấy checkpoint đúng:** nhờ TV3 cung cấp đúng checkpoint;
  đừng đổi weights để bỏ qua kiểm tra.
- **Cutoff không phải `0.30`:** dừng và đối chiếu kết quả validation với
  nhóm; không chỉnh theo Evaluation.
- **`FileExistsError`:** file kết quả đã tồn tại. Script dự đoán
  validation và E3 cố ý không ghi đè để bảo vệ kết quả cũ. Hãy sao lưu
  hoặc di chuyển các file đầu ra trước khi chạy lại.

Calibrator TV4 ghi đè `thresholds.csv` và `selection_p.json` nếu chạy
lại với cùng thư mục output. Hãy sao lưu các file này trước nếu cần giữ
lịch sử calibration.

5Không đưa ảnh/XML, checkpoint, cache hoặc predictions chi tiết lên Git
nếu nhóm chưa thống nhất. Không thay cutoff, checkpoint, tầng tương
phản hoặc danh sách 27 ảnh Evaluation để làm đẹp kết quả.
