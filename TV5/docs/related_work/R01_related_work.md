# R01 — Khảo Sát và Phân Tích Các Công Trình Liên Quan
**Người thực hiện:** TV5 (Trần Gia Huy)  
**Môn học:** Xử lý ảnh và Thị giác máy tính (121036) — Nhóm 41  
**Đề tài:** Phát hiện vết nứt có độ tương phản thấp trên mặt đường nhựa (Lớp D00, D10, D20)  
**Ngày hoàn thành:** 08/11/2026 (Đúng hạn theo kế hoạch)  
**Mã công việc liên quan:** D02, B01, P01, R04, YC06, YC11  

---

## 1. Bối cảnh và Thách thức cốt lõi $C$

Trong bài toán phát hiện hư hỏng mặt đường nhựa, thách thức trọng tâm mà Nhóm 41 tập trung giải quyết là **Độ tương phản thấp ($C$)** giữa vết nứt và bề mặt bê tông nhựa xung quanh. 

Đặc trưng vật lý của vết nứt mặt đường nhựa:
* Vết nứt thường là các khe rãnh hẹp, sâu không đồng đều, bị bám bụi, nước hoặc vật liệu trám cũ.
* Bề mặt đường nhựa có kết cấu nhám, hạt đá gồ ghề (aggregate texture), độ hấp thụ ánh sáng cao và phân bố độ chói không đồng nhất.
* Khi gặp điều kiện ánh sáng yếu, bóng râm cây cối/cột đèn, hoặc nứt nông giai đoạn đầu, sự chênh lệch mức xám giữa vùng nứt ($\mu_c$) và vùng nền xung quanh ($\mu_b$) trở nên cực kỳ nhỏ ($|\mu_c - \mu_b| \to 0$).

Hạn chế quan sát được ($F$):
* Các phương pháp truyền thống dựa trên đạo hàm bậc một/hai hoặc phân ngưỡng cục bộ bị bùng nổ biên giả do nhiễu hạt đá hoặc bị đứt gãy vết nứt.
* Các mạng nơ-ron học sâu phát hiện vật thể tiêu chuẩn (YOLOv8-n, Faster R-CNN) khi qua các tầng tích chập và pooling liên tiếp (downsampling) sẽ làm suy giảm hoặc tiêu biến hoàn toàn tín hiệu biên yếu ở các feature map sâu, dẫn đến bỏ sót vết nứt nghiêm trọng (tụt Recall trên các tầng tương phản thấp).

Dưới đây là khảo sát và phân tích chuyên sâu $\ge 3$ công trình tiêu biểu trong cộng đồng IEEE/CVPR xử lý bài toán này, làm cơ sở lý thuyết đối sánh cho giải pháp $P$ (YOLOv8-s + CLAHE + Coordinate Attention) của nhóm.

---

## 2. Phân tích chi tiết các công trình liên quan

### 2.1. Công trình 1: Phân loại khối cục bộ và đặc trưng hóa vết nứt mặt đường (Oliveira & Correia, IEEE T-ITS 2013)

* **Trích dẫn IEEE:**  
  [1] H. Oliveira and P. L. Correia, "Automatic road crack detection and characterization," *IEEE Transactions on Intelligent Transportation Systems*, vol. 14, no. 1, pp. 155–168, Mar. 2013, doi: 10.1109/TITS.2012.2208630.

* **Cơ chế hoạt động:**  
  Tác giả đề xuất hệ thống tự động phát hiện và mô tả đặc tính vết nứt dựa trên xử lý khối ảnh cục bộ (non-overlapping image blocks):
  1. Phân chia ảnh thành các khối nhỏ và phân loại khối nghi ngờ chứa vết nứt (crack candidates) dựa trên thống kê cường độ sáng cục bộ (phát triển từ kỹ thuật tính toán entropy và biến đổi ngưỡng động trong công trình EUSIPCO 2009 của cùng nhóm tác giả).
  2. Áp dụng phân tích thành phần liên thông (connected-component labeling) và toán tử hình thái học để nối liền các đoạn nứt, loại bỏ nhiễu cô lập và trích xuất đặc trưng hình học (chiều dài, độ rộng, hướng nứt).

* **Giới hạn khi gặp thách thức tương phản thấp $C$:**  
  * Phụ thuộc hoàn toàn vào giả định rằng pixel vết nứt có giá trị sáng tối hơn đáng kể so với nền trong cùng một khối. Khi tương phản cục bộ thấp ($C_W = |\mu_c - \mu_b| / (\mu_b + \epsilon) \to 0$), phân bố histogram của khối trở nên đơn đỉnh (unimodal), khiến thuật toán ngưỡng cục bộ chọn sai ngưỡng, cắt nhầm nền thành nứt hoặc bỏ sót hoàn toàn vết nứt.
  * Các hạt đá sẫm màu trên bề mặt nhựa đường có độ chênh sáng tương đương với nứt mờ, dẫn đến việc tạo ra vô số đốm biên giả (False Positives cao).

* **Điểm nhóm kế thừa:**  
  * Kế thừa nguyên lý **thích ứng cục bộ (local adaptation)**: Không áp dụng biến đổi toàn cục (global transformation) trên toàn ảnh vì ánh sáng mặt đường biến thiên theo không gian. Nhóm hiện thực hóa nguyên lý này thông qua kỹ thuật cân bằng biểu đồ cục bộ giới hạn độ tương phản (CLAHE) chia theo lưới ô $8 \times 8$.

* **Điểm nhóm làm khác / Cải tiến:**  
  * Không dùng phân ngưỡng điểm ảnh trực tiếp hay toán tử hình thái học cứng (hard rule).
  * Nhóm sử dụng mạng học sâu trích xuất đặc trưng đa quy mô để vừa nhận diện được ngữ cảnh vết nứt (contextual semantics) vừa định vị đối tượng dưới dạng Bounding Box phân loại rõ 3 lớp hư hại thực tế (D00, D10, D20).

---

### 2.2. Công trình 2: Benchmark phát hiện hư hỏng mặt đường quy mô lớn (Arya, Maeda et al., IEEE BigData / IEEE T-ITS 2020–2021)

* **Trích dẫn IEEE:**  
  [2] D. Arya, H. Maeda, S. K. Ghosh, D. Toshniwal, H. Omata, T. Kashiyama, and Y. Sekimoto, "Global Road Damage Detection: State-of-the-Art Solutions," in *2020 IEEE International Conference on Big Data (Big Data)*, Atlanta, GA, USA, 2020, pp. 5533–5539, doi: 10.1109/BigData50022.2020.9377790.  
  [3] H. Maeda, Y. Sekimoto, T. Seto, T. Kashiyama, and H. Omata, "Road damage detection and classification using deep neural networks with smartphone images," *Computer-Aided Civil and Infrastructure Engineering*, vol. 33, no. 12, pp. 1127–1141, Dec. 2018, doi: 10.1111/mice.12387.

* **Cơ chế hoạt động:**  
  Công trình xây dựng bộ dữ liệu hư hỏng mặt đường thực tế quy mô lớn (Road Damage Dataset - RDD Challenge) thu thập từ camera gắn trên ô tô tại nhiều quốc gia (Nhật Bản, Ấn Độ, Séc). Các mô hình Object Detection tiêu chuẩn (Faster R-CNN, SSD MobileNet, YOLOv3, YOLOv4) được huấn luyện trực tiếp trên ảnh RGB thô để phát hiện các nhóm tổn thất chính theo taxonomy chuẩn RDD: nứt dọc (D00), nứt ngang (D10), nứt lưới (D20) và ổ gà (D40) (các dạng mờ vạch kẻ đường thuộc nhóm nhãn riêng biệt D43/D44, không gộp chung vào D40).

* **Giới hạn khi gặp thách thức tương phản thấp $C$:**  
  * Các kiến trúc detector chuẩn được thiết kế cho vật thể tổng quát (COCO, Pascal VOC) với đặc trưng hình khối rõ rệt. Vết nứt đường là đối tượng dạng dải mảnh (thin-strip topology), diện tích nhỏ và tỷ lệ pixel nứt/nền cực thấp.
  * Khi gặp ảnh chụp dưới trời âm u, mặt đường nhựa sẫm màu đồng nhất hoặc vết nứt nông có tương phản thấp, các lớp Convolution ở backbone tiêu chuẩn không thể kích hoạt được đặc trưng cạnh nứt; mạng baseline bỏ sót phần lớn các vết nứt mờ, dẫn đến mAP@0.5 tụt dốc nghiêm trọng trên các tập con khó.

* **Điểm nhóm kế thừa:**  
  * Kế thừa toàn bộ bài toán phân loại và định dạng dữ liệu chuẩn quốc tế RDD: cấu trúc nhãn bounding box gồm 3 lớp trọng tâm D00 (nứt dọc), D10 (nứt ngang), D20 (nứt lưới/chân chim).
  * Kế thừa tiêu chuẩn đánh giá định lượng khách quan bằng giao thức COCO mAP (mAP@0.5 và mAP@0.5:0.95) để đánh giá độ chính xác định vị và phân loại.

* **Điểm nhóm làm khác / Cải tiến:**  
  * Benchmark của Arya et al. đưa ảnh thô trực tiếp vào mạng detector mà không xử lý chiều khó tương phản $C$.
  * Nhóm 41 chủ động can thiệp vào 2 vị trí quan trọng:
    1. **Tiền xử lý không gian màu LAB:** Tách riêng kênh độ chói $L$ và tăng cường tương phản thích nghi bằng CLAHE trước khi đưa vào mạng, kéo dãn khoảng cách $\Delta L$ giữa nứt và nền mà không làm sai lệch màu sắc ($a, b$).
    2. **Tăng cường kiến trúc mạng:** Nhóm nhận thấy mô hình Baseline A (YOLOv8-n ảnh thô) bị hạn chế ở khả năng duy trì đặc trưng biên mỏng, nên nhóm đã nâng cấp lên YOLOv8-s và tích hợp cơ chế chú ý Coordinate Attention.

---

### 2.3. Công trình 3: Mạng kim tự tháp đặc trưng phân cấp và cơ chế tái đánh trọng số (Yang et al., IEEE T-ITS 2020)

* **Trích dẫn IEEE:**  
  [4] F. Yang, L. Zhang, S. Yu, D. V. Prokhorov, X. Mei, and H. Ling, "Feature Pyramid and Hierarchical Boosting Network for Pavement Crack Detection," *IEEE Transactions on Intelligent Transportation Systems*, vol. 21, no. 4, pp. 1525–1535, Apr. 2020, doi: 10.1109/TITS.2019.2910595.

* **Cơ chế hoạt động:**  
  Đề xuất kiến trúc FPHBN (Feature Pyramid and Hierarchical Boosting Network) chuyên biệt cho bài toán phân đoạn nứt mặt đường:
  1. Sử dụng Feature Pyramid Network để tích hợp sâu giữa đặc trưng độ phân giải cao ở tầng nông (chứa chi tiết cạnh vi mô) với đặc trưng ngữ cảnh ngữ nghĩa ở tầng sâu.
  2. Cơ chế Hierarchical Boosting: Áp dụng boosting có trọng số ở từng tầng kim tự tháp, buộc mô hình tập trung tính toán loss trên các pixel khó phân loại (hard examples / low-contrast crack pixels).

* **Giới hạn khi gặp thách thức tương phản thấp $C$:**  
  * Mô hình giải quyết bài toán ở mức phân đoạn điểm ảnh (pixel-level segmentation), cấu trúc FPHBN có khối lượng tính toán rất lớn, tốc độ suy luận chậm (không đạt real-time trên thiết bị biên).
  * Dù có cơ chế boosting, khi độ tương phản bị suy giảm nghiêm trọng ($d' < 1.0$), các đường nối hạt đá hoặc bóng đổ nhám của bê tông nhựa cũng có phản ứng gradient mạnh tương tự như nứt mờ, khiến bộ giải mã tầng nông dễ bị nhiễu nền kích hoạt nhầm.

* **Điểm nhóm kế thừa:**  
  * Kế thừa phát hiện quan trọng của Yang et al.: Đối với vật thể mảnh và tương phản thấp, thông tin đặc trưng ở tầng nông (low-level feature map / stride nhỏ) đóng vai trò quyết định, không được để thông tin này bị mất mát qua các tầng downsampling sâu.

* **Điểm nhóm làm khác / Cải tiến:**  
  * Nhóm không đi vào phân đoạn điểm ảnh nặng nề mà tập trung vào bài toán Bounding Box Object Detection (phù hợp với thực tế kiểm định đường bộ và tương thích bộ nhãn RDD).
  * Nhóm tận dụng tầng feature map $P_3$ (stride-8) của YOLOv8 — tầng có độ phân giải cao nhất trong 3 đầu ra của PAN/FPN — và cấy trực tiếp khối Coordinate Attention vào $P_3$ để tái tạo sự tập trung không gian vào vết nứt mà không gây quá tải chi phí tính toán như mạng FPHBN.

---

### 2.4. Công trình 4: Cơ chế chú ý tọa độ định hướng cho mạng nơ-ron hiệu quả (Hou, Zhou, and Feng, IEEE/CVF CVPR 2021)

* **Trích dẫn IEEE:**  
  [5] Q. Hou, D. Zhou, and J. Feng, "Coordinate Attention for Efficient Mobile Network Design," in *Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. (CVPR)*, 2021, pp. 13713–13722, doi: 10.1109/CVPR46437.2021.01350.

* **Cơ chế hoạt động:**  
  Công trình đề xuất khối **Coordinate Attention (CA)** khắc phục nhược điểm của Squeeze-and-Excitation (SE) và CBAM:
  1. Thay vì nén toàn bộ không gian 2D thành một giá trị vô hướng bằng Global Average Pooling (làm mất thông tin vị trí), CA phân tách pooling không gian thành hai phép tích lũy 1D song song theo trục ngang ($X$) và trục dọc ($Y$):
     \[
     z_c^h(h) = \frac{1}{W} \sum_{0 \le i < W} x_c(h, i), \quad z_c^w(w) = \frac{1}{H} \sum_{0 \le j < H} x_c(j, w)
     \]
  2. Ghép nối hai vector đặc trưng định hướng, biến đổi qua phép tích chập $1 \times 1$, chuẩn hóa BatchNorm và kích hoạt phi tuyến để tạo ra hai bản đồ chú ý:
     \[
     g^h = \sigma(F_h(f)), \quad g^w = \sigma(F_w(f))
     \]
  3. Tái nhân trọng số chú ý lên tensor đặc trưng gốc:
     \[
     y_c(i, j) = x_c(i, j) \times g_c^h(i) \times g_c^w(j)
     \]

* **Giới hạn khi áp dụng trực tiếp cho vết nứt tương phản thấp:**  
  * CA ban đầu được thiết kế cho các tập dữ liệu tổng quát (ImageNet, COCO) nơi đối tượng có biên tương phản rõ ràng.
  * Nếu đưa ảnh vết nứt tương phản thấp trực tiếp vào mà không tiền xử lý tăng tương phản, đáp ứng tín hiệu $x_c(i, j)$ của vết nứt quá yếu so với nền, dẫn đến các giá trị tích lũy $z_c^h$ và $z_c^w$ bị san phẳng bởi trung bình cộng nền, khiến cơ chế attention không thể định hình được trọng số tập trung sắc nét.

* **Điểm nhóm kế thừa:**  
  * Kế thừa hoàn toàn công thức toán học phân tách pooling 1D theo 2 trục toạ độ $X, Y$ và kiến trúc bottleneck tái đánh trọng số với hệ số suy giảm $r$ ($reduction=8$).

* **Điểm nhóm làm khác / Cải tiến (Đóng góp của Nhóm 41):**  
  * Nhóm tạo ra sự **kết hợp cộng hưởng (synergistic coupling)** giữa xử lý ảnh truyền thống và học sâu hiện đại:
    * **Bước 1 (CLAHE):** Khôi phục và nâng biên độ vi sai $\Delta L$ của vết nứt so với nền tại miền không gian ảnh.
    * **Bước 2 (Coordinate Attention tại $P_3$):** Vết nứt D00 kéo dài theo trục dọc ($Y$), D10 kéo dài theo trục ngang ($X$). Hai vector pooling $1 \times W$ và $H \times 1$ của CA nắm bắt hoàn hảo tính đẳng hướng hình học này, giúp mạng "khóa" chặt vùng vết nứt mảnh theo đúng phương hướng của nó, lọc sạch nhiễu texture dạng đốm hạt đá của mặt đường nhựa.

---

## 3. Bảng tổng hợp đối sánh giữa các công trình và Giải pháp $P$ của Nhóm 41

| Tiêu chí so sánh | Oliveira & Correia (2013) [1] | Arya et al. (RDD Benchmark) [2] | Yang et al. (FPHBN) [4] | **Giải pháp $P$ của Nhóm 41** |
| :--- | :--- | :--- | :--- | :--- |
| **Bản chất phương pháp** | Xử lý ảnh truyền thống (Entropy + Ngưỡng động) | Học sâu thuần túy (Faster R-CNN / YOLO ảnh thô) | Học sâu phân cấp (FPN + Hierarchical Boosting) | **Kiến trúc lai:** CLAHE tự viết (LAB) + YOLOv8-s + Coordinate Attention |
| **Tác vụ & Đầu ra** | Phân đoạn mức xám điểm ảnh | Phát hiện Bounding Box (RDD classes) | Phân đoạn điểm ảnh (Pixel segmentation) | **Phát hiện Bounding Box** (D00 nứt dọc, D10 nứt ngang, D20 nứt lưới) |
| **Xử lý tương phản thấp ($C$)** | Ngưỡng thích nghi khối (thất bại khi chênh sáng nhỏ) | Không can thiệp (chấp nhận mất mẫu mờ) | Tái đánh trọng số mẫu khó trong hàm loss | **Kéo dãn tương phản cục bộ CLAHE trên kênh $L$** trước khi vào mạng |
| **Khả năng bắt đặc trưng nứt mảnh** | Dễ đứt đoạn do hạt đá và bóng râm | Kém ở tầng sâu do pooling liên tiếp | Tốt nhờ kết hợp đa tầng FPN nhưng rất nặng | **Rất tốt và gọn nhẹ nhờ Coordinate Attention tại tầng $P_3$** |
| **Độ phức tạp tính toán** | Thấp nhưng độ chính xác kém trên ảnh thực | Trung bình / Cao tùy model baseline | Rất cao, tốc độ chậm không real-time | **Tối ưu**, giữ nguyên tốc độ suy luận của YOLOv8, kiểm soát bộ nhớ |
| **Vị trí trên thang tính mới (Mục 5.1 đề bài)** | Mức 0 (Kỹ thuật truyền thống tham chiếu) | Mức 1 (Huấn luyện detector chuẩn trên tập dữ liệu) | Mức 2 (Kiến trúc phân đoạn mới) | **Mức 2 & Mức 3:** Thích nghi và ghép nối 2 kỹ thuật có cơ chế bù trừ, kèm suy dẫn định lượng điểm gãy E4 |

---

## 4. Danh mục tài liệu tham khảo chuẩn IEEE (Phục vụ R04 và Mục 12 Báo cáo)

```bibtex
[1] H. Oliveira and P. L. Correia, "Automatic road crack detection and characterization," IEEE Transactions on Intelligent Transportation Systems, vol. 14, no. 1, pp. 155–168, Mar. 2013, doi: 10.1109/TITS.2012.2208630.

[2] D. Arya, H. Maeda, S. K. Ghosh, D. Toshniwal, H. Omata, T. Kashiyama, and Y. Sekimoto, "Global Road Damage Detection: State-of-the-Art Solutions," in 2020 IEEE International Conference on Big Data (Big Data), Atlanta, GA, USA, 2020, pp. 5533–5539, doi: 10.1109/BigData50022.2020.9377790.

[3] H. Maeda, Y. Sekimoto, T. Seto, T. Kashiyama, and H. Omata, "Road damage detection and classification using deep neural networks with smartphone images," Computer-Aided Civil and Infrastructure Engineering, vol. 33, no. 12, pp. 1127–1141, Dec. 2018, doi: 10.1111/mice.12387.

[4] F. Yang, L. Zhang, S. Yu, D. V. Prokhorov, X. Mei, and H. Ling, "Feature Pyramid and Hierarchical Boosting Network for Pavement Crack Detection," IEEE Transactions on Intelligent Transportation Systems, vol. 21, no. 4, pp. 1525–1535, Apr. 2020, doi: 10.1109/TITS.2019.2910595.

[5] Q. Hou, D. Zhou, and J. Feng, "Coordinate Attention for Efficient Mobile Network Design," in Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. (CVPR), 2021, pp. 13713–13722, doi: 10.1109/CVPR46437.2021.01350.

[6] R. Fan, M. J. Bocus, Y. Zhu, J. Jiao, L. Wang, F. J. Ma, S. Liu, and M. Liu, "Road Crack Detection Using Deep Convolutional Neural Network and Adaptive Thresholding," in 2019 IEEE Intelligent Vehicles Symposium (IV), Paris, France, 2019, pp. 474–479, doi: 10.1109/IVS.2019.8814000.
```

---

## 5. Kết nối và Bàn giao cho Thành viên trong Nhóm

1. **Gửi TV2 (An - Phụ trách Baseline & E1):**
   * Cung cấp cơ sở lý thuyết vì sao Baseline A (YOLOv8-n ảnh thô) bị tụt điểm nghiêm trọng trên tầng tương phản thấp ở báo cáo Development (`Japan_000070`, `Japan_000091`): Do các tầng tích chập không có cơ chế tăng cường biên, các vết nứt mờ có score thấp hơn ngưỡng cutoff $0.15$.
   * Đối chiếu với kết quả của Baseline B (YOLOv8-n + CLAHE): Việc áp dụng CLAHE thô trên toàn ảnh mà không có attention chọn lọc hướng đã khuếch đại cả texture hạt đá, làm tăng False Positives.
2. **Gửi TV3 (Khôi - Phụ trách Phương pháp P):**
   * Xác nhận tính vững chắc của thiết kế $P$ (CLAHE + Coordinate Attention trên $P_3$): Khối CA giải quyết chính xác bài toán định hướng vết nứt dọc/ngang (D00/D10) mà Yang et al. và Hou et al. đã chỉ ra.
   * Đồng thuận về công thức biến thiên tương phản $\alpha$ để chuẩn bị thiết kế thực nghiệm E4 trong tài liệu `R02_e4_design.md`.
3. **Gửi TV1 (Đạt - Trưởng nhóm & Báo cáo tổng hợp):**
   * Bàn giao toàn bộ nội dung Mục 3 (Công trình liên quan) và Mục 12 (Tài liệu tham khảo $\ge 5$ nguồn chuẩn IEEE) để đưa trực tiếp vào Báo cáo thuyết minh chính thức của nhóm.
