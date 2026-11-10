# Quan sát Development dùng cho P05

Ngày 09/11/2026. Chỉ tổng hợp artifact đã có, không chạy train/detection/evaluator mới. Không có kết quả Evaluation trong tài liệu này.

| Quan sát | Nguồn và ngày gốc | Điều được phép kết luận |
|---|---|---|
| Run20 epoch, 240 optimizer steps, checkpoint status trained | P02 fine-tune `20261107T184550+0700/training/{training_config.json,training_result.json,history.jsonl}` | Đã có lifecycle fine-tune và bundle thật; không là E2 hoàn tất |
| best/last cùng SHA256 `972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e`, 44,774,115 byte/file | Byte checkpoint đã kiểm lại trong P05 | Xác định file tham chiếu; hash không chứng minh accuracy |
| 221 test PASS lịch sử =216 unit+5 integration | Biên bản kỹ thuật08/11 | Chất lượng kỹ thuật trong phạm vi đã chạy, không là bằng chứng detection. Kết quả kiểm P05 mới ghi ở checklist riêng |
| L/BGR NumPy–OpenCV khớp trong khảo sát63 Development, clip1/2/4 | `TV3/.cache/acceptance_fc1p4xis/development_check/comparison.json`, 08/11, cũng có trong ZIP gửi TV2 | Tương thích trong miền đã kiểm; không sửa provenance train OpenCV |
| Input/P3/P4/P5/gate và predict của hai preprocessing khớp trên Japan_000070/000087/000345 | Cùng comparison và biên bản08/11 | Không thấy khác biệt trong ba mẫu; không là metric hay bảo đảm ảnh khác |
| Preview full ON của ba ID, không export predictions/accuracy | `p03_preview/metadata.json` ngày08/11, `accuracy_metrics_computed=false`, `predictions_exported=false` | Dùng minh họa các stage thật, không gọi ảnh này là ca TP/FN của P |

Ảnh slide2 là Japan_000087 thuộc train, không là mẫu độc lập. Japan_000070 và Japan_000345 thuộc inner-validation nhưng tập này đã dùng chọn epoch; không gọi là test chưa nhìn thấy. Feature hiển thị bằng mean(abs(feature), channel) và cùng thang trước/sau trong từng ID; không so cường độ tuyệt đối giữa các ID tự có thang khác nhau.

Không đưa diagnostic AP50 chọn epoch hoặc bảng baseline Development vào slide để tạo xếp hạng mới. M04/cutoff/evaluator và E3/E4 còn chờ. Mẫu bảng/đồ thị sau này chỉ được điền khi tác giả run xác nhận nguồn, split, config, phiên bản backend và checksum kết quả.
