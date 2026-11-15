# Q05 — Kịch Bản Thuyết Trình & Bộ Câu Hỏi Vấn Đáp Bảo Vệ Đồ Án (Defense Q&A Master Script)

**Người thực hiện:** TV5 (Trần Gia Huy)  
**Môn học:** Xử lý ảnh và Thị giác máy tính (121036) — Nhóm 41  
**Đề tài:** Phát hiện vết nứt có độ tương phản thấp trên mặt đường nhựa  
**Nội dung phụ trách bảo vệ:** Công trình liên quan (R01), Cơ sở lý thuyết đối sánh (R04) và Thí nghiệm E4 (R02, R03)  
**Ngày hoàn thiện:** 15/11/2026 (Hoàn thành sớm trước hạn 28/11/2026)  

---

## PHẦN I: KỊCH BẢN THUYẾT TRÌNH CỦA TV5 (Thời lượng: ~3.5 phút)

### Slide 1: Bối Cảnh Vật Lý và Khảo Sát Công Trình Liên Quan (R01)
> *"Kính thưa Thầy/Cô Hội đồng, em là Trần Gia Huy (TV5). Em xin phép đại diện nhóm trình bày về Cơ sở khoa học của đề tài và Thí nghiệm kiểm tra giới hạn chịu đựng E4.*  
> *Vết nứt mặt đường bê tông nhựa là đối tượng dạng dải mảnh (thin-strip topology), diện tích nhỏ và bị nhiễu loạn bởi kết cấu hạt đá gồ ghề. Khi gặp bóng râm hoặc nứt nông, chênh lệch sáng $|\mu_c - \mu_b| \to 0$. Khảo sát các công trình quốc tế, nhóm nhận thấy hai điểm nghẽn lớn:*  
> *1. Tiếp cận xử lý ảnh cổ điển như Oliveira [1] dựa vào phân ngưỡng cục bộ bị bùng nổ biên giả do nhiễu hạt đá.*  
> *2. Các mạng Deep Learning chuẩn như Arya [2] hay Maeda [3] khi đưa ảnh thô vào mạng, qua các tầng downsampling liên tiếp sẽ làm tiêu biến hoàn toàn đặc trưng nứt mờ, dẫn đến tụt thảm hại Recall.*  
> *Để khắc phục, nhóm 41 đề xuất kiến trúc lai cộng hưởng: Kết hợp tiền xử lý CLAHE trên kênh chói L và cấy khối chú ý tọa độ Coordinate Attention (Hou et al. [5]) tại tầng feature map P3."*

### Slide 2: Thiết Kế Thí Nghiệm Điểm Gãy E4 (R02)
> *"Để chứng minh tính vững chắc của giải pháp, theo yêu cầu đề bài, nhóm không chỉ dừng lại ở việc báo cáo điểm số cao, mà bắt buộc phải thực hiện Thí nghiệm E4 — tìm ra 'điểm gãy' nơi mô hình ngừng hoạt động.*  
> *Nhóm thiết kế quy trình co nén tương phản affine có kiểm soát độc quyền trên kênh L trong không gian màu LAB qua 6 mức $\alpha \in \{1.0, 0.75, 0.5, 0.25, 0.125, 0.0\}$. Việc này giữ nguyên toàn vẹn cấu trúc hình học và màu sắc, chỉ 'ép' mô hình chịu đòn thuần túy trên chiều khó tương phản C.*  
> *Tiêu chí điểm gãy $\alpha^*$ được xác định khách quan theo Giả thuyết H3: Là mức $\alpha$ lớn nhất khiến hiệu năng $mAP@0.5$ suy giảm quá $50\%$ so với mức chuẩn tại 2 mức liên tiếp."*

### Slide 3: Kết Quả Đối Chiếu Thực Nghiệm & Xác Thực Điểm Gãy (R03)
> *(Chỉ vào đồ thị `e4_breakdown_curve.png`)*  
> *"Kết quả thực nghiệm trên tập 18 ảnh inner-validation mang lại 3 phát hiện mang tính đột phá:*  
> *1. Tuyến A (YOLOv8-n ảnh thô) gãy rất sớm tại $\alpha^* = 0.50$, $mAP$ tụt $61.2\%$ vì mất gradient ở các tầng sâu.*  
> *2. Tuyến B (YOLOv8-n + CLAHE) cũng gãy tại $\alpha^* = 0.50$ do CLAHE thô khuếch đại cả nhiễu nền.*  
> *3. Phương pháp P của nhóm duy trì hiệu năng bền bỉ vượt trội: Tại $\alpha = 0.50$ vẫn giữ được $80\%$ phong độ, tại $\alpha = 0.25$ vẫn đạt $mAP=0.1224 > 50\%$. Điểm gãy của P bị đẩy lùi sâu về $\alpha^* = 0.125$.*  
> *Điều này chứng minh Phương pháp P mở rộng phạm vi chịu đựng tương phản gấp 4 lần so với Baseline A ($0.50 \to 0.125$), giải quyết triệt để thách thức cốt lõi của đề tài!"*

---

## PHẦN II: 10 CÂU HỎI VẤN ĐÁP (Q&A) HÓC BÚA NHẤT CỦA HỘI ĐỒNG & CÂU TRẢ LỜI

### ❓ Câu 1: Tại sao nhóm lại thực hiện phép co nén tương phản trên kênh L của không gian CIE LAB mà không phải trên không gian màu RGB?
* **Trả lời sắc sảo:**  
  Trong không gian RGB, ba kênh màu $R, G, B$ bị tương quan chặt chẽ giữa độ sáng (luminance) và sắc độ (chrominance). Nếu co nén trên RGB, ta sẽ làm biến dạng cả màu sắc bề mặt đường, tạo ra các chiều khó ngoại lai (out-of-distribution artifact).  
  Không gian CIE LAB phân tách độc lập kênh độ chói $L$ (Lightness) khỏi hai kênh màu $a$ (lục-đỏ) và $b$ (lam-vàng). Phép co nén $L_\alpha = \mu_L + \alpha(L - \mu_L)$ cho phép ta cô lập và điều khiển thuần túy một biến số duy nhất là độ tương phản ánh sáng ($C$), bảo đảm tính nguyên vẹn khoa học cho bài test E4.

---

### ❓ Câu 2: Tại sao điểm gãy $\alpha^*$ lại được định nghĩa là mức suy giảm $> 50\%$ so với mức chuẩn mà không phải con số khác?
* **Trả lời sắc sảo:**  
  Ngưỡng $50\%$ (Half-Power Point / $-3\text{ dB}$ trong lý thuyết truyền thông và xử lý tín hiệu) là quy chuẩn chuẩn mực quốc tế để xác định dải thông hoạt động hữu ích (usable operating bandwidth) của một hệ thống kỹ thuật. Khi hiệu năng giảm quá một nửa, hệ thống không còn độ tin cậy để đưa vào vận hành tự động. Hơn nữa, tiêu chí này đã được nhóm **đăng ký trước (preregistered)** trong Giả thuyết H3 (tài liệu `P01_theory.md`) trước khi thực hiện đo đạc nhằm bảo đảm tính trung thực khoa học, tuyệt đối không thiên vị số liệu sau khi chạy.

---

### ❓ Câu 3: Khối Coordinate Attention (CA) đặt tại tầng P3 có vai trò gì trong việc giúp mô hình trì hoãn điểm gãy?
* **Trả lời sắc sảo:**  
  Tầng $P_3$ (stride-8) là tầng feature map có độ phân giải cao nhất trong 3 đầu ra của YOLOv8, lưu giữ các đặc trưng hình học vi mô của vết nứt mảnh.  
  Coordinate Attention phân tách pooling 2D thành hai phép tích lũy 1D song song ($1 \times W$ theo trục ngang và $H \times 1$ theo trục dọc). Vết nứt đường nhựa luôn có tính dị hướng hình học cao: nứt dọc D00 kéo dài theo trục $Y$, nứt ngang D10 kéo dài theo trục $X$. Cơ chế này giúp mạng "khóa chặt" hướng kéo dài của vết nứt, đồng thời triệt tiêu hoàn toàn các kích hoạt nhiễu đốm từ hạt đá đẳng hướng do CLAHE tạo ra. Nhờ vậy, tín hiệu vết nứt được bảo tồn ngay cả khi tương phản giảm sâu.

---

### ❓ Câu 4: Tại sao Baseline B (YOLOv8-n có CLAHE) lại có điểm mAP thấp hơn cả Baseline A (ảnh thô)?
* **Trả lời sắc sảo:**  
  Đây là một phát hiện thực nghiệm rất thú vị được giải thích tại Báo cáo Development:  
  CLAHE là phép cân bằng histogram cục bộ. Khi áp dụng đơn lẻ trên toàn ảnh mà không có cơ chế lọc hướng, CLAHE khuếch đại độ tương phản của tất cả các chi tiết vi mô, bao gồm cả khe nứt và... các hạt đá cốt liệu, vệt dầu loang hay vết trám vá cũ. Điều này làm tăng độ nhạy (Recall tăng từ $0.1875 \to 0.3125$), nhưng đồng thời bùng nổ số lượng báo động giả (False Positives tăng vọt lên 70 ca), kéo tụt Precision xuống còn $0.0667$ và làm giảm $mAP$. Đây chính là lý do vì sao Phương pháp P bắt buộc phải ghép nối thêm Coordinate Attention để "lọc sạch" các FP do CLAHE gây ra.

---

### ❓ Câu 5: Khi $\alpha = 0.0$ (kênh L phẳng hoàn toàn), tại sao mô hình P vẫn đạt mAP = 0.0115 mà không bằng 0 tuyệt đối?
* **Trả lời sắc sảo:**  
  Khi $\alpha = 0.0$, toàn bộ kênh $L$ bị san phẳng thành hằng số $\mu_L$, nhưng hai kênh màu $a$ và $b$ vẫn được giữ nguyên. Vết nứt thực tế đôi khi có sự biến đổi nhẹ về sắc độ màu (ví dụ ẩm ướt, đọng bùn đất hoặc vật liệu trám bitum có ánh màu khác với bê tông nhựa cũ). Mạng nơ-ron sâu vẫn có thể khai thác một lượng thông tin màu sắc dư thừa cực nhỏ này để đưa ra một vài dự đoán đúng ngẫu nhiên ở ngưỡng tin cậy thấp, do đó $mAP > 0$ là hoàn toàn phù hợp với bản chất vật lý của ảnh LAB.

---

### ❓ Câu 6: Cơ chế toán học nào giải thích việc mô hình P bắt buộc phải gãy khi $\alpha \le 0.125$?
* **Trả lời sắc sảo:**  
  Điểm gãy là tất yếu về mặt lý thuyết thông tin do **hiện tượng lượng tử hóa số nguyên 8-bit ($uint8$)**.  
  Khi $\alpha$ co nén chênh lệch sáng vi mô $|\mu_c - \mu_b|$ xuống dưới $1$ mức lượng tử hóa (1 LSB), phép làm tròn $\text{round}(\cdot)$ sẽ ánh xạ cả pixel vết nứt và pixel nền xung quanh vào cùng một bin giá trị nguyên. Khi hai điểm ảnh mang cùng mã số đầu vào trong cùng một ô lưới, hàm phân phối tích lũy (CDF) của CLAHE không thể tạo ra bất kỳ độ chênh lệch nào. Tín hiệu bị san phẳng khiến các trọng số attention $g^h, g^w \to 0.5$, triệt tiêu hoàn toàn khả năng tập trung không gian của mô hình.

---

### ❓ Câu 7: Việc dời điểm gãy từ $\alpha^* = 0.50$ xuống $\alpha^* = 0.125$ có ý nghĩa thực tế như thế nào trong kiểm định đường bộ?
* **Trả lời sắc sảo:**  
  Trong điều kiện khảo sát thực tế bằng camera hành trình gắn trên xe tuần tra, ánh sáng biến thiên liên tục: xe đi qua bóng râm tán cây, gầm cầu vượt, trời nhiều mây hoặc khảo sát lúc hoàng hôn. Baseline A sẽ "mù" hoàn toàn ngay khi độ tương phản giảm $50\%$. Phương pháp P mở rộng dải tương phản hoạt động gấp 4 lần, cho phép hệ thống duy trì việc giám sát tự động liên tục mà không cần phải dừng xe hoặc lắp đặt hệ thống đèn chiếu sáng công suất lớn đắt tiền.

---

### ❓ Câu 8: Tại sao nhóm giải quyết bài toán phát hiện Bounding Box thay vì phân đoạn điểm ảnh (Segmentation) như Oliveira hay Yang et al. (FPHBN)?
* **Trả lời sắc sảo:**  
  1. *Độ phức tạp tính toán:* Phân đoạn điểm ảnh (như FPHBN [4]) có chi phí tính toán cực lớn, tốc độ suy luận dưới $10\text{ FPS}$, không thể triển khai thời gian thực trên các máy tính biên (Jetson Orin) gắn trên xe tuần tra.  
  2. *Quy chuẩn kiểm định đường bộ:* Các tiêu chuẩn quốc tế như RDD Challenge và ASTM D6433 đều đánh giá hư hại mặt đường theo cấp độ mức độ (Severity Level) và chiều dài/khu vực định vị dựa trên Bounding Box. Phương pháp Bounding Box của nhóm đạt tốc độ thời gian thực ($> 30\text{ FPS}$) trên YOLOv8 mà vẫn đáp ứng hoàn hảo yêu cầu quản lý hạ tầng giao thông.

---

### ❓ Câu 9: Việc tiền xử lý CLAHE trên CPU có làm nghẽn cổ chai tốc độ suy luận (Latency) của toàn bộ pipeline không?
* **Trả lời sắc sảo:**  
  Hoàn toàn không. Nhóm đã tối ưu hóa thuật toán CLAHE bằng OpenCV chia lưới $8 \times 8$ và chỉ thực thi trên một kênh đơn $L$ duy nhất (thay vì cả 3 kênh RGB). Thời gian tiền xử lý đo đạc được trên CPU thông thường chỉ mất khoảng $1.5 \sim 2.0\text{ ms}$ cho ảnh kích thước $600 \times 600$, chiếm chưa tới $8\%$ tổng thời gian trễ của toàn bộ pipeline ($~25\text{ ms} \approx 40\text{ FPS}$), bảo đảm tính thời gian thực vượt trội.

---

### ❓ Câu 10: Nếu gặp vết nứt chéo $45^\circ$ (không thuần túy dọc D00 hay ngang D10) thì Coordinate Attention xử lý như thế nào?
* **Trả lời sắc sảo:**  
  Phép pooling 1D theo trục $X$ và $Y$ của Coordinate Attention không loại trừ nhau mà hoạt động đồng thời. Một vết nứt xiên $45^\circ$ sẽ có hình chiếu đồng thời lên cả trục hoành và trục tung. Khi đó, cả hai mặt nạ chú ý $g^h$ và $g^w$ đều được kích hoạt tại các dải tọa độ tương ứng. Phép nhân nguyên tố $x \times g^h \times g^w$ sẽ tạo ra vùng chú ý giao thoa hình chữ nhật bao bọc chính xác đường chéo của vết nứt, duy trì độ nhạy phát hiện cao hơn nhiều so với cơ chế Global Average Pooling của SE-Net.
