# Phương pháp phát hiện vết nứt tương phản thấp

Khôi, TV3, 09/11/2026. Phần lý thuyết và phương pháp cho P05, có thể ghép vào báo cáo chung. Cấu hình dưới đây là cấu hình đã triển khai và đã fine-tune trên Development, chưa phải cấu hình cuối được chọn ở M04. Chưa có kết quả Evaluation hoặc kết luận P vượt baseline.

## 1 Bài toán và cơ sở đề xuất

Nhóm xét phát hiện bounding box cho D00 nứt dọc, D10 nứt ngang và D20 nứt dạng mai rùa trên mặt đường nhựa. Thách thức tương phản thấp xuất hiện khi mức sáng của vết nứt gần với nền lân cận. Khi chênh mức sáng nhỏ, đáp ứng của các bộ lọc phát hiện biến thiên có thể yếu, trong khi texture nhựa, bóng và mép vá tạo những đáp ứng cạnh khác. Tăng độ rõ của ảnh chưa đủ chứng minh detector định vị và phân lớp tốt hơn.

Tương phản thấp, nhiễu, chiếu sáng không đều và mờ là các yếu tố khác nhau. Phép tăng tương phản có thể giãn chênh mức còn tồn tại, nhưng không đảo được toàn bộ blur hoặc phục hồi chi tiết đã nhập cùng mã mức sáng. Resize cũng có thể trộn một cấu trúc mảnh với nền. Với dữ liệu chỉ có bbox, phần nền trong hộp không cho phép suy ra trực tiếp tương phản hay bề rộng thật của đường nứt; nhóm chưa dùng trung bình trong/ngoài bbox làm phép đo C đã nghiệm thu.

Phương pháp P kết hợp CLAHE trên kênh L với Coordinate Attention (CA) ở nhánh P3 của YOLOv8-s. CLAHE tác động ở miền pixel; CA điều chỉnh feature đã học theo hai hướng không gian [1]–[5]. Giả thuyết của nhóm là phép phối hợp này có thể giúp biểu diễn tín hiệu nứt yếu trong nền có texture. Đây là giả thuyết cần thí nghiệm E2–E4, không phải kết luận nguyên nhân từ ảnh minh họa.

## 2 CLAHE và cách triển khai trên kênh L

CLAHE là cân bằng histogram thích nghi có giới hạn clipping. Với mỗi ô t có N_t pixel và 256 mức sáng, gọi n_t(k) là histogram. Code hiện tại tính ngưỡng chuẩn hóa theo clip_limit λ:

\[
\tau_t=\max(1,\lfloor\lambda N_t/256\rfloor),\qquad
\bar n_t(k)=\min(n_t(k),\tau_t),\qquad
E_t=\sum_{k=0}^{255}[n_t(k)-\bar n_t(k)].
\]

Phần bị cắt E_t được chia đều cho 256 bin; phần dư được rải theo bước nguyên trên miền mức sáng. Từ histogram sau phân phối lại, code tính CDF rồi LUT:

\[
T_t(k)=\operatorname{uint8}\!\left[\operatorname{clip}\!\left(
\operatorname{rint}\!\left({255\over N_t}\sum_{j=0}^{k}\tilde n_t(j)\right),0,255\right)\right],
\qquad L'(p)=\operatorname{rint}\!\left[\sum_{t\in\mathcal N(p)}w_t(p)T_t(L(p))\right].
\]

Nội suy song tuyến tính kết hợp bốn LUT lân cận; các trọng số có tổng bằng một. Phân phối phần dư có thể làm bin vượt cap ban đầu, nên cap không phải giới hạn gain cứng. Thuật toán không trừ CDF_min như một số công thức global histogram equalization. Cách chia ô, cap, LUT và nội suy được đối chiếu với nguồn tham chiếu OpenCV [2], [3] và implementation `clahe.py` của TV3.

Đầu vào của P là BGR uint8 H×W×3. `preprocess` chuyển BGR sang LAB bằng OpenCV, xử lý riêng L 8-bit bằng NumPy, giữ a,b khi ghép rồi chuyển về BGR. CLAHE chạy đúng một lần trên ảnh raw trước resize trong cả training và inference. Không dùng ảnh CLAHE tham khảo làm raw. Giữ a,b ở LAB không bảo đảm mọi giá trị BGR sau chuyển màu/làm tròn giữ nguyên màu tuyệt đối.

Lưới (8,8) biểu thị tám ô mỗi chiều, không phải ô kích thước 8×8 pixel. Nếu H hoặc W chưa chia hết cho số ô T_y hoặc T_x, code đệm phía dưới T_y−H%T_y pixel và phía phải T_x−W%T_x pixel bằng phản xạ không lặp pixel biên. Trong nhánh này, chiều vốn chia hết vẫn được đệm T_y hoặc T_x pixel, theo quy ước tương thích pipeline cũ. Kết quả chỉ trả miền ảnh gốc. Production hiện tại tự tính histogram, cap, redistribution, CDF/LUT và nội suy bằng NumPy; không gọi `cv2.createCLAHE` trong đường xử lý P.

CLAHE có thể làm rõ cả tín hiệu nứt và texture. Nếu tín hiệu và nhiễu cùng chịu một gain cục bộ, không có bảo đảm SNR tăng. Vì vậy clip_limit phải được khảo sát cùng TP/FN và FP trên ảnh âm, thay vì chỉ nhận xét ảnh sáng/rõ hơn. OFF là boolean bypass nguyên ảnh, không đi qua LAB; clip_limit=0 bị cấu hình hiện tại từ chối, không dùng làm công tắc OFF.

## 3 Coordinate Attention trên feature P3

CA kế thừa cơ chế của Hou, Zhou và Feng [1], [4]. Với X có C kênh, kích thước H_f×W_f, pooling theo một trục giữ tọa độ trục còn lại:

\[
z_c^h(i)={1\over W_f}\sum_{j=0}^{W_f-1}X_c(i,j),\qquad
z_c^w(j)={1\over H_f}\sum_{i=0}^{H_f-1}X_c(i,j).
\]

Hai descriptor được ghép, qua Conv1×1, BatchNorm và Hardswish rồi tách lại theo H_f và W_f. Hai Conv1×1 và sigmoid tạo gate a^h và a^w. Output giữ nguyên shape:

\[
Y_c(i,j)=X_c(i,j)a_c^h(i)a_c^w(j),\qquad m=\max(8,\lfloor C/r\rfloor).
\]

Với P3 C=128 và reduction r=8, bottleneck m=16. Chọn r=4/8/16 tạo m=32/16/8, ba kích thước thật sự khác nhau. CA OFF trả đúng tensor X, không chạy Conv/BN và không thay graph hay weights.

Nhóm đặt CA tại P3 vì feature này có độ phân giải cao hơn P4/P5 ở cùng input, phù hợp giả thuyết giữ tín hiệu mảnh. Chưa có bằng chứng đây là vị trí tối ưu. Gate sigmoid trong (0,1) thay đổi độ nổi tương đối của feature cùng quá trình học của detector, không tự khuếch đại độ lớn tuyệt đối của từng phần tử X. Tích hai vector theo trục giới hạn hình dạng attention mỗi kênh; pooling có thể pha loãng tín hiệu ngắn, còn vạch sơn/bóng/mép vá cũng có cấu trúc kéo dài. CA không phục hồi quan sát pixel đã mất do lượng tử hóa hoặc resize.

## 4 Kiến trúc và quy trình P

![Pipeline P](../../deliverables/p05/assets/pipeline.png)

*Hình 1. Pipeline hiện tại, dựng từ `preprocessing.py`, `detector.py` và `training.py`; sơ đồ mô tả implementation, không phải kết quả thực nghiệm. Bản SVG và sơ đồ native trong PPTX có thể chỉnh sửa.*

P dùng YAML scale s của Ultralytics 8.4.201, nc=3. Code kiểm graph trước khi thêm CA. Các node 0–21 giữ nguyên; CA node22 lấy feature node15, Detect chuyển thành node23 với inputs [22,18,21]. Đường PAN node15→16 giữ nguyên; CA không chèn nối tiếp vào mọi nhánh backbone/neck. Với input [1,3,640,640], P3/P4/P5 lần lượt có shape [1,128,80,80], [1,256,40,40], [1,512,20,20]. Đây là shape đã lưu/đối chiếu cho runtime này, không suy index cho mọi phiên bản YOLO [5].

Inference áp CLAHE trước LetterBox 640×640 (`auto=False`), đổi BGR thành RGB, CHW, float32/255 và thêm batch. Model chạy eval với inference_mode. NMS class-aware dùng score floor 0.001, IoU 0.5 và max_det=100; box được scale về ảnh gốc đúng một lần. Floor 0.001 phục vụ xuất scores cho bộ chấm, không phải cutoff P cho Precision/Recall/F1 đã chọn ở M04.

`load_checkpoint(path)` dựng lại đúng PModel rồi nạp state_dict strict; bundle P không dùng trực tiếp bằng `YOLO(best.pt)`. `predict(image_bgr)` không nhận XML/GT và trả `boxes`, `class_ids`, `scores`, có thể cùng rỗng. Box là XYXY float, 0-based half-open trên ảnh gốc; class 0/1/2 tương ứng D00/D10/D20. Caller gắn image_id. Giao diện này theo contract TV2; runner score cache chưa tự chứng minh đã tích hợp suy luận P.

## 5 Cấu hình và nguồn gốc checkpoint

| Thành phần | Giá trị đã triển khai | Phạm vi diễn giải |
|---|---|---|
| CLAHE | clip_limit 2.0; tile_grid_size (8,8) | Cấu hình xuất phát, chưa tối ưu M04 |
| CA | Một CA P3; reduction 8; bottleneck 16 | Input/output 128 kênh |
| Input | imgsz 640; cả hai khối ON | CLAHE trước resize |
| Dữ liệu fine-tune | Development 45 train / 18 inner-validation, seed 42 | Theo split chung; inner-validation không là Evaluation |
| Ngân sách lịch sử | 20 epoch, batch 4, 240 optimizer steps | Không chạy lại trong P05 |
| Optimizer lịch sử | AdamW; lr0 0.001; weight_decay 0.0005; nbs 4 | lrf 0.1; warmup 3 epoch; freeze=0, DFL vẫn frozen theo thư viện |
| Augmentation lịch sử | Tất cả augmentation ngẫu nhiên OFF | Theo resolved config của run |
| Runtime ghi nhận | Python 3.13; torch 2.15.0+cpu; Ultralytics 8.4.201; NumPy 2.5.3; OpenCV 5.0.0.93 | Môi trường run/preview đã lưu, không là cam kết máy khác |

Checkpoint tham chiếu là `TV3/results/p02_finetune/20261107T184550+0700/training/best.pt`, status trained, 44,774,115 byte, SHA256 `972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e`. Weights khởi tạo YOLOv8-s đến từ Ultralytics assets v8.4.0, có provenance và hash riêng. Backbone/neck và head được ánh xạ; classifier khác số lớp được ghi nhận, CA được khởi tạo mới rồi fine-tune cùng detector.

Run ngày 07/11 dùng CLAHE OpenCV. Source hiện tại dùng CLAHE NumPy; bằng chứng ngày 08/11 ghi L/BGR khớp từng pixel trên 63 Development với clip 1/2/4 và so sánh predict/feature ở ba ID. Đây là kiểm tương thích trong miền đã đo, không đổi provenance thành run train NumPy và không bảo đảm mọi ảnh/máy. Checkpoint chọn epoch bằng AP50 inner-validation của backend TV2; đó là tuning diagnostic, chưa phải metric nhóm nghiệm thu. P05 không dùng giá trị diagnostic này để xếp hạng P với baseline.

## 6 Minh họa và kế hoạch đối chứng

![L trước CLAHE](../../deliverables/p05/assets/Japan_000087_l_before.png)
![L sau CLAHE](../../deliverables/p05/assets/Japan_000087_l_after.png)

*Hình 2. L trước/sau CLAHE, Japan_000087, Development train, 1024×1024; preview NumPy ngày 08/11. Hai ảnh giữ thang uint8 gốc. Hình cho thấy phép đổi mức sáng, không xác nhận detection tốt hơn.*

![P3 trước CA](../../deliverables/p05/assets/Japan_000345_p3_before_ca.png)
![P3 sau CA](../../deliverables/p05/assets/Japan_000345_p3_after_ca.png)

*Hình 3. Feature P3 trước/sau CA của Japan_000345, Development inner-validation, chế độ full ON. Hiển thị mean(abs(feature), channel), cùng thang tuyến tính trong một ID. Feature không phải ảnh đường được khôi phục hay mask nứt. Metadata còn lưu tensor/gate để đối chiếu.*

E2 dự kiến khảo sát clip 1/2/4 khi r=8 và r=4/8/16 khi clip=2, gồm năm cấu hình duy nhất có chung cấu hình gốc. Đổi clip cho E2 cần fine-tune nhất quán train/inference; đổi reduction cần kiến trúc/checkpoint tương thích. Chỉ đổi clip lúc inference là một stress test khác. Registry hiện có không chứng minh M04 đã chạy hay chọn cấu hình.

| Mã toggle | Registry | CLAHE | CA |
|---|---|---|---|
| P11 | full | ON | ON |
| P10 | ca_off | ON | OFF |
| P01 | clahe_off | OFF | ON |
| P00 | both_off | OFF | OFF |

Mã P01 trong bảng biểu thị toggle, khác nhiệm vụ lý thuyết P01. E3 giữ cùng checkpoint đã train, YOLOv8-s, dữ liệu, resize, NMS và cutoff đã khóa. Master enable_c_block=False bypass cả hai thành phần. Các ảnh Hình 2–3 là full ON, không phải ảnh của bốn biến thể. Toggle đã được kiểm kỹ thuật, chưa có bảng E3 chính thức. Vì checkpoint train ON, inference OFF có thể lệch phân bố; không suy thành hiệu ứng của bốn mô hình được train riêng. P00 vẫn là YOLOv8-s, không đổi thành baseline YOLOv8-n.

## 7 Dự đoán điểm gãy và cách phân tích

Các giả thuyết dưới đây diễn giải lại P01 để trình bày; không sửa preregistration gốc và không tạo bằng chứng thời điểm mới. Git hiện chưa chứng minh dự đoán đã lưu trước lúc viết code. H1 dự đoán AP50(P11)>AP50(P00) trên inner-validation tầng thấp với điều kiện E3 giữ nguyên; nếu chênh lệch ≤0 thì giả thuyết này không được hỗ trợ. H2 dự đoán clip4 tạo nhiều FP ảnh âm hơn clip1 trong khảo sát train/inference nhất quán; nếu FP4≤FP1 thì không được hỗ trợ. Cả hai chưa có kết quả được nghiệm thu.

H3 gắn điểm gãy với sự nhập mức sáng 8-bit khi nén tương phản. P01 đề xuất nén L quanh trung bình ảnh rồi lượng tử hóa; phép stress, lưới mức và tiêu chí vẫn chờ Huy/nhóm. Không có alpha gãy đã xác nhận. Trước lượng tử hóa, affine giảm cả chênh mức và nhiễu cùng hệ số, nên không suy SNR/AP giảm tuyến tính theo alpha. Ở alpha=0 chỉ L hằng, a,b còn giữ; không bảo đảm BGR hằng hoặc AP=0. H4 dự đoán khó giữ recall khi bề rộng sau resize dưới một pixel so với nhóm từ hai pixel, với điều kiện có phép đo vết nứt thật được xác định trước; không lấy cạnh bbox làm bề rộng hay stride8 làm ngưỡng phát hiện cứng.

Khi có run được xác nhận, phân tích phải ghi image_id, cấu hình, checkpoint, cutoff, GT/prediction matching và TP/FP/FN theo tầng/lớp, giữ ảnh zero-target. AP lớp không có GT cần xử lý đúng protocol, không tự điền 0. Không lấy trung bình AP từng ảnh hoặc ba tầng thay AP overall. Texture, bóng, nhầm lớp, sai định vị và confidence thấp là các hướng kiểm tra; ảnh/gate hiện có chưa xác định nguyên nhân nhân quả cho lỗi detection.

## 8 Kế thừa đóng góp và giới hạn bàn giao

Nhóm kế thừa YOLOv8, CLAHE và CA, có trích nguồn [1]–[5]. Phần triển khai của TV3 là CLAHE NumPy, nối preprocessing nhất quán train/inference, CA riêng trên nhánh P3, kiểm API/checkpoint và toggle có metadata. Phần thiết kế cần kiểm chứng là cách phối hợp hai mức xử lý để ứng phó C, phạm vi tham số và dự đoán thất bại. Tự cài CLAHE không tự chứng minh thuật toán mới hoặc đủ điều kiện học thuật YC06.

P đã fine-tune và có minh họa kiểm chứng kỹ thuật trên Development. Mẫu nhỏ, inner-validation dùng để chọn epoch và P khác scale với baseline A/B nên chưa cho phép kết luận khái quát hay tách riêng đóng góp nhân quả của CLAHE/CA. Bản phương pháp này có thể chuyển cho Đạt biên tập; cấu hình cuối, cutoff/evaluator, B04, provenance/candidate P04 và kết quả E2–E4 còn chờ chủ nhiệm xác nhận. P05 là bản nháp có kiểm chứng, chưa nghiệm thu bàn giao cuối.

## Tài liệu tham khảo

[1] Q. Hou, D. Zhou, and J. Feng, “Coordinate Attention for Efficient Mobile Network Design,” CVPR, 2021, arXiv:2103.02907v1. [Paper](https://arxiv.org/abs/2103.02907v1).

[2] OpenCV, “Histograms — Histogram Equalization,” tài liệu chính thức, truy cập 09/11/2026. [Tutorial](https://docs.opencv.org/4.x/d5/daf/tutorial_py_histogram_equalization.html).

[3] OpenCV, “clahe.cpp,” mã nguồn tham chiếu, tag 4.12.0. [Source](https://github.com/opencv/opencv/blob/4.12.0/modules/imgproc/src/clahe.cpp).

[4] Q. Hou, “CoordAttention/coordatt.py,” code tác giả, nhánh main, truy cập 09/11/2026. [Source](https://github.com/houqb/CoordAttention/blob/main/coordatt.py).

[5] Ultralytics, “YOLOv8,” tài liệu chính thức, truy cập 09/11/2026; graph P đối chiếu package 8.4.201 tại máy. [Documentation](https://docs.ultralytics.com/models/yolov8/).

Nguồn nội bộ, hash và ánh xạ claim–code được ghi riêng trong [references.md](references.md), [figures_manifest.md](figures_manifest.md) và [gói P05](../../deliverables/p05/README.md).
