# Q05 — Kịch Bản Thuyết Trình & Bộ Câu Hỏi Vấn Đáp Bảo Vệ Đồ Án (Defense Q&A Script)

**Người thực hiện:** TV5 (Trần Gia Huy)  
**Môn học:** Xử lý ảnh và Thị giác máy tính (121036) — Nhóm 41  
**Đề tài:** Phát hiện vết nứt có độ tương phản thấp trên mặt đường nhựa (Lớp D00, D10, D20)  
**Nội dung phụ trách bảo vệ:** Công trình liên quan (R01), Tài liệu tham khảo IEEE (R04) và Thí nghiệm điểm gãy E4 (R02, R03)  
**Ngày cập nhật:** 26/11/2026 (đã đồng bộ với số liệu thực đo E1–E4 trên `main`)

---

## PHẦN I: KỊCH BẢN THUYẾT TRÌNH CỦA TV5 (~3–3.5 phút)

### Slide 1: Bối Cảnh Vật Lý & Công Trình Liên Quan (R01, R04)
> *"Kính thưa Hội đồng, em là Trần Gia Huy (TV5). Em xin trình bày phần Tổng quan công trình liên quan và Thí nghiệm kiểm tra điểm gãy E4 của Nhóm 41.*  
> *Vết nứt mặt đường nhựa là đối tượng dạng dải mảnh, diện tích nhỏ và nằm trên nền kết cấu hạt đá nhám. Khi thiếu sáng, bóng râm hoặc nứt nông, chênh lệch độ chói giữa vết nứt và nền giảm mạnh. Qua khảo sát các công trình quốc tế:*  
> *1. Nhóm phương pháp xử lý ảnh cục bộ như Oliveira & Correia (IEEE T-ITS 2013 [1]) dễ sinh biên giả do hạt đá khi chênh sáng thấp.*  
> *2. Các mạng học sâu chuẩn trên ảnh thô theo chuẩn nhãn RDD (Arya et al. [2], Maeda et al. [3]) dễ mất đặc trưng mảnh qua các tầng downsampling, trong khi các mô hình phân đoạn dày đặc như FPHBN (Yang et al. [4]) lại có chi phí tính toán nặng.*  
> *Từ đó nhóm thử nghiệm kiến trúc lai: tiền xử lý CLAHE trên kênh L (CIE LAB) kết hợp Coordinate Attention (Hou et al., CVPR 2021 [5]) tại nhánh P3 của YOLOv8-s."*

### Slide 2: Thiết Kế Thí Nghiệm Kiểm Tra Điểm Gãy E4 (R02)
> *"Theo yêu cầu bài tập lớn, ngoài đo điểm trên tập kiểm thử Evaluation (E1 và E3) và khảo sát độ nhạy tham số trên inner-validation Development (E2), nhóm phải thực hiện Thí nghiệm E4 để khảo sát giới hạn chịu đựng của phương pháp P khi tăng cường độ thách thức C có kiểm soát.*  
> *Nhóm áp dụng phép co nén affine kênh độ chói $L$ trong không gian LAB trên 18 ảnh inner-validation Development (16 GT) qua 6 mức $\alpha \in \{1.0, 0.75, 0.5, 0.25, 0.125, 0.0\}$. Tại $\alpha = 1.0$, giữ nguyên ảnh gốc để khớp đúng baseline B04; ở các mức $\alpha < 1.0$, giữ hai kênh sắc độ $a, b$ trong không gian LAB trung gian trước khi chuyển về BGR để chấm trên cùng runner `TV4Evaluator` (`pycocotools 2.0.11`) với cutoff cố định: A = `0.15`, B = `0.05`, P = `0.30`.*  
> *Tiêu chí xác định điểm gãy vận hành $\alpha^*$ do nhóm đề xuất tại R02 là giá trị $\alpha < 1.0$ lớn nhất có $mAP@0.5(\alpha^*) < 0.5 \times mAP@0.5(1.0)$ và duy trì mức giảm dưới 50% ở mức kế tiếp."*

### Slide 3: Kết Quả Thực Đo & Kết Luận Trung Thực E4 (R03)
> *(Chỉ vào đồ thị [`TV5/deliverables/e4/e4_breakdown_curve.png`](../../deliverables/e4/e4_breakdown_curve.png))*  
> *"Kết quả thực nghiệm E4 trên 18 ảnh inner-validation cho thấy bức tranh trung thực như sau:*  
> *1. Ở mức giảm tương phản nhẹ–vừa ($\alpha = 0.75$ và $0.5$), Phương pháp P giữ $mAP@0.5$ nhỉnh hơn Tuyến A (`0.2238` vs `0.2213` tại $\alpha=0.75$; `0.1871` vs `0.1657` tại $\alpha=0.5$) và tạo ít báo nhầm hơn (`FP=1` và `FP=0` so với `FP=7` và `FP=6` của A).*  
> *2. Tuy nhiên, khi nén xuống $\alpha \le 0.25$, cả P và A đều chạm điểm gãy tại **$\alpha^*_A = \alpha^*_P = 0.25$**. Riêng P từ $\alpha \le 0.25$ không còn dự đoán đúng nào ở cutoff `0.30` (`TP=0, FP=0, FN=16`, $mAP@0.5$ chỉ còn `0.0218`–`0.0244`). Do đó, **giả thuyết P dời điểm gãy $\alpha^*$ xuống thấp hơn A không được ủng hộ**.*  
> *3. Tuyến B (YOLOv8-n + CLAHE) gãy sớm ngay tại $\alpha^*_B = 0.75$ (`0.0967 -> 0.0447`) và dao động mạnh (tăng vọt lên `0.1447` ở $\alpha=0.25$ dù chỉ có 2 TP và tới 51 FP), phản ánh độ nhạy kém ổn định với nhiễu CLAHE trên mẫu nhỏ."*

---

## PHẦN II: 10 CÂU HỎI VẤN ĐÁP (Q&A) & CÂU TRẢ LỜI CHUẨN XÁC

### ❓ Câu 1: Tại sao nhóm nén tương phản trên kênh $L$ của CIE LAB mà không nén trực tiếp trên RGB? Có bảo toàn màu sắc tuyệt đối không?
* **Trả lời:**  
  Trong RGB, độ sáng và màu sắc trộn lẫn trên cả 3 kênh. Tách sang CIE LAB cho phép co nén trực tiếp kênh độ chói $L$ quanh $\mu_L$ và giữ nguyên hai kênh $a, b$ trong biểu diễn LAB trung gian.  
  *Lưu ý kỹ thuật:* Sau khi ghép $(L_\alpha, a, b)$ và chuyển ngược `LAB -> BGR` ở kiểu `uint8`, việc làm tròn và kẹp miền gamut (gamut clipping) vẫn có thể gây sai lệch nhỏ về sắc độ hoặc pixel (thực tế kiểm thử cho thấy ngay cả round-trip ở $\alpha = 1.0$ cũng làm đổi ~72–82% pixel). Vì vậy, tại $\alpha = 1.0$ hàm `apply_contrast_stress` trả về bản sao ảnh gốc để bảo toàn mốc $M(1.0)$, còn ở $\alpha < 1.0$ phép biến đổi giữ $a, b$ ở tầng LAB trung gian chứ không khẳng định bất biến màu tuyệt đối sau khi chuyển về BGR.

---

### ❓ Câu 2: Tại sao chọn ngưỡng giảm $> 50\%$ làm tiêu chí điểm gãy $\alpha^*$? Đây có phải chuẩn quốc tế không?
* **Trả lời:**  
  Không, đây là **quy ước vận hành nội bộ** do nhóm đề xuất trong `P01_theory.md` và chuẩn hóa thành quy tắc cụ thể trong `R02_e4_design.md` (không đồng nhất với chuẩn $-3\text{ dB}$ trong xử lý tín hiệu vì $mAP@0.5$ không phải đại lượng công suất). Mốc 50% giúp phân biệt suy giảm chấp nhận được với trạng thái mất quá nửa hiệu năng ban đầu, kèm điều kiện mức $\alpha$ kế tiếp cũng giữ dưới 50% để tránh kết luận nhầm do dao động ngẫu nhiên (như dao động cục bộ của Tuyến B).

---

### ❓ Câu 3: Tại sao trên E4 thực tế, Phương pháp P lại gãy cùng $\alpha^* = 0.25$ với Baseline A thay vì chịu đựng sâu hơn?
* **Trả lời:**  
  Dữ liệu thực đo từ [`e4_breakdown_summary.csv`](../../deliverables/e4/e4_breakdown_summary.csv) và [`e4_by_stratum.csv`](../../deliverables/e4/e4_by_stratum.csv) cho thấy hai nguyên nhân chính:
  1. **Điểm tin cậy tụt dưới cutoff `0.30`:** Tại $\alpha = 0.5$, P chỉ còn 2 TP và 0 FP (`mAP@0.5 = 0.1871`); khi giảm tiếp xuống $\alpha = 0.25$, biên độ tín hiệu yếu đi khiến không còn dự đoán nào của P vượt được cutoff vận hành `0.30` (`TP=0, FP=0, FN=16`).
  2. **Giới hạn ở tầng tương phản thấp:** Trên cả 6 ảnh (3 GT) của `Tuong_phan_thap`, P cũng như A và B đều đạt `TP = 0` tại cutoff vận hành ngay từ $\alpha = 1.0$, và từ $\alpha \le 0.25$ thì `mAP@0.5` trên ranking của P cũng về `0.0000`. Kết quả này đồng nhất với **E1** (trên 27 ảnh Evaluation, AP50 của P là `3.27%`, chưa vượt A `4.29%` hay B `7.84%`) và **E3** (tắt CLAHE làm AP50 tăng từ `3.27%` lên `6.91%`).

---

### ❓ Câu 4: Tại sao Baseline B (YOLOv8-n + CLAHE) có kết quả dao động bất thường (`mAP@0.5` tại $\alpha = 0.25$ lại cao hơn $\alpha = 1.0$)?
* **Trả lời:**  
  1. Tuyến B dùng cutoff thấp (`0.05`) và khuếch đại tương phản bằng CLAHE không có lọc hướng, dẫn đến bùng nổ báo nhầm (`FP = 45–100` trên 18 ảnh).
  2. Tập inner-validation chỉ có **18 ảnh / 16 GT**, nên chỉ cần thứ hạng confidence của **1–2 hộp đúng** thay đổi giữa đống FP là `mAP@0.5` có thể nhảy vọt (từ `0.0369` ở $\alpha=0.5$ lên `0.1447` ở $\alpha=0.25$ dù số TP thực tế giảm từ 3 xuống 2 và FP vẫn là 51). Do đó B vẫn bị đánh giá là gãy sớm tại $\alpha^*_B = 0.75$ và thiếu ổn định.

---

### ❓ Câu 5: Tại $\alpha = 0.0$ (kênh $L$ phẳng hoàn toàn), tại sao $mAP@0.5$ của A, B, P vẫn lớn hơn 0?
* **Trả lời:**  
  Khi $\alpha = 0.0$, kênh $L$ bị san phẳng thành hằng số $\mu_L$, nhưng thông tin trên hai kênh sắc độ $a, b$ vẫn còn. Tuy nhiên với 18 ảnh / 16 GT và ngưỡng sàn `0.001` khi tính AP:
  - P có `TP = 0, FP = 0` tại cutoff `0.30` (giá trị `mAP@0.5 = 0.0244` chỉ đến từ các box score rất thấp $< 0.30$).
  - A có `2 TP` nhưng đi kèm `14 FP`; B có `1 TP` nhưng đi kèm `100 FP`.  
  Như vậy các TP xuất hiện ở $\alpha = 0.0$ chỉ mang tính ngẫu nhiên / nhiễu nền trên tập mẫu nhỏ, không chứng minh khả năng phát hiện thực tế khi mất hoàn toàn tương phản độ chói.

---

### ❓ Câu 6: Cơ chế lượng tử hóa 8-bit (< 1 LSB) có giải thích được điểm gãy ở mọi tầng tương phản không?
* **Trả lời:**  
  Không áp dụng đồng loạt cho mọi tầng. Theo công thức $\Delta L_\alpha = \alpha \cdot \Delta L_0$ trong `R02_e4_design.md`:
  - Chỉ đối với các vết nứt **tương phản thấp tự nhiên** ($\Delta L_0 \le 8$), khi nén về $\alpha = 0.125$ độ chênh lý thuyết mới giảm xuống $\le 1.0$ LSB (lượng tử hóa `uint8` gộp pixel nứt và nền vào cùng bin).
  - Đối với tầng **trung bình và cao** ($\Delta L_0 \approx 15\text{--}30$), tại $\alpha = 0.25$ và $0.125$ độ chênh lý thuyết vẫn còn khoảng $3.8\text{--}7.5$ LSB và $1.9\text{--}3.75$ LSB. Việc P rơi về `TP = 0` từ $\alpha = 0.25$ cho thấy hiệu năng suy giảm và điểm tin cậy tụt dưới cutoff `0.30` xảy ra *trước* khi tín hiệu bị triệt tiêu hoàn toàn xuống dưới 1 LSB.

---

### ❓ Câu 7: Nhóm dùng định dạng Bounding Box thay vì Segmentation dựa theo chuẩn nào?
* **Trả lời:**  
  Nhóm lựa chọn bài toán phát hiện Bounding Box với 3 lớp (`D00` nứt dọc, `D10` nứt ngang, `D20` nứt lưới) để tương thích trực tiếp với **hệ thống nhãn của bộ dữ liệu RDD / GRDDC** (Arya et al. [2], Maeda et al. [3]) và giao thức đánh giá `TV4Evaluator`. (Lưu ý: các tiêu chuẩn khảo sát hiện trạng mặt đường như **ASTM D6433** quy định quy trình khảo sát chỉ số PCI ngoài hiện trường, không phải quy chuẩn định dạng bounding box cho học sâu).

---

### ❓ Câu 8: Phương pháp P có khắc phục được lỗi của Baseline B trong thực tế và có chứng minh được tối ưu qua E2 không?
* **Trả lời:**  
  Trên E4, P giảm đáng kể số báo nhầm so với B (`FP = 0–2` so với `45–100` của B) và giữ Precision cao hơn A ở $\alpha = 0.75$–$0.5$. Tuy nhiên trên **E1 (27 ảnh Evaluation)**, AP50 của P (`3.27%`) chưa vượt A (`4.29%`) hay B (`7.84%`), và trên **E2** (`clip_limit ∈ {1, 2, 4}`, `r ∈ {4, 8, 16}`) kết quả chỉ mô tả độ nhạy tham số quanh cấu hình khóa (vì `r = 8` dùng checkpoint khóa ngày 07/11 train bằng OpenCV CLAHE, còn `r = 4, 16` train trên nhánh khảo sát bằng NumPy CLAHE). Nhóm không khẳng định `P` đã tối ưu hay đã giải quyết triệt để thách thức tương phản thấp.

---

### ❓ Câu 9: Khối CLAHE trong Phương pháp P chạy bằng OpenCV hay tự cài? Có đo tốc độ real-time (FPS) không?
* **Trả lời:**  
  Trong mã nguồn production hiện tại (`TV3/src/proposed_method/clahe.py`), bước CLAHE trên kênh $L$ được **tự cài bằng NumPy** (histogram, clipping, redistribution, CDF, LUT và nội suy song tuyến) và chỉ gọi OpenCV để đọc/đổi màu/resize ảnh (còn checkpoint khóa ngày 07/11 được huấn luyện lịch sử bằng OpenCV CLAHE). Các thực nghiệm E1–E4 của nhóm tập trung đánh giá các chỉ số chính xác phát hiện (`mAP@0.5`, `mAP@0.5:0.95`, `Precision`, `Recall`, `F1`) chứ **chưa thực hiện benchmark tốc độ suy luận (FPS / latency)** trên phần cứng triển khai thực tế, nên nhóm không đưa ra cam kết định lượng về tốc độ real-time.

---

### ❓ Câu 10: Với vết nứt chéo $45^\circ$, Coordinate Attention hoạt động như thế nào?
* **Trả lời:**  
  Coordinate Attention tạo hai bản đồ chú ý 1D theo trục dọc và trục ngang rồi nhân tách biến theo từng phần tử ($Y_c(i,j) = X_c(i,j)\,a_c^h(i)\,a_c^w(j)$). Khi vết nứt nằm chéo, hình chiếu của nó kích hoạt các dải tọa độ trên cả hai trục nên tích $a_c^h \cdot a_c^w$ vẫn có thể giữ lại phản hồi tại vùng giao cắt chứa vết nứt; tuy nhiên vì đây là tích tách biến dạng hình chữ nhật chứ không phải mặt nạ chéo chuyên biệt, các điểm giao ngoài đường chéo cũng được nhân trọng số tương ứng, nên đây là đặc tính hỗ trợ giữ thông tin định hướng chứ không phải bảo đảm hình học tuyệt đối hay cam kết vượt trội trên mọi góc nghiêng.
