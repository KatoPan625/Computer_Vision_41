# DATA\_DOCUMENTATION --  (Trần Như Đạt)

> \*\*Phạm vi:\*\* Hồ sơ mô tả dữ liệu và phần bàn giao E3 do Trần Như Đạt phụ trách
> trong dự án `Computer\_Vision\_41`.
>
> \*\*Nguyên tắc:\*\* Chỉ mô tả thông tin đã được đối chiếu với cấu trúc dữ
> liệu, mã kiểm tra, cấu hình thực nghiệm hoặc tài liệu nguồn. Những nội
> dung chưa thể xác nhận được ghi rõ bên dưới.

## 1\. Vị trí và cấu trúc dữ liệu

Thư mục dữ liệu do Trần Như Đạt quản lý:

``` text
TV1/
└── Du\_lieu\_thu\_nghiem/
```

Các nhóm thư mục đã được ghi nhận:

* `Chia\_tap\_du\_lieu/Development/`: ảnh JPG được sắp xếp theo ba tầng
tương phản.
* `Chia\_tap\_du\_lieu/Development/XML\_tuong\_ung/`: annotation XML tương
ứng, cũng được sắp xếp theo tầng.
* `Anh\_kiem\_tra\_bbox/`: ảnh phục vụ kiểm tra bounding box.
* `Anh\_tien\_xu\_ly\_CLAHE/`: ảnh liên quan đến bước tiền xử lý CLAHE.

Ví dụ cặp ảnh -- annotation:

``` text
Chia\_tap\_du\_lieu/
└── Development/
    ├── Tuong\_phan\_trung\_binh/
    │   └── Japan\_000018.jpg
    └── XML\_tuong\_ung/
        └── Tuong\_phan\_trung\_binh/
            └── Japan\_000018.xml
```

Tên và đường dẫn thực tế cần được giữ đúng như trong repository. Không
đổi tên hoặc di chuyển ảnh/XML gốc khi tích hợp các phần của nhóm.

## 2\. Nguồn dữ liệu, xuất xứ và giấy phép

Tên file ảnh có tiền tố quốc gia, ví dụ `Japan\_...`; các mã lớp `D00`,
`D10`, `D20` và định dạng annotation PASCAL VOC phù hợp với quy ước của
**RDD2022 -- The multi-national Road Damage Dataset released through
CRDDC 2022**.

Tài liệu nguồn RDD2022 mô tả dữ liệu ảnh đường bộ từ nhiều quốc gia,
trong đó có Nhật Bản; ảnh và annotation của tập train được cung cấp dưới
dạng JPG và XML theo định dạng PASCAL VOC.

* **Dataset nguồn có khả năng tương ứng:** RDD2022.
* **Kho mã nguồn chính thức:**
https://github.com/sekilab/RoadDamageDetector
* **Trang Figshare của bộ dữ liệu:**
https://figshare.com/articles/dataset/RDD2022\_-\_The\_multi-national\_Road\_Damage\_Dataset\_released\_through\_CRDDC\_2022/21431547
* **Bài báo mô tả dataset:** https://doi.org/10.1002/gdj3.260

## 3\. Phân tầng độ tương phản

Dữ liệu được chia thành ba tầng:

Tên thư mục               Mức tương phản

\---

`Tuong\_phan\_thap`         Thấp
`Tuong\_phan\_trung\_binh`   Trung bình
`Tuong\_phan\_cao`          Cao

Theo mô tả quy trình phân loại đã được trao đổi trong nhóm, việc phân
tầng được thực hiện **thủ công dựa trên quan sát sự khác biệt về độ sáng
và màu sắc giữa vết nứt với mặt đường xung quanh**.

Diễn giải định tính: - **Tương phản thấp:** vết nứt khó phân biệt với
nền đường do khác biệt độ sáng/màu sắc nhỏ. - **Tương phản trung bình:**
vết nứt có thể nhận biết nhưng độ khác biệt với nền chưa thật rõ. -
**Tương phản cao:** vết nứt nổi bật, dễ phân biệt hơn với nền đường.

Đây là mô tả định tính, không phải các ngưỡng đo lường định lượng. Không
có căn cứ hiện tại để công bố ngưỡng số cụ thể, công thức tương phản
hoặc một chỉ số tự động dùng để chia tầng. Nếu báo cáo yêu cầu tiêu chí
tái lập chính xác, nhóm cần bổ sung hướng dẫn phân loại gốc hoặc quy
trình thống nhất giữa người gán tầng.

Để mô tả định lượng các tầng đã chia mà không thay đổi nhãn tầng, có thể
tính chênh lệch độ sáng kênh L trong không gian LAB cho từng ảnh:

``` text
ΔL = |mean(L pixels inside a ground-truth box)
      - mean(L pixels outside that box)|
```

Chỉ tính trên các ảnh và box annotation hiện có; sau đó tổng hợp trung vị
và khoảng tứ phân vị theo nhãn tầng đã gán sẵn. Đây là chỉ số mô tả để
đối chiếu các tầng, không phải ngưỡng phân loại, không dùng để gán lại
tầng và không thay thế quy trình phân tầng thủ công. Box chứa cả vùng
nền trong hộp nên ΔL chỉ là proxy độ sáng, không phải phép đo thuần
riêng biệt của vết nứt.

Tính thử trên 90 ảnh hiện có (30 ảnh mỗi tầng), chỉ với các ảnh có box
thuộc các lớp `D00`, `D10`, `D20`. Mỗi ảnh được biểu diễn bằng trung vị
ΔL của các box; bảng dưới tổng hợp trung vị và IQR giữa các ảnh trong
từng tầng. L trong phép tính OpenCV có miền 0–255.

| Tầng đã gán | Ảnh có box / không có box | Trung vị ΔL | IQR |
| --- | ---: | ---: | ---: |
| Tương phản thấp | 22 / 8 | 36.50 | 28.22–56.89 |
| Tương phản trung bình | 27 / 3 | 32.41 | 15.25–57.51 |
| Tương phản cao | 15 / 15 | 16.31 | 13.93–24.72 |

Các ảnh không có box thuộc ba lớp trên không được tính vào thống kê ΔL.
Thứ tự số đo không tăng theo tên tầng; do box chứa nền và phép đo phụ
thuộc toàn cảnh ảnh, kết quả này chỉ là mô tả hạn chế, tuyệt đối không
dùng để đổi nhãn tầng hay chọn lại tập Evaluation.

## 4\. Quy ước nhãn và annotation

### 4.1. Các lớp được sử dụng

Trong bộ dữ liệu/pipeline hiện tại, ba lớp được giữ lại và ánh xạ như
sau:

&#x20;   Class ID trong pipeline Mã nhãn   Ý nghĩa

\---

&#x20;                         0 `D00`     Vết nứt dọc (Longitudinal crack)
                          1 `D10`     Vết nứt ngang (Transverse crack)
                          2 `D20`     Vết nứt dạng mai rùa/lưới (Alligator crack)


Các ý nghĩa lớp trên theo bảng phân loại của RDD2022. Pipeline của nhóm
sử dụng ba lớp `D00`, `D10`, `D20`; không đưa các lớp khác của bộ
RDD2022 vào ánh xạ E3 hiện tại.

### 4.2. Cấu trúc XML

Mã kiểm tra dataset của nhóm đọc annotation theo cấu trúc PASCAL VOC,
với các trường chính:

* `filename`: tên ảnh tương ứng.
* `size/width`, `size/height`: chiều rộng và chiều cao ảnh.
* `object`: mỗi đối tượng được gán nhãn.
* `object/name`: mã lớp, ví dụ `D00`, `D10`, `D20`.
* `object/bndbox`: hộp giới hạn gồm `xmin`, `ymin`, `xmax`, `ymax`.

### 4.3. Quy ước tọa độ bounding box

Annotation XML nguồn theo quy ước PASCAL VOC:

* Tọa độ nguyên theo pixel.
* Tọa độ bắt đầu từ 1 (1-based).
* Biên phải và biên dưới được tính bao gồm (inclusive).

Khi chuyển sang quy ước nội bộ của loader/pipeline, tọa độ được đổi sang
0-based, half-open:

``` text
x1 = xmin - 1
y1 = ymin - 1
x2 = xmax
y2 = ymax
```

Do đó, box nội bộ có dạng `\[x1, y1, x2, y2]`, với miền tọa độ tương ứng
`\[x1, x2)` và `\[y1, y2)`. Không áp dụng phép trừ 1 lần nữa nếu box đã
được chuyển đổi bởi loader.

### 4.4. Kiểm tra tính hợp lệ

Script kiểm tra dataset xác minh: - XML đọc được và có cấu trúc hợp
lệ. - Tên ảnh trong XML khớp với tên file ảnh. - Kích thước trong XML
khớp với kích thước ảnh thực tế. - Có trường `object`, tên lớp và
`bndbox` với bốn tọa độ nguyên. - Bounding box nằm trong kích thước ảnh
và có thứ tự tọa độ hợp lệ. - Ảnh và XML được ghép cặp theo tên file
(stem).

Script kiểm tra không chỉnh sửa ảnh/XML gốc. Các báo cáo kiểm tra được
xuất riêng.

## 5\. Chia tập phục vụ thực nghiệm

Thông tin đã xác nhận trong quy trình thực nghiệm của nhóm:

* Bộ dữ liệu được tổ chức thành ba tầng tương phản, mỗi tầng ban đầu
có 30 ảnh (tổng cộng 90 ảnh trong bộ dữ liệu thực nghiệm đã mô tả).
* Tệp cấu hình chia tập Development được tham chiếu tại
`TV2/reports/tv2\_development/split.json`.
* Seed chia tập: `42`.
* Development gồm 45 ảnh train và 18 ảnh inner-validation.
* Inner-validation có 6 ảnh mỗi tầng tương phản (`val\_per\_tier: 6`).
* Đã kiểm tra đủ ảnh JPG và XML tương ứng cho 18/18 ảnh
inner-validation.
* Tập Evaluation dùng trong E3 gồm 27 ảnh, chia đều 9 ảnh mỗi tầng
tương phản.

`split.json` do TV2 quản lý; TV1 tham chiếu tệp này và không tự
tạo/chỉnh sửa một danh sách chia tập khác. Khi báo cáo số lượng ảnh, cần
nêu rõ đang nói đến toàn bộ bộ dữ liệu, Development hay Evaluation để
tránh cộng trùng.

## 6\. Tiền xử lý CLAHE trong phương pháp P

Trong cấu hình phương pháp P dùng cho E3:

* CLAHE được áp dụng trên kênh L của không gian màu LAB.
* `clipLimit = 2.0`.
* `tile\_grid\_size = (8, 8)`.

`PDetector.predict()` nhận ảnh đầu vào BGR `uint8`, kích thước
`H × W × 3`. Không áp dụng CLAHE thêm một lần bên ngoài pipeline trước
khi gọi hàm này.

Đây là thông tin cấu hình phương pháp P trong thực nghiệm, không phải
một thao tác làm thay đổi dữ liệu ảnh/XML gốc.

## 7\. Phạm vi bàn giao của Trần Như Đạt

* Giữ nguyên ảnh/XML gốc tại vị trí dữ liệu đã thống nhất.
* Bàn giao mô tả nguồn dữ liệu, phân tầng tương phản và quy ước
nhãn/annotation.
* Bàn giao script E3, bảng kết quả, biểu đồ và phần phân tích do TV1
phụ trách.
* Baseline và số liệu nền hiện có được tham chiếu từ TV2.
* Checkpoint/weights dung lượng lớn được chia sẻ riêng theo quy ước
nhóm, không tự ý commit lên Git.

## Tài liệu tham khảo

1. Arya, D. et al. (2024). *RDD2022: A multi-national image dataset for
automatic road damage detection*. Geoscience Data Journal.
https://doi.org/10.1002/gdj3.260
2. Kho mã nguồn RDD2022 của Sekilab:
https://github.com/sekilab/RoadDamageDetector
3. Trang dữ liệu RDD2022 trên Figshare:
https://figshare.com/articles/dataset/RDD2022\_-\_The\_multi-national\_Road\_Damage\_Dataset\_released\_through\_CRDDC\_2022/21431547

\---

*Tài liệu mô tả trạng thái thông tin đã đối chiếu tại thời điểm bàn
giao. Những nội dung liên quan đến nguồn và giấy phép phải được xác nhận
trên đúng bản dữ liệu mà nhóm sử dụng trước khi phát hành hoặc phân phối
lại dữ liệu.*
