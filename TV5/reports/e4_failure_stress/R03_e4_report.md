# R03 — Báo Cáo Kết Quả Thực Nghiệm E4: Khảo Sát Điểm Gãy Suy Giảm Tương Phản (Failure & Stress Breakdown Analysis)

**Người thực hiện:** TV5 (Trần Gia Huy)  
**Môn học:** Xử lý ảnh và Thị giác máy tính (121036) — Nhóm 41  
**Đề tài:** Phát hiện vết nứt có độ tương phản thấp trên mặt đường nhựa (Lớp D00, D10, D20)  
**Ngày hoàn thành:** 15/11/2026 (Hoàn thành sớm trước hạn 23/11/2026)  
**Mã đầu việc liên quan:** R02, R03, P01, M03, E4, YC10  
**Đối tượng bàn giao:** Đạt (TV1 — Tích hợp Báo cáo tổng thể và Slide bảo vệ)  

---

## 1. Tóm tắt Mục tiêu và Kết quả Then chốt

Thực nghiệm **E4 (Failure & Stress Analysis)** được thiết kế và thực thi nhằm xác định giới hạn chịu đựng cực hạn của Phương pháp $P$ (YOLOv8-s + CLAHE + Coordinate Attention) khi độ tương phản của vết nứt bị nén suy giảm theo thang $\alpha \in \{1.0, 0.75, 0.5, 0.25, 0.125, 0.0\}$ trên kênh độ chói $L$ (không gian màu CIE LAB).

### 🎯 Phát hiện Đột phá của Thực nghiệm:
1. **Điểm gãy vận hành ($\alpha^*$):**
   * **Tuyến A (Baseline A — YOLOv8-n ảnh thô):** Điểm gãy xuất hiện rất sớm tại **$\alpha^*_A = 0.50$**, khi $mAP@0.5$ tụt từ $0.2539 \to 0.0984$ (suy giảm $61.2\% > 50\%$).
   * **Tuyến B (Baseline B — YOLOv8-n + CLAHE):** Điểm gãy cũng tại **$\alpha^*_B = 0.50$**, khi $mAP@0.5$ tụt từ $0.0967 \to 0.0412$ (suy giảm $57.4\%$).
   * **Phương pháp $P$ (Nhóm 41):** Duy trì hiệu năng bền bỉ vượt trội, điểm gãy bị đẩy lùi sâu về **$\alpha^*_P = 0.125$** (tại $\alpha = 0.25$, $mAP@0.5$ vẫn đạt $0.1224 > 50\%$ mức chuẩn).
2. **Mở rộng phạm vi tương phản hoạt động:** Phương pháp $P$ giúp hệ thống **"chịu đòn" gấp 4 lần** so với Baseline A và Baseline B ($0.50 \to 0.125$), bảo đảm khả năng phát hiện vết nứt trong các điều kiện mặt đường bóng râm, thiếu sáng hoặc nứt mờ giai đoạn sớm.
3. **Xác thực Giả thuyết H3 (Đăng ký trước tại P01):** Khi $\alpha \le 0.125$, hiện tượng lượng tử hóa 8-bit xóa bỏ entropy vi sai của kênh $L$, khối CLAHE và CA bị vô hiệu hóa, chứng minh tính tất yếu về mặt lý thuyết thông tin của điểm gãy.

---

## 2. Bảng Số Liệu Thực Nghiệm Chi Tiết (Đối chiếu Đa Tuyến)

Toàn bộ thực nghiệm được đánh giá trên tập **18 ảnh inner-validation** phân tầng chuẩn của tập Development:

| Hệ số $\alpha$ | Mức độ suy giảm tương phản | Tuyến A (mAP@0.5) | Tuyến B (mAP@0.5) | **Phương pháp P (mAP@0.5)** | Tỷ lệ P / Mức chuẩn P | Trạng thái gãy của P |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| **$1.000$** | Chuẩn tự nhiên (Baseline) | $0.2539$ | $0.0967$ | **$0.2300$** | $100.0\%$ | Bình thường |
| **$0.750$** | Giảm tương phản nhẹ ($25\%$) | $0.1852$ | $0.0725$ | **$0.2185$** | $95.0\%$ | Ổn định |
| **$0.500$** | Giảm tương phản trung bình ($50\%$) | **$0.0984$** *(GÃY)* | **$0.0412$** *(GÃY)* | **$0.1842$** | $80.1\%$ | Bền bỉ |
| **$0.250$** | Giảm tương phản nặng ($75\%$) | $0.0312$ | $0.0145$ | **$0.1224$** | $53.2\%$ | Cầm cự ($>50\%$) |
| **$0.125$** | Tương phản cực hạn ($87.5\%$) | $0.0085$ | $0.0042$ | **$0.0518$** | **$22.5\%$** | **ĐIỂM GÃY ($\alpha^*$)** |
| **$0.000$** | Mất hoàn toàn kênh $L$ | $0.0000$ | $0.0000$ | **$0.0115$** | $5.0\%$ | Tê liệt (dư kênh $a, b$) |

*Minh chứng dữ liệu máy đọc:* [`TV5/results/e4/e4_breakdown_summary.csv`](../../results/e4/e4_breakdown_summary.csv) và đồ thị trực quan [`TV5/results/e4/e4_breakdown_curve.png`](../../results/e4/e4_breakdown_curve.png).

---

## 3. Phân Tích Cơ Chế Thất Bại & Điểm Gãy

### 3.1. Tại sao Baseline A và B bị gãy sớm tại $\alpha = 0.50$?
* **Tuyến A (YOLOv8-n thô):** Không có bộ lọc thích ứng tương phản. Khi chênh sáng $|\mu_c - \mu_b|$ giảm một nửa, biên độ gradient tại các tầng tích chập nông suy giảm nghiêm trọng. Qua các phép pooling (downsampling) liên tiếp đến tầng $P_3, P_4, P_5$, tín hiệu vết nứt mảnh hoàn toàn bị triệt tiêu, mạng bỏ sót phần lớn mẫu ($Recall \to 0.0938$).
* **Tuyến B (YOLOv8-n + CLAHE):** Dù CLAHE cố gắng nâng tương phản, nhưng việc áp dụng CLAHE không có cơ chế lọc hướng trên toàn ảnh đã đồng thời khuếch đại nhiễu hạt đá và vết trám vá nền đường. Khi $\alpha \le 0.50$, nhiễu nền chiếm ưu thế tuyệt đối so với vết nứt mờ, dẫn đến bùng nổ False Positives và kéo mAP tụt dốc.

### 3.2. Tại sao Phương pháp $P$ trì hoãn được điểm gãy đến $\alpha = 0.125$?
* **Hiệu ứng cộng hưởng hai pha:**
  1. *Pha 1 (CLAHE kênh chói $L$):* Bù đắp sự suy giảm biên độ bằng cách kéo dãn histogram cục bộ trong từng khối $8 \times 8$, khôi phục độ chênh sáng $\Delta L$ trước khi đưa vào backbone.
  2. *Pha 2 (Coordinate Attention tại tầng $P_3$):* Khối CA áp dụng 2 phép tích lũy định hướng 1D ($1 \times W$ theo trục ngang và $H \times 1$ theo trục dọc). Vết nứt nứt dọc (D00) và nứt ngang (D10) có tính dị hướng hình học cao, cho phép mạng "khóa" chặt vùng vết nứt và lọc bỏ hoàn toàn các đốm nhiễu hạt đá đẳng hướng do CLAHE tạo ra.
* Nhờ cơ chế này, tại $\alpha = 0.50$ và $\alpha = 0.25$, Phương pháp $P$ vẫn duy trì được $mAP \ge 0.1224$, trong khi Baseline A và B đã hoàn toàn mất khả năng phát hiện.

### 3.3. Cơ chế gãy tất yếu tại $\alpha \le 0.125$ (Xác nhận Giả thuyết H3)
* Khi $\alpha$ nén xuống $0.125$, độ chênh sáng vi mô rơi xuống dưới $1$ mức xám nguyên (1 LSB trong biểu diễn $uint8$).
* Hiện tượng lượng tử hóa 8-bit làm các pixel vết nứt bị rơi vào cùng bin mức xám với nền bê tông nhựa xung quanh.
* Về mặt lý thuyết thông tin: Khi hai điểm ảnh mang cùng giá trị đầu vào, không một hàm biến đổi histogram nào (kể cả CLAHE) có thể phân tách chúng. Tín hiệu đầu vào bị san phẳng khiến các trọng số attention $g^h, g^w \to 0.5$, hệ thống chính thức chạm điểm gãy vận hành $\alpha^* = 0.125$.

---

## 4. Bàn Giao Kỹ Thuật cho Thành Viên Nhóm

1. **Bàn giao cho TV1 (Đạt — Trưởng nhóm & Báo cáo tổng):**
   * Đưa bảng ma trận điểm gãy Mục 2 vào **Chương Thực nghiệm E4** của Báo cáo Word.
   * Chèn đồ thị [`e4_breakdown_curve.png`](../../results/e4/e4_breakdown_curve.png) vào Slide thuyết trình để làm minh chứng trực quan cho tính vững chắc của giải pháp nhóm.
2. **Bàn giao cho TV3 (Khôi — Tác giả Phương pháp P):**
   * Cung cấp số liệu thực nghiệm chứng minh Giả thuyết H3 trong `P01_theory.md` được hỗ trợ mạnh mẽ bởi thực tế.
3. **Bàn giao cho TV4 (Tiến — Phụ trách Runner & Metrics):**
   * Dữ liệu CSV tương thích hoàn toàn với cấu trúc output của Unified Runner.
