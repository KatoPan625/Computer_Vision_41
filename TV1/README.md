# TV1 --- Trần Như Đạt

**Phụ trách:** Trần Như Đạt\
**Dự án:** `Computer_Vision_41`\
**Phạm vi:** Hồ sơ dữ liệu, thí nghiệm E3 (inference-time ablation) và
biên tập báo cáo/slide thuộc phạm vi TV1.

## 1. Giới thiệu

Thư mục `TV1` lưu trữ tài liệu và sản phẩm bàn giao do thành viên 1 phụ
trách:

-   Mô tả nguồn dữ liệu, cấu trúc dữ liệu và giấy phép sử dụng.
-   Ghi nhận tiêu chí phân tầng độ tương phản.
-   Mô tả quy ước nhãn và annotation.
-   Lưu script, kết quả và phân tích thí nghiệm E3.
-   Tổng hợp nội dung báo cáo và slide thuộc phạm vi được phân công.

TV1 không phải bản sao của toàn bộ source code, dữ liệu hoặc checkpoint
của dự án. Các thành phần do TV2, TV3 và TV4 quản lý được tham chiếu tại
vị trí tương ứng.

## 2. Cấu trúc thư mục

Cấu trúc TV1 trong nhánh sạch:

``` text
TV1/
├── README.md
├── DATA_DOCUMENTATION_TV1_revised.md
├── CODE_GUIDE_TV1.md
├── Bao_cao_ket_qua_E3_inference_time_ablation_D04.docx
├── run_e3_ablation.py
├── run_p_inner_validation.py
└── results/
    └── e3/
        └── evaluation/
            ├── e3_comparison.csv
            └── e3_run_manifest.json
```

Dữ liệu ảnh/XML được chia sẻ qua Drive theo thống nhất của nhóm, không
được commit vào nhánh này. Khi thêm hoặc di chuyển file bàn giao, cập
nhật README để phản ánh đúng nội dung đã commit.

## 3. Hồ sơ dữ liệu

Tài liệu mô tả chi tiết:

-   [`DATA_DOCUMENTATION_TV1_revised.md`](DATA_DOCUMENTATION_TV1_revised.md)

Tài liệu này trình bày cấu trúc dữ liệu, nguồn dataset, giấy phép, phân
tầng tương phản, nhãn, annotation, chia tập và cấu hình tiền xử lý.
Những thông tin chưa được xác minh phải tiếp tục được đánh dấu để đối
chiếu với nguồn gốc trước khi công bố.

**Nguyên tắc quản lý dữ liệu:**

-   Giữ nguyên ảnh và XML gốc.
-   Không chia sẻ lại hoặc chỉnh sửa dữ liệu gốc khi ghép các phần của
    nhóm.
-   Ảnh/XML dung lượng lớn được chia sẻ riêng theo thống nhất của nhóm,
    không tự ý commit lên Git.
-   Chỉ ghi giấy phép và điều kiện sử dụng sau khi xác nhận đúng bản dữ
    liệu nhóm đang sử dụng.

## 4. Thí nghiệm E3 --- Inference-time ablation

### 4.1. Mục tiêu

E3 đánh giá ảnh hưởng của hai thành phần CLAHE và Coordinate Attention
(CA) trong phương pháp P bằng cách bật/tắt từng thành phần ở giai đoạn
suy luận.

**Đây là inference-time ablation:** các cấu hình sử dụng cùng một
checkpoint P đã huấn luyện; thành phần được bật/tắt trong quá trình
inference. Không huấn luyện lại mô hình riêng cho từng cấu hình.

### 4.2. Các cấu hình

  Cấu hình    CLAHE   Coordinate Attention
  ----------- ------- ----------------------
  Full        Bật     Bật
  CLAHE OFF   Tắt     Bật
  CA OFF      Bật     Tắt
  Both OFF    Tắt     Tắt

Các cấu hình được chạy trên cùng tập Evaluation gồm 27 ảnh, chia đều 9
ảnh mỗi tầng tương phản. Confidence threshold được hiệu chỉnh trên
inner-validation và sử dụng ở mức `0.30` cho phép so sánh tại ngưỡng cố
định.

### 4.3. Kết quả tóm tắt

  Cấu hình      mAP@0.5   mAP@0.5:0.95   Precision    Recall        F1
  ----------- --------- -------------- ----------- --------- ---------
  Full          0.03266        0.01612     0.33333   0.04762   0.08333
  CLAHE OFF     0.06912        0.03614           0         0         0
  CA OFF        0.00790        0.00392     0.02521   0.07143   0.03727
  Both OFF      0.00870        0.00456           0         0         0

**Nhận xét ngắn:**

-   Full có Precision và F1 cao nhất trong bốn cấu hình tại confidence
    threshold `0.30`.
-   CLAHE OFF có mAP cao nhất nhưng Precision, Recall và F1 tại ngưỡng
    cố định đều bằng 0. Điều này cho thấy mAP và các chỉ số tại một
    confidence threshold phản ánh những khía cạnh đánh giá khác nhau.
-   CA OFF và Both OFF có kết quả F1 thấp hơn Full trong lần chạy này.
-   Kết quả chỉ phản ánh tập Evaluation và thiết lập thực nghiệm đã sử
    dụng; không nên khái quát thành kết luận tuyệt đối ngoài phạm vi thí
    nghiệm.

### 4.4. Thiết lập thực nghiệm

-   Inner-validation: 18 ảnh, 6 ảnh mỗi tầng tương phản.
-   Evaluation: 27 ảnh, 9 ảnh mỗi tầng tương phản.
-   Seed chia tập: `42`.
-   Confidence threshold được chọn trên inner-validation: `0.30`.
-   Các cấu hình ablation dùng chung checkpoint P; không huấn luyện lại
    riêng từng cấu hình.

## 5. Script và cách chạy

Giải thích chi tiết luồng hoạt động, các file đầu vào/đầu ra và cách
chạy lại an toàn được ghi trong
[`CODE_GUIDE_TV1.md`](CODE_GUIDE_TV1.md).

Các script E3 có thể phụ thuộc vào source của TV3, công cụ của TV4, dữ
liệu và split file do các thành viên quản lý. Chạy lệnh từ thư mục gốc
repository, trừ khi hướng dẫn của script yêu cầu khác.

Ví dụ:

``` bash
python TV1/run_p_inner_validation.py
python TV1/run_e3_ablation.py
```

Lệnh hiệu chỉnh threshold đã sử dụng:

``` bash
python TV4/calibrate_p.py --predictions TV1/results/e3/predictions_p_val.json --output TV1/results/e3 --data-root TV1/Du_lieu_thu_nghiem --split-json TV2/reports/tv2_development/split.json
```

Trước khi chạy, cần kiểm tra:

1.  Các thư mục và file dữ liệu tồn tại đúng đường dẫn.
2.  Split file của TV2 có sẵn và đúng phiên bản đã thống nhất.
3.  Source/phương pháp P của TV3 có sẵn.
4.  Checkpoint P đúng phiên bản đã thống nhất được cung cấp ở vị trí
    script yêu cầu.
5.  Môi trường Python đã cài các thư viện theo hướng dẫn chung của dự
    án.

Không commit checkpoint/weights dung lượng lớn lên Git nếu nhóm đã thống
nhất chia sẻ riêng.

## 6. Sản phẩm bàn giao

Cập nhật danh sách theo các file thực tế đã được đưa lên repository:

- [x] `DATA_DOCUMENTATION_TV1_revised.md` --- hồ sơ mô tả dữ liệu.
- [x] Script tạo dự đoán inner-validation (`run_p_inner_validation.py`).
- [x] Script chạy E3 ablation (`run_e3_ablation.py`).
- [x] Bảng tổng hợp kết quả E3 (`results/e3/evaluation/e3_comparison.csv`).
- [x] Manifest và ngưỡng đã khóa (`results/e3/evaluation/e3_run_manifest.json`, `results/e3/selection_p.json`).
- [x] Báo cáo E3 D04 với bảng theo tầng tương phản và biểu đồ cột (`Bao_cao_ket_qua_E3_inference_time_ablation_D04.docx`).
- [ ] Nội dung slide thuộc phạm vi TV1.

Bản cuối của báo cáo E3 là `Bao_cao_ket_qua_E3_inference_time_ablation_D04.docx`. File `Bao_cao_ket_qua_E3_inference_time_ablation.docx` (không có hậu tố `_D04`) là bản cũ, chỉ giữ để tham khảo; khi ghép báo cáo D05 dùng bản `_D04`.

Chỉ đánh dấu hoàn thành những mục đã có file thực tế và đã được thống
nhất bàn giao.

## 7. Phụ thuộc và phân chia trách nhiệm

| Nội dung | Tham chiếu | Ghi chú |
| --- | --- | --- |
| Baseline và số liệu nền | TV2 | Tham chiếu kết quả hiện có; không tự ý sửa |
| Source/phương pháp P và checkpoint | TV3 | Weights chia sẻ riêng theo quy định nhóm |
| Công cụ hiệu chỉnh threshold | TV4 | Sử dụng inner-validation |
| Hồ sơ dữ liệu, E3, báo cáo/slide thuộc phạm vi TV1 | TV1 | Trần Như Đạt phụ trách |

Nếu cần chỉnh sửa file do thành viên khác phụ trách, cần trao đổi và
thống nhất phiên bản trước khi thay thế hoặc cập nhật lên nhánh chung.

## 8. Git và quy trình cộng tác

-   Đọc hướng dẫn push/pull trong `CONTRIBUTING` ở thư mục gốc
    repository.
-   Nhánh gợi ý cho TV1: `tv1/data-ablation`.
-   Chỉ commit tài liệu, script và kết quả mà nhóm thống nhất lưu trên
    Git.
-   Không commit ảnh/XML lớn, checkpoint hoặc weights nếu nhóm quy định
    chia sẻ riêng.
-   Không đưa file tạm, cache, log cá nhân hoặc bản sao dữ liệu gốc lên
    repository.

------------------------------------------------------------------------

*Cập nhật README khi cấu trúc thư mục, đường dẫn, script hoặc sản phẩm
bàn giao thay đổi.*
