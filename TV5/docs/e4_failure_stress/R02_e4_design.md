# R02 — Thiết Kế Thí Nghiệm E4 và Tiêu Chí Xác Định Điểm Gãy (Failure Boundary)
**Người thực hiện:** TV5 (Trần Gia Huy)  
**Môn học:** Xử lý ảnh và Thị giác máy tính (121036) — Nhóm 41  
**Đề tài:** Phát hiện vết nứt có độ tương phản thấp trên mặt đường nhựa  
**Mã công việc liên quan:** P01, M03, R02, R03, YC10  
**Đối tượng bàn giao / phối hợp:** TV3 (Khôi), TV4 (Tiến), TV1 (Đạt)  

---

## 1. Mục tiêu và Ý nghĩa của Thí nghiệm E4

Theo quy định đánh giá Bài tập lớn (Mục 6 và Mục 8 trong tài liệu hướng dẫn môn học):
* **E4 (Kiểm tra điểm không hoạt động / hoạt động kém):** Nhóm không chỉ chứng minh phương pháp $P$ giải quyết được thách thức $C$, mà bắt buộc phải kiểm tra giới hạn chịu đựng của phương pháp — tìm ra "ngưỡng gãy" (breakdown boundary) nơi mà $P$ ngừng hoạt động hoặc suy giảm hiệu năng nghiêm trọng.
* **Nguyên tắc khoa học:** Thách thức $C$ phải được gia tăng cường độ một cách có kiểm soát (controlled stress test) mà không làm biến dạng các chiều khó khác (không tự ý thêm nhiễu hạt, không xoay méo hình học hay làm mờ). Điểm gãy quan sát được từ thực nghiệm phải được đối chiếu trực tiếp với **Dự đoán điểm gãy đã đăng ký trước tại P01 (Mục 8 - Giả thuyết H3)**.

Tài liệu này phê duyệt và chuẩn hóa quy trình stress test tương phản do TV3 (Khôi) đề xuất tại mục 6.3 trong `P01_theory.md`, thiết lập cơ sở toán học và tiêu chí vận hành định lượng cho E4.

---

## 2. Mô hình hóa Thách thức $C$ và Quy trình Stress Test

### 2.1. Phép biến đổi nén độ tương phản có kiểm soát

Để chỉ tác động thuần túy lên chiều khó độ tương phản $C$ mà giữ nguyên toàn bộ cấu trúc hình học của vết nứt và thông tin màu sắc ngoại vi, phép biến đổi được thực hiện độc quyền trên **kênh độ sáng $L$** trong không gian màu CIE LAB trước khi đưa qua khối CLAHE và mô hình detector:

1. Chuyển đổi ảnh gốc $I_{BGR}$ sang không gian màu LAB:
   \[
   I_{LAB} = \mathcal{F}_{BGR \to LAB}(I_{BGR})
   \]
2. Tính giá trị độ sáng trung bình của toàn ảnh trên kênh $L$:
   \[
   \mu_L = \frac{1}{H \times W} \sum_{i=1}^{H} \sum_{j=1}^{W} L(i, j)
   \]
3. Áp dụng phép nén tương phản affine có tham số điều khiển $\alpha \in [0, 1]$:
   \[
   L_\alpha(i, j) = \text{clip}_{[0, 255]} \left( \text{round}\left( \mu_L + \alpha \cdot [L(i, j) - \mu_L] \right) \right)
   \]
4. Ghép lại kênh $L_\alpha$ với hai kênh màu sắc gốc $a, b$ và chuyển ngược về BGR:
   \[
   I_{BGR}^{(\alpha)} = \mathcal{F}_{LAB \to BGR}(L_\alpha, a, b)
   \]

### 2.2. Thang mức độ suy giảm tương phản $\alpha$

Thực nghiệm E4 sẽ quét qua 6 mức giá trị $\alpha$ giảm dần:

| Mức $\alpha$ | Định nghĩa mức độ $C$ | Mô tả trực quan và tính chất tín hiệu |
| :---: | :--- | :--- |
| **$1.0$** | Mức chuẩn (Baseline condition) | Ảnh nguyên bản ban đầu, giữ nguyên tương phản tự nhiên của tập Development. |
| **$0.75$** | Giảm tương phản nhẹ | Biên độ chênh sáng giảm $25\%$, mô phỏng điều kiện ánh sáng khuếch tán yếu. |
| **$0.50$** | Giảm tương phản trung bình | Chênh lệch sáng giảm $50\%$, vết nứt bắt đầu mờ nhạt rõ rệt so với nền nhựa. |
| **$0.25$** | Giảm tương phản nặng | Chênh sáng chỉ còn $25\%$, các vết nứt nông tiệm cận mức màu nền asphalt. |
| **$0.125$** | Tương phản cực hạn (Severe stress) | Chênh sáng chỉ còn $12.5\%$, mắt thường khó quan sát được đường đi của vết nứt. |
| **$0.0$** | Mất hoàn toàn tương phản kênh $L$ | Toàn bộ kênh $L$ trở thành hằng số phẳng ($\mu_L$), chỉ còn lại thông tin màu sắc $a, b$. |

---

## 3. Cơ chế Toán học của Hiện tượng Điểm Gãy (Breakdown Mechanism)

Tại sao phương pháp $P$ (CLAHE + Coordinate Attention) phải gãy khi $\alpha$ giảm xuống một ngưỡng nhất định?

Giả sử tại một vùng lân cận cục bộ chứa vết nứt, mức sáng trung bình của vết nứt là $\mu_c$ và của nền là $\mu_b$. Độ chênh sáng ban đầu là:
\[
\Delta L_0 = |\mu_c - \mu_b|
\]
Sau phép nén với hệ số $\alpha$, độ chênh lệch mức sáng lý thuyết là $\Delta L_\alpha = \alpha \cdot \Delta L_0$.

Tuy nhiên, trong miền biểu diễn số nguyên 8-bit ($uint8 \in [0, 255]$), khi hệ số co nén $\alpha$ giảm sâu khiến độ chênh trung bình $\Delta L_\alpha = \alpha \cdot \Delta L_0$ suy giảm về dưới 1 mức lượng tử hóa (1 LSB), khoảng cách phân bố mức xám giữa tập hợp pixel vết nứt và nền xung quanh bị thu hẹp đáng kể so với phương sai tự nhiên do nhiễu hạt cốt liệu ($\sigma_{texture}$). Khi đó, mức độ chồng lấn phân bố (distribution overlap) tăng vọt, phần lớn các pixel vết nứt sau làm tròn $\text{round}(\cdot)$ sẽ rơi vào cùng các bin lượng tử hóa của nền lân cận, xóa mờ ranh giới vi sai:
* **Hậu quả dây chuyền lên Pipeline của $P$:**
  1. **Khối CLAHE:** Thuật toán CLAHE hoạt động dựa trên việc tính lược đồ phân bố mức xám cục bộ (local histogram) và ánh xạ qua hàm phân phối tích lũy (CDF). Khi các pixel vết nứt bị rơi vào cùng bin lượng tử hóa với nền lân cận trong cùng một ô lưới, phép biến đổi histogram cục bộ không thể phân tách hay khuếch đại sự tương phản giữa hai điểm ảnh có cùng giá trị mức xám. CLAHE suy giảm nghiêm trọng khả năng phục hồi biên vết nứt.
  2. **Khối Coordinate Attention (CA):** Hai vector tích lũy định hướng $z^h$ và $z^w$ của CA phụ thuộc vào sự sai khác cường độ kích hoạt đặc trưng của nứt so với nền. Khi tín hiệu gốc trên kênh chói $L$ bị san phẳng bởi lượng tử hóa, đầu vào của tầng tích chập không còn sự phân hóa không gian $\to$ các trọng số attention $g^h, g^w \to 0.5$ (phân bố đồng đều), cơ chế tập trung hướng bị suy giảm tác dụng.

Do đó, **điểm gãy là tất yếu về mặt lý thuyết thông tin**, xảy ra khi hiện tượng co nén và lượng tử hóa 8-bit làm tiêu biến entropy vi sai của vết nứt so với nền.

---

## 4. Tiêu chí Xác định Điểm Gãy Định Lượng (Quantitative Breakdown Criteria)

Để tránh đánh giá chủ quan bằng mắt thường và tuân thủ chặt chẽ Giả thuyết H3 đã đăng ký ở `P01_theory.md`, TV5 xác lập tiêu chuẩn xác định điểm gãy vận hành như sau:

### 4.1. Định nghĩa Điểm Gãy Vận Hành ($\alpha^*$)
Gọi $M(\alpha) = mAP@0.5(P, \alpha)$ là độ chính xác trung bình tại ngưỡng IoU 0.5 của phương pháp $P$ ứng với mức độ nén $\alpha$ trên tập thử nghiệm.

Điểm gãy $\alpha^*$ được định nghĩa là giá trị $\alpha$ lớn nhất trên lưới giảm dần $\{1.0 \to 0.75 \to 0.5 \to 0.25 \to 0.125 \to 0.0\}$ thỏa mãn đồng thời hai điều kiện:
1. **Hiệu năng suy giảm trên $50\%$ so với mức chuẩn:**
   \[
   M(\alpha^*) < 0.5 \times M(1.0)
   \]
2. **Tính đơn điệu và bền vững:** Mức kế tiếp thấp hơn ($\alpha_{next} < \alpha^*$) cũng duy trì mức suy giảm $< 0.5 \times M(1.0)$ (xác nhận hệ thống thực sự gãy, không phải biến động ngẫu nhiên).

### 4.2. Khung Giả Thuyết H3 và Phân Định Ranh Giới Đăng Ký Trước (Preregistration Scope)
* **Đối chiếu với đăng ký trước của P01 (Khôi - Mục 8):**
  * Trong văn bản đăng ký trước `P01-v1.0`, Giả thuyết H3 xác lập nguyên lý: Ở các mức nén mạnh làm mất entropy vi sai mức sáng trên lát cắt thực nghiệm, khả năng duy trì lợi ích của CLAHE+CA sẽ suy giảm so với mức còn phân tách được.
  * **P01 chưa dự đoán một giá trị $\alpha^*$ cụ thể** mà để ở trạng thái dự thảo, yêu cầu rubric R02/TV5 chuẩn hóa giao thức trước khi chạy thực nghiệm. Đồng thời, P01 lưu ý thông tin màu sắc giữ lại trên hai kênh $a, b$ khiến $\alpha = 0.0$ không mặc nhiên bảo đảm $mAP = 0$ tuyệt đối.
* **Đề xuất thăm dò của R02 (TV5 Working Hypothesis):**
  * Để phục vụ đối chiếu thực nghiệm có kiểm soát trong E4, TV5 đề xuất giả thuyết làm việc:
    * Với các vết nứt có độ tương phản ban đầu trung bình hoặc rõ (Tầng 1 và 2), $\Delta L_0 \approx 15 \sim 30$. Khi $\alpha = 0.5$ và $0.25$, độ chênh trung bình vẫn còn $\ge 4 \sim 8$ mức xám, CLAHE và CA được kỳ vọng vẫn duy trì được trên $50\%$ hiệu năng.
    * Với mức $\alpha = 0.25 \to 0.125$, đối với các vết nứt thuộc Tầng 3 (độ tương phản thấp tự nhiên, $\Delta L_0 \le 8$), độ chênh sau nén $\Delta L_\alpha \le 2$ mức xám, sự chồng lấn phân bố với nền tăng mạnh.
    * **Khoảng gãy đề xuất thăm dò:** TV5 ước lượng điểm gãy $\alpha^*$ của phương pháp $P$ sẽ rơi vào khoảng candidate:
      \[
      \alpha^* \in [0.125, 0.25]
      \]
    * Tại $\alpha = 0.0$ (kênh $L$ hoàn toàn phẳng), mạng $P$ chỉ còn dựa vào thông tin màu sắc dư thừa trên kênh $a, b$ và ngữ cảnh viền ngoài, do đó hiệu năng dự kiến suy giảm sâu so với $\alpha = 1.0$, nhưng không giả định cứng là $mAP = 0$ tuyệt đối.
  * *Lưu ý quy chuẩn:* Khoảng giá trị $\alpha^* \in [0.125, 0.25]$ nêu trên là đề xuất phân tích nội bộ của R02 nhằm định hướng so sánh, hoàn toàn tách biệt và không làm thay đổi phát biểu nguyên bản của Giả thuyết H3 đã khóa bằng SHA256 trong P01.

---

## 5. Kế hoạch Triển khai Thực nghiệm (Phục vụ R03)

1. **Bộ dữ liệu áp dụng:** Sử dụng 18 ảnh `inner-validation` của tập Development (tuân thủ nguyên tắc không can thiệp vào tập Evaluation trước khi khóa phiên bản chính thức).
2. **Kịch bản chạy:**
   * TV5 sẽ phối hợp với TV4 (Tiến - sử dụng runner chung `M03`) để chạy batch inference phương pháp $P$ và các baseline ($A, B$) qua 6 mức $\alpha$.
   * Thu thập kết quả mAP@0.5, Precision, Recall và F1-score tại từng mức $\alpha$.
3. **Mẫu biểu đồ và bảng kết quả đối chiếu:**
   * **Bảng số liệu:** Bảng ma trận $6 \times 3$ biểu diễn mAP@0.5 của Tuyến A (YOLOv8-n), Tuyến B (YOLOv8-n + CLAHE), và Phương pháp P (YOLOv8-s + CLAHE + CA) theo từng mức $\alpha$.
   * **Đồ thị suy giảm:** Vẽ đồ thị đường cong $mAP@0.5$ theo trục hoành $\alpha \in [1.0, 0.0]$. Đường cong của $P$ được kỳ vọng sẽ nằm cao hơn và duy trì độ dốc phẳng hơn so với $A$ và $B$ trước khi chạm đến điểm gãy $\alpha^*$.
   * **Hình ảnh trực quan:** Trích xuất ít nhất 3 ca ảnh tiêu biểu thể hiện trực quan quá trình vết nứt bị xóa mờ dần theo $\alpha$ và phản ứng tương ứng của bounding box dự đoán.
