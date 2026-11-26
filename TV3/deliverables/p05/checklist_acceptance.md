# Checklist nghiệm thu nội dung P05

## Kiểm hiện hành — 15/11/2026

Bản sửa ngày khóa 15/11 đã xuất lại DOCX tám trang/PPTX sáu slide và xem toàn bộ ảnh render. Word có permalink comment xác nhận của leader; slide 6 ghi ngày hiệu lực 13/11/2026 và notes dẫn cùng permalink. Package/layout PPTX có 0 finding, 0 warning; không kiểm Microsoft Office desktop. Biên bản/hash mới ở `current_review_20261115` của inventory; các kiểm ngày 14/11 bên dưới giữ phạm vi và commit gốc.

**P05 ĐẠT kỹ thuật trong phạm vi nội dung/đóng gói đã kiểm; CHỜ XÁC NHẬN nghiệm thu chính thức.** Cấu hình production đã khóa, không dùng trạng thái `P05_VERIFIED_DRAFT_PENDING_P04` lịch sử để nói còn chờ chọn P. Bản hiện hành dùng [P_LOCK](../../docs/proposed_method/P_LOCK.md), checkpoint SHA256 `972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e`, clip2/grid8/r8/input640, Full ON, cutoff 0.30. **Khóa sau E1, không chọn lại theo Evaluation.** Ngày khóa: **13/11/2026**, theo [leader xác nhận](https://github.com/KatoPan625/Computer_Vision_41/issues/11#issuecomment-6879378184).

| Tiêu chí P05 | Trạng thái kỹ thuật | Bằng chứng / giới hạn |
|---|---|---|
| Lý thuyết C/F/P, công thức CLAHE/CA, pipeline và kế thừa/đóng góp | ĐẠT | method_section, references và source đã đối chiếu; không tự nhận thuật toán mới/YC06 |
| Checkpoint/config/cutoff/nguồn quyết định đồng bộ | ĐẠT | P_LOCK, P04_handoff và Office/Markdown; mốc tạo Issue #9 13/11 12:39:07 +07 khác mốc hiệu lực chưa xác minh |
| Bảng E1/E3 có nguồn, kết luận đúng giới hạn | ĐẠT | CSV/manifest thật; P chưa vượt A/B, CLAHE OFF AP50 cao hơn Full nhưng P/R/F1=0 tại 0.30; không chọn lại P |
| Ảnh/sơ đồ/caption và đường nhận artifact | ĐẠT | 8 PNG cũ giữ nguyên, 7 file bổ sung portable; index P02/P03 ghi hash/shape/lát cắt; excerpt không là full NPZ |
| DOCX/PPTX chỉnh sửa được và nhất quán với Markdown | Kiểm tại mục Office hiện hành | Hai sản phẩm Office, builders, render/QA hiện hành trong inventory; kiểm 09/11 bên dưới chỉ là lịch sử |
| Nguồn tham khảo kiểm chứng được | ĐẠT trong phạm vi phương pháp | Năm nguồn sơ cấp [1]–[5] đã kiểm 09/11; không tự hoàn thành yêu cầu ≥3 related works của TV5 |
| Q&A/phân tích lỗi và giới hạn H1–H4 | ĐẠT trong phạm vi biên soạn | Không dựng matching, alpha gãy hoặc chứng cứ trước-code; chưa thay Q03 hay nghiệm thu H3/E4 |
| Nghiệm thu chính thức P05 | CHỜ XÁC NHẬN | Phần kỹ thuật đã cập nhật 26/11 (DOCX/PPTX mới, khảo sát độ nhạy E2 3 mức CLAHE & CA kèm giới hạn điều kiện huấn luyện); theo dõi review/nghiệm thu qua PR #28 và Issues nhóm |

### Kiểm Office và tài liệu ngày 14/11

[Inventory hiện hành](evidence_inventory.json), trường `current_review_20261125`, ghi kiểm/hash bản DOCX/PPTX mới; đọc kết quả đó cùng mục hiện hành này. Không sửa các SHA provenance gốc để ép khớp source mới. Bộ test đầy đủ trên Python 3.13 đạt **334 passed, 1 skipped** (0 failed).

Kiểm Markdown ngày 14/11: **108 link cục bộ hợp lệ, 0 link thiếu** trong chín tài liệu hỗ trợ; đủ đúng sáu heading slide. `git diff --check` cho chín file exit 0. P01, snapshot Sheet và verification 09/11 khớp nguyên byte với HEAD; toàn nội dung lịch sử README/checklist 09/11 được giữ dưới nhãn lịch sử. Không dùng các kiểm này thay kết quả render Office hoặc test mô hình.

### Các phần còn chờ, không chặn việc chuyển P05 review

| Phần còn thiếu | Chủ nhiệm / điều kiện xác nhận |
|---|---|
| Metric sáu run E2 Development | **ĐÃ HOÀN TẤT** tại `TV4/docs/e2_parameter_survey_report.md` (PR #27) và đã đồng bộ vào `TV3_P05_method.docx` / `TV3_P05_slides.pptx` |
| E2 khảo sát độ nhạy reduction CA (`r ∈ {4, 8, 16}`) | **ĐÃ BỔ SUNG** khảo sát độ nhạy 3 giá trị `r ∈ {4, 8, 16}` (`TV3/deliverables/e2_parameter_survey/`, 20 epochs trên 45 train / chấm 18 val); **giới hạn:** `r=8` tái sử dụng `best.pt` khóa 07/11 (OpenCV CLAHE theo `P_LOCK.md`) còn `r=4/16` train bằng NumPy CLAHE hiện tại nên chỉ mô tả độ nhạy, không kết luận `r=8` tốt nhất |
| Protocol E4/H3 và kết quả thực đo | **ĐÃ HOÀN TẤT** trên `main` (`TV5/docs/e4_failure_stress/R02_e4_design.md`, `TV5/reports/e4_failure_stress/R03_e4_report.md`, 6 mức `α ∈ {1.0, 0.75, 0.5, 0.25, 0.125, 0.0}`): P gãy cùng mức `α* = 0.25` với tuyến A; giả thuyết đẩy điểm gãy xuống thấp hơn A không được ủng hộ |
| P01 trước-code và YC06 | Người phụ trách xác nhận giới hạn Git: commit 05/11 thêm P01 và code cùng lúc; chỉ chứng minh trước train 07/11, không tạo chứng cứ hồi tố |
| B04 và nghiệm thu P01–P05 | An/người phụ trách/người kiểm tra xác nhận tiếp nhận độc lập; source snapshot portable không thay biên nhận hoặc tái lập sạch |
| Source drift candidate lịch sử | Giữ guard/hash cũ; nhóm quyết định provenance riêng, không nới guard để ép PASS. Production đã khóa |

Sheet live đọc trong rà soát 14/11: P01/P02/P03 hoàn thành, P04 đang làm, P05 chưa bắt đầu, tất cả Duyệt=false. Không suy trạng thái Sheet hiện tại từ snapshot đó. Theo yêu cầu cập nhật ngày 15/11, bản sửa được đưa lên PR #20 để kiểm CI/review và bàn giao cho Đạt qua Issue #11; không sửa Sheet, tự tick Duyệt hoặc đóng Issue.

### File thay đổi của lượt hiện hành

Các Markdown hiện có được cập nhật tại `docs/proposed_method/{P05_plan,slide_outline,qna}.md`, `reports/proposed_method/{method_section,references,development_observations,failure_analysis,figures_manifest}.md` và `deliverables/p05/{README,checklist_acceptance}.md`; builders, Office và `evidence_inventory.json` được đồng bộ theo bản hiện hành. Bảy asset P03 bổ sung được liệt kê chính xác trong [verification bàn giao](../TV3_to_TV2_20261108_verification.json). Không có sản phẩm audit/handoff mới ngoài gói cần thiết, không xóa artifact cũ. Danh sách file Git cuối cùng phải lấy từ `git status/diff` tại lúc bàn giao; danh sách tạo mới 09/11 bên dưới không phải danh sách Git hiện tại.

## Checklist và bằng chứng lịch sử ngày 09/11/2026

Các mục 1–6 dưới đây giữ số kiểm, trạng thái Sheet và danh sách file của bản 09/11. Những hàng chờ cấu hình/cutoff, protocol E3 hoặc thiếu E1/E3 đã được cập nhật ở phần hiện hành; không suy nghiệm thu nhóm từ các dấu [x] lịch sử.

Khôi, 09/11/2026, nhánh TV3. Trạng thái **P05_VERIFIED_DRAFT_PENDING_P04**. Có thể chuyển báo cáo/slide cho Đạt biên tập; chưa đủ điều kiện tự đánh dấu P05 hoàn tất hoặc tick Duyệt trên Sheet.

## 1 Nội dung đã thực hiện

- [x] Đọc và đối chiếu P01, P04_handoff, biên bản kỹ thuật08/11, README, đặc tả, báo cáo/metadata P02/P03/P04 và gói TV3→TV2 hiện có.
- [x] Kiểm code/config thực tế CLAHE, CA, YOLOv8-s, train/inference, preprocessing và công tắc; đọc contract TV2 và protocol TV4. Không giả định tính sẵn có của checkpoint/ảnh.
- [x] Soạn phần lý thuyết, cơ chế, kiến trúc/pipeline, tham số, kế thừa/đóng góp, dự đoán điểm gãy, hạn chế và nguồn kiểm chứng.
- [x] Xuất DOCX sáu trang và PPTX sáu slide, có sơ đồ/ảnh thực và speaker notes. Có nguồn Markdown để ghép/chỉnh.
- [x] Tách source NumPy hiện tại với nguồn train OpenCV07/11; phân biệt Development/inner-validation với Evaluation.
- [x] Ghi nguồn hình/config/run/ID/partition/hash và quy tắc hiển thị; không dùng contact sheet technical_only làm feature đã học.
- [x] Không dùng metric diagnostic chọn epoch làm kết quả chính thức; không tự điền E2–E4, cutoff, mức cải thiện hoặc alpha điểm gãy.
- [x] Có Q&A và hướng phân tích lỗi, ghi rõ chưa là Q03 đã diễn tập hoặc lỗi P đã được matching chứng minh.

## 2 Kiểm chứng trong lượt P05

| Kiểm | Kết quả | Phạm vi |
|---|---|---|
| Unit suite mới | **216 PASS, 9 deselected**, 20.87s, exit0 | Chạy `TV3/.venv/bin/python -B -m pytest TV3/tests -m unit -q -p no:cacheprovider --strict-markers`; không integration/train/Evaluation |
| Đối chiếu source | CLAHE một lần trên L trước resize; CA22 từ15; Detect23=[22,18,21]; đúng bảng toggle | Review đọc source/config và kiểm unit; không lấy số test làm chứng cứ accuracy |
| Ảnh P03 dùng trong gói | **8/8** SHA khớp preview gốc và metadata | Bản sao nguyên byte PNG đã xuất, không sao chép dataset |
| Checkpoint best/last | Cả hai44,774,115byte; SHA khớp metadata | Đọc byte/hash; không nạp model mới hoặc train lại |
| Source ghi trong metadata preview08/11 | **8/8** hash khớp khi đối chiếu | Không biến archive train cũ thành source mới |
| Word | Sáu trang đã render và xem từng trang; công thức OMML, không thiếu ký hiệu | Render bằng bundled LibreOffice; không khẳng định đã xem trong Microsoft Word |
| PowerPoint | Sáu slide đã render sau reimport, native diagrams/table, bảy PNG nhúng, đủ sáu notes | Artifact Tool; package/layout zero findings, không khẳng định đã thử PowerPoint desktop |
| Nguồn công khai | arXiv CA, code tác giả, docs/source CLAHE, docs YOLOv8 | Dẫn số [1]–[5], không bịa DOI/paper YOLOv8; CVF403 không dùng làm nguồn đã đọc |
| Bảo toàn phạm vi | Source/config/tests/P01/checkpoint lịch sử giữ nguyên | Hash đối chiếu đầu/cuối; chỉ sửa README TV3 để thêm lối vào P05, thêm file P05 |

Biên bản máy đọc được và hash sản phẩm hiện hành nằm trong [evidence_inventory.json](evidence_inventory.json). Log/ảnh render nằm trong `_qa/`; không tính chúng là kết quả thí nghiệm. Biên bản kỹ thuật 08/11 có 221 PASS lịch sử.

## 3 Những phần chờ trước nghiệm thu cuối

| Còn chờ | Chủ nhiệm | Điều kiện đóng |
|---|---|---|
| Runner/chốt backend đánh giá | Tiến, An | M03 và evaluator/backend/version được xác nhận, không tự mặc định TV2=TV4 |
| Cấu hình và cutoff P | Tiến | M04/E2 có CSV/hình/run/config/hash và quy tắc chọn trên Development, tác giả xác nhận |
| B04 | An, Khôi | An độc lập nhận source/weights, nạp/predict và tích hợp/cache đúng contract. Đã có ZIP08/11 không thay biên nhận nghiệm thu |
| Source/provenance/candidate P04 | Khôi cùng nhóm | Giải quyết source drift đúng provenance, khóa phiên bản và config khi đủ phụ thuộc; không sửa hash archive hoặc nới guard |
| Protocol E3 | Đạt, Tiến | Khóa cùng checkpoint/dữ liệu/cutoff/NMS/metric, rồi nhận run/ảnh/bảng do chủ nhiệm xác nhận |
| Protocol E4/điểm gãy | Huy, Đạt, Tiến | C định lượng, phép tạo mức/lưới/tiêu chí và dự đoán được duyệt trước run; không coi dự thảo P01 là protocol đã chốt |
| P01 và YC06 | Huy/nhóm, người kiểm tra | Xử lý thiếu chứng cứ trước-code và ranh giới đóng góp học thuật. P05 không tự chứng minh hoặc nghiệm thu thay |
| Số liệu/ảnh chính thức | Tác giả run tương ứng | Xác nhận split, ID, phiên bản, hash, cutoff/backend; không lấy Development làm Evaluation |
| P05 cuối | Khôi, Đạt, người kiểm tra | Cập nhật phần bị ảnh hưởng sau P04, tác giả xác nhận số liệu và người kiểm tra nhận phần viết/slide |

## 4 Trạng thái nhóm quan sát được

Snapshot Sheet live lịch sử ngày 09/11 (vẫn được giữ nguyên để truy vết) ghi nhận P03 đã hoàn thành nhưng chưa duyệt; P04 đang làm; P05 chưa bắt đầu ở thời điểm đọc. Khi Khôi cập nhật trạng thái sau bàn giao, dán đúng minh chứng vào `P04`, `P05`, `YC06`; không tự tick cột Duyệt hoặc sửa cột G công thức.

## 5 Quy tắc cập nhật sau P04

1. Nhận run_id/config/checkpoint/source/backend/version/cutoff và bằng chứng tác giả xác nhận.
2. Đổi mô tả “cấu hình xuất phát” chỉ ở các chỗ bị ảnh hưởng; giữ lịch sử run07/11 và P01 nguyên byte.
3. Bổ sung số liệu/ảnh matching chính thức, ghi đúng split. Nếu không có kết quả hoặc giả thuyết bị bác bỏ, ghi đúng giới hạn đó.
4. Cập nhật Markdown, xuất lại DOCX/PPTX, render từng trang/slide, kiểm hash/caption/link và gửi người kiểm tra nghiệm thu.

## 6 Danh sách file của P05

**Chỉnh sửa:** `TV3/README.md` để tách trạng thái P05 và thêm link gói. `.gitignore` đã dirty từ yêu cầu trước, không chỉnh trong lượt P05.

**Tạo mới ở docs:** `TV3/docs/proposed_method/P05_plan.md`, `slide_outline.md`, `qna.md`.

**Tạo mới ở reports/proposed_method:** `method_section.md`, `references.md`, `development_observations.md`, `failure_analysis.md`, `figures_manifest.md`.

**Tạo mới ở scripts/proposed_method:** `build_p05_report.py`, `build_p05_slides.py`, `run_e2_ca_survey.py`, `run_p_inference_e4.py`. Đây là công cụ đóng gói/hỗ trợ thực nghiệm, không đổi thuật toán P.

**Tạo mới ở deliverables/p05:** `TV3_P05_method.docx`, `TV3_P05_slides.pptx`, `README.md`, `checklist_acceptance.md`, `evidence_inventory.json`.

**Tạo mới ở deliverables/p05/assets:** `pipeline.svg`, `pipeline.png`, `coordinate_attention.svg`, `coordinate_attention.png`, `Japan_000070_raw_bgr.png`, `Japan_000070_output_bgr.png`, `Japan_000087_l_before.png`, `Japan_000087_l_after.png`, `Japan_000345_raw_bgr.png`, `Japan_000345_output_bgr.png`, `Japan_000345_p3_before_ca.png`, `Japan_000345_p3_after_ca.png`.

Các file `_build/` và `_qa/` là scratch tự sinh, đã nằm trong quy tắc ignore theo cấu trúc hiện có; inventory kiểm cuối ghi rõ chúng không thuộc danh sách sản phẩm. Không tự động stage/commit/push; không sửa source/config/checkpoint/data hoặc tài liệu thành viên khác.
