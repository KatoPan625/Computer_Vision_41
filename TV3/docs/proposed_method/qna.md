# Gợi ý trình bày và trả lời P05

Cập nhật 25/11/2026. Chuẩn bị nội dung bảo vệ Q03 đã đồng bộ kết quả E1 (`TV2`), E2 (`TV4` + khảo sát 3 mức CA `r=4/8/16` của `TV3`), E3 (`TV1`) và trạng thái hỗ trợ E4 (`TV5`).

**P khác baseline ở đâu?** P dùng YOLOv8-s, CLAHE trên L và một CA nhánh P3. A/B của TV2 dùng scale n. Vì vậy P so A/B không tách riêng tác động khối C; E3 phải giữ nguyên scale s và checkpoint.

**Vì sao dùng CLAHE?** Histogram cục bộ có thể giãn chênh mức còn tồn tại dưới chiếu sáng không đều. Clipping hạn chế tăng quá mạnh, nội suy giảm gián đoạn giữa các ô. Texture/nhiễu cũng có thể được giãn, nên không bảo đảm tăng SNR hoặc accuracy.

**Nhóm tự làm gì?** Tự triển khai histogram/cap/redistribution/CDF/LUT/interpolation bằng NumPy, tích hợp một lần trước resize và CA vào nhánh P3, tạo toggle/metadata/test. Nhóm kế thừa thuật toán CLAHE, CA và YOLOv8; chưa nhận phát minh mới hay tự nghiệm thu YC06.

**Có dùng OpenCV CLAHE trong P không?** Production hiện tại không gọi CLAHE đóng gói; OpenCV vẫn đổi màu/đọc ảnh/resize và làm oracle ở test. Checkpoint lịch sử 07/11 thực sự được train bằng CLAHE OpenCV. Kiểm tương đương 08/11 cho phép mô tả tính tương thích trong miền đã kiểm, không đổi nguồn gốc run.

**CA có tăng biên ảnh không?** CA tác động feature, không sửa histogram. Hai gate sigmoid nhân với feature, đổi độ nổi tương đối; không bảo đảm tăng biên, phục hồi mất mức hoặc chọn đúng nứt.

**Vì sao P3?** Độ phân giải feature cao hơn P4/P5 ở input 640 phù hợp giả thuyết tín hiệu mảnh. Đây là lựa chọn thiết kế chưa chứng minh tối ưu. CA22 lấy node15, Detect23 nhận [22,18,21], đường PAN15→16 giữ nguyên.

**P00 có phải baseline A?** Không. P00 bypass CLAHE/CA trong cùng graph/weights YOLOv8-s, còn A là YOLOv8-n. Ablation inference có thể lệch phân bố vì model train ON; chưa là so sánh bốn model train độc lập.

**clip2 và r8 đã tối ưu chưa?** Chưa. Đây là cấu hình production đã khóa, không phải kết luận tối ưu. Issue #11 cung cấp CLI Development clip1/2/4 × CA ON/OFF với cùng weights; đó là ablation inference-only. Khảo sát P01 train/inference nhất quán vẫn gồm năm cấu hình clip/r; đổi r cần checkpoint tương thích. Xem [lệnh E2](P04_handoff.md#e2-development-inference-only).

**Các ảnh chứng minh P tốt hơn không?** Không. Chúng là preview Development full ON có nguồn và hash, không có accuracy/matching. Feature mean-absolute cùng thang không phải mask hoặc bản giải thích nhân quả. Japan_000087 thuộc train, hai ID còn lại thuộc inner-validation đã dùng chọn epoch.

**P đã train và khóa chưa?** Có bundle 20 epoch / 240 optimizer steps; leader đã khóa checkpoint SHA256 `972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e`, clip2/grid8/r8/input 640, full ON, cutoff 0.30 theo [P_LOCK](P_LOCK.md). **Khóa sau E1, không chọn lại theo Evaluation.** Ngày khóa: **13/11/2026**, theo [leader xác nhận](https://github.com/KatoPan625/Computer_Vision_41/issues/11#issuecomment-6879378184); hạn 15/11 không phải ngày khóa. Nghiệm thu toàn P04/M04/B04 vẫn cần xác nhận riêng. Candidate tool tiếp tục chặn source drift lịch sử đúng chủ đích, không đổi snapshot để ép PASS.

**Điểm gãy là bao nhiêu?** Theo kết quả E4 thực đo trên 18 ảnh Development inner-validation (`TV5/reports/e4_failure_stress/R03_e4_report.md`, `TV5/deliverables/e4/e4_breakdown_summary.csv`) qua 6 mức α ∈ {1.0, 0.75, 0.5, 0.25, 0.125, 0.0}: P giữ `mAP@0.5 = 0.2238` tại α=0.75 và `0.1871` tại α=0.50, nhưng tụt còn `0.0218` (`TP=0`) từ α=0.25 → **P gãy tại α* = 0.25, cùng mức với tuyến A (α* = 0.25; tuyến B gãy tại 0.75)**. Giả thuyết "P đẩy điểm gãy xuống thấp hơn A" không được ủng hộ. Tại α=0 vẫn còn kênh a, b và prior mô hình nên không mặc nhiên AP=0 (`mAP@0.5 = 0.0244`, `TP=0`).

**P01 có chứng minh đăng ký trước-code không?** Chưa. Git hiện chỉ chứng minh P01 và source P02 nằm cùng commit 05/11 trước run 07/11. Không đổi timestamp/hash để lấp khoảng trống này.

**Khi nào cập nhật kết luận?** Khi chủ nhiệm xác nhận run/metric và nghiệm thu phần báo cáo tương ứng. Production P đã khóa theo P_LOCK; khóa không tự xác nhận kết luận khoa học. Ghi đúng Development/Evaluation, nguồn số, config, hash và phiên bản; không đưa diagnostic chọn epoch vào kết luận Evaluation.

**E1/E3 đã có gì?** E1 ALL 27 ảnh / 42 GT có AP50 A/B/C/P = 0.04293917 / 0.07837485 / 0.02147457 / 0.03265594. P chưa vượt A/B trong run này. E3 full/clahe_off/ca_off/both_off có AP50 = 0.03265594 / 0.06911711 / 0.00790084 / 0.00869752, cùng checkpoint và cutoff 0.30, không train lại. CLAHE OFF AP50 cao hơn Full nhưng P/R/F1 tại cutoff đều bằng 0. AP xếp hạng scores qua nhiều mức, khác một điểm cutoff. Bảng đủ và nguồn CSV/manifest trong [method_section](../../reports/proposed_method/method_section.md).

**E2 xong chưa?** Đã thực hiện khảo sát độ nhạy 3 giá trị cho cả hai kỹ thuật chính trên 18 ảnh Development inner-validation (16 GT, cutoff khóa 0.30, bộ chấm `TV4Evaluator` `pycocotools 2.0.11`): (1) CLAHE `clip_limit ∈ {1.0, 2.0, 4.0}` (inference-only trên `best.pt`, `CA=ON`) đạt `mAP@0.5 = 0.2073 / 0.2300 / 0.1309` và `F1 = 0.2105 / 0.2857 / 0.2000` (`TV4/docs/e2_parameter_survey_report.md`), cùng (2) Coordinate Attention `reduction r ∈ {4, 8, 16}` đạt `mAP@0.5 = 0.2017 / 0.2300 / 0.1556` và `F1 = 0.1111 / 0.2857 / 0.0000` (`TV3/deliverables/e2_parameter_survey/`). **Lưu ý giới hạn quan trọng:** mức `r = 8` tái sử dụng checkpoint khóa `best.pt` (train ngày 07/11 bằng OpenCV CLAHE theo `P_LOCK.md`), còn `r = 4` và `r = 16` train bổ sung bằng NumPy CLAHE trên môi trường hiện tại; do đó chênh lệch giữa ba mức có thể lẫn ảnh hưởng pipeline CLAHE/môi trường train, chỉ dùng để mô tả độ nhạy và không kết luận `r = 8` là tối ưu.

**E4/H3 kết quả ra sao?** E4 đã chạy suy luận thật và merge vào `main` (`TV5/docs/e4_failure_stress/R02_e4_design.md`, `TV5/reports/e4_failure_stress/R03_e4_report.md`) qua 6 mức α ∈ {1.0, 0.75, 0.5, 0.25, 0.125, 0.0} trên 18 ảnh Development inner-validation. P có `mAP@0.5 = 0.2300 / 0.2238 / 0.1871 / 0.0218 / 0.0191 / 0.0244` và gãy tại **α* = 0.25** (cùng mức với tuyến A; tuyến B gãy tại 0.75). Ở mức suy giảm nhẹ–vừa (0.75, 0.50) P giữ tỷ lệ mAP cao hơn A, nhưng không đẩy được điểm gãy vận hành xuống thấp hơn A.

**P03 có thể nhận ngoài cache chưa?** Tám PNG cũ và bảy asset bổ sung đã nằm trong gói `TV3/deliverables/p05/assets/`, gồm metadata nguyên byte, năm PNG Japan_000345 và tensor excerpt thật, kèm bộ hình trung gian 3 mức E2 trong `TV3/deliverables/e2_parameter_survey/figures/`.

**P05 đã nghiệm thu chưa?** Phần kỹ thuật P05 (Word DOCX, Slide PPTX dựng bằng `build_p05_slides.py` dùng `python-pptx` chuẩn, khảo sát độ nhạy E2 và toàn bộ kiểm thử) đã đồng bộ với `main` và sẵn sàng bàn giao ghép báo cáo chung; tiến độ và nghiệm thu được theo dõi qua GitHub Issues/PR của nhóm.
