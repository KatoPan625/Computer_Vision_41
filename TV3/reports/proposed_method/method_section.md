# Phương pháp phát hiện vết nứt tương phản thấp

Khôi, TV3, cập nhật 25/11/2026. Phần phương pháp, khảo sát tham số E2 đủ 3 giá trị cho cả hai kỹ thuật chính (CLAHE và Coordinate Attention) và bằng chứng đối chiếu E1/E3 cho P05, sẵn chuyển Đạt ghép vào báo cáo chung. Production P đã khóa clip2, grid8, reduction8, input640, full ON và cutoff 0.30 theo Issue #9 (13/11/2026). E1 và E3 đã có kết quả Evaluation lưu sẵn, không hỗ trợ kết luận P vượt baseline. Phần đóng góp kỹ thuật TV3 sẵn bàn giao; nghiệm thu nhóm vẫn chờ xác nhận.

## 1 Bài toán và cơ sở đề xuất

Nhóm xét phát hiện bounding box cho D00 nứt dọc, D10 nứt ngang và D20 nứt dạng mai rùa trên mặt đường nhựa. Thách thức tương phản thấp xuất hiện khi mức sáng của vết nứt gần với nền lân cận. Khi chênh mức sáng nhỏ, đáp ứng của các bộ lọc phát hiện biến thiên có thể yếu, trong khi texture nhựa, bóng và mép vá tạo những đáp ứng cạnh khác. Tăng độ rõ của ảnh chưa đủ chứng minh detector định vị và phân lớp tốt hơn.

Tương phản thấp, nhiễu, chiếu sáng không đều và mờ là các yếu tố khác nhau. Phép tăng tương phản có thể giãn chênh mức còn tồn tại, nhưng không đảo được toàn bộ blur hoặc phục hồi chi tiết đã nhập cùng mã mức sáng. Resize cũng có thể trộn một cấu trúc mảnh với nền. Với dữ liệu chỉ có bbox, phần nền trong hộp không cho phép suy ra trực tiếp tương phản hay bề rộng thật của đường nứt; nhóm chưa dùng trung bình trong/ngoài bbox làm phép đo C đã nghiệm thu.

Phương pháp P kết hợp CLAHE trên kênh L với Coordinate Attention (CA) ở nhánh P3 của YOLOv8-s. CLAHE tác động ở miền pixel; CA điều chỉnh feature đã học theo hai hướng không gian [1]–[5]. Giả thuyết của nhóm là phép phối hợp này có thể giúp biểu diễn tín hiệu nứt yếu trong nền có texture. E1/E3 dưới đây cho bằng chứng có giới hạn về cấu hình đã chạy. Ảnh minh họa không xác lập nguyên nhân, còn E2 train nhất quán và E4 chưa đủ bằng chứng nghiệm thu.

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

Inference áp CLAHE trước LetterBox 640×640 (`auto=False`), đổi BGR thành RGB, CHW, float32/255 và thêm batch. Model chạy eval với inference_mode. NMS class-aware dùng score floor 0.001, IoU 0.5 và max_det=100; box được scale về ảnh gốc đúng một lần. Floor 0.001 phục vụ xuất scores cho bộ chấm, khác cutoff P=0.30 cho Precision/Recall/F1 theo protocol đã lưu.

`load_checkpoint(path)` dựng lại đúng PModel rồi nạp state_dict strict; bundle P không dùng trực tiếp bằng `YOLO(best.pt)`. `predict(image_bgr)` không nhận XML/GT và trả `boxes`, `class_ids`, `scores`, có thể cùng rỗng. Box là XYXY float, 0-based half-open trên ảnh gốc; class 0/1/2 tương ứng D00/D10/D20. Caller gắn image_id. Giao diện này theo contract TV2; runner score cache chưa tự chứng minh đã tích hợp suy luận P.

## 5 Cấu hình khóa và nguồn gốc checkpoint

| Thành phần | Giá trị đã triển khai | Phạm vi diễn giải |
|---|---|---|
| CLAHE | clip_limit 2.0; tile_grid_size (8,8) | Production đã khóa, chưa chứng minh tối ưu |
| CA | Một CA P3; reduction 8; bottleneck 16 | Input/output 128 kênh |
| Input | imgsz 640; cả hai khối ON | CLAHE trước resize |
| Dữ liệu fine-tune | Development 45 train / 18 inner-validation, seed 42 | Theo split chung; inner-validation không là Evaluation |
| Ngân sách lịch sử | 20 epoch, batch 4, 240 optimizer steps | Không chạy lại trong P05 |
| Optimizer lịch sử | AdamW; lr0 0.001; weight_decay 0.0005; nbs 4 | lrf 0.1; warmup 3 epoch; freeze=0, DFL vẫn frozen theo thư viện |
| Augmentation lịch sử | Tất cả augmentation ngẫu nhiên OFF | Theo resolved config của run |
| Runtime ghi nhận | Python 3.13; torch 2.15.0+cpu; Ultralytics 8.4.201; NumPy 2.5.3; OpenCV 5.0.0.93 | Môi trường run/preview đã lưu, không là cam kết máy khác |

Checkpoint production đã khóa là `TV3/results/p02_finetune/20261107T184550+0700/training/best.pt`, status trained, 44,774,115 byte, SHA256 `972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e`. Weights khởi tạo YOLOv8-s đến từ Ultralytics assets v8.4.0, có provenance và hash riêng. Backbone/neck và head được ánh xạ; classifier khác số lớp được ghi nhận, CA được khởi tạo mới rồi fine-tune cùng detector.

Run ngày 07/11 dùng CLAHE OpenCV. Source hiện tại dùng CLAHE NumPy; bằng chứng ngày 08/11 ghi L/BGR khớp từng pixel trên 63 Development với clip 1/2/4 và so sánh predict/feature ở ba ID. Đây là kiểm tương thích trong miền đã đo, không đổi provenance thành run train NumPy và không bảo đảm mọi ảnh/máy. Checkpoint chọn epoch bằng AP50 inner-validation của backend TV2; đó là tuning diagnostic, chưa phải metric nhóm nghiệm thu. P05 không dùng giá trị diagnostic này để xếp hạng P với baseline.

Issue #9 do leader KatoPan625 tạo lúc 13/11/2026 05:39:07 UTC, tức 12:39:07 giờ Việt Nam. Đây là thời điểm tạo issue. Ngày khóa có hiệu lực: **13/11/2026**, theo [leader xác nhận](https://github.com/KatoPan625/Computer_Vision_41/issues/11#issuecomment-6879378184). **Khóa sau E1, không chọn lại theo Evaluation.** P05 giữ nguyên checkpoint, cutoff và cấu hình. Xem [P_LOCK](../../docs/proposed_method/P_LOCK.md).

## 6 Minh họa và bằng chứng thực nghiệm

![L trước CLAHE](../../deliverables/p05/assets/Japan_000087_l_before.png)
![L sau CLAHE](../../deliverables/p05/assets/Japan_000087_l_after.png)

*Hình 2. L trước/sau CLAHE, Japan_000087, Development train, 1024×1024; preview NumPy ngày 08/11. Hai ảnh giữ thang uint8 gốc. Hình cho thấy phép đổi mức sáng, không xác nhận detection tốt hơn.*

![P3 trước CA](../../deliverables/p05/assets/Japan_000345_p3_before_ca.png)
![P3 sau CA](../../deliverables/p05/assets/Japan_000345_p3_after_ca.png)

*Hình 3. Feature P3 trước/sau CA của Japan_000345, Development inner-validation, chế độ full ON. Hiển thị mean(abs(feature), channel), cùng thang tuyến tính trong một ID. Feature không phải ảnh đường được khôi phục hay mask nứt. Metadata còn lưu tensor/gate để đối chiếu.*

Khảo sát độ nhạy tham số E2 trên 18 ảnh Development inner-validation (16 GT, seed 42, ngưỡng vận hành khóa 0.30, chấm bằng bộ chấm dùng chung `TV4.src.metrics.evaluate_detections` / `pycocotools 2.0.11`) được thực hiện với ba giá trị cho mỗi kỹ thuật chính của P: (1) `clip_limit` của CLAHE ở ba mức `1.0 / 2.0 / 4.0` (suy luận inference-only trên checkpoint khóa `r=8`, đã được TV4 chấm tại `TV4/docs/e2_parameter_survey_report.md`) và (2) tỷ số nén kênh `reduction r` của Coordinate Attention ở ba mức `4 / 8 / 16` (`clip=2.0`, 20 epochs trên 45 ảnh Development train; trọng số khóa production vẫn giữ nguyên `r=8`). **Giới hạn điều kiện huấn luyện cần lưu ý:** mức `r=8` tái sử dụng checkpoint khóa `best.pt` (train ngày 07/11/2026 bằng OpenCV CLAHE theo `P_LOCK.md`), trong khi `r=4` và `r=16` được huấn luyện bổ sung trong `run_e2_ca_survey.py` bằng pipeline NumPy CLAHE hiện tại trên môi trường hiện tại; do đó chênh lệch giữa ba mức `r=4/8/16` có thể lẫn cả ảnh hưởng của pipeline CLAHE và môi trường train chứ không chỉ riêng `r`, nên bảng dưới đây chỉ dùng để mô tả độ nhạy trên 18 ảnh Development, không dùng để kết luận `r=8` là tốt nhất hay tối ưu.

| Cấu hình CLAHE (CA ON) | mAP@0.5 | mAP@0.5:0.95 | Precision | Recall | F1 (0.30) |
|---|---|---|---|---|---|
| clip_limit = 1.0 | 0.2073 | 0.0624 | 0.6667 | 0.1250 | 0.2105 |
| clip_limit = 2.0 (khóa) | 0.2300 | 0.0738 | 0.6000 | 0.1875 | 0.2857 |
| clip_limit = 4.0 | 0.1309 | 0.0541 | 0.5000 | 0.1250 | 0.2000 |

![Khảo sát CLAHE 3 mức](../../deliverables/e2_parameter_survey/figures/Japan_000070_clahe_3levels_pipeline.png)

*Hình 4. So sánh độ nhạy ba giá trị `clip_limit` (1.0 / 2.0 / 4.0) qua các bước trung gian kênh L, ảnh BGR sau CLAHE và đầu ra phát hiện trên `Japan_000070` (tầng tương phản thấp, Development inner-validation). Mức `clip=1.0` giữ báo động giả thấp nhưng biên nứt chưa đủ nổi; mức `clip=4.0` khuếch đại mạnh texture hạt nhựa đường làm mAP@0.5 giảm sâu xuống 0.1309; mức `clip=2.0` đạt chỉ số cao hơn trong ba mức khảo sát nhưng trùng điều kiện lúc huấn luyện nên chỉ mang ý nghĩa phân tích độ nhạy.*

| Cấu hình CA (clip=2.0) | mAP@0.5 | mAP@0.5:0.95 | Precision | Recall | F1 (0.30) |
|---|---|---|---|---|---|
| r = 4 (m = 32) | 0.2017 | 0.0787 | 0.5000 | 0.0625 | 0.1111 |
| r = 8 (m = 16, khóa) | 0.2300 | 0.0738 | 0.6000 | 0.1875 | 0.2857 |
| r = 16 (m = 8) | 0.1556 | 0.0332 | 0.0000 | 0.0000 | 0.0000 |

![Khảo sát CA 3 mức r](../../deliverables/e2_parameter_survey/figures/Japan_000091_ca_r4_r8_r16_pipeline.png)

*Hình 5. So sánh độ nhạy ba giá trị `reduction r` (4 / 8 / 16) qua đặc trưng P3 trước CA, bản đồ cổng chú ý `a^h × a^w`, đặc trưng P3 sau CA và đầu ra phát hiện trên `Japan_000091` (tầng tương phản trung bình, Development inner-validation). Khi `r=4` (`m=32`), số tham số nút thắt tăng gấp đôi trên tập 45 ảnh và tổng TP tại cutoff 0.30 là 1; khi `r=16` (`m=8`), phép nén quá gắt làm giảm dung lượng tương tác 128 kênh P3 khiến không hộp nào vượt ngưỡng 0.30 (`TP=0`); mức `r=8` (`m=16`, checkpoint khóa 07/11) ghi nhận `mAP@0.5=0.2300`, `F1=0.2857`. Vì `r=8` train bằng OpenCV CLAHE còn `r=4/16` train bằng NumPy CLAHE trên môi trường mới, bảng này chỉ mô tả độ nhạy và không kết luận `r=8` tốt nhất. Xem đầy đủ CSV và hình 3 ca tiêu biểu tại `TV3/deliverables/e2_parameter_survey/`.*

| Mã toggle | Registry | CLAHE | CA |
|---|---|---|---|
| P11 | full | ON | ON |
| P10 | ca_off | ON | OFF |
| P01 | clahe_off | OFF | ON |
| P00 | both_off | OFF | OFF |

Mã P01 trong bảng biểu thị toggle, khác nhiệm vụ lý thuyết P01. Master enable_c_block=False bypass cả hai thành phần. Hình 2–3 chỉ minh họa full ON trên Development. P00 giữ YOLOv8-s, khác baseline A dùng YOLOv8-n.

E1 đã được An cho phép mở Evaluation ngày 09/11 theo authorized_protocol.json. Bảng sau lấy hàng ALL của e1_results.csv: 27 ảnh, 42 GT, COCO bbox AP qua pycocotools 2.0.11. AP dùng scores theo protocol, P/R/F1 dùng cutoff của mỗi model. Các số AP dưới đây nằm trong [0,1], không phải phần trăm.

| Model | AP50 | AP50 đến 95 | Cutoff P/R/F1 |
|---|---|---|---|
| A | 0.04293917 | 0.01946002 | 0.15 |
| B | 0.07837485 | 0.02565932 | 0.05 |
| C | 0.02147457 | 0.00745375 | 0.10 |
| P | 0.03265594 | 0.01611587 | 0.30 |

Nguồn: TV2/reports/tv2_e1_20261109/e1_results.csv, e1_replay_manifest.json và TV2/deliverables/E1_authorized_20261109/authorized_protocol.json. AP50 của P thấp hơn A và B, cao hơn C trong run này. P dùng scale s còn A/B dùng scale n, nên so sánh này chưa tách riêng tác động của CLAHE/CA.

E3 lấy trực tiếp từ TV1/results/e3/evaluation/e3_run_manifest.json. Bốn chế độ giữ cùng SHA checkpoint production, 27 Evaluation, 42 GT, cutoff 0.30, không retraining. Manifest ghi evaluator TV4.src.metrics.evaluate_detections và pycocotools 2.0.11.

| Chế độ | AP50 | Precision | Recall | F1 | TP / FP / FN |
|---|---|---|---|---|---|
| full | 0.03265594 | 0.333333 | 0.047619 | 0.083333 | 2 / 4 / 40 |
| clahe_off | 0.06911711 | 0 | 0 | 0 | 0 / 1 / 42 |
| ca_off | 0.00790084 | 0.025210 | 0.071429 | 0.037267 | 3 / 116 / 39 |
| both_off | 0.00869752 | 0 | 0 | 0 | 0 / 191 / 42 |

CLAHE OFF có AP50 cao nhất trong E3 nhưng P/R/F1 bằng 0 tại cutoff 0.30. AP tích hợp thứ hạng scores theo protocol, khác một điểm vận hành cố định. Không chọn lại cutoff hoặc production theo kết quả này. Vì checkpoint train full ON, inference OFF có thể lệch phân bố; E3 không tương đương bốn model train độc lập. Kết quả chưa chứng minh cơ chế nào gây từng lỗi hay P tốt hơn baseline.

## 7 Dự đoán điểm gãy và cách phân tích

Các giả thuyết dưới đây diễn giải lại P01 để trình bày; không sửa preregistration gốc và không tạo bằng chứng thời điểm mới. Git hiện chưa chứng minh dự đoán đã lưu trước lúc viết code. H1 dự đoán AP50(P11)>AP50(P00) trên inner-validation tầng thấp với điều kiện E3 giữ nguyên; nếu chênh lệch ≤0 thì giả thuyết này không được hỗ trợ. H2 dự đoán clip4 tạo nhiều FP ảnh âm hơn clip1 trong khảo sát train/inference nhất quán; nếu FP4≤FP1 thì không được hỗ trợ. E3 trên Evaluation không thay kiểm định H1 đúng miền, H2 chưa có khảo sát train/inference nhất quán được nghiệm thu.

H3 gắn điểm gãy với sự nhập mức sáng 8-bit khi nén tương phản. Thiết kế E4 (`TV5/docs/e4_failure_stress/R02_e4_design.md`) và thực nghiệm E4 thực đo (`TV5/reports/e4_failure_stress/R03_e4_report.md`, `TV5/deliverables/e4/e4_breakdown_summary.csv`) đã chạy suy luận thật trên 18 ảnh Development inner-validation qua 6 mức α ∈ {1.0, 0.75, 0.5, 0.25, 0.125, 0.0} với checkpoint khóa `best.pt` (cutoff 0.30). Kết quả thực đo cho thấy P giữ `mAP@0.5 = 0.2238` (97.30% mốc gốc) tại α=0.75 và `0.1871` (81.33%) tại α=0.50, nhưng từ α ≤ 0.25 tụt xuống `0.0218 / 0.0191 / 0.0244` với `TP = 0` → **gãy tại α* = 0.25, cùng mức với tuyến A (α* = 0.25; tuyến B gãy tại 0.75)**; giả thuyết P đẩy điểm gãy xuống thấp hơn A không được ủng hộ. Trước lượng tử hóa, affine giảm cả chênh mức và nhiễu cùng hệ số, nên không suy SNR/AP giảm tuyến tính theo alpha. Ở alpha=0 chỉ L hằng, a,b còn giữ; không bảo đảm BGR hằng hoặc AP=0. H4 dự đoán khó giữ recall khi bề rộng sau resize dưới một pixel so với nhóm từ hai pixel, với điều kiện có phép đo vết nứt thật được xác định trước; không lấy cạnh bbox làm bề rộng hay stride8 làm ngưỡng phát hiện cứng.

Khi có run được xác nhận, phân tích phải ghi image_id, cấu hình, checkpoint, cutoff, GT/prediction matching và TP/FP/FN theo tầng/lớp, giữ ảnh zero-target. AP lớp không có GT cần xử lý đúng protocol, không tự điền 0. Không lấy trung bình AP từng ảnh hoặc ba tầng thay AP overall. Texture, bóng, nhầm lớp, sai định vị và confidence thấp là các hướng kiểm tra; ảnh/gate hiện có chưa xác định nguyên nhân nhân quả cho lỗi detection.

## 8 Kế thừa đóng góp và giới hạn bàn giao

Nhóm kế thừa YOLOv8, CLAHE và CA, có trích nguồn [1]–[5]. Phần triển khai của TV3 là CLAHE NumPy, nối preprocessing nhất quán train/inference, CA riêng trên nhánh P3, kiểm API/checkpoint và toggle có metadata. Phần thiết kế cần kiểm chứng là cách phối hợp hai mức xử lý để ứng phó C, phạm vi tham số và dự đoán thất bại. Tự cài CLAHE không tự chứng minh thuật toán mới hoặc đủ điều kiện học thuật YC06.

P đã fine-tune, có minh họa Development, khảo sát độ nhạy E2 3 giá trị cho CLAHE (`clip 1/2/4`) và CA (`r = 4/8/16`), bảng E1/E3 có nguồn, công cụ hỗ trợ E4 (`run_p_inference_e4.py`) và kết quả E4 thực đo trên `main` (`TV5/reports/e4_failure_stress/R03_e4_report.md`, P gãy cùng mức α* = 0.25 với tuyến A). Mẫu nhỏ (45 train / 18 val / 27 eval), inner-validation dùng để chọn epoch và P khác scale với A/B giới hạn khả năng khái quát và quy tác động cho riêng CLAHE/CA. Phần kỹ thuật P05 đã đồng bộ để Đạt ghép báo cáo chung. Lệnh `p04_handoff.py verify-locked` xác minh độc lập gói production khóa cùng archive nguồn train ngày 07/11.

## Tài liệu tham khảo

[1] Q. Hou, D. Zhou, and J. Feng, “Coordinate Attention for Efficient Mobile Network Design,” CVPR, 2021, arXiv:2103.02907v1. [Paper](https://arxiv.org/abs/2103.02907v1).

[2] OpenCV, “Histograms — Histogram Equalization,” tài liệu chính thức, truy cập 09/11/2026. [Tutorial](https://docs.opencv.org/4.x/d5/daf/tutorial_py_histogram_equalization.html).

[3] OpenCV, “clahe.cpp,” mã nguồn tham chiếu, tag 4.12.0. [Source](https://github.com/opencv/opencv/blob/4.12.0/modules/imgproc/src/clahe.cpp).

[4] Q. Hou, “CoordAttention/coordatt.py,” code tác giả, nhánh main, truy cập 09/11/2026. [Source](https://github.com/houqb/CoordAttention/blob/main/coordatt.py).

[5] Ultralytics, “YOLOv8,” tài liệu chính thức, truy cập 09/11/2026; graph P đối chiếu package 8.4.201 tại máy. [Documentation](https://docs.ultralytics.com/models/yolov8/).

Nguồn nội bộ, hash và ánh xạ claim–code được ghi riêng trong [references.md](references.md), [figures_manifest.md](figures_manifest.md) và [gói P05](../../deliverables/p05/README.md).
