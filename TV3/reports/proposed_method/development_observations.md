# Quan sát Development dùng cho P05

Cập nhật 15/11/2026. Bằng chứng Development, Evaluation và kiểm kỹ thuật được tách theo phạm vi dưới đây. P05 đọc kết quả đã xuất; không chạy lại Evaluation hoặc training.

## Trạng thái hiện hành ngày 14/11

Production đã khóa **clip2/grid8/r8/input640/Full ON, cutoff 0.30**, checkpoint SHA256 `972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e` theo [P_LOCK](../../docs/proposed_method/P_LOCK.md). Ngày khóa: **13/11/2026**, theo [leader xác nhận](https://github.com/KatoPan625/Computer_Vision_41/issues/11#issuecomment-6879378184). **Khóa sau E1, không chọn lại theo Evaluation.**

Đã có sáu JSON Development inference-only `clip{1,2,4}_ca_{on,off}.json`, mỗi run 18 inner-validation, cùng weights. Không retraining, scoring, chọn cấu hình hoặc đọc Evaluation trong các run mới. Sáu output khác nhau; clip2/CA ON khớp nguyên predictions lịch sử `predictions_full_validation18.json`.

| clip_limit | Box khi CA ON | Box khi CA OFF |
|---|---|---|
| 1 | 527 | 1566 |
| 2 | 544 | 1605 |
| 4 | 486 | 1603 |

Các tổng trên ở **score floor 0.001**, là số prediction, không phải TP, AP hoặc metric chất lượng. **Cập nhật sau PR #27 & PR #28:** Tiến (`TV4`) đã hoàn tất chấm điểm 6 run trên tại `TV4/docs/e2_parameter_survey_report.md` (`mAP@0.5` khi CA ON cho `clip=1/2/4` là `0.2073 / 0.2300 / 0.1309`), và `TV3` đã bổ sung khảo sát độ nhạy 3 mức `reduction r ∈ {4, 8, 16}` tại `TV3/deliverables/e2_parameter_survey/` (`mAP@0.5 = 0.2017 / 0.2300 / 0.1556`; lưu ý `r=8` dùng `best.pt` khóa 07/11 train bằng OpenCV CLAHE còn `r=4/16` train bằng NumPy CLAHE hiện tại, nên chỉ mô tả độ nhạy). Nguồn: [sáu JSON portable](../../deliverables/e2_development_20261114/), [P04 handoff](../../docs/proposed_method/P04_handoff.md#e2-development-inference-only).

## Quan sát lịch sử 07–09/11 được giữ làm minh chứng

| Quan sát | Nguồn và ngày gốc | Điều được phép kết luận |
|---|---|---|
| Run20 epoch, 240 optimizer steps, checkpoint status trained | P02 fine-tune `20261107T184550+0700/training/{training_config.json,training_result.json,history.jsonl}` | Đã có lifecycle fine-tune và bundle thật; không là E2 hoàn tất |
| best/last cùng SHA256 `972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e`, 44,774,115 byte/file | Byte checkpoint đã kiểm lại trong P05 | Xác định file tham chiếu; hash không chứng minh accuracy |
| 221 test PASS lịch sử =216 unit+5 integration | Biên bản kỹ thuật08/11 | Chất lượng kỹ thuật trong phạm vi đã chạy, không là bằng chứng detection. Kết quả kiểm P05 mới ghi ở checklist riêng |
| L/BGR NumPy–OpenCV khớp trong khảo sát63 Development, clip1/2/4 | `TV3/.cache/acceptance_fc1p4xis/development_check/comparison.json`, 08/11, cũng có trong ZIP gửi TV2 | Tương thích trong miền đã kiểm; không sửa provenance train OpenCV |
| Input/P3/P4/P5/gate và predict của hai preprocessing khớp trên Japan_000070/000087/000345 | Cùng comparison và biên bản08/11 | Không thấy khác biệt trong ba mẫu; không là metric hay bảo đảm ảnh khác |
| Preview full ON của ba ID, không export predictions/accuracy | `p03_preview/metadata.json` ngày08/11, `accuracy_metrics_computed=false`, `predictions_exported=false` | Dùng minh họa các stage thật, không gọi ảnh này là ca TP/FN của P |


Ảnh slide 2 là Japan_000087 thuộc train. Japan_000070 và Japan_000345 thuộc inner-validation đã dùng chọn epoch; không gọi là test độc lập. Feature hiển thị bằng mean(abs(feature), channel), cùng thang trước/sau trong mỗi ID; không so cường độ tuyệt đối giữa các ID có scale khác nhau. Không dùng diagnostic chọn epoch làm kết quả Evaluation.

Đường cache trong bảng là provenance gốc. [Metadata portable](../../deliverables/p05/assets/P03_metadata_20261108.json), tám PNG cũ và bảy asset bổ sung đã nằm trong gói P05 chuẩn bị review. [Index bàn giao](../../deliverables/TV3_to_TV2_20261108_verification.json) ánh xạ tên/hash và chỉ số excerpt; không cần sửa metadata cũ. Các file bổ sung đã được commit trong PR #20; người nhận cần lấy đúng nhánh/commit bàn giao.

## Đối chiếu Evaluation đã xuất

E1 ALL, [e1_results.csv](../../../TV2/reports/tv2_e1_20261109/e1_results.csv): 27 ảnh / 42 GT; AP50 A/B/C/P = 0.04293917 / 0.07837485 / 0.02147457 / 0.03265594. **P chưa vượt A/B** trong run này. Replay manifest ghi pycocotools 2.0.11 và cutoff P=0.30, cùng checkpoint production.

E3, [e3_run_manifest.json](../../../TV1/results/e3/evaluation/e3_run_manifest.json): AP50 full/clahe_off/ca_off/both_off = 0.03265594 / 0.06911711 / 0.00790084 / 0.00869752, cùng 27 ảnh / 42 GT, checkpoint và cutoff 0.30, không retraining. Full P/R/F1 = 0.333333 / 0.047619 / 0.083333. CLAHE OFF có AP50 cao hơn nhưng P/R/F1 tại 0.30 đều bằng 0. AP dùng thứ hạng scores qua nhiều mức, khác một điểm vận hành. Xem bảng đầy đủ và giới hạn trong [method_section](method_section.md); không chọn lại production/ngưỡng từ các số này.

## Phạm vi kiểm kỹ thuật

Windows native **315 passed, 0 failed, 0 skipped, 0 warnings** chỉ áp dụng commit `63a382d8032e40a712004cad1807a012f4a72cc2`, run `43591100828`, job `132435801271`. Các cập nhật P05 hiện tại chưa chạy native CI. Lượt này không chạy lại Linux unit suite; kiểm nội dung và Office hiện hành được ghi ở [checklist](../../deliverables/p05/checklist_acceptance.md), tách khỏi [verification 09/11](../../deliverables/p05/verification_20261109.json).
