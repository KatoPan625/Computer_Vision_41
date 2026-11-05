# Yêu cầu 2 — Kiểm tra dữ liệu

Phiên bản1.0, run thực tế **04/11/2026 17:26:03 UTC+07:00**. Commit nguồn: `4cf332f25711c2426c2b88d4fdca3c7b7b437ed3`.

**Kết luận:** hoàn tất kiểm tra trong phạm vi đặc tả cho phép:90ID ảnh gốc,91XML gốc, split63/27 và nội dung63Development. **0 lỗi chặn,3 cảnh báo**, loader TV2 khớp manifest. **Không tuyên bố đã kiểm nội dung27Evaluation** hoặc đã hoàn thành P01/E1–E4.

## 1. Phạm vi và cách làm

Nguồn thật: `TV3/Du_lieu_thu_nghiem/`, không giải nén/chia lại/di chuyển dữ liệu. Không chạy `chia_tap_du_lieu.py`, preprocessing, detector hoặc metric thực nghiệm.

Theo mụcJ.1 trong đặc tả TV3, Evaluation chỉ được kiểm đường dẫn/số lượng/ID. Công cụ cũng bảo vệ bản gốc có ID thuộc Evaluation, resolved target và file identity của symlink/hardlink. Không đọc pixel, XML hoặc checksum nội dung của Evaluation qua đường dẫn khác. Các thống kê nhãn/kích thước dưới đây **chỉ là Development**. Không dùng bảng CSV/ảnh CLAHE/overlay tham khảo để thay ảnh gốc hoặc suy ra nhãn Evaluation.

Tái sử dụng `TV2/src/dataset.py::load_samples`, không viết lại loader GT dùng chung, metric hoặc runner. Phần audit bổ sung tìm XML dư/trùng ID, kiểm nhãn và bbox, decode ảnh, checksum bản sao và đối chiếu split metadata. Kết quả gộp trong **một JSON**, gồm manifest63ảnh hợp lệ tại khóa `development_manifest`; không tạo CSV manifest trùng chức năng.

## 2. Số lượng, cặp file và split

| Tầng | Ảnh gốc | XML gốc | Development ảnh/XML | Evaluation ảnh/XML |
|---|---:|---:|---:|---:|
| Thấp | 30 | 30 | 21/21 | 9/9 |
| Trung bình | 30 | **31** | 21/21 | 9/9 |
| Cao | 30 | 30 | 21/21 | 9/9 |
| Tổng | **90** | **91** | **63/63** | **27/27** |

- Không có ảnh thiếu XML trong các nhóm được kiểm kê; cặp file đối chiếu đúng tầng và ID, không ghép XML từ tầng khác.
- Không có ID ảnh trùng trong mỗi population hoặc giữa Development/Evaluation, kể cả kiểm va chạm tên không phân biệt hoa/thường. Hợp hai split bằng đúng90ID gốc, không thiếu/thừa ID, không đổi tầng.
- Có **hai đường dẫn XML cùng ID `Japan_000225`** ở tầng thấp/trung bình của XML gốc. Chưa kết luận hai file có nội dung giống nhau: ID này thuộc Evaluation nên nội dung được giữ kín.
- Không phát hiện ảnh Development có pixel trùng nhau dưới ID khác. Không kiểm duplicate pixel giữa Development/Evaluation vì không đọc Evaluation.
- Split nội bộ TV2 trong `TV2/reports/tv2_development/split.json` khớp63ID thực:45train/18validation, mỗi tầng15/6; train/val rời nhau. Chỉ đọc/đối chiếu split đã công bố, không sinh split mới.
- Các nhánh ảnh CLAHE và overlay đều có90file theo kiểm kê đường dẫn; không dùng làm raw input. Số548file toàn cây gồm cả bản sao, tài liệu và script, không phải548ảnh nghiên cứu độc lập.

## 3. Nhãn và ảnh không có mục tiêu — chỉ Development

| Tầng | Số ảnh | Có mục tiêu | Zero-target | D00 | D10 | D20 | Box mục tiêu |
|---|---:|---:|---:|---:|---:|---:|---:|
| Thấp | 21 | 14 | **7** | 7 | 9 | 5 | 21 |
| Trung bình | 21 | 19 | **2** | 13 | 5 | 17 | 35 |
| Cao | 21 | 11 | **10** | 3 | 5 | 12 | 20 |
| Tổng | **63** | **44** | **19** | **23** | **19** | **34** | **76** |

Ngoài phạm vi có D40=11box, D43=11, D44=27, D50=24; tổng73box. Toàn Development có149object được đếm từ XML. Nhãn mục tiêu duy nhất là D00/D10/D20; nhãn ngoài phạm vi không được đổi tên thành nứt. Không phát hiện nhãn trống hoặc loại nhãn khác trong Development.

**Giữ đủ19ảnh zero-target** trong manifest và pipeline. Đây là ảnh âm đối với ba lớp mục tiêu, không có nghĩa ảnh thiếu XML hoặc không có hư hỏng khác. Loader hiện có bỏ qua GT ngoài phạm vi, không biến chúng thành ignore regions; prediction lớp mục tiêu không ghép được GT mục tiêu có thể là FP theo evaluator chung.

Tỷ lệ ảnh âm, số box và thành phần lớp giữa các tầng khác nhau. Không quy mọi chênh lệch kết quả sau này cho riêng tương phản. Các tên tầng hiện hữu không tự chứng minh đã có ngưỡng C định lượng; rubric vẫn cần Đạt/Tiến xác nhận.

## 4. Kích thước, ảnh/XML và checksum

- Development có **62ảnh600×600** và **1ảnh1024×1024: `Japan_000087`**, tất cả decode được, uint8,3kênh; kích thước XML khớp ảnh.
- Không thấy XML Development hỏng, filename sai hoặc bbox D00/D10/D20 không hợp lệ theo giả định VOC1-based inclusive của loader. Bbox được kiểm trên kích thước từng ảnh, không cố định600×600.
- **63/63ảnh và63/63XML Development** khớp từng byte với bản gốc cùng tầng/ID. Đây là dữ liệu raw, không phải ảnh CLAHE/overlay được thay vào split.
- SHA256 trước/sau của **252file đã đọc nội dung** giữ nguyên:126file Development và126bản gốc tương ứng. Metadata size/mtime của **548file dữ liệu** cũng giữ nguyên; không thêm/xóa/đổi file trong dataset.
- Loader TV2 thực tế trả63sample và76box mục tiêu, khớp ID, số GT và kích thước trong manifest audit; ảnh zero-target được giữ.

**Giới hạn:** chưa xác nhận nội dung ảnh/XML của27Evaluation. Phân bố kích thước của toàn90ảnh và trường hợp540×540 nêu trong đặc tả **chưa được kiểm chứng đầy đủ ở lượt này**; không mở Evaluation hoặc bản gốc cùng ID để bổ sung số liệu đó. Stat equality của Evaluation không thay kiểm checksum/nhãn. Việc kiểm nội dung Evaluation, nếu cần, thuộc người chủ trì trước đánh giá chính thức.

## 5. Ba cảnh báo cần giao Đạt/Tiến

| Cảnh báo | Chứng cứ | Cách xử lý hiện tại |
|---|---|---|
| XML gốc dư ở tầng trung bình | `XML_tuong_ung/Tuong_phan_trung_binh/Japan_000225.xml`, không có ảnh cùng ID trong tầng này | Ghi cảnh báo; không ghép nhầm, không xóa XML |
| ID XML gốc xuất hiện ở hai tầng | `Japan_000225.xml` có ở cả thấp/trung bình; split không có trùng ID này | Dùng cặp file theo split/tầng, không glob XML toàn bộ rồi ghép chỉ bằng ID |
| Box ngoài phạm vi không khớp giả định tọa độ | Development tầng trung bình, `Japan_000076.xml`, object index3, **D50**, box `(0,141,47,159)`, ảnh600×600 | `xmin=0` không khớp VOC1-based; loader bỏ qua D50. Không sửa hoặc clamp; Đạt/Tiến xác nhận convention nguồn |

Giả định VOC1-based inclusive →0-based half-open là quy ước hiện tại của baseline, chưa phải chứng minh nguồn RDD dùng convention đó. Cảnh báo D50 không được diễn giải thành lỗi của các box mục tiêu hoặc lý do tự đổi toàn bộ tọa độ.

## 6. Kiểm thử và lệnh thực thi

Đã viết test trước khi tạo công cụ: lượt RED20test thất bại do chưa có implementation. Sau triển khai, review độc lập phát hiện hai điểm cần sửa: alias Evaluation qua symlink/hardlink và manifest rỗng khi XML ghép mơ hồ. Ba regression test thất bại trước sửa; thêm một test va chạm ID khác hoa/thường cũng thất bại trước sửa. Tất cả đã đạt sau sửa.

**Kết quả cuối:**26test audit mới +71test baseline hiện hữu = **97passed,84subtests passed,0failed,0errors,0skipped**. Test audit gồm dữ liệu Development thật và fixture toy chỉ để thử nhánh lỗi; không dùng fixture làm thí nghiệm accuracy. Test chặn đọc Evaluation kiểm cả `Path.open` và `builtins.open`.

Lượt full suite dùng bản sao65file TV2 được đối chiếu SHA256 trong cacheTV3 để temporary fixtures không ghi vào thư mục của An; bản sao/cache test đã dọn. Lệnh, exit code, stdout và hash source được lưu trong JSON kết quả. Không sửa test/baseline/runner của TV2.

| Lệnh / thao tác đã thực thi | Kết quả |
|---|---|
| `TV3/.venv/bin/python -B -m pytest -q --tb=short -p no:cacheprovider TV3/tests/proposed_method/test_dataset_audit.py` | Sau sửa26passed, exit0 |
| Pytest bản sao `TV2/tests` cùng `TV3/tests`, `PYTHONPATH` trỏ bản sao; argv đầy đủ trong JSON | 97passed +84subtests, exit0 |
| `TV3/.venv/bin/python -B TV3/scripts/proposed_method/audit_dataset.py --data-root TV3/Du_lieu_thu_nghiem --output <JSON-tạm-trong-cache-TV3>` | Exit0,0error/3warning; gộp kết quả và log test vào JSON bàn giao, dọn bản tạm |
| `TV3/.venv/bin/python -B TV3/scripts/proposed_method/audit_dataset.py --help` | Exit0 |

Muốn chạy audit lại, dùng đường output mới; CLI từ chối ghi trong dataset hoặc ghi đè file đã có:

```bash
TV3/.venv/bin/python -B TV3/scripts/proposed_method/audit_dataset.py --output TV3/results/dataset_audit/<run_moi>.json
```

Đây là mẫu lệnh với placeholder, không phải lượt đã chạy. Công cụ không tự thay split/nhãn hoặc tạo dữ liệu dẫn xuất.

## 7. File và minh chứng

Chỉ thêm4file có chức năng riêng, tất cả trong TV3:

1. [audit_dataset.py](../../scripts/proposed_method/audit_dataset.py): công cụ chỉ đọc, dùng lại được.
2. [test_dataset_audit.py](../../tests/proposed_method/test_dataset_audit.py):26test, gồm real Development integration.
3. `TV3/reports/proposed_method/dataset_audit.md`: báo cáo chính này, đồng thời giữ checklist/trình tự để không tạo plan/review document riêng.
4. [20261104T172603+0700.json](../../results/dataset_audit/20261104T172603+0700.json): kết quả, manifest63ID, danh sách19zero-target, checksum, code version và log kiểm thử. File runtime được Git bỏ qua; giữ kèm khi bàn giao.

SHA256 JSON: `387211e38d36d8cd7d7f742368617aa2fb350ea71a5927fb3bbd2c0b33b34d70`.

Không có prediction, ảnh P trung gian, CSV metric hoặc metric detector mới. Không tạo P hoặc thay code của An/Tiến/Đạt/Huy trong Yêu cầu2.

## 8. Trạng thái và bước tiếp theo

- [x] Kiểm kê90ảnh/91XML, ba tầng, split63/27 và ID.
- [x] Audit nội dung63Development và bản gốc tương ứng, GT/nhãn ngoài phạm vi, zero-target, kích thước và checksum.
- [x] Đối chiếu loader/split TV2, chạy test và kiểm dữ liệu không đổi.
- [x] Ghi rõ Evaluation chỉ kiểm metadata đường dẫn, không coi phần chưa đọc là đã xác minh.

**Đạt/Tiến:** nhận ba cảnh báo, xác nhận convention XML và rubric C; không tự sửa dữ liệu. **An:** vẫn cần checkpoint A/B/C + hash/metadata để inference/replay thật. **Huy:** cung cấp R01 để đối chiếu P01. Các thiếu hụt này không ngăn hoàn tất audit Development nhưng chưa cho phép nhận P/E1–E4 đã chạy.

Bước kế là **P01** cho phương án đã chốt **YOLOv8-s + CLAHE + Coordinate Attention**: đọc PDF, viết cơ chế, nguồn kế thừa/đóng góp và dự đoán điểm gãy trước code/chạy P. Hạn08/11 theo đặc tả04/11; chưa kiểm Sheet live. Dừng ở Yêu cầu2 trong lượt này.

## 9. Bảo trì chú thích và tài liệu — 04/11/2026

Sau lượt audit trên, bổ sung comment tiếng Việt trước đủ8hàm trong script và24hàm trong test, gồm cả hàm lồng nhau. AST trước/sau giống nhau, không sửa thuật toán hoặc assertion. Lệnh chạy lại thực tế:

```bash
TV3/.venv/bin/python -B -m pytest -q --tb=short -p no:cacheprovider TV3/tests/proposed_method/test_dataset_audit.py
```

Kết quả mới: **26passed trong1.13s,0failed,0skipped, exit0**; đây là suite audit, không phải lượt chạy lại71test baseline. Giữ nguyên JSON kết quả audit gốc và hash lịch sử trong đó. SHA256 file hiện tại sau khi chỉ thêm comment:

- Script: `63a81f91194115197bafc6fb849ae71e34fe5fce48548591bac68837fc91c1d0`.
- Test: `1908a29f755294d7828c517d1d63901f135318ce43e1acf628af2a75c93e2adc`.

Đã gộp hướng dẫn môi trường vào [README](../../README.md#moi-truong), interface vào [báo cáo repository](repository_audit.md#giao-dien), bỏ hai bản tài liệu riêng sau khi cập nhật link. Không đổi nội dung dự đoán P01 hoặc JSON/TSV minh chứng. Không chạy detector/P hay chỉnh dữ liệu gốc trong lượt bảo trì này.
