# Tiếp nhận cập nhật nhóm — 08/11/2026

## GitHub và việc đã làm tiếp

Remote `main=aac0eb9e4102fbd263ffab0928ca6f8e17fdf036`, `TV3=efe26c67444a9b95cb3c023652a4e545760bf077`. Đã có commit TV4 `30b87f7` (Metric and test) và TV3 `cc6a7c8` (phương pháp P/trainer/ảnh trung gian/guard/kiểm thử). Không có open PR hoặc release tại lần kiểm. Nhánh local `tv2/tv3-integration` đã fast-forward tới main mới; các thay đổi TV2 chưa commit từ05–06/11 được giữ nguyên. Không tạo commit hoặc push.

Khôi công bố run P ngày07/11:20 epoch,45/18 Development, best epoch20, diagnostic AP50=0.23004002527912368; bundle best SHA256 `972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e`. Các giá trị này lấy từ source/config/biên bản TV3, **chưa được An kiểm bằng checkpoint**. Weights/log/archive bị Git ignore; An xác nhận chưa nhận riêng. Không so con số này với baseline để nhận P tốt/kém hơn trước khi kiểm lại artifact/protocol.

## Hai điều chỉnh consumer TV2

1. Launcher mới xuất `training_metadata.split_ids` và `evaluation_content_read`; consumer cũ yêu cầu `inner_split` và `evaluation_used`. TV2 nay nhận cả schema cũ/mới, đối chiếu split45/18 nguyên thứ tự, yêu cầu mọi khai báo hiện diện đúng boolean false. Nếu hai bộ trường mâu thuẫn hoặc `split` khai khác Development thì từ chối. Không sửa/re-export bundle để ép schema.
2. CLAHE production TV3 đã sang NumPy trong `clahe.py`. Fingerprint inference TV2 nay có4 file, thêm dependency này. Metadata/source archive lúc train vẫn giữ riêng; không gán source NumPy hiện tại cho checkpoint train bằng OpenCV07/11.

TDD: đã thấy test native metadata/fingerprint/conflicting declaration thất bại trước sửa, rồi **87/87 unittest TV2 đạt**. Test dùng random fixture chỉ kiểm contract, không xuất metric chất lượng P. API graph/load/predict giữ nguyên; không triển khai hoặc train P thay Khôi.

## Đối chiếu bộ metric TV4

**21/21 unit TV4 đạt.** Chạy backend pycocotools trên9 bộ cache Development A/B/C × train/validation/all. Mọi trường chung overall/by-stratum/by-class/per-image khớp TV2 trong tolerance1e-12; sai khác lớn nhất1.1102230246251565e-16 do làm tròn F1. TV4 có thêm chi tiết ghép nhãn và ảnh âm. 63 XML khớp manifest; cache/metadata/metric nguồn giữ nguyên trước/sau. Receipt local và script ở `results/tv2_team_review_20261108/tv4_parity.json`, `verify_tv4_parity.py`.

Hai lỗi **chỉ trong fallback khi thiếu pycocotools**, cần Tiến sửa trước khi nhận các backend tương đương:

- `TV4/src/evaluator.py:82`: AP fallback chọn GT đã match thay vì thử GT chưa match. Ví dụ2GT `[0,0,10,10]`, `[3,0,13,10]`; dự đoán `[0,0,6,10]` score.9 và `[1,0,11,10]` score.8 (IoU giữa dự đoán.4545, vẫn qua NMS.5): COCO AP50=1, fallback=0.504950495.
- `TV4/src/evaluator.py:112`: fallback bỏ qua max_dets. Với cap10,10FP cao điểm và TP thứ11: COCO AP50=0, fallback=0.09090909.

TV2 giữ backend pycocotools bắt buộc hiện có, chưa tự chuyển sang TV4 hoặc nhận M03/M04 hoàn tất. Parity hỗ trợ Tiến chốt nguồn/backend/version cụ thể; không thay nghiệm thu hoặc quyết định cutoff P.

## Kiểm checkout TV3 trên Windows

Chỉ chạy unit tự chứa: `python -B -m pytest TV3/tests -m unit -q -p no:cacheprovider --strict-markers`, với `PYTHONUTF8=1`. Không chạy integration, optimizer/fine-tune smoke, audit thật hoặc Evaluation. **176 passed,40 failed,9 deselected** trong log `.cache/tv3_unit_checkout_20261108.log`; không dùng kết quả221 PASS trên Linux do Khôi công bố thay kết quả máy An.

Phân loại đủ40 failure:

| Nhóm | Số ca | Diễn giải |
|---|---:|---|
| Symlink fixture | 31 | Windows WinError1314 trước khi kiểm guard |
| Hardlink fixture | 3 | Sandbox WinError5 trước khi kiểm guard |
| Tên file khác hoa/thường | 1 | dev.XML ghi đè dev.xml, không tạo được tình huống mơ hồ |
| Thiếu JSON bàn giao | 4 | P04 source inventory bắt buộc `p04_sheet_snapshot_20261108.json`, file không tracked |
| Unit phụ thuộc archive thật | 1 | Test technical checkpoint truyền ARCHIVE lịch sử chưa nhận; lỗi thiếu thư mục trước nhánh cần kiểm |

35 ca là điều kiện platform/fixture chưa kiểm được, không chứng minh guard sai. Năm ca còn lại cho thấy suite checkout-only còn phụ thuộc artifact ngoài Git. Khôi cần gửi snapshot thật hoặc tách dependency khỏi unit inventory, dùng archive fixture tạm trong test technical, và chỉ dựng symlink ở nhánh alias thay vì cả nhánh lexical. Không tạo snapshot Sheet giả hoặc đổi lỗi thành pass/skip. Chưa sửa source/test TV3.

## Gói cần Khôi gửi để kiểm B04

- **Bắt buộc:** `best.pt` đúng hash trên; `training_config.json`, `training_result.json`, `history.jsonl`, `dataset_manifest.json`, lệnh/log train và nguồn/hash pretrained.
- **Đối chiếu source:** archive source đúng lúc train07/11; JSON/ảnh bằng chứng so sánh OpenCV–NumPy và P03. Checkpoint được train trước khi preprocessing đổi implementation, nên cần đối chiếu độc lập.
- **Bổ sung P04:** snapshot Sheet JSON thật và candidate/snapshot/manifest lịch sử nếu muốn tái kiểm inventory/đóng gói. Chưa cần chúng để raw inference bằng TV2.
- Gửi qua link/ZIP riêng, giữ tên/hash nguyên gốc. `last.pt` không bắt buộc cho inference nếu đã có best; có URL/hash pretrained thì chưa cần gửi thêm weights COCO lớn. Không gửi Evaluation.

Khi có gói, An kiểm hash/load/predict nguyên ảnh, ảnh âm/1024, tương đương preprocessing và suy luận lặp; Tiến chốt evaluator/cutoff P. Hiện **làm tiếp được tích hợp source và đối chiếu metric**, chưa chạy P trained hoặc hoàn tất B04 từ GitHub đơn lẻ. P04/E2–E4 còn phụ thuộc chủ nhiệm/protocol nhóm; E1 cần khóa cuối và quyền mở Evaluation rõ ràng. Kết quả inner-validation không phải E1 chính thức.

Không huấn luyện lại A/B/C, không train P, không đọc/chạy Evaluation, không sửa dữ liệu/split/tầng, không sửa Sheet hoặc phần source các thành viên khác. Chưa kiểm cài sạch/GPU hoặc nội dung bundle P thật. Các báo cáo05–06/11 là mốc lịch sử, không sửa để che thay đổi trạng thái hiện tại.
