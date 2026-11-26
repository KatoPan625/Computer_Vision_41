# Nguồn tham khảo P05

Nguồn công khai đã được kiểm ngày 09/11/2026; nguồn nội bộ cập nhật ngày 14/11/2026. Lượt cập nhật nội bộ không được ghi thành lần đọc lại website. Số [1]–[5] thống nhất với phần báo cáo và notes trong slide. Không coi tài liệu website mới nhất là chứng cứ cho graph/runtime lịch sử.

## Nguồn hiện hành ngày 14/11/2026

- [P_LOCK](../../docs/proposed_method/P_LOCK.md): SHA256 `972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e`, clip2/grid8/r8/input640, Full ON, cutoff 0.30. Issue #9 do KatoPan625 tạo `2026-11-13T05:39:07Z` = 13/11/2026 12:39:07 +07. Ngày hiệu lực: **13/11/2026**, theo [leader xác nhận](https://github.com/KatoPan625/Computer_Vision_41/issues/11#issuecomment-6879378184). **Khóa sau E1, không chọn lại theo Evaluation.**
- [E1 CSV](../../../TV2/reports/tv2_e1_20261109/e1_results.csv), [replay manifest](../../../TV2/reports/tv2_e1_20261109/e1_replay_manifest.json), [authorized protocol](../../../TV2/deliverables/E1_authorized_20261109/authorized_protocol.json): E1 ALL 27 ảnh / 42 GT, pycocotools 2.0.11, An cho phép mở 09/11, cutoff A/B/C/P = 0.15/0.05/0.10/0.30. P chưa vượt A/B; E1 không chứng minh M04/E2 hoàn tất.
- [E3 manifest](../../../TV1/results/e3/evaluation/e3_run_manifest.json): full/clahe_off/ca_off/both_off dùng cùng checkpoint, 27 Evaluation / 42 GT và cutoff 0.30, không retraining. CLAHE OFF có AP50 cao hơn Full nhưng P/R/F1 tại cutoff đều bằng 0. Đây là runtime ablation, không phải bốn model train độc lập.
- [E2 Development JSON](../../deliverables/e2_development_20261114/), [báo cáo E2 TV4](../../../TV4/docs/e2_parameter_survey_report.md), [khảo sát độ nhạy CA TV3](../../deliverables/e2_parameter_survey/), [P04_handoff](../../docs/proposed_method/P04_handoff.md#e2-development-inference-only): kết quả độ nhạy 3 mức `clip_limit ∈ {1.0, 2.0, 4.0}` và 3 mức `reduction r ∈ {4, 8, 16}` trên 18 ảnh inner-validation (lưu ý `r=8` dùng `best.pt` 07/11 train bằng OpenCV CLAHE còn `r=4/16` train bằng NumPy CLAHE hiện tại).
- [Thiết kế E4 R02](../../../TV5/docs/e4_failure_stress/R02_e4_design.md), [báo cáo E4 thực đo R03](../../../TV5/reports/e4_failure_stress/R03_e4_report.md), [bảng tóm tắt E4](../../../TV5/deliverables/e4/e4_breakdown_summary.csv): 6 mức `α ∈ {1.0, 0.75, 0.5, 0.25, 0.125, 0.0}` trên 18 ảnh inner-validation; P gãy tại `α* = 0.25` cùng mức với tuyến A (`α* = 0.25`, tuyến B gãy tại `0.75`).
- [P03 metadata portable](../../deliverables/p05/assets/P03_metadata_20261108.json), [bàn giao P02/P03](../../deliverables/TV3_to_TV2_20261108_BAN_GIAO.md), [index hash](../../deliverables/TV3_to_TV2_20261108_verification.json): metadata nguyên byte và ánh xạ asset chia sẻ, không phụ thuộc đường cache riêng để đọc gói nhỏ. Metadata liệt kê cả artifact lịch sử chưa có trong gói nhỏ; tensor excerpt không thay full NPZ.
- [Snapshot source train 07/11](../../deliverables/p02_training_source_20261107/): 11 file gồm tám source nguyên byte và ba metadata. Run gốc dùng OpenCV CLAHE, không đổi thành NumPy hoặc tuyên bố tái lập sạch trên máy nhận.
- [Sheet](https://docs.google.com/spreadsheets/d/1U3eKPJvzB_JJO3hENR_-Q1INyRrexBu0mec9x0Op7AE/edit), live được rà soát ngày 14/11: P01/P02/P03 hoàn thành, P04 đang làm, P05 chưa bắt đầu; tất cả Duyệt=false. P05 thuộc Khôi, hạn 23/11. Không sửa Sheet hoặc snapshot 09/11.

## Nguồn công khai — kiểm lịch sử ngày 09/11/2026

| Số | Thông tin thư mục có thể kiểm chứng | Hỗ trợ nội dung | Kiểm nguồn |
|---|---|---|---|
| [1] | Q. Hou, D. Zhou, J. Feng, “Coordinate Attention for Efficient Mobile Network Design,” CVPR, 2021, arXiv:2103.02907v1, submitted 04/03/2021. https://arxiv.org/abs/2103.02907v1 | Pool hai trục, cơ chế gate, giới hạn quy về feature | arXiv metadata đọc trực tiếp; CVF trả 403 nên không dùng trang CVF để nhận đã đọc |
| [2] | OpenCV, “Histograms — Histogram Equalization.” https://docs.opencv.org/4.x/d5/daf/tutorial_py_histogram_equalization.html và API https://docs.opencv.org/4.x/d6/db6/classcv_1_1CLAHE.html | Cơ chế histogram cục bộ và số tile | Tài liệu chính thức; API hiện chuyển tới 4.13.0, khác package runtime 5.0.0.93 |
| [3] | OpenCV, “modules/imgproc/src/clahe.cpp,” tag 4.12.0. https://github.com/opencv/opencv/blob/4.12.0/modules/imgproc/src/clahe.cpp | Cap chuẩn hóa, redistribution, LUT, reflect101 và nội suy | Raw source tag đọc trực tiếp https://raw.githubusercontent.com/opencv/opencv/4.12.0/modules/imgproc/src/clahe.cpp; không gán tag này là version lúc train |
| [4] | Q. Hou, “CoordAttention/coordatt.py,” code tác giả. https://github.com/houqb/CoordAttention/blob/main/coordatt.py | m=max(8,C//r), Hardswish, Conv/BN và hai sigmoid | Raw main đọc trực tiếp https://raw.githubusercontent.com/houqb/CoordAttention/main/coordatt.py; main là nguồn động, không tự ghi commit chưa biết |
| [5] | Ultralytics, “YOLOv8.” https://docs.ultralytics.com/models/yolov8/ | Detector và nguồn kiến trúc kế thừa | Tài liệu chính thức đọc trực tiếp. Không bịa paper YOLOv8, DOI hoặc lấy AP COCO trên website làm kết quả P |

Không thêm DOI/trang hội nghị chưa đối chiếu. P05 không thay R01/R04 hoặc tự nhận đã hoàn thành tổng quan ≥3 công trình của TV5. Các tài liệu này đủ kiểm chứng cơ chế đang viết, không tự đáp ứng mọi số lượng nguồn của báo cáo chung.

## Nguồn nội bộ nền và snapshot lịch sử

- [P01_theory.md](../../docs/proposed_method/P01_theory.md): lý thuyết, H1–H4 và đề xuất E4 gốc. Giữ nguyên toàn file và marker preregistration; các câu trạng thái 04–05/11 là lịch sử.
- [Biên bản kỹ thuật 08/11](technical_acceptance_20261108.md): phân biệt NumPy hiện tại/run OpenCV cũ, test lịch sử, tình trạng P01/YC06/P04 và giới hạn nghiệm thu.
- [P04_handoff.md](../../docs/proposed_method/P04_handoff.md), [P04_support](P04_support_20261108.md): danh mục khảo sát và công tắc; không lấy candidate lịch sử làm khóa source hiện tại.
- [Cấu hình P](../../configs/p03_default.json), [registry](../../configs/p04_variants.json), [contract tích hợp](../../configs/p04_integration_contract.json), [run requirements](../../configs/p_finetune_requirements.json).
- [Fine-tune](P02_finetune_20261107.md) và [verification](p02_finetune_verification_20261107.json): nguồn train/checkpoint, 20 epoch, split45/18, selector diagnostic. Không lấy các AP này làm Evaluation.
- [Dataset audit](dataset_audit.md) là số liệu lịch sử; P05 không chạy lại full audit; cập nhật14/11 chỉ đọc kết quả Evaluation đã xuất.
- [TV2 protocol](../../../TV2/docs/detector_protocol.md), [contract P](../../../TV2/docs/p_handoff_contract.md), [TV4 protocol](../../../TV4/docs/evaluation_and_matching_protocol.md): giao diện và nguồn đánh giá cần chủ nhiệm xác nhận.
- [Gói TV3→TV2](../../deliverables/TV3_to_TV2_20261108_BAN_GIAO.md): có gói source/weights/bằng chứng, chưa chứng minh An tiếp nhận B04.
- [Sheet](https://docs.google.com/spreadsheets/d/1U3eKPJvzB_JJO3hENR_-Q1INyRrexBu0mec9x0Op7AE/edit), snapshot đọc live `Công việc!A9:K29` ngày 09/11 (lịch sử): P03 hoàn thành chưa duyệt, P04 đang làm, M03/M04/R02 chưa bắt đầu, B04 đang vướng, P05 chưa bắt đầu. Snapshot đọc trong P05 lưu ở [sheet_snapshot_20261109.json](../../deliverables/p05/sheet_snapshot_20261109.json); không sửa Sheet.

Khi trạng thái mâu thuẫn, dùng code/metadata thật cho mô tả implementation, dùng mốc ngày của báo cáo cho kết quả lịch sử và dùng Sheet live cho tiến độ nhóm. Tài liệu đặc tả ứng viên không thay quyết định CLAHE+CA đã triển khai.

## Đối chiếu claim với code

| Claim trong P05 | File/hàm đối chiếu |
|---|---|
| Histogram, cap, phần dư, CDF, nội suy | `src/proposed_method/clahe.py`: `_tile_lut`, `_axis_weights`, `equalize_luminance` |
| LAB/L, đúng một lần trước resize, OFF nguyên byte | `preprocessing.py`: `PConfig`, `preprocess`; `training.py`: `PDataset.load_image`; `detector.py`: `PDetector.predict` |
| Pool theo W/H, bottleneck, gate, identity OFF | `attention.py`: `CoordinateAttention` |
| Scale s, CA22 từ15, Detect23=[22,18,21] | `detector.py`: `PModel.__init__` |
| NMS, tọa độ, class mapping, bundle strict | `detector.py`: `PDetector.predict`, `load_checkpoint` |
| Hiển thị feature/gate không là ảnh khôi phục | `inspection.py`: `capture_model_stages`; `export_p03.py`: `write_png`, `export_preview` |
| E2 cần kiến trúc/config tương thích; runtime chỉ đổi toggle với checkpoint | `p04_variants.json`, `finetune_p.py`, `export_p03.py` |
| Chặn source drift lúc tạo candidate | `p04_handoff.py`: `create_candidate`; P04_handoff hiện hành |

Hash nguồn của lượt P05, checkpoint và metadata minh họa nằm trong inventory máy đọc được của gói. Liên hệ bài giảng 18/20/23/27 được giữ trong P01; P05 không nhận đã mở lại các PDF ngoài repo trong lượt này và không gán số trang chưa kiểm lại cho DOCX/slide.
