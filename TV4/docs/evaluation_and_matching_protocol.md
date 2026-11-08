# Giao Thức Đánh Giá và Ghép Nhãn — Phân Hệ TV4
**Người thực hiện:** TV4 (Tiến — Phụ trách Bộ chấm, Runner chung và Thí nghiệm E2)  
**Phạm vi:** Đề tài "Phát hiện vết nứt có độ tương phản thấp trên mặt đường nhựa" — Nhóm Computer Vision 41  
**Trạng thái:** Đã chốt kỹ thuật cho Thực hiện 1 (Milestone M02)  
**Tương thích:** Kế thừa giao thức TV2 (`TV2/docs/detector_protocol.md`), sẵn sàng phục vụ Baseline A/B/C và Phương pháp P (`TV3`).

---

## 1. Bản Chất Dữ Liệu và Lựa Chọn Metric: Bounding Box vs. Segmentation Mask

### 1.1. Bản chất dữ liệu thực tế
* Toàn bộ dữ liệu của đề tài trích xuất từ tập **RDD2022 (Japan)** với định dạng nhãn gốc là **Pascal VOC XML**.
* Trong mỗi tệp XML, các vùng tổn hại mặt đường được gán nhãn thông qua thẻ `<bndbox>` gồm 4 tọa độ: `xmin`, `ymin`, `xmax`, `ymax`.
* **Dữ liệu hoàn toàn KHÔNG có mặt nạ phân đoạn pixel (Segmentation Polygon Mask)** do chuyên gia gán.
* Tất cả các mô hình khảo sát trong nhóm:
  * Baseline A: YOLOv8-n ảnh gốc (Object Detection).
  * Baseline B: YOLOv8-n tiền xử lý CLAHE (Object Detection).
  * Baseline C: Faster R-CNN ResNet50-FPN (Object Detection).
  * Phương pháp đề xuất P: YOLOv8-s + CLAHE + Coordinate Attention trên P3 neck (Object Detection).
  Đều nhận đầu vào là ảnh toàn cảnh (BGR uint8) và xuất ra danh sách **Bounding Boxes** kèm `class_id` và `score`.

### 1.2. Vì sao KHÔNG sử dụng Metric của Mask (Pixel IoU, Dice Score)?
1. **Sự không tương thích về hình học vết nứt:**
   * Vết nứt mặt đường là các cấu trúc hình học cực kỳ thanh mảnh, uốn lượn, diện tích pixel thực tế của vết nứt chỉ chiếm khoảng $1\% - 5\%$ diện tích của bounding box bao quanh nó.
   * Phần còn lại ($95\% - 99\%$) bên trong bounding box thực chất là **kết cấu nền đường nhựa xung quanh (background asphalt texture)**.
2. **Sai lệch nghiêm trọng nếu áp dụng Mask Metric lên Bounding Box:**
   * Nếu dùng hộp chữ nhật làm mask giả định (pseudo-mask) rồi tính **Mask mIoU** hoặc **Dice Coefficient**, giá trị thu được sẽ bị làm loãng hoàn toàn bởi diện tích nền đường, không đo được bản chất vết nứt.
   * Ngược lại, nếu cố gắng sinh mask nhị phân tự động (ví dụ qua phân ngưỡng Otsu/Canny bên trong box) thì độ đo bị phụ thuộc vào thuật toán phân đoạn phụ trợ đó chứ không còn phản ánh trung thực năng lực của detector.
3. **Mục tiêu thực tế trong bảo trì công trình giao thông:**
   * Bài toán kiểm định đường bộ thực tế cần khoanh vùng vị trí đoạn nứt nguy hiểm (Localization & Categorization) để xếp lịch duy tu sửa chữa, tương ứng hoàn toàn với tác vụ **Object Detection**.

### 1.3. Hệ Thống Metric Chuẩn Được Chốt

TV4 chốt sử dụng hệ thống đo lường 2 cấp độ chuẩn mực quốc tế (COCO Detection Benchmark):

#### Cấp 1: Metric xếp hạng đa ngưỡng (Ranking / Detector Quality)
* **$mAP@0.5$ (mAP50) — Metric chính (Primary Metric):**
  * Đo diện tích dưới đường cong Precision-Recall tại ngưỡng trùng khớp $IoU = 0.50$ trên 101 điểm nội suy recall ($R_{101}$ theo chuẩn COCO).
  * Phản ánh chính xác khả năng phát hiện đúng vị trí vết nứt mà không bị quá khắt khe bởi biên hộp (vốn có sai số do người gán nhãn manual trên ảnh thực tế).
* **$mAP@0.5:0.95$ (mAP50-95) — Metric phụ (Secondary Metric):**
  * Trung bình mAP trên 10 ngưỡng IoU từ $0.50$ đến $0.95$ (bước nhảy $0.05$).
  * Đo độ khít và độ chính xác định vị hình học của bounding box.
* **Quy tắc gộp dự đoán (Global Pooling):**
  * Toàn bộ dự đoán của các ảnh trong tập/tầng được gom lại thành một pool duy nhất để tính đường cong PR, **không lấy trung bình cộng của từng ảnh riêng lẻ** (tránh sai lệch do ảnh có số lượng box chênh lệch lớn).
  * Điểm toàn tập (`ALL`) được tính bằng cách gộp tất cả dự đoán toàn tập, không lấy trung bình 3 tầng.

#### Cấp 2: Metric điểm vận hành cố định (Operational Point Metrics)
Tại một điểm cắt độ tin cậy cố định $\tau_{conf}$ (được xác định qua bước Calibration trên tập Development, ví dụ A=0.15, B=0.05, C=0.10) và ngưỡng $\tau_{IoU} = 0.5$:
* **Precision (Độ chính xác):** 
  $$Precision = \frac{TP}{TP + FP}$$
* **Recall (Độ bao phủ / Khả năng bắt vết nứt):**
  $$Recall = \frac{TP}{TP + FN}$$
* **F1-Score (Trung bình điều hòa):**
  $$F1 = \frac{2 \cdot Precision \cdot Recall}{Precision + Recall} = \frac{2 \cdot TP}{2 \cdot TP + FP + FN}$$

---

## 2. Quy Tắc Ghép Nhãn (Matching Rules) & Xác Định TP, FP, FN

Mô hình kiểm định thực hiện phép ghép hình học theo cơ chế **Tham lam dựa trên độ tin cậy (Greedy Confidence-ordered Matching)** với nguyên tắc **Một-Một (One-to-One Matching)**.

### 2.1. Không gian nhãn mục tiêu (Class Scope)
Chỉ thực hiện ghép nhãn trên **3 lớp mục tiêu bắt buộc**:
* `0`: **`D00`** (Vết nứt dọc - Longitudinal Crack)
* `1`: **`D10`** (Vết nứt ngang - Transverse Crack)
* `2`: **`D20`** (Vết nứt lưới / da cá sấu - Alligator Crack)

> [!IMPORTANT]
> **Quy tắc bảo toàn lớp (Class-aware):** Không bao giờ ghép chéo lớp. Một dự đoán lớp $C_i$ chỉ có thể ghép với Ground Truth thuộc đúng lớp $C_i$. Nếu một dự đoán có $IoU \ge 0.5$ với một GT lớp khác, nó vẫn bị coi là ghép trượt!

### 2.2. Thuật toán ghép nhãn chi tiết (Matching Algorithm)

Đối với mỗi ảnh trong tập đánh giá:
1. **Lọc ngưỡng tin cậy:** Lọc tất cả các dự đoán có $score \ge \tau_{conf}$. Các dự đoán có $score < \tau_{conf}$ bị loại bỏ khỏi tính toán P/R/F1.
2. **Sắp xếp ưu tiên:** Sắp xếp các dự đoán hợp lệ theo thứ tự giảm dần của $score$. Nếu điểm bằng nhau, giữ thứ tự ban đầu.
3. **Khởi tạo trạng thái:**
   * Mọi hộp Ground Truth (GT) của ảnh được gán trạng thái `unmatched`.
   * Danh sách `TP`, `FP`, `FN` được khởi tạo rỗng.
4. **Duyệt từng dự đoán (Greedy Assignment):**
   * Với dự đoán $P_k$ có lớp $c_k$:
     * Tìm tất cả các $GT_j$ thỏa mãn đồng thời:
       1. Cùng lớp ($class(GT_j) == c_k$).
       2. Chưa bị ghép (`status == unmatched`).
     * Tính $IoU(P_k, GT_j)$ với tất cả các $GT_j$ ứng viên.
     * Tìm $GT_{best}$ có giá trị $IoU$ lớn nhất: $IoU_{max} = \max_j IoU(P_k, GT_j)$.
     * **Phân định kết quả:**
       * Nếu $IoU_{max} \ge \tau_{IoU}$ (mặc định $0.5$):
         * Đánh dấu $P_k$ là **True Positive (TP)**.
         * Chuyển trạng thái $GT_{best}$ thành `matched`.
       * Nếu không có ứng viên nào hoặc $IoU_{max} < \tau_{IoU}$:
         * Đánh dấu $P_k$ là **False Positive (FP)**.
5. **Xác định False Negative (FN):**
   * Sau khi duyệt hết tất cả dự đoán, mọi hộp Ground Truth thuộc 3 lớp mục tiêu vẫn ở trạng thái `unmatched` được đánh dấu là **False Negative (FN)**.

### 2.3. Đẳng thức bảo toàn Ground Truth
Thuật toán đảm bảo chặt chẽ nguyên lý bảo toàn:
$$N_{GT} = TP + FN$$
Trong đó $N_{GT}$ là tổng số hộp nhãn mục tiêu hợp lệ trong ảnh.

---

## 3. Xử Lý Dự Đoán Trùng Lặp (Duplicate Predictions)

### 3.1. Hiện tượng dự đoán trùng lặp trong Object Detection
Trên thực tế, khi phát hiện vết nứt, một mô hình detector có thể đưa ra nhiều bounding box chồng lấn lên cùng một vết nứt thực tế (do hậu xử lý NMS chưa triệt để, hoặc do mô hình nhận diện từng đoạn nứt nhỏ nối tiếp nhau).

### 3.2. Quy tắc xử lý chuẩn
Theo nguyên tắc **Một-Một (One-to-One Matching)**:
1. Dự đoán có **điểm tin cậy cao nhất** thỏa mãn $IoU \ge 0.5$ sẽ được ghép với GT và được tính là **TP**.
2. **Tất cả các dự đoán còn lại** bao phủ cùng GT đó (dù có $IoU \ge 0.5$ với GT) đều bị xem là **dự đoán dư thừa và bị phạt là False Positive (FP)**.

### 3.3. Lý giải kỹ thuật & Ý nghĩa thực tiễn
* **Tránh hiện tượng "spam box" tăng điểm ảo:** Nếu không phạt các box trùng lặp, một mô hình có thể tạo ra hàng chục box xung quanh một vết nứt để "bao vây" nhằm nâng cao xác suất trúng mà không bị trừng phạt.
* **Ý nghĩa kiểm định đường bộ:** Trong bảo trì hạ tầng giao thông, mỗi vết nứt thực tế chỉ cần 1 báo cáo định vị. Việc hệ thống sinh ra 3 - 4 cảnh báo trùng lặp tại cùng 1 vị trí sẽ làm sai lệch khối lượng hư hỏng cần duy tu, gây lãng phí nhân lực và chi phí thẩm định của đơn vị quản lý đường bộ.

---

## 4. Xử Lý Ảnh Không Có Nhãn Mục Tiêu (Zero-Target / Negative Images)

### 4.1. Thực tế phân bố trên bộ dữ liệu
Trong 63 ảnh tập Development:
* Có **44 ảnh dương (Positive Images)** chứa ít nhất một vết nứt mục tiêu (tổng cộng 76 box D00/D10/D20).
* Có **19 ảnh âm (Negative / Zero-target Images)** hoàn toàn không chứa bất kỳ vết nứt D00, D10, D20 nào (chiếm tỷ lệ $30.16\%$).
  * Tầng thấp: 7 ảnh âm.
  * Tầng trung bình: 2 ảnh âm.
  * Tầng cao: 10 ảnh âm.

### 4.2. Quy tắc đánh giá bắt buộc
1. **Tuyệt đối KHÔNG loại bỏ ảnh âm khỏi tập đánh giá:**
   * Ảnh âm là bài kiểm tra cốt lõi để đo lường khả năng chống chịu nhiễu nền của mô hình (ví dụ: vết vá đường cũ, bóng cây, vệt nước, vết dầu, mối nối bê tông nhựa).
2. **Quy tắc phân định TP, FP, FN trên ảnh âm ($N_{GT} = 0$):**
   * Vì $N_{GT} = 0$, hiển nhiên $FN = 0$ (không có mục tiêu để bỏ sót).
   * **Nếu mô hình không đưa ra dự đoán nào:**
     * $TP = 0, FP = 0, FN = 0$.
     * Đây là trường hợp **True Negative hoàn hảo** (ảnh sạch được nhận diện chính xác là sạch).
   * **Nếu mô hình đưa ra $K$ dự đoán ($K \ge 1$ có $score \ge \tau_{conf}$):**
     * Không có GT nào để ghép $\rightarrow$ **Toàn bộ $K$ dự đoán đều bị tính là FP ($FP = K, TP = 0$)**.
3. **Chỉ số theo dõi chuyên biệt:**
   * TV4 bổ sung trường chỉ số: **`fp_on_negative_images`** (Số cảnh báo giả trên ảnh âm).
   * Chỉ số này giúp nhóm chẩn đoán ngay lập tức xem phương pháp P hay tiền xử lý CLAHE có làm tăng đột biến cảnh báo giả trên mặt đường sạch hay không.
4. **Tác động lên mAP:**
   * Toàn bộ các FP trên ảnh âm được gom vào tập dự đoán chung để tính COCO mAP. Chúng làm tăng mẫu số của Precision tại các mức Recall, kéo đường cong PR đi xuống, đảm bảo mô hình nhiều báo động giả sẽ bị trừng phạt định lượng rõ ràng.

---

## 5. Xử Lý Các Nhãn Ngoài Phạm Vi (Out-of-Scope Labels)

Trong tệp XML gốc của RDD2022 Japan có các nhãn phụ:
* `D40`: Vạch kẻ đường mờ / hư hỏng (Lane line blur).
* `D43`: Vạch sang đường cho người đi bộ mờ (Crosswalk blur).
* `D44`: Vạch sơn đỗ xe / ranh giới khác mờ.
* `D50`: Nắp cống / khe co giãn / mối nối cầu (Manhole / expansion joint).

### Quy định xử lý:
1. **Lọc bỏ trước khi đánh giá:** Loader của TV4 tự động loại bỏ các nhãn này ra khỏi tập Ground Truth mục tiêu.
2. **Không đổi tên nhãn:** Tuyệt đối không gộp các hư hỏng này vào lớp vết nứt.
3. **Trừng phạt nếu dự đoán nhầm:** Nếu mô hình detector dự đoán nhầm nắp cống hoặc vạch kẻ đường thành D00/D10/D20, do vị trí đó không có GT vết nứt, dự đoán đó sẽ tự động bị tính là **False Positive (FP)**.

---

## 6. Đánh Giá Phân Tầng Theo Thách Thức C (Stratified Evaluation)

Theo yêu cầu của đề bài (Mục 2 & Mục 6 trong `debai.md`), toàn bộ kết quả của các thí nghiệm E1–E4 bắt buộc phải được báo cáo phân tầng theo cường độ của thách thức C:

| Tên tầng | Tiêu chí phân tầng C | Số ảnh Dev | Số ảnh Eval (Khóa) |
| :--- | :--- | :---: | :---: |
| **`Tuong_phan_thap`** | Độ tương phản giữa vết nứt và mặt đường cực thấp (chiều khó chính C) | 21 | 9 |
| **`Tuong_phan_trung_binh`** | Độ tương phản trung bình, vết nứt quan sát được tương đối rõ | 21 | 9 |
| **`Tuong_phan_cao`** | Vết nứt đen nổi rõ trên nền đường sáng màu | 21 | 9 |
| **`ALL`** | Toàn bộ tập dữ liệu (Pooled toàn diện) | 63 | 27 |

### Yêu cầu cấu trúc đầu ra của bộ chấm TV4:
Mỗi lượt chấm phải trả về 4 khối thông tin:
1. **`overall`**: Thống kê tổng hợp toàn bộ tập ảnh.
2. **`by_stratum`**: Thống kê chi tiết riêng biệt cho từng tầng (`Tuong_phan_thap`, `Tuong_phan_trung_binh`, `Tuong_phan_cao`).
3. **`by_class`**: Thống kê chi tiết riêng biệt cho từng lớp `D00`, `D10`, `D20` trong từng tầng.
4. **`per_image`**: Bảng dữ liệu chi tiết của từng ảnh (phục vụ vẽ biểu đồ phân tán và trích xuất ít nhất 3 ca lỗi tiêu biểu cho E1).

---

## 7. Kết Luận Bàn Giao Thực Hiện 1
Giao thức đánh giá và ghép nhãn này chính thức được khóa làm chuẩn mực đo lường duy nhất cho toàn bộ nhóm (TV1, TV2, TV3, TV4, TV5). Mọi so sánh giữa Baseline A/B/C và Phương pháp P đều phải tuân thủ nghiêm ngặt bộ quy tắc này.
