# P04 — hỗ trợ E2–E4 và bản khóa production P

Leader **KatoPan625** đã khóa checkpoint/config/cutoff P theo [Issue #9](https://github.com/KatoPan625/Computer_Vision_41/issues/9); [P_LOCK.md](P_LOCK.md) là hồ sơ chính thức. **Khóa sau E1, không chọn lại theo Evaluation.** Ngày khóa có hiệu lực: **13/11/2026**, theo [leader xác nhận](https://github.com/KatoPan625/Computer_Vision_41/issues/11#issuecomment-6879378184). Không dùng hạn 15/11, ngày train hoặc ngày hồ sơ E1/E3 làm ngày khóa.

Issue #9 được tạo/công bố lúc **13/11/2026 12:39:07 UTC+07:00** (`created_at=2026-11-13T05:39:07Z`). Đây là mốc công bố nguồn quyết định, không đồng nhất với ngày khóa có hiệu lực. Leader yêu cầu E1/E3/E4 dùng cùng checkpoint/cutoff; E2 chỉ khảo sát trên Development, không dùng kết quả để chọn lại P hoặc chạy lại E1. Evaluation đã mở cho E1 ngày 09/11/2026; mốc mở Evaluation không xác định ngày khóa.

P production: YOLOv8-s, CA22 tại P3/node15, Detect23=[22,18,21], CLAHE LAB/L clip2/grid8 trước resize, r8, input640, cả CLAHE/CA ON. Checkpoint `TV3/results/p02_finetune/20261107T184550+0700/training/best.pt`, SHA256 `972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e`, cutoff **0.30**. Floor0.001, NMS class-aware IoU0.5, max100 giữ nguyên.

Khóa production không tự xác nhận P04/M04/B04 hoặc toàn bộ E2–E4 hoàn tất. [Snapshot Sheet08/11](../../reports/proposed_method/p04_sheet_snapshot_20261108.json), [báo cáo P04](../../reports/proposed_method/P04_support_20261108.md), candidate cũ và toàn [P01](P01_theory.md) giữ nguyên. Trạng thái chờ khóa trong các hồ sơ có ngày là lịch sử.

## Ranh giới tích hợp

- [TV2 contract](../../../TV2/docs/p_handoff_contract.md): `load_checkpoint/predict(image_bgr)` nhận raw BGR uint8, không nhận XML/GT; box XYXY half-open trên ảnh gốc, D00/D10/D20=0/1/2; CLAHE một lần trước resize.
- [E1 authorized protocol](../../../TV2/deliverables/E1_authorized_20261109/authorized_protocol.json) ghi P cùng hash, selected epoch20 và cutoff0.30. [E3 manifest](../../../TV1/results/e3/evaluation/e3_run_manifest.json) dùng cùng hash/threshold cho bốn mode. Chỉ dùng các định danh/protocol này để đối chiếu; không lấy metric Evaluation chọn lại P.
- E1 ghi backend pycocotools2.0.11, không fallback. E3 ghi `TV4.src.metrics.evaluate_detections`/pycocotools2.0.11. Giữ nguồn evaluator của từng run; không nhận hai implementation tương đương chỉ từ tên backend.
- Tiến/An xác nhận báo cáo M04/E2 và nghiệm thu B04; Đạt/Huy xác nhận phần E3/E4 còn thiếu. E4 cần rubric C/phép tạo mức/lưới mức/tiêu chí gãy được duyệt trước chạy; không tự suy alpha hoặc dùng bbox làm mask nứt.

## E2 Development inference-only

Issue #11 bổ sung [run_e2_development.py](../../scripts/proposed_method/run_e2_development.py) để Tiến khảo sát **clip1/2/4 × CA ON/OFF** với checkpoint khóa. Đây là ablation **inference-only**: clip khác2 thay preprocessing khi suy luận, CA OFF bypass attention đã train ON; có thể lệch phân bố. Kết quả không là model train lại, không thay config production, không chứng minh tối ưu và không hoàn tất khảo sát train/inference nhất quán của P01.

Chạy từ repository root sau khi đã nhận raw derived Development/audit/split và môi trường TV3. Mặc định `--data TV3/derived/p02_development_v1`, `--checkpoint` là file khóa, và dùng đủ **18 inner-validation**. Có thể truyền `--image-ids Japan_000070` để chạy thử một ID Development hợp lệ. Mỗi output phải chưa tồn tại; nếu chạy lại, đổi tên run.

Bash, sáu output riêng:

```bash
for clip in 1 2 4; do
  for ca in on off; do
    TV3/.venv/bin/python -B TV3/scripts/proposed_method/run_e2_development.py \
      --clip-limit "$clip" --ca "$ca" \
      --output "TV3/results/e2_development/tien_clip${clip}_ca_${ca}_run01"
  done
done
```

PowerShell, sau khi tạo venv và cài dependency trên Windows:

```powershell
foreach ($clip in 1, 2, 4) {
  foreach ($ca in 'on', 'off') {
    & 'TV3/.venv/Scripts/python.exe' -B TV3/scripts/proposed_method/run_e2_development.py `
      --clip-limit $clip --ca $ca `
      --output "TV3/results/e2_development/tien_clip${clip}_ca_${ca}_run01"
    if ($LASTEXITCODE -ne 0) { throw 'E2 Development run failed' }
  }
}
```

CLI kiểm split/ID/đường dẫn/checksum raw Development, hash và production config của checkpoint trước inference. Nó giữ grid8/r8/input640, master/CLAHE ON, raw đi qua preprocessing một lần; không đọc Evaluation, không train/chọn tham số/tính accuracy metric. `experiment.json` lưu `inference_only_ablation`, production config và config thí nghiệm, hash checkpoint/input/source, phiên bản, cutoff0.30 và predictions theo ID. Prediction giữ score từ0.001; cutoff0.30 là metadata để downstream score đúng protocol, không lọc mất score AP. CLI không sửa checkpoint hoặc exporter P03.

Output trong `TV3/results/e2_development/<run>` được Git ignore, không ghi đè production. `export_p03.py` vẫn chỉ cho đổi boolean toggle khi kèm checkpoint; guard clip/grid/r/input production giữ nguyên.

### Sáu lượt suy luận Development đã xác minh — 14/11/2026

Đã chạy CLI thật, mỗi lượt dùng18 ID inner-validation đã công bố, cùng checkpoint khóa. Cả sáu exit0, không train, không đọc Evaluation, không tính metric hoặc chọn tham số. Kiểm byte sau chạy xác nhận checkpoint, P01 và manifest dữ liệu giữ nguyên. Bản JSON dưới đây là bản sao **nguyên byte** của `experiment.json` tại `TV3/results/e2_development/20261114_tv3_clip<clip>_ca_<ca>/`, được chuẩn bị đưa cùng phần bàn giao để Tiến nhận được predictions/provenance ngoài cache.

| clip | CA | Ảnh | Box tại floor0.001 | JSON bàn giao / SHA256 |
|---:|---|---:|---:|---|
| 1 | ON | 18 | 527 | [clip1_ca_on.json](../../deliverables/e2_development_20261114/clip1_ca_on.json), `ea31b50e3b8b9e81be93c6f234bd563eddfc4beb5389d9b6685ab86f63052d10` |
| 1 | OFF | 18 | 1566 | [clip1_ca_off.json](../../deliverables/e2_development_20261114/clip1_ca_off.json), `2f41dc1433f6beda41c703924c9b2825885f052b3aa33cb1add4c6aac4c537ac` |
| 2 | ON | 18 | 544 | [clip2_ca_on.json](../../deliverables/e2_development_20261114/clip2_ca_on.json), `ed764beb929b5244f8040261309ac9fafe3da5db8f2b77d59a6c12d82ea1e85a` |
| 2 | OFF | 18 | 1605 | [clip2_ca_off.json](../../deliverables/e2_development_20261114/clip2_ca_off.json), `42fe9e6bc0c02a258277b1c8ddb2265b17af2d82d016fc06b5902136de97e85a` |
| 4 | ON | 18 | 486 | [clip4_ca_on.json](../../deliverables/e2_development_20261114/clip4_ca_on.json), `4a121f2b5026c1f461e167077b8cf0ba50b3b192f676aa02f6cb40fab3a6e62e` |
| 4 | OFF | 18 | 1603 | [clip4_ca_off.json](../../deliverables/e2_development_20261114/clip4_ca_off.json), `8a04113231a166ef8cdc24d7b4b328b44f2e98994655619eeeb614f35753402c` |

Sáu tập predictions khác nhau, không tái dùng một cache cho các clip. Riêng clip2/CA ON khớp hoàn toàn `predictions_full_validation18.json` bàn giao09/11. Số box ở bảng **không phải TP/FP/FN/AP hoặc chứng cứ chất lượng**. Mỗi JSON giữ predictions từ score0.001 để tính AP; Tiến áp cutoff khóa0.30 khi tính P/R/F1. Dùng trường `predictions` của đúng JSON theo từng giá trị, không dùng cả record làm một prediction và không dùng chung cache cho clip khác nhau.

### Cập nhật đồng bộ E2 (đủ 3 giá trị cho CLAHE & CA) và hỗ trợ E4 — 25/11/2026

1. **Kết quả E2 của TV4 (`TV4/docs/e2_parameter_survey_report.md`, đã merge PR #27):** Trên 18 ảnh inner-validation (16 GT, cutoff 0.30, `TV4Evaluator` / `pycocotools 2.0.11`), 3 mức `clip_limit` với `CA=ON` đạt: `clip=1.0` (`mAP@0.5=0.2073, F1=0.2105`), `clip=2.0` (`mAP@0.5=0.2300, F1=0.2857`), `clip=4.0` (`mAP@0.5=0.1309, F1=0.2000`).
2. **Khảo sát độ nhạy bổ sung 3 giá trị `reduction r ∈ {4, 8, 16}` cho Coordinate Attention ([run_e2_ca_survey.py](../../scripts/proposed_method/run_e2_ca_survey.py)):** Chấm trên 18 ảnh val ở cutoff 0.30 (`clip=2.0`, 20 epochs trên 45 ảnh train): `r=4 (m=32)` đạt `mAP@0.5=0.2017, F1=0.1111 (TP=1, FP=1)`; `r=8 (m=16, khóa)` đạt `mAP@0.5=0.2300, F1=0.2857 (TP=3, FP=2)`; `r=16 (m=8)` đạt `mAP@0.5=0.1556, F1=0.0000 (TP=0, FP=0)`. **Giới hạn điều kiện huấn luyện:** `r=8` tái sử dụng `best.pt` khóa ngày 07/11 (train bằng OpenCV CLAHE theo `P_LOCK.md` dòng 44), còn `r=4/16` train mới bằng NumPy CLAHE hiện tại; chênh lệch vì vậy lẫn cả ảnh hưởng pipeline CLAHE và môi trường train, chỉ dùng mô tả độ nhạy và không kết luận `r=8` tối ưu. Toàn bộ CSV/JSON và 7 hình trung gian song song lưu tại `TV3/deliverables/e2_parameter_survey/`. Bản production khóa không thay đổi (`best.pt`, `r=8`).
3. **Hỗ trợ E4 thực tế cho TV5 ([run_p_inference_e4.py](../../scripts/proposed_method/run_p_inference_e4.py)):** Dùng lệnh sau (hoặc import `predict_bgr_batch`) để gọi trực tiếp `best.pt` đã khóa trên từng thư mục ảnh suy giảm tương phản α mà không vướng `dataset_guard`:

```bash
TV3/.venv/bin/python -B TV3/scripts/proposed_method/run_p_inference_e4.py \
  --image-dir <thu_muc_anh_suy_giam_alpha> \
  --output <file_predictions_alpha.json> \
  --split-val-only
```

4. **Xác minh gói production khóa (`p04_handoff.py verify-locked`):** Kiểm tra toàn vẹn `best.pt` (`972fb4ac...`), `P01_theory.md`, 8/8 file nguồn train gốc trong `TV3/deliverables/p02_training_source_20261107/` và hợp đồng [p04_integration_contract.json](../../configs/p04_integration_contract.json) (`p_confidence=0.30`):

```bash
TV3/.venv/bin/python -B TV3/scripts/proposed_method/p04_handoff.py verify-locked
```

## Khảo sát P01 và các toggle E3

Danh mục [P01 mục6.1](P01_theory.md) có **năm cấu hình train/inference nhất quán**, khác sáu lượt ablation inference phía trên. Giữ grid8/input640, split/seed/ngân sách/khởi tạo/optimizer/augmentation/selector theo protocol được duyệt:

| Cấu hình | clipLimit | r / bottleneck C=128 | Điều kiện |
|---|---:|---:|---|
| P gốc | 2 | 8 / 16 | Checkpoint khóa, không train lại |
| Clip thấp | 1 | 8 / 16 | Cần model fine-tune clip1 theo khảo sát riêng |
| Clip cao | 4 | 8 / 16 | Cần model fine-tune clip4 theo khảo sát riêng |
| CA rộng | 2 | 4 / 32 | Kiến trúc/checkpoint r4 riêng |
| CA hẹp | 2 | 16 / 8 | Kiến trúc/checkpoint r16 riêng |

Không nạp r4/r16 vào bundle r8 hoặc sửa config bundle. Chưa chạy khảo sát train mới trong Issue #11.

E3 dùng cùng weights YOLOv8-s, dữ liệu/resize/NMS/cutoff khóa; A YOLOv8-n không thay đối chứng P cùng weights. API toggle hiện hữu:

| Mode | CLAHE | CA | `set_ablation` |
|---|---|---|---|
| `full` | ON | ON | `enable_c_block=True, enable_clahe=True, enable_ca=True` |
| `ca_off` | ON | OFF | `enable_c_block=True, enable_clahe=True, enable_ca=False` |
| `clahe_off` | OFF | ON | `enable_c_block=True, enable_clahe=False, enable_ca=True` |
| `both_off` | OFF | OFF | `enable_c_block=True, enable_clahe=False, enable_ca=False` |

Master OFF bypass cả CLAHE/CA. CLAHE OFF giữ raw, CA OFF identity; không xuất gate giả khi CA OFF. Runtime ablation không chứng minh hiệu ứng train độc lập.

## Lệnh hỗ trợ và cách tích hợp

Candidate `TV3/results/p04_support/20261108T065500+0700/candidate` là snapshot lịch sử. Hash archive, source train và checkout hiện tại là các đối tượng khác nhau. Inventory hiện bao phủ `tests/conftest.py`, requirements lock, CLAHE/guard và dependency TV2; `verify` candidate cũ tiếp tục báo mismatch khi source thay đổi. `create` với run07/11 tiếp tục từ chối core source drift đúng chủ đích. Khóa leader không yêu cầu nới guard, đổi hash hoặc tạo candidate giả.

Source gốc đã được đối chiếu8/8 SHA và có [bản source bàn giao](../../deliverables/p02_training_source_20261107/) cùng [metadata/index](../../deliverables/TV3_to_TV2_20261108_verification.json). `training_config.git_head=30b87f7…` chỉ khớp5/8 file nên không dùng riêng Git revision đó để nhận tái lập đầy đủ. Dùng snapshot nguyên byte để kiểm nguồn run OpenCV cũ; source NumPy hiện tại và `TV2/src/dataset.py` đã thay đổi là nguồn khác. Không sửa các đường/hash trong JSON lịch sử. Tái lập nguồn/hash đã kiểm không phải chạy lại optimizer hoặc xác nhận tái lập training end-to-end.

Các lệnh dưới đây chỉ dùng khi provenance/source/checkpoint thực sự đáp ứng guard, output phải mới; ở checkout hiện tại với run cũ chúng có thể từ chối đúng thiết kế:

```bash
TV3/.venv/bin/python -B TV3/scripts/proposed_method/p04_handoff.py create \
  --training TV3/results/p02_finetune/20261107T184550+0700/training \
  --training-source TV3/deliverables/p02_training_source_20261107 \
  --output TV3/results/p04_support/my_new_candidate
TV3/.venv/bin/python -B TV3/scripts/proposed_method/p04_handoff.py verify \
  --output TV3/results/p04_support/my_new_candidate
```

`candidate.json` ghi config/hash/phiên bản/split/P01; source checkout ở `snapshot`, source run gốc ở `training_source`, log/history ở `training_metadata`. Không sửa snapshot cũ hoặc gán source NumPy mới cho run OpenCV cũ. Công cụ giữ `scientific_freeze=false`, `p04_complete=false`; integrity không thay nghiệm thu và các cờ này không phủ nhận [khóa production](P_LOCK.md).

An dùng `load_checkpoint/predict` và hash trong P_LOCK để nhận bản P; dữ liệu ảnh vẫn nhận riêng. File `best.pt` đã được Git theo dõi, clone có quyền sẽ nhận được; không force-add weights mới. Source training gốc, một chuỗi ảnh/tensor P03 đầy đủ và sáu predictions E2 được chuẩn bị trong deliverables; sau khi được duyệt commit/push, người nhận có thể lấy chúng từ Git, không phụ thuộc cache cá nhân. P02/P03 vẫn cần biên nhận/nghiệm thu của An/Tiến/Đạt.

[CI PR](../../../.github/workflows/tv3-unit.yml) kiểm đường `.pt` mới và chạy unit Python3.13 trên Ubuntu/Windows. Windows thật tại commit `63a382d8032e40a712004cad1807a012f4a72cc2`: **315 passed, 0 failed, 0 skipped, 0 warnings**, chín integration deselected, Windows Server2025/Python3.13.17; [log](https://github.com/KatoPan625/Computer_Vision_41/actions/runs/43591100828/job/132435801271). Không áp kết quả đó cho thay đổi mới chưa push, không dùng lượt E2 Linux làm chứng cứ E2 Windows.
