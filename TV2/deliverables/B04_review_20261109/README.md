# Gói An gửi Tiến review B04 — 09/11/2026

An đã nhận bundle Khôi, kiểm checksum/log/source, load P và suy luận hai lượt đủ63ảnh Development; raw predictions khớp chính xác. AP50 trên18inner-validation=.23004002527912368, khớp record train. CLAHE NumPy/OpenCV khớp pixel63ảnh ở clip2/grid8; metric TV4 pycocotools khớp TV2 cho cả A/B/C/P.

## Tiến cần xác nhận

1. Nguồn evaluator/backend/version chung: đề xuất **pycocotools bắt buộc**. Fallback hiện có2ca sai khác; xem review/script đi kèm, chọn bỏ fallback hoặc sửa và bổ sung test.
2. P confidence đề xuất **.30**: cùng12ngưỡng/quy tắc A/B/C, tối đa micro-F1 trên18validation, hòa lấy cutoff cao hơn. Giữ floor.001, NMS.5, cap100, một cutoff mọi tầng. Chưa khóa chính thức hoặc chọn trên Evaluation.
3. Nghiệm thu phần B04 đã kiểm nạp/suy luận/tái lập; ghi nguồn/ngày xác nhận, phối hợp khóa bản P cuối sau E2/P04.
4. Nếu M03/M04 đã làm riêng, gửi commit hoặc gói runner/config/lệnh/CSV/ảnh/nhận xét E2. Sheet live và GitHub hiện mới thể hiện hoàn thành M01/M02.

## File trong gói

- `ABCP_inner_validation.csv`:4tuyến, ngưỡng/metric/TP-FP-FN; P có nhãn proposed.
- `P_confidence_trials.csv`, `P_confidence_proposal.json`:12ngưỡng và bằng chứng chọn.30, ID validation và checkpoint/prediction hash.
- `verification_summary.json`: hash/nguồn kỹ thuật và phạm vi kiểm chứng.
- `TV4_REVIEW_2026-11-09.md`: review theo source, test và Sheet live; phân biệt metric với runner/E2.
- `reproduce_tv4_fallback.py`: hai fixture tự tạo, không đọc dataset, không train.
- `SHA256SUMS.txt`: kiểm integrity file trong gói.

## Tái hiện lỗi fallback

Từ máy đã có repo và môi trường detector (điều chỉnh đường dẫn):

```powershell
& 'D:\Projects\XLAVTGMT\Computer_Vision_41\.venv\Scripts\python.exe' -B reproduce_tv4_fallback.py --repo 'D:\Projects\XLAVTGMT\Computer_Vision_41'
```

Script kiểm đúng source TV4 hiện tại, cần pycocotools để làm đối chứng. Khi Tiến sửa, các assert mô tả lỗi hiện hữu phải được thay bằng regression yêu cầu hai nhánh bằng nhau; không giữ “lỗi xảy ra” làm tiêu chuẩn pass mới.

Gói này để review số liệu/contract, không chứa weights, dataset hoặc full source adapter. Code TV2 mới ở nhánh local `tv2/tv3-integration`, chưa commit/push; muốn tích hợp trên máy khác cần nhận đúng source/config và bundle riêng. Checkpoint P SHA256 `972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e`.

P hiện chưa vượt A theo AP50; tầng thấp vẫn TP0/FN3 ở cutoff đề xuất. Đây là diagnostics đã dùng chọn epoch/cutoff, **không phải E1**, không tự nhận xử lý xong tương phản thấp. Chưa mở Evaluation hoặc khóa P khoa học cuối.
