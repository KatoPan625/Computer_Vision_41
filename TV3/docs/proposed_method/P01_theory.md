# P01 — Cơ sở lý thuyết và dự đoán trước khi triển khai P

**TV3 — Khôi · môn 121036 · bản review 1.1 · ngày 05/11/2026.**

Bản review này cập nhật trạng thái và nguồn; đăng ký trước `P01-v1.0` ngày04/11/2026 ở mục8 cùng toàn bộ đề xuất E4 ở mục6.3 được giữ nguyên byte.

Trạng thái: **Khôi đã chọn thiết kế đầu tiên để triển khai; chưa nghiệm thu hiệu quả hoặc tính tối ưu**. P đã được chọn: **YOLOv8-s + CLAHE + Coordinate Attention (CA)**, đầu ra bounding box. Không dùng phương án chuẩn hóa nền ứng viên trong đặc tả thay cho quyết định này. Tài liệu này gom quyết định phương pháp, liên hệ bài giảng và tham số vào một chỗ để hạn chế file trùng nội dung.

Đây là tài liệu cơ chế và thiết kế P, không phải báo cáo hiệu quả detection. Thiết kế gốc được ghi trước source P02; bản review1.1 phản ánh tiến độ sau kiểm tra kỹ thuật và trước huấn luyện P. Ở thời điểm ghi bản1.0 chưa có code/weights/run P. Cập nhật P02: đã có source và kiểm tra kỹ thuật với weights ngẫu nhiên trên Development; chưa có weights fine-tune hoặc metric P, chưa chạy E1–E4. Xem [kết quả kỹ thuật và hướng dẫn](../../README.md#p02--source-và-kiểm-tra-kỹ-thuật). R01 của Huy chưa tìm thấy trong repository; định nghĩa cường độ C và quy trình E4 còn chờ đối chiếu. Chưa kiểm lại Sheet trực tuyến, không coi là lịch mới nhất đã xác minh.

## 1. Tác vụ, thách thức C và bằng chứng đã có

Phát hiện ba loại hư hỏng trên đường nhựa: **D00 nứt dọc, D10 nứt ngang, D20 nứt dạng mai rùa**. Mỗi đối tượng có bounding box và nhãn lớp; không có mask phân đoạn. D40/D43/D44/D50 ngoài phạm vi. Các baseline được giữ nguyên: A=YOLOv8-n raw; B=YOLOv8-n+CLAHE; C=Faster R-CNN ResNet-50-FPN theo implementation hiện có. Metric chính mAP@0.5; phụ mAP@0.5:0.95, Precision/Recall/F1.

**C là sự gần nhau của mức sáng vết nứt và nền nhựa lân cận**, làm tín hiệu hình dạng khó tách khỏi biến thiên nền. Cần phân biệt:

| Yếu tố | Đại lượng thay đổi | Quan hệ với C |
|---|---|---|
| Tương phản thấp | Chênh mức sáng vết nứt/nền nhỏ | Chiều khó đang nghiên cứu |
| Bóng/chiếu sáng không đều | Mức nền thay đổi theo vị trí | Có thể làm giảm tương phản cục bộ hoặc tạo biên giả |
| Texture/nhiễu | Phương sai nền và đáp ứng cạnh tăng | Có thể che tín hiệu dù chênh mức trung bình vẫn còn |
| Mờ | Thành phần tần số cao và biên suy giảm | Tăng tương phản không đảo được toàn bộ phép làm mờ |
| Nứt mảnh/resize | Bề rộng hữu hiệu giảm; trộn pixel | Có thể mất tín hiệu trước khi CA hoạt động |

Để lập luận, xét các tập pixel vết nứt và nền lân cận **giả định biết được**, với trung bình \(\mu_c,\mu_b\), độ lệch chuẩn \(\sigma_c,\sigma_b\). Hai đại lượng tham chiếu là

\[
C_W=\frac{|\mu_c-\mu_b|}{\mu_b+\epsilon},\qquad
d'=\frac{|\mu_c-\mu_b|}{\sqrt{(\sigma_c^2+\sigma_b^2)/2+\epsilon^2}}.
\]

\(\epsilon>0\) cùng đơn vị mức sáng. \(C_W\) mô tả chênh sáng tương đối; \(d'\) còn xét độ phân tán. **Chưa dùng hai công thức này để chia tầng dữ liệu**: bbox chứa cả nền, không xác định tập pixel nứt; lấy trung bình trong/ngoài bbox rồi gọi là tương phản nứt thật sẽ gây sai lệch. Đạt/Huy cần chốt rubric đo C hoặc quy trình đo lát cắt/mẫu pixel trên Development. Không đổi ba tầng đã công bố bằng một ngưỡng tự đặt sau kết quả.

### 1.1. Hạn chế F từ báo cáo Development của An

Các số dưới đây được đọc từ [validation_comparison.csv](../../../TV2/reports/tv2_development/validation_comparison.csv) và [case_diagnostics.csv](../../../TV2/reports/tv2_development/case_diagnostics.csv), cùng [report.md](../../../TV2/reports/tv2_development/report.md). Đây là **kết quả An đã lưu**, chưa được TV3 chạy lại vì thiếu checkpoint.

| Ca của A | Dấu hiệu trong CSV | Diễn giải được phép |
|---|---|---|
| `Japan_000070`, tầng thấp, hai D10 | GT0: best correct-class IoU≈0.648758 nhưng score≈0.002748; GT1: best IoU≈0.036332 | Có cả tín hiệu box đúng nhưng thiếu confidence và thất bại định vị; hạ cutoff không giải quyết hết |
| `Japan_000091`, tầng trung bình, D00 | Best IoU≈0.677122, score≈0.013368 | Box phù hợp có score dưới cutoff A=0.15 |
| `Japan_001180`, tầng cao, D20 | Best correct-class IoU≈0.875084, score≈0.097759; box sống ở cutoff là D00, score≈0.396662, IoU≈0.039135 | Có yếu tố lớp/confidence/hình học; không quy hết cho tương phản thấp |

Trên **18 inner-validation**, AP50 lưu sẵn: A≈0.253881, B≈0.096671, C≈0.168588. B thấp hơn A trong cấu hình này là lý do phải kiểm giả thuyết khuếch đại texture, **không chứng minh CLAHE luôn có hại**, cũng không chứng minh CA sẽ khắc phục. A/B chạy 20 epoch, C 8 epoch và khác kiến trúc/optimizer; không suy ra xếp hạng tổng quát từ bảng nhỏ này.

F được đề xuất cho P: biểu diễn của detector có thể chưa tách tốt **tín hiệu hình dạng nứt yếu** khỏi **texture nền**; CLAHE đơn lẻ có thể đồng thời nâng cả hai. Đây là **giả thuyết cơ chế**, chưa phải kết luận nguyên nhân E1. E1 còn cần người phụ trách kiểm soát các chiều khó khác và báo theo tầng [5, tr.8].

## 2. P được chọn và ranh giới giao diện

### Quyết định triển khai được Khôi xác nhận — 04/11/2026

Khôi đã chọn phương án đầu tiên dưới đây để triển khai P02; đây là xác nhận thiết kế thử nghiệm, không phải nghiệm thu hiệu quả/tính tối ưu. Phần dự đoán đăng ký trước ở mục8 được giữ nguyên byte; không thêm ngưỡng E4. Source P02 hiện đã có và đã qua kiểm tra kỹ thuật; xem bằng chứng ở mục10. Việc chọn thiết kế không đồng nghĩa Huy/nhóm đã duyệt rubric E4 hoặc P01 đã được nghiệm thu.

| Quyết định | Đối chiếu thực tế / phương án triển khai |
|---|---|
| Detector | YAML YOLOv8-s của Ultralytics8.4.201, scale s, nc=3; build model ngẫu nhiên không tải weights |
| Tensor đã chạy kiểm tra | Input `[1,3,640,640]` → node15/P3 `[1,128,80,80]`, node18/P4 `[1,256,40,40]`, node21/P5 `[1,512,20,20]`; decoded head `[1,7,8400]`; stride8/16/32 |
| CA | Node22 mới lấy trực tiếp node15; C128→128, output giữ shape P3; Detect node23 nhận `[22,18,21]`. Giữ nguyên node15→16, P4/P5 |
| CLAHE | LAB/L uint8, clip2.0, grid(8,8), đúng một lần trước resize ở cả dataset training/validation và API predict nhận raw BGR |
| CA reduction / E2 | Xuất phát r8 (m16); khảo sát r4/8/16 (m32/16/8). CLAHE clip1/2/4; chưa chọn giá trị tối ưu |
| E3 | Bypass riêng CLAHE/CA và master OFF cả hai; giữ graph/weights/dữ liệu/ngưỡng; OFF CA là identity, không thay detector |
| Weights khởi tạo | Source YOLOv8-s head22 được ánh xạ sang head23; chỉ cho khác tensor classifier khi nc nguồn khác3 và phải báo rõ. YOLOv8-n không tương thích; CA khởi tạo mới phải train |
| Checkpoint P | Bundle state_dict + cấu hình + metadata, load strict cùng kiến trúc/reduction. Round-trip checkpoint ngẫu nhiên chỉ chứng minh khả năng lưu/nạp, không chứng minh có P đã train |

Phạm vi implementation hiện có: `TV3/src/proposed_method/preprocessing.py`, `attention.py`, `detector.py`, `training.py` và `TV3/tests/proposed_method/test_p_pipeline.py`. Các test đã kiểm tra graph, forward/backward, ánh xạ weights ngẫu nhiên và API; chưa kiểm tương thích một checkpoint YOLOv8-s pretrained thật, chưa chạy optimizer/training end-to-end. Lượt review P01 này chỉ sửa tài liệu, không triển khai tiếp P02.

### 2.1. Thứ tự xử lý

```mermaid
flowchart LR
    I["BGR uint8, H×W×3"] --> L["BGR → LAB; lấy L"]
    L --> C["CLAHE trên L; giữ a,b"]
    C --> B["LAB → BGR, nguyên H×W"]
    B --> Y["YOLOv8-s: resize/letterbox, backbone, neck"]
    Y --> F["Feature P3 trước Detect"]
    F --> A["Coordinate Attention C→C"]
    A --> D["Detect P3/P4/P5; NMS; trả tọa độ ảnh gốc"]
    Y --> D
    D --> O["boxes, class_ids, scores"]
```

Mũi tên trực tiếp từ YOLO tới Detect là các nhánh P4/P5. **Khối giải quyết C gồm CLAHE và CA**, một khối tác động mức sáng ảnh, một khối tác động feature học được. Các bước khác tái sử dụng detector/pipeline chung.

1. Nhận BGR `uint8`, `(H,W,3)`; không nhận XML/GT, không sửa mảng ảnh của caller.
2. Nếu CLAHE bật: chuyển BGR→LAB theo OpenCV, xử lý **chỉ L 8-bit**, ghép lại a/b và chuyển BGR. Áp đúng một lần trên ảnh raw, **trước resize/letterbox**, nhất quán train/inference. Không đưa ảnh từ thư mục CLAHE tham khảo vào pipeline rồi áp lần hai. Giữ a/b ở bước ghép không bảo đảm RGB sau làm tròn/gamut giống tuyệt đối màu gốc.
3. Detector là YOLOv8-s ba lớp. CA nằm trên nhánh feature P3 cuối neck, ngay trước đầu Detect. P4/P5 giữ như mô hình nền; train phải cập nhật CA cùng detector, không gắn CA ngẫu nhiên vào weights rồi coi là P đã học.
4. Inference dùng chính quá trình resize/letterbox và ánh xạ box về ảnh gốc của Ultralytics; không đảo scale lần hai. Hậu xử lý giữ floor score 0.001, NMS class-aware IoU 0.5, tối đa 100 box toàn ảnh theo giao diện hiện có.
5. Public `predict(image_bgr)` trả `{"boxes": [...], "class_ids": [...], "scores": [...]}`; caller gắn `image_id`. Ba list cùng độ dài, có thể rỗng. XYXY float, 0-based half-open trên ảnh gốc; D00/D10/D20↔0/1/2. Không xuất mask, box normalized hoặc nhãn ngoài phạm vi.

Nguồn interface: [detector_protocol.md](../../../TV2/docs/detector_protocol.md), [p_handoff_contract.md](../../../TV2/docs/p_handoff_contract.md), [mapping đã audit](../../reports/proposed_method/repository_audit.md#giao-dien). Đây là hợp đồng thật, không phải một API runner P mới: runner hiện chỉ nhận **cache P để score**, chưa có inference `--model P`. An phụ trách nhận B04; TV3 không tạo lại baseline, runner hoặc evaluator.

### 2.2. Vị trí CA được đề xuất cho P02

Đã đọc YAML YOLOv8 trong **Ultralytics 8.4.201 đang cài**, file `TV3/.venv/lib/python3.13/site-packages/ultralytics/cfg/models/v8/yolov8.yaml`. Scale s có width multiplier 0.50; node15 là C2f P3 với 128 kênh, node18/21 là P4/P5; Detect hiện lấy `[15,18,21]` [9].

Thiết kế: giữ các node0–21, thêm **CA từ node15**, rồi Detect nhận `[CA(P3),18,21]`. Nếu biểu diễn YAML bằng cách chèn CA ở cuối trước Detect, CA là node22, Detect thành node23; **không đổi đường node15→16 trong PAN**. Đã dựng graph P02 bằng module PyTorch từ YAML thật và kiểm forward640, số kênh, output shape cùng ánh xạ weights trong test. Không suy rằng mọi fork/version đều có đúng các index này.

Lý do chọn một nhánh: P3 có độ phân giải feature cao hơn P4/P5, phù hợp giả thuyết tín hiệu mảnh cần giữ chi tiết. Chèn ở cả ba nhánh làm thay đổi nhiều tham số hơn và tăng khó phân tích trên tập nhỏ; chèn chỉ ở P5 xử lý sau nhiều downsampling. Đây là quyết định kỹ thuật **chưa được chứng minh tối ưu**. Stride8 không có nghĩa mọi vết nứt dưới8pixel đều không thể phát hiện.

## 3. Cơ chế CLAHE: ảnh thay đổi ở đâu?

Histogram equalization nối từ phân bố mức sáng/CDF trong bài18 [1, tr.40] sang biến đổi cục bộ. Với tile \(t\), histogram \(n_t(k)\), \(N_t\) pixel và \(K=256\) mức:

\[
\tau_t=\max\left(1,\left\lfloor\lambda N_t/K\right\rfloor\right),\quad
\bar n_t(k)=\min(n_t(k),\tau_t),\quad
E_t=\sum_k(n_t(k)-\bar n_t(k)).
\]

Phân phối lại \(E_t\) vào các bin tạo \(\tilde n_t\), rồi lập LUT theo CDF:

\[
T_t(k)\approx \operatorname{round}\left(\frac{K-1}{N_t}\sum_{j=0}^k\tilde n_t(j)\right),\qquad
L'(p)=\sum_{t\in\mathcal N(p)} w_t(p)T_t(L(p)).
\]

\(w_t\) là trọng số nội suy giữa bốn tile lân cận, tổng bằng1. Công thức mô tả CPU CLAHE8-bit OpenCV; chi tiết làm tròn/phần dư/biên cần đối chiếu implementation khi P02 kiểm output [7]. LUT này **không phải** công thức global equalization trừ CDFmin trong mọi trường hợp. `tileGridSize=(8,8)` là **số tile**, không phải tile8×8pixel. `clipLimit=2` là hệ số chuẩn hóa theo số pixel/tile, không phải cắt mọi bin ở2pixel. Redistribution có thể nâng bin lại qua cap ban đầu; không suy một giới hạn gain cứng từ cap đó.

Ở vùng có nhiều mức sáng tập trung, ánh xạ có thể giãn chênh mức còn tồn tại, giúp các bộ lọc thấy biên yếu rõ hơn. Đạo hàm bên dưới là gần đúng liên tục của ánh xạ LUT rời rạc, không phải cam kết gain tại mọi pixel hoặc tại mức sáng đã bị lượng tử hóa trùng nhau. Xét gần đúng tuyến tính trong vùng có cùng LUT và trọng số gần cố định:

\[
\Delta L'\approx T'(L)\Delta L,\qquad
\nabla L'\approx T'(L)\nabla L.
\]

Nhưng nhiễu/texture trong cùng khoảng mức sáng cũng có thể được giãn. Nếu cùng chịu gain \(a\), cả tín hiệu và độ lệch chuẩn nhiễu cùng nhân \(|a|\): không có bảo đảm SNR tăng. CLAHE không phải denoiser; nội suy tile còn làm ánh xạ phụ thuộc vị trí. Đây là lý do khảo sát clipLimit và theo dõi FP ở ảnh zero-target thay vì chỉ nhìn ảnh sáng/rõ hơn [6].

Không thêm Gaussian blur, high-pass, Canny hay FFT vào P phiên bản này. Bài18/20 cho biết làm mượt giảm cả nhiễu lẫn chi tiết mảnh, trong khi high-pass tăng cả biên và texture [1], [2]. Những kỹ thuật đó giải thích trade-off, không phải các khối đang có trong P. **Tắt CLAHE phải bypass nguyên ảnh; `clipLimit=0` không phải OFF**, vì trong implementation tham chiếu nó bỏ giới hạn clipping mà vẫn equalize [7].

## 4. Cơ chế Coordinate Attention: feature thay đổi ở đâu?

Với \(X\in\mathbb R^{C\times H_f\times W_f}\), CA của Hou và cộng sự giữ một tọa độ khi tổng hợp theo tọa độ kia [8]:

\[
z_c^h(i)=\frac1{W_f}\sum_j X_c(i,j),\qquad
z_c^w(j)=\frac1{H_f}\sum_i X_c(i,j).
\]

Ghép hai descriptor, Conv1×1→BN→h-swish, tách lại hai chiều; hai Conv1×1 và sigmoid tạo \(a^h,a^w\). Output:

\[
Y_c(i,j)=X_c(i,j)a_c^h(i)a_c^w(j),\quad
m=\max(8,\lfloor C/r\rfloor).
\]

\(m\) là số kênh bottleneck trong **code tác giả** [8a]; chọn input/output cùng C để giữ shape. Đây là attention định hướng trên feature, không trực tiếp tăng histogram ảnh. Kiến thức nối về pooling, convolution học được, BN và receptive field trong bài27 [4, tr.188–192].

**Lập luận thích nghi của nhóm:** cấu trúc nứt kéo dài có thể để lại đáp ứng liên tục theo hàng/cột, dù mỗi điểm yếu; tổng hợp có tọa độ có thể giúp phân biệt với một phần texture cục bộ. Kỳ vọng này phụ thuộc feature đã học và dữ liệu, không đồng nhất hướng D00/D10 với một trục ảnh ở mọi góc chụp. CA chưa được bài gốc chứng minh riêng cho nứt nhựa tương phản thấp.

Giới hạn suy ra từ công thức: gate sigmoid nằm trong(0,1), nên không được nói khối này tự khuếch đại độ lớn tuyệt đối của feature đầu vào; nó có thể thay đổi **độ nổi tương đối**, cùng khả năng thích nghi của các lớp được huấn luyện. Mặt nạ mỗi kênh có dạng tích hai vector, hạn chế mô tả cấu trúc bất quy tắc; pooling có thể pha loãng tín hiệu rất ngắn/mảnh. Vạch sơn, bóng và mép vá cũng có cấu trúc kéo dài, có thể được chú ý sai. CA không khôi phục tín hiệu pixel đã mất do clipping/quantization/resize.

## 5. Liên hệ bài giảng và phần đóng góp

Số trang dưới đây là **trang PDF tính từ1**, có thể khác số slide in trên trang. Đã trích text của toàn bộ năm PDF và đối chiếu các trang liên quan; không gán CLAHE/CA cho bài giảng nếu bài chỉ trình bày kiến thức nền.

| Nguồn | Nội dung đối chiếu | Sử dụng trong lập luận P |
|---|---|---|
| Bài18 tr.37–40 | Point operators, affine/gamma, histogram/CDF | Phân biệt đổi sáng toàn cục với ánh xạ histogram cục bộ; giải thích chênh mức sáng |
| Bài18 tr.47–52 | Convolution, Gaussian, gradient/Sobel | Biên yếu tạo đáp ứng nhỏ; trade-off nhiễu/chi tiết; không nhận Gaussian là khối P |
| Bài20 tr.10–15 | Tần số thấp/cao, convolution theorem, Gaussian | Nứt và texture đều có thể chứa thành phần tần số cao; tăng tương phản không đồng nghĩa tách hai nguồn |
| Bài23 tr.19–23 | Cạnh yếu, hysteresis, pipeline Canny | Minh họa đáp ứng yếu có thể bị ngưỡng loại; không suy score YOLO là gradient hoặc ngưỡng Canny |
| Bài23 tr.27 | P/R/F1 cho cạnh | Khái niệm TP/FP/FN; P này đánh giá **box theo IoU**, không dùng pixel-edge metric |
| Bài27 tr.188–192 | Learned convolution, BN/pooling, receptive field/GAP | Cơ sở giải thích CA factorized pooling trên feature; mô hình học được vẫn phải giải thích cơ chế |
| Đề41 tr.1–2,6–8 | C/F/P, cơ chế, mức mới, dự đoán trước, E1–E4 | Không coi chạy API là đóng góp; dự đoán được phép bị bác bỏ |

**Kế thừa:** kiến trúc YOLOv8 thuộc Ultralytics; nguồn weights pretrained sẽ phải được khai báo khi thực sự nhận/nạp (hiện chưa có); CLAHE/OpenCV là kỹ thuật và implementation có sẵn; CA cùng công thức/gate theo Hou và code tác giả. Không nhận mình phát minh các thành phần đó.

**Phần nhóm thiết kế và cần kiểm chứng:** đặt một CA trên P3 với nguyên đường PAN, gắn CLAHE nhất quán train/inference, chọn phạm vi tham số tránh sweep trùng bottleneck, và thiết kế đối chứng tách tác động kiến trúc s/n khỏi khối xử lý C. Lập luận quantization/texture/resize và dự đoán dưới đây là phần phân tích của nhóm. Đây là **mức thích nghi/kết hợp có lý luận dự kiến**, chưa tự tuyên bố đã đạt mức mới2/3. Chỉ bọc hai API rồi có output không đủ đáp ứng YC06; nhóm còn phải chứng minh bằng E2/E3/E4, ảnh trung gian và phân tích thất bại [5, tr.6–8]. Nếu không chứng minh được đóng góp, báo trung thực, không đổi tên thành thuật toán mới.

## 6. Tham số và thí nghiệm dự kiến — chưa chạy

### 6.1. Cấu hình xuất phát và E2

| Thành phần | Giá trị xuất phát đề xuất | Khảo sát E2 | Lý do / điều kiện |
|---|---|---|---|
| CLAHE clipLimit \(\lambda\) | 2.0 | **1.0,2.0,4.0** | Bắt đầu theo B; xét gain và FP texture, không gọi2.0 là tối ưu |
| CLAHE tileGridSize | (8,8) | Cố định trong sweep clip; có thể khảo sát (4,4),(8,8),(16,16) riêng | Số tile; tile nhỏ hơn nhạy cấu trúc cục bộ nhưng ít mẫu histogram hơn |
| CA vị trí | Một khối nhánh P3 | Cố định | Giữ ít biến; không đồng thời đổi cả vị trí và reduction |
| CA reduction \(r\) | 8 | **4,8,16** | Với C128: m=32,16,8, ba bottleneck khác nhau thật |
| YOLO input size | 640 | Cố định | Khớp cấu hình chung, không tự chuẩn hóa ảnh gốc thành600 |
| Seed / thiết bị protocol hiện tại | 42 / CPU | Cố định và ghi threads=4 | Thay thiết bị cần ghi rõ, không bảo đảm bitwise giữa mọi máy |
| Confidence cho P/R/F1 | **Chưa chọn** | Chọn trên inner-validation theo protocol Tiến duyệt, rồi khóa | Không dùng cutoff tối ưu của A làm cutoff tối ưu P |
| AP/NMS/max detections | Theo mục2.1/7 | Giữ cố định | Tránh trộn score cutoff với AP |

Không dùng sweep r=16/32/64 tại C128: do `max(8,C//r)`, cả ba đều thành m8, không khảo sát năng lực khác nhau. E2 tối thiểu khảo sát **cả clip và r**, mỗi cái ba giá trị; thay một yếu tố/lượt. Giữ split, seed, ngân sách train, initialization protocol, augmentation, optimizer và cách chọn checkpoint; ghi thay đổi m/parameter count. r thay graph nên cần train các biến thể; không lấy weights khác shape nạp im lặng. Với clip, so sánh pipeline train/inference nhất quán; chỉ đổi clip lúc inference phải ghi là stress test, không nhập nhằng với thí nghiệm train đầy đủ. Ngân sách epoch/batch/lr P chưa chốt với An, không giả định weights/khả năng train đã có.

Đầu ra cần cho P02/P03: raw; L trước/sau CLAHE; BGR sau CLAHE; letterbox; feature P3 trước/sau CA với cùng quy tắc hiển thị; gate hàng/cột; box cuối. Tensor feature không phải ảnh phục hồi; lưu tensor/stat bên cạnh preview để tránh mỗi ảnh tự normalize làm sai diễn giải. Ghi ID Development, config, code version, checkpoint/hash, seed, thư viện, lệnh và thời gian. Hiện đã có preview ghép raw/L/CLAHE/letterbox/feature CA và thống kê tensor cho hai ảnh Development với weights ngẫu nhiên (mục10); chưa có gate hàng/cột xuất riêng hoặc ảnh box từ P đã train. Không nhận preview technical là bằng chứng xử lý C hoặc tạo output giả/file `complete=true`.

### 6.2. E3: tắt đúng khối xử lý C

**Công tắc đã có trong `PConfig` và API `PDetector.set_ablation`, không phải cờ CLI của runner chung:** `enable_c_block`, `enable_clahe`, `enable_ca`. Master OFF buộc bypass cả CLAHE lẫn CA. OFF CLAHE trả ảnh raw nguyên giá trị, không đi LAB round-trip; OFF CA trả feature identity. Giữ YOLOv8-s, head ba lớp, resize, NMS, dữ liệu, cutoff, seed và **cùng một checkpoint P đã train**, không reload YOLOv8-n hoặc train lại giữa các chế độ.

| Chế độ | CLAHE | CA | Mục đích |
|---|---|---|---|
| P11 | ON | ON | P đầy đủ |
| P10 | ON | OFF | Bỏ riêng attention |
| P01 | OFF | ON | Bỏ riêng CLAHE; tên chế độ này không phải mã công việc P01 |
| P00 | OFF | OFF | Đối chứng cùng weights, bỏ toàn khối C |

Khi chạy thí nghiệm sau này, đặt tên run `clahe_on_ca_off`, v.v. để tránh nhầm mã công việc. Kiểm checksum weights trước/sau, chỉ mode ON/OFF được đổi; không chọn lại cutoff riêng cho từng hàng. Toggle CA không bỏ tham số khỏi checkpoint; BN/conv trong CA không chạy khi bypass. Tắt sau khi train ON có thể gây lệch phân bố, nên đây là **ablation inference có kiểm soát**, không đo trọn hiệu ứng học lại khi bỏ khối. Một YOLOv8-s raw train độc lập có thể bổ sung đối chứng năng lực, nhưng khác weights và phải báo tách riêng.

So sánh A(n) với P(s) thay đồng thời kích thước model và hai thành phần. Nếu P00 vẫn hơn A, chưa thể gán toàn bộ chênh lệch cho khối C. Nếu P11 không hơn P00, giả thuyết xử lý C chưa được hỗ trợ; cần báo đúng điều đó [5, tr.8].

### 6.3. E4: đề nghị Huy duyệt trước khi dùng

Đề nghị tạo biến thể **Development** giữ hình học bằng nén tương phản trên L, trước CLAHE:

\[
L_\alpha(p)=Q\{\mu_L+\alpha[L(p)-\mu_L]\},\quad
\alpha\in\{1,0.75,0.5,0.25,0.125,0\}.
\]

Q là làm tròn/clamp8-bit; \(\mu_L\) là trung bình L của chính ảnh. Không thêm nhiễu/mờ/đổi kích thước vào cùng sweep; không sửa ảnh gốc hoặc XML. Đây là stress test đề xuất, **không phải phép tạo tầng đã được nhóm phê duyệt**. Nếu quy trình Huy khác, thêm phụ lục phiên bản mới trước chạy, giữ nguyên dự đoán gốc.

Trước lượng tử hóa, phép affine giảm cả chênh mức và nhiễu cùng hệ số; không được khẳng định SNR giảm theo \(\alpha\), AP giảm tuyến tính, hoặc CLAHE chắc chắn thất bại tại \(\alpha=0.5\). Điểm yếu có cơ sở là sự nhập mức do Q: khi nứt và nền có cùng mã mức sáng ở vùng quan sát, thông tin phân biệt cục bộ đó bị mất; CA không tạo lại quan sát đã mất. Ở \(\alpha=0\), toàn L thành hằng nhưng vẫn giữ a/b; chroma và prior mô hình có thể cho box. Không gọi ảnh BGR hoàn toàn hằng hay bảo đảm AP bằng0.

## 7. Kế hoạch đo và giới hạn dữ liệu

Tái sử dụng [split.json](../../../TV2/reports/tv2_development/split.json): **45 train/18 inner-validation**, mỗi tầng15/6, seed42; không chia lại. Không dùng27Evaluation cho chọn tham số, xem lỗi hay stress test TV3. Theo [audit dữ liệu](../../reports/proposed_method/dataset_audit.md), 63Development gồm44positive/19zero-target,76box mục tiêu; thấp/trung/cao lần lượt14/19/11positive. Inner-validation có10positive/8zero-target,16GT, trong đó tầng thấp chỉ3GT. AP dao động lớn trên tập nhỏ, không suy ý nghĩa thống kê từ một mức tăng nhỏ.

mAP@0.5 là chính; AP50–95 là phụ, tính bằng evaluator dùng chung theo toàn bộ scores sau floor. P/R/F1 dùng cutoff P khóa trước so sánh, IoU≥0.5, đúng lớp, ghép một-một theo score; giữ ảnh âm, prediction trùng là FP. Lớp/tầng không có GT: AP N/A, không tự gán0. Báo overall, từng tầng, từng lớp, số ảnh/GT và FP trên zero-target. Không lấy trung bình AP từng ảnh hoặc ba tầng để thay overall AP. Implementation hiện có thuộc TV2, Tiến cần xác nhận bản metric/runner nghiệm thu; TV3 không viết metric khác để chứng minh P tốt.

Inner-validation dùng chọn tham số/checkpoint/cutoff nên kết quả Development là **kết quả phát triển**, không phải đánh giá độc lập. Không chạy trên toàn63 rồi gọi là test không thấy trước45train. Ba tầng khác nhau cả thành phần lớp, số box, tỷ lệ ảnh âm; lớp D20 phân nhánh, phối cảnh và độ mảnh cũng gây nhiễu. Chỉ các kiểm tra có kiểm soát cùng ảnh mới hỗ trợ mạnh hơn cho diễn giải về C.

## 8. Dự đoán đăng ký trước — giữ nguyên sau khi có kết quả P

**Mã `P01-v1.0`; ghi trước code/run P.** Đã biết thống kê audit Development và kết quả baseline An ở mục1; đây không phải giả thuyết mù với baseline. Chưa quan sát kết quả P. Các ngưỡng dưới đây là tiêu chí thử nghiệm đặt trước, không phải số liệu thu được. Nội dung giữa hai marker được khóa bằng SHA256 ở mục9.

<!-- BEGIN PREREGISTRATION P01-v1.0 -->

**H1 — ích lợi của toàn khối C.** Trên inner-validation tầng thấp, cùng checkpoint/cutoff/điều kiện E3, dự đoán AP50(P11)>AP50(P00). Bác bỏ lợi ích theo tiêu chí này nếu chênh lệch≤0; nếu AP không xác định thì kết luận chưa kiểm được. Báo cả AP50–95, Recall và FP ảnh âm để thấy đánh đổi; không đổi metric chính sau khi xem kết quả. Không dự đoán một mức tăng phần trăm cụ thể từ số liệu chưa có.

**H2 — rủi ro khuếch đại nền.** Với các biến thể CLAHE train/inference nhất quán, cùng điều kiện khác, dự đoán clip4.0 tạo nhiều FP trên ảnh zero-target inner-validation hơn clip1.0 tại cutoff khóa chung. Nếu FP4≤FP1, dự đoán này không được hỗ trợ; không thay bằng nhận xét ảnh trông rõ hơn. Đây là kỳ vọng thực nghiệm, không định lý đơn điệu của detector. Báo đồng thời TP/FN để tránh nhận giảm tất cả dự đoán là cải thiện.

**H3 — điểm gãy do mất mức sáng.** Với stress test E4 đề xuất, dự đoán ở mức nén mạnh làm các cặp mức sáng nứt/nền nhập cùng mã8-bit trên lát cắt Development được Huy xác định trước, khả năng giữ lợi ích của CLAHE+CA suy giảm so với mức còn tách được. Lý do: histogram mapping không tách được hai pixel cùng mức trong cùng ánh xạ; context còn lại không khôi phục quan sát đã mất. Kiểm bằng mã mức sáng/lát cắt và đường AP50 qua alpha, không chỉ cảm quan. **Chưa dự đoán một alpha gãy cụ thể: DỰ THẢO chờ rubric R01/Huy**, không bịa ngưỡng C từ bbox.

Đề nghị tiêu chí điểm gãy vận hành: với M(alpha)=AP50(P11,alpha) và M(1)>0, gãy khi M(alpha)<0.5M(1) ở hai mức liên tiếp trên lưới alpha giảm dần. 0.5 là định nghĩa mức suy giảm, không phải ngưỡng vật lý đã dự đoán. Nếu M(1)=0/N/A thì tiêu chí không áp dụng; nếu chưa có hai mức liên tiếp thỏa, ghi chưa quan sát điểm gãy trên lưới này. Alpha1 là mốc của stress pipeline cùng phép chuyển màu, không mặc nhiên bitwise giống pipeline không qua LAB. Huy/nhóm phải duyệt cả phép tạo stress và tiêu chí trước chạy.

**H4 — giới hạn resize/độ mảnh.** Nếu kiểm soát được nhóm mẫu Development và có phép đo bề rộng vết nứt thực trên lát cắt được định nghĩa trước, dự đoán nhóm có bề rộng sau resize<1pixel khó giữ recall hơn nhóm≥2pixel trong cùng điều kiện tương phản. Không dùng cạnh ngắn bbox làm bề rộng vết nứt. Nếu không có phép đo hoặc nhóm so sánh đủ, ghi không kiểm được; nếu recall không giảm, dự đoán không được hỗ trợ. Đây là giả thuyết phụ về lấy mẫu, không thay cho chứng minh C, không đặt ranh giới phát hiện cứng ở stride8.

**Các khả năng làm giả thuyết sai:** pretrained/finetune không thích nghi CLAHE; CA chọn texture thay nứt; tín hiệu bị mất trước attention; quá ít mẫu hoặc overfit; phân lớp/định vị mới là lỗi chi phối; gate không học hữu ích. Không giả định r8 có AP tốt nhất chỉ vì là cấu hình xuất phát. Nếu E3 không hỗ trợ hoặc H3 chưa đủ phép đo, báo thất bại/chưa kiểm được và giữ nguyên dự đoán này.

<!-- END PREREGISTRATION P01-v1.0 -->

## 9. Phiên bản, nguồn đọc và khả năng kiểm chứng

- Mốc ghi bản: **2026-11-04T17:44:52+07:00**.
- HEAD nguồn đối chiếu: `4cf332f25711c2426c2b88d4fdca3c7b7b437ed3`, nhánh `TV3`. Đây là **commit nền, không phải commit chứa P01**.
- SHA256 phần giữa marker đăng ký trước, tính trên UTF-8 nguyên byte, không gồm hai marker: `3bb333040e5cee4e9316f424fe8b31d59af90f52ff4a31b7a3fa48f56af29b1a`.
- Bản review1.1 **sẵn để commit local riêng trên nhánh TV3**, chỉ chứa file P01 này. Lượt05/11 chưa stage/commit: yêu cầu quyền ghi Git index trong `.git` được bảo vệ bị công cụ từ chối (`rejected by user`). Khi commit được thực hiện, lấy hash bằng `git log -1 --format=%H -- TV3/docs/proposed_method/P01_theory.md`; không ghi commit nền thành commit P01 và không chèn hash tự tham chiếu vào tài liệu.
- **Nhóm chưa nghiệm thu P01; R01/rubric C/E4 chưa được Huy/nhóm xác nhận.** Commit dự kiến sẽ khóa tài liệu hiện tại trước huấn luyện, không tạo bằng chứng rằng đã có commit trước lúc viết source P02. Timestamp/hash local gốc là bằng chứng được giữ lại để reviewer đối chiếu, không thay lịch sử Git. Không tick Duyệt trên Sheet. Sau kết quả thực nghiệm chỉ thêm phụ lục, không sửa mục8 hoặc mục6.3 gốc.
- SHA256 **toàn file trước review1.1**: `34bee33fdb07f81bd5bf0ca82d81428238fc996b1d35b74a875f01e181ec6db5`. Sửa trạng thái/trích dẫn làm SHA256 toàn file thay đổi; hash này không phải hash phần dự đoán. Phần giữa marker ở mục8 vẫn có SHA256 gốc nêu trên; nguyên mục6.3 E4 cũng được so byte trước/sau. Không tạo thêm bản P01 trùng lặp trong repo.

Ở lượt soạn gốc đã đọc đặc tả, protocol/contract, source/YAML và CSV có sẵn; `pdfinfo`, `pdftotext -layout` trên năm PDF, đọc các trang được dẫn; tra cứu tài liệu chính thức OpenCV, paper/code CA. Text trích ở `/tmp/cv41_p01_reading/` chỉ là tệp tạm của lượt cũ, không phải thành phần bàn giao hoặc đường dẫn được bảo đảm còn tồn tại. Lượt review05/11 đọc lại các PDF nguồn ở đường dẫn đã cung cấp, đối chiếu source P02 và log đã có; không chạy lại detector, training, pytest hoặc mở Evaluation.

| PDF nguồn | SHA256 |
|---|---|
| Computer_Vision 18.pdf | `0ff84bda87bae01fabf2474735fa8b6583ca6fd903d6a3f8c3b5b30c05a64a43` |
| Computer_Vision 20.pdf | `d144a9ce3f6378fe138dcf552d8f15f9de5d229931309c21e26a149d1876755a` |
| Computer_Vision 23.pdf | `12eba9d39c87c10d23ce025803d441abfd7ccc1b27760f7d4c8117426541e033` |
| Computer_Vision 27.pdf | `a3cfe436aa2ac4ef2a6cce4fc530915656196436c76b1b0565834d45f3c122c2` |
| Computer_Vision 41.pdf | `0276ad69a796d0788ea27e26c66bddcf9386a92ad245dfae2fc5d1b91c889e0c` |

Năm PDF nguồn nằm ở đường dẫn đã cung cấp trong `Bản tải về/.../Xử lý ảnh/`, đều được đọc lại SHA256 khớp bảng trên khi review. `TV3/Computer_Vision 41.pdf` hiện không còn trong workspace; tham chiếu trong repo chuyển sang [bản chuyển văn bản đề41](../../debai.md), không tạo bản sao PDF mới. Bản chuyển văn bản không thay nguồn PDF gốc khi đối chiếu số trang.

**Kiểm chứng của lượt review P01:** Git root/nhánh/status/diff và staging; đối chiếu cơ chế với paper/code CA và OpenCV chính thức, YAML/source P02, trang PDF nền tảng; kiểm link nội bộ, hash dự đoán, mục6.3, diff tài liệu và phạm vi staging trước commit. Không tạo test hình thức hoặc chạy pytest/training cho thay đổi chỉ có tài liệu. Hash source/test hiện tại khớp [lượt kỹ thuật đã lưu](../../results/p02_technical/20261104T232244+0700/verification.json); số pass dưới đây thuộc lượt đó, không phải kết quả test mới ngày05/11.

## 10. Bàn giao P01 và trạng thái hiện tại

| Nội dung | Trạng thái / người tiếp nhận |
|---|---|
| P01 | Có C/F/P, công thức, nguồn, liên hệ bài giảng, phần kế thừa/thiết kế, tham số và dự đoán trước; bản1.1 sẵn gửi review, chưa nghiệm thu |
| Phạm vi commit dự kiến | Chỉ `TV3/docs/proposed_method/P01_theory.md`; không đưa README đang có nhiều cập nhật P02, source, dữ liệu, kết quả runtime hoặc thay đổi thành viên khác vào commit |
| Source P02 đã có | Bốn module preprocessing/attention/detector/training; test riêng `test_p_pipeline.py`; không sửa chúng trong lượt review này |
| Kiểm thử kỹ thuật đã lưu | 27test P; full suite124passed +84subtests passed, exit0 ngày04/11/2026. Có forward640, loss/backward tới CA, ánh xạ weights ngẫu nhiên, checkpoint round-trip và API/dataset; chưa optimizer step hoặc training end-to-end |
| Output Development đã có | Smoke `technical_only` trên `Japan_000070`600×600 và `Japan_000087`1024×1024; có preview trung gian và thống kê feature, không có metric hiệu quả hoặc P đã fine-tune |
| Minh chứng | [verification.json](../../results/p02_technical/20261104T232244+0700/verification.json), [ảnh600](../../results/p02_technical/20261104T232244+0700/Japan_000070_technical_steps.png), [ảnh1024](../../results/p02_technical/20261104T232244+0700/Japan_000087_technical_steps.png), [preflight](../../results/p02_preflight/20261104T233612+0700/preflight.json). `results/` bị ignore: chia sẻ riêng khi review, không giả định push Git sẽ gửi kèm |
| An / Khôi | Nguồn/checkpoint khởi tạo YOLOv8-s và actual layer transfer còn chờ; thống nhất ngân sách train và bàn giao API/weights thật để An tích hợp. Checkpoint A/B/C cần An để replay, không thay bằng n cho P |
| Tiến | Xác nhận implementation metric/runner và cách chọn cutoff P; không yêu cầu viết lại bộ chấm |
| Đạt | Xác nhận convention XML/rubric tầng và cảnh báo trong [audit dữ liệu](../../reports/proposed_method/dataset_audit.md); không tự sửa split/nhãn |
| Huy / nhóm | Cung cấp và đối chiếu R01, duyệt biến C định lượng, phép stress E4, lát cắt và tiêu chí gãy. Hiện chưa đủ căn cứ ghi ngưỡng alpha gãy; giữ nguyên dự đoán DỰ THẢO, không đặt ngưỡng mới trong review |
| Chưa thể tuyên bố | Nhóm đã duyệt P01; P02/P03 đã nghiệm thu; đã có pretrained/weights P fine-tune; E1–E4/Q03 hoàn thành; P cải thiện detection |
| Tiếp theo | Review bản1.1 với Huy/nhóm và ghi nhận nhận xét bằng phụ lục. Lượt này hoàn tất bản review tài liệu; commit local còn chặn vì quyền ghi Git index bị từ chối. Không chạy training, push hoặc merge. Mốc P01 08/11 theo đặc tả, chưa xác minh Sheet live |

## 11. Nguồn tham khảo

Nguồn ngoài được đọc ngày04/11 và kiểm lại05/11/2026 từ trang chính thức; trích dẫn theo số nguồn trong câu. Không thêm DOI không xác minh hoặc gán CA/CLAHE cho bài giảng nền tảng. Phiên bản website OpenCV4.x giải thích cơ chế, không tự chứng minh output bitwise của OpenCV5.0.0.93 đang cài; P02 cần kiểm bản chạy thật. Paper CA không thay chứng minh thực nghiệm cho tập dữ liệu này.

[1] Tài liệu môn học121036, *Computer_Vision 18*, tr.37–40,47–52, PDF do nhóm cung cấp; SHA256 ở mục9.

[2] Tài liệu môn học121036, *Computer_Vision 20*, tr.10–15, PDF do nhóm cung cấp; SHA256 ở mục9.

[3] Tài liệu môn học121036, *Computer_Vision 23*, tr.19–23,27, PDF do nhóm cung cấp; SHA256 ở mục9.

[4] Tài liệu môn học121036, *Computer_Vision 27*, tr.188–192, PDF do nhóm cung cấp; SHA256 ở mục9.

[5] Tài liệu môn học121036, *Computer_Vision 41* (PDF gốc; [bản chuyển văn bản trong repo](../../debai.md)), tr.1–2,6–11, PDF yêu cầu bài tập lớn.

[6] OpenCV, [“Histograms — Histogram Equalization”](https://docs.opencv.org/4.x/d5/daf/tutorial_py_histogram_equalization.html), tài liệu chính thức; [API cv::CLAHE](https://docs.opencv.org/4.x/d6/db6/classcv_1_1CLAHE.html).

[7] OpenCV, [“clahe.cpp”](https://github.com/opencv/opencv/blob/4.x/modules/imgproc/src/clahe.cpp), implementation tham chiếu nhánh4.x: cap chuẩn hóa, redistribution, LUT và interpolation.

[8] Q. Hou, D. Zhou, and J. Feng, [“Coordinate Attention for Efficient Mobile Network Design”](https://arxiv.org/abs/2103.02907), arXiv:2103.02907v1,2021 (CVPR2021 theo metadata arXiv), mục3.2. Dùng paper/arXiv chính thức; trang CVF trả403 ở lượt kiểm nên không dùng trang đó xác minh metadata. [8a] Q. Hou, [code tác giả, coordatt.py](https://github.com/houqb/CoordAttention/blob/main/coordatt.py), tham chiếu bottleneck/gate.

[9] Ultralytics, [“YOLOv8”](https://docs.ultralytics.com/models/yolov8/), tài liệu chính thức; kiến trúc thiết kế được đối chiếu YAML **package8.4.201 tại máy này**, không lấy index từ website làm bằng chứng graph đã chạy.
