# Ba ca lỗi E1 thực tế của TV2

Các ca được chọn sau khi chấm E1 để phân tích lỗi, không dùng để đổi ngưỡng, checkpoint, ROI hoặc split. Với mỗi tầng, chọn ảnh dương có FN+FP của baseline A lớn nhất; hòa chọn F1 thấp nhất rồi ID nhỏ nhất. Đây là mẫu ca lỗi có chủ đích, không đại diện phân bố lỗi của toàn bộ 27 ảnh.

Khung xanh là GT XML; khung đỏ là dự đoán vượt ngưỡng đã khóa của model. Confidence A/B/C/P=0.15/0.05/0.10/0.30; IoU matching=0.5. Ba tầng là nhãn thủ công của nhóm, chưa có ngưỡng tương phản định lượng. Box bao không phải mask từng nét nứt.

| Ảnh | Tầng | Số GT | A TP/FP/FN | B TP/FP/FN | C TP/FP/FN | P TP/FP/FN |
|---|---|---:|---|---|---|---|
| Japan_000240 | Tuong_phan_cao | 5 | 0/0/5 | 1/5/4 | 0/1/5 | 0/2/5 |
| Japan_000072 | Tuong_phan_thap | 3 | 0/0/3 | 0/2/3 | 0/0/3 | 0/0/3 |
| Japan_000100 | Tuong_phan_trung_binh | 3 | 0/1/3 | 1/15/2 | 0/1/3 | 0/0/3 |

## E1-High-03 Japan_000240

Ảnh có các nét nứt và ranh giới vá sẫm màu ở nửa trái/phía trước, vạch sơn trắng rõ bên phải và một GT D00 nhỏ ở xa. Cùng ảnh chứa mục tiêu có độ rõ và kích thước khác nhau, dù nhãn tầng chung là cao. P xuất hai khung D20, một khung lớn gộp nhiều phần mặt đường và một khung ở mép phải.

**Bằng chứng dự đoán.** A TP=0/FP=0/FN=5; không có box vượt cutoff 0.15. GT D20 có best IoU đúng lớp=0.462236 score=0.011117; ứng viên D10 sai lớp đạt IoU=0.538532 score=0.004572. GT D00 nhỏ ở xa có best IoU=0.462415 score=0.003876. P vẫn FN=5 và thêm FP=2; khung D20 lớn score=0.387406 chỉ có IoU=0.202476 với GT D20. B có TP=1/FP=5/FN=4.

**Giả thuyết về C.** Lỗi tồn tại cả ở tầng cao và ở vùng có đường nứt nhìn thấy, nên giả thuyết chỉ tương phản thấp quyết định thất bại không được ba ca này ủng hộ.

**Yếu tố nhiễu.** Nhiều kiểu nứt cùng ảnh, ranh giới vá/kết cấu mặt đường, kích thước rất nhỏ ở xa và phối cảnh; nhãn tương phản là cấp ảnh thủ công, không đồng nghĩa mọi box đều có tương phản cao.

**Giới hạn kết luận.** Ca này giới hạn giải thích C đơn lẻ: lỗi còn liên quan định vị/lớp/scale. Không kết luận phương pháp nào giải quyết C từ một ca hoặc chỉnh cấu hình theo ảnh Evaluation.

![Baseline A và GT](cases/Japan_000240_A_overlay.png)

[Ảnh gốc](cases/Japan_000240_raw.png) · [B](cases/Japan_000240_B_overlay.png) · [C](cases/Japan_000240_C_overlay.png) · [P](cases/Japan_000240_P_overlay.png)

## E1-Low-01 Japan_000072

Ảnh trời nhiều mây, mặt đường ở phần dưới tối; các nét nứt trong khung nhãn mảnh và gần màu mặt đường. Bầu trời chiếm phần lớn ảnh, có vạch sơn sáng và nắp ca-pô ở mép dưới. Overlay B có hai khung đỏ trên vùng trời/dây điện, ngoài các GT mặt đường.

**Bằng chứng dự đoán.** A và P đều TP=0/FP=0/FN=3. A có ứng viên D00 cho GT0 IoU=0.575029 nhưng score=0.004774, dưới cutoff 0.15. GT1 D10 chỉ đạt best IoU đúng lớp=0.031873, GT2 D00 best IoU đúng lớp=0; vì thế không thể quy cả ba FN chỉ cho cutoff. B vẫn FN=3 và thêm FP=2.

**Giả thuyết về C.** Tương phản quan sát thấp và độ sáng mặt đường thấp có thể góp phần làm confidence thấp. Đây là giả thuyết phù hợp nhãn tầng thủ công, chưa có phép đo tương phản hay can thiệp kiểm soát.

**Yếu tố nhiễu.** Độ sáng/ánh sáng thời tiết, nét nứt mảnh, phối cảnh và vùng mặt đường chỉ chiếm phần dưới ảnh; nền trời/dây điện gây FP ở B. Không đổi ROI hoặc ngưỡng sau khi xem ảnh.

**Giới hạn kết luận.** Ca này minh họa bỏ sót trên tầng thấp, không chứng minh tương phản là nguyên nhân duy nhất hoặc CLAHE/CA đã khắc phục C. Không hạ cutoff riêng cho ảnh.

![Baseline A và GT](cases/Japan_000072_A_overlay.png)

[Ảnh gốc](cases/Japan_000072_raw.png) · [B](cases/Japan_000072_B_overlay.png) · [C](cases/Japan_000072_C_overlay.png) · [P](cases/Japan_000072_P_overlay.png)

## E1-Medium-02 Japan_000100

Ảnh đường hẹp có mũi tên sơn trắng lớn phía trước, nhiều mảng vá và bóng công trình bên phải. Một nét nứt chéo ở nửa phải nhìn thấy bằng mắt; hai vùng D00 nhỏ hơn nằm gần lề trái và phía xa. Khung A đỏ D00 score 0.347258 ở phần giữa phía trước không khớp ba GT.

**Bằng chứng dự đoán.** A TP=0/FP=1/FN=3; FP D00 score=0.347258 có IoU=0 với mọi GT. GT D10 có ứng viên D00 IoU=0.614100 score=0.008966, còn best IoU đúng D10=0.230867: sai lớp/định vị cũng hiện diện. P TP=0/FP=0/FN=3. B nhận đúng một GT D00 (IoU=0.503836, score=0.125352) nhưng có FP=15 và FN=2.

**Giả thuyết về C.** Tầng trung bình vẫn có cấu trúc nền và chênh lệch sáng làm mục tiêu khó tách; chưa tách được tác động tương phản khỏi vạch sơn, mảng vá, bóng và kiểu nứt.

**Yếu tố nhiễu.** Vạch mũi tên trắng, mảng vá, bóng, phối cảnh và khác loại nứt. B còn phát hiện nhầm vùng dây điện/cột và nhiều vùng nền; các box XML là vùng bao, không phải mask từng nét.

**Giới hạn kết luận.** Một TP của B đi kèm nhiều FP trong ca này không xác lập tác dụng nhân quả của CLAHE. Không suy XML/tầng sai từ dự đoán khác GT; giữ quy ước dữ liệu nhóm đã xác nhận.

![Baseline A và GT](cases/Japan_000100_A_overlay.png)

[Ảnh gốc](cases/Japan_000100_raw.png) · [B](cases/Japan_000100_B_overlay.png) · [C](cases/Japan_000100_C_overlay.png) · [P](cases/Japan_000100_P_overlay.png)

Best IoU trong JSON/CSV chỉ là chẩn đoán hình học từ toàn bộ box sau score floor, không phải TP bổ sung. TP/FP/FN lấy từ evaluator đã khóa với matching một-một đúng lớp. JSON lưu mọi GT, class/box/score/IoU của ứng viên tốt nhất theo lớp, qua cutoff và không xét lớp.

Đã xem trực quan 3 ảnh gốc và 12 overlay. Đã kiểm hash nguồn ảnh/XML không đổi, PNG raw khớp pixel nguồn decode và overlay sao chép khớp từng byte. Chưa huấn luyện, suy luận lại hoặc chỉnh tham số; phân tích này không xác lập tác động nhân quả riêng của tương phản.
