# Nội dung trình bày P05

Khôi, TV3, 09/11/2026. Sáu slide tổng cộng, khổ 16:9. Nội dung dùng để ghép vào slide chung; chưa có kết luận E1–E4 chính thức. Nguồn số [1]–[5] theo `TV3/reports/proposed_method/references.md`.

## Slide 1 Bài toán và phương pháp P

**Thông điệp:** Phát hiện bounding box D00/D10/D20 khi tín hiệu nứt gần mức sáng nền.

- Tương phản thấp làm biên yếu khó tách khỏi texture nhựa.
- P kết hợp CLAHE trên L với Coordinate Attention tại P3 của YOLOv8-s.
- Mục tiêu là kiểm giả thuyết biểu diễn tốt hơn, chưa có bằng chứng P vượt baseline.

**Hình:** preview raw `Japan_000070/raw_bgr.png`, Development inner-validation, 600×600. Không vẽ box dự đoán hay coi ảnh này là ca thất bại của P.

**Lời trình bày:** Bài toán là detection ba lớp, không phân đoạn. Bóng, texture, blur và độ mảnh có thể cùng gây khó, nên không quy mọi lỗi cho tương phản. CLAHE tác động lên mức sáng, còn CA tác động lên feature học được. Ảnh được xuất từ artifact P03 có metadata, không phải mẫu Evaluation. P dùng scale s, baseline A/B dùng scale n nên so sánh khác model không tách được riêng ích lợi của khối C.

**Nguồn notes:** P01 mục 1–2; `preprocessing.py`; `detector.py`; preview metadata 08/11; [1], [4], [5].

## Slide 2 CLAHE trên kênh L

**Thông điệp:** Histogram cục bộ có giới hạn clipping, CDF và nội suy LUT.

- Chia 8×8 ô, 256 mức L. Đây là số ô, không phải ô 8×8 pixel.
- clip_limit=2.0. Cap bin là max(1, floor(2N/256)), N là số pixel mỗi ô.
- Áp đúng một lần trước resize, giữ a,b khi ghép LAB.

**Hình:** `Japan_000087/l_before.png` và `l_after.png` đặt cạnh nhau, toàn ảnh cùng mức hiển thị uint8. Nhãn Development train 1024×1024. Chú thích ngắn: “Giãn tương phản có thể làm rõ cả nứt và texture”.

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

**Lời trình bày:** CA chỉ tác động đường P3 trực tiếp vào Detect, không chèn vào mọi nhánh PAN. NMS class-aware IoU 0.5, floor 0.001, tối đa 100 box; floor không phải cutoff P đã chọn. API predict nhận raw BGR và trả ba list boxes/class_ids/scores, mapping 0/1/2=D00/D10/D20. Bundle phải nạp bằng load_checkpoint của TV3, không dùng YOLO(best.pt) trực tiếp.

**Nguồn notes:** `detector.py:27–45,103–125`; `preprocessing.py`; TV2 `p_handoff_contract.md`; [5].

## Slide 5 Ảnh trung gian và đối chứng E3

**Hình:** Japan_000345, Development inner-validation, 600×600. Hai cặp raw/BGR sau CLAHE và P3 trước/sau CA. Feature là mean(abs(feature), channel), cùng thang tuyến tính trước/sau cho ID này. Không có GT/prediction overlay và không có kết quả accuracy.

**Bảng bốn chế độ:**

| Chế độ | CLAHE | CA |
|---|---|---|
| P11 full | ON | ON |
| P10 ca_off | ON | OFF |
| P01 clahe_off | OFF | ON |
| P00 both_off | OFF | OFF |

**Chú thích:** P01 trong bảng là mã toggle, khác mã nhiệm vụ P01. Bốn chế độ giữ cùng checkpoint và điều kiện suy luận. Bảng mô tả hỗ trợ kỹ thuật, E3 chính thức chưa chạy/xác nhận.

**Lời trình bày:** Ảnh trình bày là full ON. Không gán chúng cho bốn biến thể nếu chưa xuất tương ứng. Runtime ablation không train lại, có thể lệch phân bố vì checkpoint train ON. Không đổi P00 thành YOLOv8-n. Không suy accuracy từ độ sáng ảnh feature sau gate.

**Nguồn notes:** preview metadata 08/11 ID Japan_000345; `inspection.py`; `set_ablation` trong `detector.py`; P04_handoff.

## Slide 6 Đóng góp và giới hạn hiện tại

**Đóng góp triển khai:** CLAHE NumPy, tích hợp nhất quán trước resize, CA tại P3 và bộ toggle có truy vết.

**Giả thuyết cần kiểm:** texture gây FP; lượng tử hóa/resize mất tín hiệu; CA có thể chú ý nhầm cấu trúc kéo dài. Không có alpha điểm gãy đã xác nhận.

**Còn chờ:** M04 chọn cấu hình và cutoff/evaluator, An tiếp nhận B04, khóa source/provenance P04, protocol E3/E4.

**Kết luận:** Có phần phương pháp và minh họa Development để bàn giao biên tập. Hiệu quả detection và phiên bản cuối còn chờ xác nhận.

**Lời trình bày:** Không nhận CLAHE/CA/YOLO là phát minh của nhóm. Run đã fine-tune là bằng chứng lifecycle, không là E2 hoàn tất. P01 chưa có chứng cứ Git đủ chứng minh dự đoán lưu trước khi code. Mục tiêu phần trình bày là giải thích cơ chế và giới hạn trung thực. Sau khi tác giả số liệu xác nhận, thay nội dung tương ứng theo checklist, không tự bổ sung mức cải thiện.

**Nguồn notes:** biên bản kỹ thuật 08/11 mục 2,4,7; P04_handoff; Sheet live 09/11 `Công việc!A9:K29`; [1]–[5].
