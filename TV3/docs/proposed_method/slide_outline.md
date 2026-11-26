# Nội dung trình bày P05

Khôi, TV3, cập nhật 26/11/2026. **Tám slide tổng cộng**, khổ 16:9, xuất trực tiếp bằng script Python chuẩn [build_p05_slides.py](../../scripts/proposed_method/build_p05_slides.py) (`python-pptx`). Đã bổ sung Slide 5 & Slide 6 trình bày khảo sát độ nhạy E2 (3 mức `clip_limit` 1.0/2.0/4.0 của CLAHE và 3 mức `reduction r` 4/8/16 của Coordinate Attention kèm ảnh trung gian từng bước và giới hạn điều kiện huấn luyện). Production P giữ nguyên khóa theo [P_LOCK](P_LOCK.md), cutoff 0.30; ngày khóa **13/11/2026**, theo [leader xác nhận](https://github.com/KatoPan625/Computer_Vision_41/issues/11#issuecomment-6879378184). **Khóa sau E1, không chọn lại theo Evaluation.** Nguồn số [1]–[5] theo `TV3/reports/proposed_method/references.md`.

## Slide 1 Bài toán và phương pháp P

**Thông điệp:** Phát hiện bounding box D00/D10/D20 khi tín hiệu nứt gần mức sáng nền.

- Tương phản thấp làm biên yếu khó tách khỏi texture nhựa.
- P kết hợp CLAHE trên L với Coordinate Attention tại P3 của YOLOv8-s.
- Production P đã khóa. E1 chưa cho thấy P dẫn đầu.

**Hình:** [raw Japan_000070](../../deliverables/p05/assets/Japan_000070_raw_bgr.png), Development inner-validation, 600×600. Không vẽ box dự đoán hay coi ảnh này là ca thất bại của P.

**Lời trình bày:** Bài toán là detection ba lớp, không phân đoạn. Bóng, texture, blur và độ mảnh có thể cùng gây khó, nên không quy mọi lỗi cho tương phản. CLAHE tác động lên mức sáng, còn CA tác động lên feature học được. Ảnh được xuất từ artifact P03 có metadata, không phải mẫu Evaluation. P dùng scale s, baseline A/B dùng scale n nên so sánh khác model không tách được riêng ích lợi của khối C.

**Nguồn notes:** P01 mục 1–2; `preprocessing.py`; `detector.py`; preview metadata 08/11; [1], [4], [5].

## Slide 2 CLAHE trên kênh L

**Thông điệp:** Histogram cục bộ có giới hạn clipping, CDF và nội suy LUT.

- Chia 8×8 ô, 256 mức L. Đây là số ô, không phải ô 8×8 pixel.
- clip_limit=2.0. Cap bin là max(1, floor(2N/256)), N là số pixel mỗi ô.
- Áp đúng một lần trước resize, giữ a,b khi ghép LAB.

**Hình:** [L trước](../../deliverables/p05/assets/Japan_000087_l_before.png) và [L sau](../../deliverables/p05/assets/Japan_000087_l_after.png) của Japan_000087 đặt cạnh nhau, toàn ảnh cùng mức hiển thị uint8. Nhãn Development train 1024×1024. Chú thích ngắn: “Giãn tương phản có thể làm rõ cả nứt và texture”.

**Lời trình bày:** Code hiện tại tự tính histogram, cap, redistribution, LUT và bilinear interpolation bằng NumPy. Trong bước CLAHE, OpenCV chỉ chuyển BGR↔LAB; OpenCV còn đọc ảnh/resize ở bước khác. CLAHE không khử nhiễu và không bảo đảm tăng SNR. Run checkpoint 07/11 dùng CLAHE OpenCV; preview NumPy 08/11 dùng lại checkpoint đã train. Bằng chứng tương đương chỉ thuộc miền Development đã kiểm. Tắt CLAHE bằng boolean bypass, không dùng clip=0.

**Nguồn notes:** [2], [3]; `clahe.py:17–89`, `preprocessing.py:48–69`; preview metadata ID Japan_000087 và nguồn run.

## Slide 3 Coordinate Attention tại P3

**Thông điệp:** Pool riêng hai trục, giữ tọa độ còn lại và tạo hai gate sigmoid.

**Sơ đồ chỉnh sửa được:** X tách nhánh mean theo W và mean theo H; concatenate, Conv1×1/BN/Hardswish; split; Conv1×1/sigmoid từng nhánh; nhân với X.

**Công thức:** Y_c(i,j)=X_c(i,j) a_c^h(i) a_c^w(j).

- P3 có 128 kênh. r=8 tạo bottleneck m=max(8,128//8)=16.
- Gate trong (0,1) đổi độ nổi tương đối, không bảo đảm khôi phục tín hiệu đã mất.

**Lời trình bày:** CA kế thừa Hou và cộng sự, không phải thuật toán mới của nhóm. Pool theo W giữ H và ngược lại. Nhóm đặt một CA trên nhánh P3 cuối neck; chưa chứng minh vị trí này tối ưu. OFF trả đúng feature input và không chạy Conv/BN. Gate trung bình kênh để minh họa không phải segmentation mask hay bản giải thích nhân quả.

**Nguồn notes:** [1], [4]; `attention.py`; `detector.py:27–45`.

## Slide 4 Kiến trúc và pipeline P

**Sơ đồ chỉnh sửa được:** Raw BGR uint8 → BGR/LAB → CLAHE NumPy trên L → BGR → LetterBox 640 → RGB/CHW/float01 → YOLOv8-s backbone/neck. P3/node15 → CA22 → Detect23; P4/node18 và P5/node21 vào Detect23. Detect → NMS → XYXY ảnh gốc. Đường PAN node15→16 giữ nguyên.

**Nhãn:** P3 128×80×80; P4 256×40×40; P5 512×20×20 ở input 640. Bỏ batch dimension.

**Lời trình bày:** CA chỉ tác động đường P3 trực tiếp vào Detect, không chèn vào mọi nhánh PAN. NMS class-aware IoU 0.5, floor 0.001, tối đa 100 box; floor khác cutoff P=0.30 đã khóa. API predict nhận raw BGR và trả ba list boxes/class_ids/scores, mapping 0/1/2=D00/D10/D20. Bundle phải nạp bằng load_checkpoint của TV3, không dùng YOLO(best.pt) trực tiếp.

**Nguồn notes:** `detector.py:27–45,103–125`; `preprocessing.py`; TV2 `p_handoff_contract.md`; [5].

## Slide 5 Khảo sát E2 (1/2): Tham số CLAHE `clip_limit ∈ {1.0, 2.0, 4.0}`

**Thông điệp:** So sánh song song 3 mức `clip_limit` trên 18 ảnh Development inner-validation (16 GT, cutoff 0.30, bộ chấm `TV4Evaluator`).

| clip_limit (CA ON) | mAP@0.5 | mAP50-95 | F1 (.30) | TP/FP/FN |
|---|---:|---:|---:|---|
| 1.0 | 0.2073 | 0.0624 | 0.2105 | 2 / 1 / 14 |
| 2.0 (khóa) | 0.2300 | 0.0738 | 0.2857 | 3 / 2 / 13 |
| 4.0 | 0.1309 | 0.0541 | 0.2000 | 2 / 2 / 14 |

**Hình:** [Japan_000070_clahe_3levels_pipeline.png](../../deliverables/e2_parameter_survey/figures/Japan_000070_clahe_3levels_pipeline.png).

## Slide 6 Khảo sát độ nhạy E2 (2/2): Tham số CA `reduction r ∈ {4, 8, 16}`

**Thông điệp:** So sánh độ nhạy 3 mức `r = 4 / 8 / 16` trên 18 ảnh Dev val ở cutoff 0.30 (`clip=2.0`, 20 epochs trên 45 ảnh train). **Giới hạn:** `r = 8` tái sử dụng `best.pt` khóa 07/11 (OpenCV CLAHE theo `P_LOCK.md`), còn `r = 4 / 16` train bổ sung bằng NumPy CLAHE hiện tại; chỉ mô tả độ nhạy, không kết luận `r = 8` tối ưu.

| r (bottleneck m) | mAP@0.5 | mAP50-95 | F1 (.30) | TP/FP/FN |
|---|---:|---:|---:|---|
| r = 4 (m = 32) | 0.2017 | 0.0787 | 0.1111 | 1 / 1 / 15 |
| r = 8 (m = 16, khóa) | 0.2300 | 0.0738 | 0.2857 | 3 / 2 / 13 |
| r = 16 (m = 8) | 0.1556 | 0.0332 | 0.0000 | 0 / 0 / 16 |

**Hình:** [Japan_000091_ca_r4_r8_r16_pipeline.png](../../deliverables/e2_parameter_survey/figures/Japan_000091_ca_r4_r8_r16_pipeline.png).

## Slide 7 Kết quả E1 và E3 trên Evaluation

**Thông điệp:** P chưa vượt A/B ở E1; E3 cho thấy AP và một điểm cutoff cần được đọc riêng.

**Hai bảng native, chỉnh sửa được:** 27 ảnh / 42 GT; AP trong [0,1].

| E1 model | AP50 |
|---|---|
| A | 0.04293917 |
| B | 0.07837485 |
| C | 0.02147457 |
| P | 0.03265594 |

| E3 mode | AP50 | F1 tại 0.30 |
|---|---|---|
| full | 0.03265594 | 0.083333 |
| clahe_off | 0.06911711 | 0 |
| ca_off | 0.00790084 | 0.037267 |
| both_off | 0.00869752 | 0 |

**Lời trình bày:** CLAHE OFF có AP50 cao nhất E3 nhưng P/R/F1 tại cutoff 0.30 đều bằng 0. AP dùng thứ hạng scores qua nhiều mức, khác một điểm vận hành. E3 giữ cùng checkpoint, không train lại. P dùng scale s, A/B dùng scale n nên so sánh khác model chưa tách được tác động riêng CLAHE/CA. Không chọn lại production/cutoff theo Evaluation. Các preview Japan_000345 giữ trong assets và DOCX; không trình bày chúng như ca lỗi đã có matching.

**Nguồn notes:** `TV2/reports/tv2_e1_20261109/e1_results.csv`, `e1_replay_manifest.json`, `TV2/deliverables/E1_authorized_20261109/authorized_protocol.json`; `TV1/results/e3/evaluation/e3_run_manifest.json`. An cho phép mở Evaluation cho E1 ngày 09/11. Cutoff E1 A/B/C/P = 0.15/0.05/0.10/0.30. AP50 đến 95 và bảng đầy đủ P/R/F1, TP/FP/FN giữ trong method_section, không thêm vào bảng trên slide.

## Slide 8 Cấu hình khóa và giới hạn bàn giao

**Thông điệp:** Giữ production đã khóa; tóm tắt đóng góp TV3, hỗ trợ E4 (`run_p_inference_e4.py`) và giới hạn công bố trung thực.

- Production **clip2 / grid8 / r8 / input640 / Full ON / cutoff 0.30**. Checkpoint SHA256 `972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e`.
- **Khóa sau E1, không chọn lại theo Evaluation.** Ngày khóa: **13/11/2026**, theo [leader xác nhận](https://github.com/KatoPan625/Computer_Vision_41/issues/11#issuecomment-6879378184).
- E2 đã có khảo sát độ nhạy 3 giá trị cho cả CLAHE (`clip 1.0/2.0/4.0`, TV4 đã chấm) và CA (`r = 4/8/16`, TV3 bổ sung trên Development; lưu ý `r=8` dùng `best.pt` 07/11 OpenCV CLAHE còn `r=4/16` train bằng NumPy CLAHE hiện tại nên chỉ mô tả độ nhạy, không kết luận `r=8` tốt nhất). E4 thực đo trên `main` (`R03_e4_report.md`, 6 mức `α ∈ {1.0, 0.75, 0.5, 0.25, 0.125, 0.0}`): P gãy tại `α* = 0.25` cùng mức với tuyến A; giả thuyết đẩy điểm gãy xuống thấp hơn A không được ủng hộ.
- Gói P05 & E2 của TV3 đã đồng bộ 100% với `main`, sẵn sàng bàn giao ghép báo cáo chung.

**Lời trình bày:** TV3 tự triển khai CLAHE NumPy, tích hợp trước resize, CA riêng nhánh P3 và toggle có truy vết. CLAHE/CA/YOLOv8 là kỹ thuật kế thừa; không tự tuyên bố đạt YC06. P01 chưa chứng minh lưu dự đoán trước viết code; Git chỉ chứng minh trước training 07/11. P01/P02/P03 trên Sheet đã hoàn thành nhưng vẫn Duyệt=false; P04 đang làm. Q&A chưa là Q03 đã diễn tập. Native Windows 315 passed, 0 failed/skipped/warnings chỉ áp dụng commit `63a382d8032e40a712004cad1807a012f4a72cc2`, run `43591100828`, job `132435801271`; chưa kiểm cập nhật P05 hiện tại.

**Nguồn notes:** P_LOCK, P04_handoff; sáu JSON `TV3/deliverables/e2_development_20261114/clip{1,2,4}_ca_{on,off}.json`; P01 nguyên bản; Sheet live đọc trong rà soát 14/11. M04 chờ Tiến xử lý fallback R1/R2 của runner; Huy/Tiến/Đạt xác nhận rubric E4/ΔL/lưới mức trước run.
