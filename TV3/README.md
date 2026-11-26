# TV3 — Phương pháp P phát hiện vết nứt tương phản thấp

> **Cập nhật bàn giao 26/11/2026 (nhánh `handoff/fix-issue`, PR #28):**
> - **Khảo sát độ nhạy E2 3 giá trị cho mỗi kỹ thuật chính** trên 18 ảnh Development inner-validation (16 GT, cutoff khóa `0.30`, `TV4Evaluator` / `pycocotools 2.0.11`): `CLAHE clip_limit ∈ {1.0, 2.0, 4.0}` (`mAP@0.5 = 0.2073 / 0.2300 / 0.1309`) và `Coordinate Attention reduction r ∈ {4, 8, 16}` (`mAP@0.5 = 0.2017 / 0.2300 / 0.1556`, `F1 = 0.1111 / 0.2857 / 0.0000`) kèm 7 hình trung gian song song tại `TV3/deliverables/e2_parameter_survey/` (script [run_e2_ca_survey.py](scripts/proposed_method/run_e2_ca_survey.py)). **Giới hạn:** `r=8` tái sử dụng `best.pt` khóa 07/11 (OpenCV CLAHE) còn `r=4/16` train mới bằng NumPy CLAHE hiện tại, nên chỉ mô tả độ nhạy và không kết luận `r=8` tốt nhất.
> - **Bổ sung cầu nối hỗ trợ E4 thật cho TV5:** [run_p_inference_e4.py](scripts/proposed_method/run_p_inference_e4.py) gọi trực tiếp `best.pt` trên thư mục ảnh suy giảm tương phản α mà không vướng `dataset_guard`.
> - **Bổ sung xác minh khóa production, tài liệu bàn giao & Slide Python chuẩn:** `p04_handoff.py verify-locked` kiểm chứng trọn bộ `best.pt` + `P01_theory.md` + 8/8 file nguồn train gốc `07/11` + [p04_integration_contract.json](configs/p04_integration_contract.json); [HANDOFF.md](docs/proposed_method/HANDOFF.md) tổng hợp hướng dẫn bàn giao trong phạm vi `TV3/`; [build_p05_slides.py](scripts/proposed_method/build_p05_slides.py) dùng `python-pptx` chuẩn tái xuất 8 slide [TV3_P05_slides.pptx](deliverables/p05/TV3_P05_slides.pptx) cùng [TV3_P05_method.docx](deliverables/p05/TV3_P05_method.docx).

## 1. Giới thiệu P

Khôi phụ trách **CLAHE tự cài bằng NumPy trên LAB/L + YOLOv8-s + Coordinate Attention (CA) tại P3**, phát hiện bounding box ba lớp **D00/D10/D20** trên mặt đường nhựa. P đã fine-tune thật **20 epoch trên Development 45 train / 18 validation**, có bundle best/last `trained` và công cụ xuất ảnh P03. Leader **KatoPan625** đã khóa production P theo [Issue #9](https://github.com/KatoPan625/Computer_Vision_41/issues/9), với cutoff **0.30** và checkpoint SHA256 `972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e`; [hồ sơ khóa chính thức](docs/proposed_method/P_LOCK.md) đối chiếu cùng hash/cutoff trong E1/E3. **Khóa sau E1, không chọn lại theo Evaluation.** Ngày khóa có hiệu lực: **13/11/2026**, theo [leader xác nhận](https://github.com/KatoPan625/Computer_Vision_41/issues/11#issuecomment-6879378184); hạn 15/11 không phải ngày khóa. Quyết định khóa không tự nghiệm thu toàn bộ P04/M04/B04 hoặc kết luận P cải thiện detection.

Issue #9 được tạo/công bố lúc **13/11/2026 12:39:07 UTC+07:00** (`created_at=2026-11-13T05:39:07Z`), không đồng nghĩa ngày khóa có hiệu lực. Quyết định yêu cầu E1/E3/E4 dùng cùng bản P; E2 chỉ khảo sát độ nhạy trên Development, không chọn lại P hoặc chạy lại E1. Evaluation đã mở cho E1 ngày 09/11/2026; xem nguồn và phân biệt các mốc trong P_LOCK.

```text
Raw BGR uint8 → LAB → CLAHE NumPy trên L → BGR → resize/letterbox → RGB/CHW/float01
                                                               ↓
                                                        YOLOv8-s neck
                                            P3 → CA ─┐
                                            P4 ──────┼→ Detect → NMS → box ảnh gốc
                                            P5 ──────┘
```

Production dùng [CLAHE NumPy](src/proposed_method/clahe.py), không gọi `cv2.createCLAHE`; OpenCV chuyển đổi màu/đọc ghi/resize, còn CLAHE OpenCV chỉ làm oracle trong test. CLAHE áp dụng **một lần trước resize**, dùng chung hàm cho training/inference. Checkpoint ngày 07/11 được train bằng OpenCV CLAHE cũ; tương thích pixel/predict với bản NumPy đã được đối chiếu trong miền Development, không đổi provenance của run cũ. CA22 nhận node15/P3; Detect23 nhận `[22,18,21]`, giữ đường PAN node15→16 và P4/P5. Đây là thiết kế thử nghiệm đã chọn, chưa được chứng minh tối ưu. Cơ chế, công thức và dự đoán đăng ký trước nằm trong [P01](docs/proposed_method/P01_theory.md).

**Mọi lệnh bên dưới chạy từ repository root**, nơi có cả `TV2/` và `TV3/`. TV3 dùng namespace package Python; không cần thêm `__init__.py` hoặc cài package TV3 để import từ root. Dữ liệu, phần lớn weights/`results/`, `.cache/` và `.venv/` cần nhận/tạo riêng sau clone. Ngoại lệ: checkpoint P `best.pt` đã được Git theo dõi, có trong clone được cấp quyền; xem mục9.

## 2. Cấu trúc và cách đọc tài liệu

```text
TV3/
├── README.md, .gitignore
├── requirements.txt, requirements-lock-linux-cpu.txt
├── Computer_Vision 41.pdf, debai.md
├── src/proposed_method/
│   └── {clahe,preprocessing,attention,detector,training,dataset_guard,inspection}.py
├── scripts/proposed_method/
│   └── {audit_dataset,prepare_p_data,smoke_optimizer,finetune_p,export_p03,p04_handoff,run_e2_development,run_e2_ca_survey,run_p_inference_e4,build_p05_report,build_p05_slides}.py
├── tests/
│   ├── conftest.py
│   └── proposed_method/
│       └── {test_dataset_audit,test_prepare_p_data,test_p_pipeline,test_clahe,
│            test_dataset_guard,test_finetune_p,test_p03_export,test_p04_handoff}.py
├── configs/
│   └── {p03_default,p_finetune_requirements,p04_variants,p04_integration_contract}.json
├── docs/proposed_method/
│   └── {P01_theory,P02_finetune_plan,P03_plan,P04_plan,P04_handoff,P_LOCK}.md
├── reports/proposed_method/                 # báo cáo/minh chứng có mốc thời gian
├── Du_lieu_thu_nghiem/                      # dữ liệu gốc, nhận riêng; Git ignore
├── derived/                                # YOLO raw dẫn xuất; Git ignore
├── weights/pretrained/                     # pretrained nhận/tải riêng; Git ignore
└── results/, .cache/, .venv/                # artifact/runtime cục bộ; Git ignore
```

README này là hướng dẫn vận hành hiện tại. [P_LOCK](docs/proposed_method/P_LOCK.md) ghi bản production và giới hạn bằng chứng ngày khóa. [Hướng dẫn P04](docs/proposed_method/P04_handoff.md) giải thích biến thể/candidate và điều kiện phối hợp; [contract nhận P](../TV2/docs/p_handoff_contract.md) và [protocol detector](../TV2/docs/detector_protocol.md) là ranh giới tích hợp với An.

| Tài liệu | Vai trò |
|---|---|
| [P01](docs/proposed_method/P01_theory.md) | Cơ chế, nguồn và dự đoán giữ nguyên; các đoạn tiến độ là snapshot cũ |
| [PDF đề gốc](Computer_Vision%2041.pdf), [đề bài](debai.md) | Yêu cầu học phần; phân công/nghiệm thu dùng Sheet hiện hành. Đặc tả ứng viên nội bộ cũ không nằm trong gói Git và không thay quyết định P hiện tại |
| Kế hoạch [P04](docs/proposed_method/P04_plan.md) | Trình tự/tiến độ triển khai P04, không phải nghiệm thu nhóm |
| Audit [repository](reports/proposed_method/repository_audit.md), [dữ liệu](reports/proposed_method/dataset_audit.md) | Minh chứng kiểm kê ban đầu ngày 04/11 |
| P02 [báo cáo train](reports/proposed_method/P02_finetune_20261107.md), [JSON](reports/proposed_method/p02_finetune_verification_20261107.json), [nguồn pretrained](reports/proposed_method/p_pretrained_source_20261107.json) | Config/checkpoint/log/hash và diagnostic validation ngày 07/11 |
| P04 [báo cáo](reports/proposed_method/P04_support_20261108.md), [JSON](reports/proposed_method/p04_verification_20261108.json), [snapshot Sheet](reports/proposed_method/p04_sheet_snapshot_20261108.json) | Candidate và phụ thuộc quan sát ngày 08/11; P04 chưa hoàn tất |

Các số mục README trong báo cáo cũ thuộc bố cục tại thời điểm viết. Dùng tên mục/lệnh hiện tại khi vận hành; giữ nguyên kế hoạch, báo cáo và snapshot để truy vết.

<a id="moi-truong"></a>

## 3. Cài môi trường

Môi trường đã ghi nhận: **Linux x86_64, Python 3.13.18, CPU**; torch 2.15.0+cpu, torchvision 0.29.2+cpu, Ultralytics 8.4.201, OpenCV 5.0.0.93, NumPy 2.5.3, pytest 9.2.0. Graph/loss/trainer phụ thuộc phiên bản Ultralytics này; khi đổi phiên bản cần kiểm chứng lại.

Máy nhận cần Python 3.13. Tạo venv khi đường đích chưa có:

```bash
python3.13 -m venv TV3/.venv
TV3/.venv/bin/python -m pip install --cache-dir TV3/.cache/pip -r TV3/requirements-lock-linux-cpu.txt
```

Bản lock lưu đầy đủ phiên bản cho Linux/Python 3.13. Nếu chỉ cài tập yêu cầu trực tiếp, dùng `-r TV3/requirements.txt` thay bản lock; file này tái sử dụng requirements TV2 theo đường dẫn tương đối và chọn CPU wheels.

Đặt cache trong TV3 và tắt tải weights/dependency tự động khi chạy API/test:

```bash
export PYTHONDONTWRITEBYTECODE=1
export YOLO_CONFIG_DIR="$PWD/TV3/.cache/ultralytics"
export MPLCONFIGDIR="$PWD/TV3/.cache/matplotlib"
export YOLO_OFFLINE=True
export YOLO_AUTOINSTALL=False
TV3/.venv/bin/python -m pip check
```

Đã có bằng chứng `pip check`/import trên môi trường cục bộ. GitHub Actions đã cài dependency CPU và chạy unit thành công trên Windows Server2025/CPython3.13.17 tại commit `63a382d8032e40a712004cad1807a012f4a72cc2`; đây không phải kiểm chứng training/E2 thật trên Windows hoặc GPU. Không sao chép `.venv` giữa máy; venv cục bộ hiện còn phụ thuộc runtime Python trong `TV3/.cache/python/`.

PowerShell trên máy nhận Windows, khi `TV3/.venv` chưa tồn tại:

```powershell
py -3.13 -m venv TV3/.venv
& 'TV3/.venv/Scripts/python.exe' -m pip install -r TV3/requirements.txt
```

Không dùng lock Linux để cài Windows. Kết quả CI chỉ áp dụng cho commit đã chạy, không tự áp dụng cho phần bàn giao/tài liệu mới chưa push.

<a id="p02-data"></a>

## 4. Chuẩn bị dữ liệu Development

Nhận ảnh/XML **Development**, audit và artifact cần thiết từ Đạt/nhóm, giữ đúng layout trong `TV3/Du_lieu_thu_nghiem/`. Không dùng ảnh CLAHE/overlay tham khảo làm raw input. **Không mở, đọc hoặc kiểm metadata Evaluation thật.** `audit_dataset.py` vẫn có trong source để truy vết và kiểm bằng fixture; không chạy full audit dữ liệu thật trong phạm vi hiện hành.

Split duy nhất là [split.json của TV2](../TV2/reports/tv2_development/split.json), SHA256 `751c98bc9a442635c9257f818a13a8908157f687fbbc9f450bd5759e1d881fb8`: **45 train / 18 validation**, mỗi tầng 15/6. Không tạo split khác.

Nếu đã nhận đủ derived/audit/raw Development, dùng `verify_data` ở mục12 để kiểm checksum và ID; không sửa path/hash trong bản cũ. Verification có thể bind root đã ghi trong provenance sang root repo hiện tại mà không đọc root máy cũ.

Nếu cần tạo derived mới, tái sử dụng **audit đã nhận**, chỉ đọc Development. Ví dụ dưới đây dùng đường audit lịch sử được bàn giao riêng; thay đường dẫn nếu gói nhận có tên khác:

```bash
TV3/.venv/bin/python -B TV3/scripts/proposed_method/prepare_p_data.py \
  --data-root TV3/Du_lieu_thu_nghiem \
  --split-file TV2/reports/tv2_development/split.json \
  --audit-manifest TV3/results/dataset_audit/20261104T172603+0700.json \
  --output TV3/derived/development_received_v2 --imgsz 640
```

Output phải chưa tồn tại. Integration test hiện dùng cố định `TV3/derived/p02_development_v1`; chạy trên bộ artifact đã nhận tương ứng. Với derived mới, truyền đúng `--data` cho CLI. Audit/manifest/data.yaml cũ là bằng chứng bất biến: giữ nguyên bytes. Nếu YAML còn root máy cũ, training bị từ chối trước dựng model; export derived mới thay vì sửa YAML/hash cũ.

Converter dùng lại loader/đổi box TV2, copy raw byte-identical, xuất lớp **0=D00, 1=D10, 2=D20**, giữ ảnh âm với label rỗng. CLAHE thực hiện ở `PDataset.load_image`/`PDetector.predict`, không thực hiện khi export dữ liệu.

| Tập | Ảnh | Zero-target | D00 box | D10 box | D20 box |
|---|---:|---:|---:|---:|---:|
| Train | 45 | 11 | 17 | 14 | 29 |
| Validation | 18 | 8 | 6 | 5 | 5 |
| Tổng | 63 | 19 | 23 | 19 | 34 |

Derived gồm `images/{train,val}/`, `labels/{train,val}/`, `data.yaml`, `manifest.json`; `p_input_stage: raw`, trạng thái `ready_data_only`, `source_inputs_unchanged=true`. Manifest lưu ID/nhãn/hash/split và kiểm hình học. Quy ước loader là VOC 1-based inclusive → XYXY 0-based half-open → YOLO XYWH normalized; [hồ sơ E1 authorized](../TV2/deliverables/E1_authorized_20261109/authorized_protocol.json) đã ghi xác nhận convention này. [Audit dữ liệu](reports/proposed_method/dataset_audit.md) giữ nguyên ba cảnh báo lịch sử, gồm D50 ngoài phạm vi có xmin=0 ở `Japan_000076`.

## 5. Chạy test

[Workflow TV3 unit](../.github/workflows/tv3-unit.yml) chạy khi tạo/cập nhật PR vào `main`, Python3.13 trên `ubuntu-latest` và `windows-latest`, cài `TV3/requirements.txt` thay bản lock Linux rồi chạy unit. Workflow còn từ chối đường `.pt` mới trong các commit PR, giữ checkpoint có sẵn. **Windows: PASSED cho commit `63a382d8032e40a712004cad1807a012f4a72cc2`**, trên Windows Server2025/CPython3.13.17: **315 passed, 0 failed, 0 skipped, 0 warnings, 9 integration deselected**, 54.44s. [Log runner thật](https://github.com/KatoPan625/Computer_Vision_41/actions/runs/43591100828/job/132435801271), [Draft PR #19](https://github.com/KatoPan625/Computer_Vision_41/pull/19). Đây không phải kết quả mô phỏng Linux; các thay đổi mới chưa push chưa được Windows CI kiểm. Không bật đặc quyền symlink cho CI; test chỉ skip symlink thực sự cần khi máy thiếu quyền/hỗ trợ, lỗi OS khác vẫn phải thất bại. Runner này không cần skip. Lỗi thread bị nâng thành lỗi CI, không bị giấu dưới warning.

Kết quả integration lịch sử **đã ghi trong [biên bản ngày 08/11](reports/proposed_method/technical_acceptance_20261108.md)**: **221 PASS = 216 unit + 5 integration; 0 FAIL, 0 SKIP**, bốn ca không chạy theo phạm vi. Không cộng/gộp mốc này với 315 unit Windows hoặc coi đây là đã kiểm lại integration hiện tại.

Unit suite dùng fixture tự tạo, không cần dataset/checkpoint riêng:

```bash
TV3/.venv/bin/python -B -m pytest TV3/tests -m unit \
  -q -p no:cacheprovider --strict-markers
```

Sau khi có Development raw/derived/audit, pretrained ở mục6 và checkpoint ở mục9, chạy nhóm integration được phép:

```bash
TV3/.venv/bin/python -B -m pytest TV3/tests \
  -m 'integration and not smoke' \
  -k 'not real_development_manifest_matches_the_frozen_population' \
  -q -p no:cacheprovider --strict-markers
```

Bốn ca loại tường minh: audit thật có kiểm metadata Evaluation và ba ca optimizer/one-epoch training smoke. Không ghi chúng là PASS/SKIP; không chạy full suite hoặc toàn bộ integration khi còn giới hạn cấm Evaluation và không train lại. Nhóm được chọn vẫn dùng model/checkpoint/Development thật để kiểm mapping, intermediate export, pixel/predict và source drift; không chạy E1–E4 chính thức.

Marker đăng ký tại `tests/conftest.py`: `unit`, `integration`, `development`, `pretrained`, `trained_checkpoint`, `smoke`. Unit tự tạo fixture, không phụ thuộc archive P04 cục bộ. **Thiếu artifact integration phải báo lỗi**, không đổi thành pass hoặc tự skip; skip symlink unit chỉ áp dụng khi OS thiếu quyền/hỗ trợ thật. Spy/mock chỉ quan sát nhánh lỗi/I/O; fixture toy không chứng minh accuracy. Fixture tạm nằm trong `TV3/.cache` và được dọn, không ghi vào `results/` lịch sử. Các mốc70/72/100/177 trong báo cáo cũ thuộc source/thời điểm trước; dùng biên bản mới để xác định phiên bản và phạm vi đã kiểm.

## 6. Huấn luyện

### Fine-tune P02 thật

Launcher [finetune_p.py](scripts/proposed_method/finetune_p.py) gọi `PTrainer`/`PDataset`/`PModel` hiện có, kiểm pretrained, 126 file Development nguồn, 127 file derived và split trước/sau train. [Provenance pretrained](reports/proposed_method/p_pretrained_source_20261107.json) ghi YOLOv8-s COCO assets v8.4.0, **22,588,772 bytes**, SHA256:

```text
1f47a78bf100391c2a140b7ac73a1caae18c32779be7d310658112f7ac9aa78a
```

Nếu chưa nhận file này, tải vào đường dẫn mới rồi đối chiếu hash:

```bash
mkdir -p TV3/weights/pretrained
curl -fL --no-clobber -o TV3/weights/pretrained/yolov8s-v8.4.0.pt \
  https://github.com/ultralytics/assets/releases/download/v8.4.0/yolov8s.pt
sha256sum TV3/weights/pretrained/yolov8s-v8.4.0.pt
```

Nguồn công bố AGPL-3.0; runtime ghi Ultralytics 8.4.201, checkpoint nguồn ghi 8.0.0.dev0. Mapping unfused chuyển chính xác 349 tensor, đổi Detect22→23, bỏ 6 tensor classifier COCO80→3; CA khởi tạo riêng rồi được train.

Lệnh dùng config P tường minh, cùng ngân sách mặc định đã ghi cho P02; output phải mới:

```bash
TV3/.venv/bin/python -B TV3/scripts/proposed_method/finetune_p.py \
  --data TV3/derived/p02_development_v1 \
  --pretrained TV3/weights/pretrained/yolov8s-v8.4.0.pt \
  --p-config TV3/configs/p03_default.json \
  --output TV3/results/p02_finetune/reproduce_01 \
  --epochs 20 --imgsz 640 --batch 4 --seed 42
```

**Cấu hình thực thi** đến từ mặc định/đối số `finetune_p.py` và `--p-config <JSON PConfig>` tùy chọn. Bỏ `--p-config` dùng `PConfig(imgsz=--imgsz)`; khi truyền, `imgsz` JSON phải khớp CLI và cả ba cờ khối phải ON. [`p_finetune_requirements.json`](configs/p_finetune_requirements.json) là **metadata về yêu cầu, ngân sách đã thực hiện, kết quả và điều kiện nghiệm thu**; runner không đọc file này để điều khiển train và không nhận nó làm JSON `--p-config`.

Ngân sách P02: AdamW lr0=0.001, lrf=0.1, weight_decay=0.0005, freeze=0, nbs=batch=4, warmup 3 epoch; CPU 4 threads, workers=0, seed=42; AMP/cache/multi-scale và augmentation ngẫu nhiên OFF. Native DFL frozen theo library. Constructor reset threads nên launcher khóa lại và kiểm 4 threads ở từng optimizer step/validation. `training.py` còn comment lịch sử “chưa chạy train chính thức ở P02 này”; trạng thái train thực tế đọc ở báo cáo P02 và log của run.

`training_config.json` và `resolved_trainer_args.json` lưu cấu hình hiệu lực trước train; `dataset_manifest.json`, `history.jsonl`, `trainer/results.csv`, `training_result.json` giữ ID/hash/source/version/diễn biến. Chọn EMA FP32 theo common COCO AP50 trên đúng 18 validation, hòa chọn epoch sớm. Đây là **diagnostic chọn epoch**, chưa là metric chính thức hoặc đánh giá độc lập. Bundle `best.pt`/`last.pt` phục vụ inference; chưa hỗ trợ resume optimizer/scheduler native. Giữ graph CA bằng launcher P, không thay bằng lệnh train YOLO mặc định.

<a id="p02--source-và-kiểm-tra-kỹ-thuật"></a>
<a id="p02-optimizer-smoke"></a>

### Optimizer smoke tùy chọn

Chỉ chạy khi Khôi cho phép kiểm optimizer; không chạy trong lượt nghiệm thu/giải quyết conflict hiện tại. Sau khi có derived Development, lệnh dưới đây kiểm forward → loss → backward → một SGD step bằng weights ngẫu nhiên:

```bash
TV3/.venv/bin/python -B TV3/scripts/proposed_method/smoke_optimizer.py \
  --data TV3/derived/p02_development_v1 \
  --output TV3/results/p02_optimizer_smoke/my_new_run --imgsz 640 --seed 42
```

Output mới gồm `smoke.json` và `p_random_one_step_technical.pt`, ghi config/hash/gradient/delta CA. Smoke kiểm kỹ thuật với hai ảnh train, chưa kiểm đầy đủ vòng epoch và không tính accuracy. Bundle `technical_only` cần opt-in `allow_technical=True`; dùng bundle fine-tuned cho inference bàn giao. Minh chứng smoke ngày 05/11 ở `TV3/results/p02_optimizer_smoke/20261105T122718+0700/`, cần chia sẻ riêng nếu đối chiếu.

## 7. Inference và ảnh trung gian P03

Load bundle P02 thật, đưa **raw BGR uint8** vào `predict`; preprocessing giữ nguyên mảng caller:

```bash
TV3/.venv/bin/python -B - <<'PY'
from pathlib import Path
import cv2
import numpy as np
from TV3.src.proposed_method.detector import load_checkpoint

checkpoint = Path('TV3/results/p02_finetune/20261107T184550+0700/training/best.pt')
image_path = Path('TV3/derived/p02_development_v1/images/train/Japan_000087.jpg')
image = cv2.imdecode(np.fromfile(image_path, dtype=np.uint8), cv2.IMREAD_COLOR)
if image is None:
    raise ValueError(f'Cannot decode image: {image_path}')
detector = load_checkpoint(checkpoint)
print({'image_id': image_path.stem, **detector.predict(image)})
PY
```

Ví dụ dùng checkpoint P khóa có trong Git; dataset nhận riêng. Đối chiếu hash ở mục9 trước khi load. Caller gắn `image_id`, không đưa XML/GT hoặc ảnh đã CLAHE vào detector. Số box trả về chỉ kiểm API; ở score floor thấp, ảnh âm vẫn có dự đoán.

Xuất P03 trên các ID Development tường minh, không sweep hoặc chấm điểm:

```bash
TV3/.venv/bin/python -B TV3/scripts/proposed_method/export_p03.py \
  --data TV3/derived/p02_development_v1 \
  --output TV3/results/p03/my_new_trained_preview \
  --image-ids Japan_000070 Japan_000087 Japan_000345 \
  --checkpoint TV3/results/p02_finetune/20261107T184550+0700/training/best.pt
```

Để chỉ xem raw/L/CLAHE không cần checkpoint, dùng output mới, bỏ `--checkpoint`, thêm `--config TV3/configs/p03_default.json`; metadata ghi `BLOCKED_NO_CHECKPOINT` cho model. Checkpoint technical cần thêm `--allow-technical`. Khi cùng truyền config/checkpoint, chỉ được đổi ba cờ toggle; clip/grid/reduction/imgsz phải khớp bundle.

Mỗi ảnh có PNG từng bước, `tensors.npz`, `metadata.json`: raw/L/BGR; khi có checkpoint thêm input tensor/letterbox, P3 trước/sau, P4/P5 và gate thật. Hook chỉ quan sát predict, được gỡ sau chạy; raw không bị CLAHE hai lần. Feature trước/sau dùng chung thang hiển thị cho mỗi ảnh, gate dùng [0,1]; tensor/stat giữ nguyên, CA OFF không xuất gate giả. Metadata lưu ID/partition/config/source/input/output hashes, phiên bản, lệnh, thời gian. Feature/gate không phải ảnh phục hồi hoặc bằng chứng accuracy.

## 8. API, cấu hình và ablation

Module public: `TV3.src.proposed_method.detector`.

| API | Input / hành vi | Output |
|---|---|---|
| `load_checkpoint(path, *, allow_technical=False)` | Bundle P local; rebuild graph và strict load; không tự tải weights | `PDetector` |
| `PDetector.predict(image_bgr)` | `np.ndarray`, H×W×3, raw BGR uint8, kích thước dương | `dict`: `boxes`, `class_ids`, `scores`, ba list cùng độ dài |
| `PDetector.set_ablation(...)` | Keyword bool `enable_c_block`, `enable_clahe`, `enable_ca`; giữ weights | Cập nhật cờ runtime |
| `save_checkpoint(path, model, *, training_metadata=None)` | `PModel`; từ chối ghi đè; mặc định technical | Bundle `tv3-yolov8s-ca-p3-v1` |

`boxes`: XYXY float, 0-based half-open theo pixel **ảnh gốc**; `class_ids`: int 0/1/2=D00/D10/D20; `scores`: float [0,1]. Ba list rỗng hợp lệ. Inference giữ **floor=0.001, NMS class-aware IoU=0.5, max 100 box/ảnh**. Floor AP khác cutoff P/R/F1 **0.30 đã khóa**; không đổi cutoff theo Evaluation.

`PConfig` tại [preprocessing.py](src/proposed_method/preprocessing.py) là dataclass bất biến có validate:

| Trường | Mặc định | Miền / ý nghĩa |
|---|---|---|
| `clip_limit` | 2.0 | Hữu hạn >0; khảo sát 1/2/4 |
| `tile_grid_size` | `(8,8)` | Hai số nguyên dương, số tile trên L |
| `reduction` | 8 | Nguyên >0; bottleneck `max(8,128//r)`; khảo sát 4/8/16 |
| `imgsz` | 640 | Nguyên ≥32, chia hết 32 |
| `enable_c_block` | True | Master switch, OFF bypass cả CLAHE và CA |
| `enable_clahe`, `enable_ca` | True | Công tắc riêng khi master ON |

[`p03_default.json`](configs/p03_default.json) là PConfig đầy đủ. [`p04_variants.json`](configs/p04_variants.json) là registry để P04 mở rộng thành tám PConfig; không truyền registry trực tiếp vào `--p-config`. [`p04_integration_contract.json`](configs/p04_integration_contract.json) giữ các slot candidate lịch sử; không dùng giá trị `null` trong đó để phủ nhận cutoff0.30 trong [P_LOCK](docs/proposed_method/P_LOCK.md), không điền xác nhận giả.

Sau khi load `detector`, tắt riêng CLAHE bằng `detector.set_ablation(enable_clahe=False, enable_ca=True)`; bypass cả khối bằng `detector.set_ablation(enable_c_block=False)`; bật lại bằng cả ba cờ `True`. E3 cần cùng YOLOv8-s/checkpoint/dữ liệu/resize/NMS/cutoff; A YOLOv8-n không thay đối chứng P cùng weights. Tắt sau train ON là ablation inference, có thể lệch phân bố. Thay clip cho khảo sát train/inference nhất quán cần fine-tune tương ứng; thay reduction đổi shape nên cần model/checkpoint riêng. Hồ sơ E3 đã lưu cùng hash/cutoff; không chạy lại E3 trong Issue #11. CLI [E2 Development inference-only](docs/proposed_method/P04_handoff.md#e2-development-inference-only) cho clip1/2/4 × CA ON/OFF bằng weights khóa, output riêng; đây là ablation khi suy luận, không thay khảo sát train/inference nhất quán hoặc production P.

## 9. Checkpoint, artifact và candidate P04

Bản production đã khóa trong [P_LOCK](docs/proposed_method/P_LOCK.md), cutoff **0.30**. Vị trí nhận đã đối chiếu với Git tree: [best.pt tại commit11ea173](https://github.com/KatoPan625/Computer_Vision_41/blob/11ea173/TV3/results/p02_finetune/20261107T184550%2B0700/training/best.pt). Clone repository có quyền đã chứa file; tải qua GitHub cần đăng nhập nếu repository riêng tư. Không có mirror tải ngoài được xác minh. Root `.gitignore` chặn `*.pt`; TV3 chỉ có ngoại lệ đúng `best.pt` này. Ignore không chặn `git add -f`, nên CI chặn đường `.pt` mới; không sửa/xóa weights khóa hoặc lịch sử Git.

Phân biệt pretrained COCO để warm-start, bundle `technical_only` để kiểm smoke và bundle fine-tuned P để inference. Native Ultralytics `.pt` khác định dạng bundle P, không truyền thẳng vào loader TV3; native resume/export chưa kiểm chứng. Metadata bundle phải được đối chiếu với log/hash train.

Run P02: `TV3/results/p02_finetune/20261107T184550+0700/`, output `training/`, log `training.log`. Đủ **20 epoch / 240 optimizer step**, cả 8/8 tensor tham số CA đổi. Best epoch 20 nên EMA FP32 best/last cùng SHA256, mỗi file **44,774,115 bytes**:

```text
972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e
```

```bash
sha256sum \
  TV3/results/p02_finetune/20261107T184550+0700/training/best.pt \
  TV3/results/p02_finetune/20261107T184550+0700/training/last.pt
```

[Báo cáo P02](reports/proposed_method/P02_finetune_20261107.md) và [JSON verification](reports/proposed_method/p02_finetune_verification_20261107.json) ghi strict reload/predict/graph/provenance; preview thật ở `trained_preview/` cùng run. Diagnostic trên 18 validation: AP50=0.2300400253, AP50–95=0.0737698998. Validation dùng chọn epoch, nên chưa là metric chính thức hoặc đánh giá độc lập. Lượt `20261107T183835+0700` dừng do threads sai được giữ riêng cùng `ABORTED.json`, không chọn làm bàn giao.

Candidate P04 cũ: `TV3/results/p04_support/20261108T065500+0700/candidate/`. **Snapshot lịch sử và artifact gốc được giữ nguyên.** `p04_handoff.py verify` còn đối chiếu hash với file đang dùng trong checkout; README/test/launcher thay đổi ở lượt dọn này làm strict verify candidate cũ **báo source mismatch như dự kiến**. PASS ngày 08/11 trong báo cáo P04 thuộc checkout lúc đó, không phải strict PASS trên cây hiện tại. Tính nguyên vẹn của bundle snapshot lưu trữ và sự khớp của checkout hiện tại là hai phép kiểm khác nhau; giữ nguyên hàng rào strict và snapshot cũ.

Lệnh đối chiếu candidate cũ (từ chối khi source hiện tại khác snapshot):

```bash
TV3/.venv/bin/python -B TV3/scripts/proposed_method/p04_handoff.py verify \
  --output TV3/results/p04_support/20261108T065500+0700/candidate
```

Khi cần đóng gói checkout sau thay đổi, xem điều kiện `create/verify` trong [hướng dẫn P04](docs/proposed_method/P04_handoff.md#lệnh-hỗ-trợ-và-cách-tích-hợp), dùng output mới và giữ source train gốc riêng. Hiện `create` còn từ chối vì core source khác lần train; không tạo candidate mới hoặc nới guard để ép PASS. Snapshot lịch sử thiếu `tests/conftest.py`; inventory source hiện tại đã lấy file này, requirements lock, CLAHE/guard và dependency TV2 cần thiết. Công cụ luôn giữ `scientific_freeze=false`, `p04_complete=false`; integrity không thay nghiệm thu. Candidate tham chiếu checkpoint/dataset bằng path/hash; checkpoint khóa đã có trong Git, dataset/log/snapshot khác nhận riêng. Các cờ candidate không thay quyết định khóa leader. Giữ JSON/log/snapshot cũ đúng với source của lần train trước.

## 10. Trạng thái và giới hạn

| Mục | Đã có | Còn chờ |
|---|---|---|
| P01 | Lý thuyết, nguồn và dự đoán gốc giữ nguyên | Huy/nhóm đối chiếu R01/rubric C/E4, nghiệm thu; chưa có commit riêng chứng minh P01 commit trước code |
| P02 | Fine-tune20epoch, checkpoint/cutoff0.30 đã khóa; [source training nguyên byte và metadata](deliverables/p02_training_source_20261107/), strict load/predict | Nghiệm thu B04 và xác nhận người kiểm tra; không nhận checkout hiện tại là source training gốc |
| P03 | Ảnh từng bước/tensor/gate/config, toggle; [mẫu chia sẻ](deliverables/p05/assets/P03_metadata_20261108.json) và [index/hash bàn giao](deliverables/TV3_to_TV2_20261108_verification.json) | Tiến/Đạt tiếp nhận/nghiệm thu; hình trung gian không chứng minh cải thiện detection |
| P04 | **Production P đã khóa** (13/11/2026, [Issue #9](https://github.com/KatoPan625/Computer_Vision_41/issues/9), cutoff `0.30`); khảo sát độ nhạy E2 3 giá trị cho CLAHE (`TV4`, PR #27) và CA `r=4/8/16` (`TV3/deliverables/e2_parameter_survey/`, lưu ý khác điều kiện CLAHE lúc train giữa `r=8` và `r=4/16`); E4 đã chạy thật và merge (`TV5/reports/e4_failure_stress/R03_e4_report.md`, `α* = 0.25` cùng tuyến A); `p04_handoff.py verify-locked` (PASS) | Đã hoàn tất và merge (PR #28, PR #23); hỗ trợ Đạt khi ghép báo cáo chung |
| P05 | Đã xuất mới và đồng bộ Word [TV3_P05_method.docx](deliverables/p05/TV3_P05_method.docx), Slide 8 trang [TV3_P05_slides.pptx](deliverables/p05/TV3_P05_slides.pptx) (bằng `build_p05_slides.py` dùng `python-pptx` chuẩn), đủ E1/E2/E3 và Q&A tại [gói P05](deliverables/p05/README.md) | Đạt tiếp nhận ghép báo cáo chung `D05`/`D06` và review/nghiệm thu qua GitHub Issues/PR |
| Q03, E1–E4 | E1 protocol và E3 manifest ghi cùng P khóa; có đầu vào E2/E4 | Chủ nhiệm xác nhận kết luận/nghiệm thu từng phần; Issue #11 không chạy lại Evaluation |

[Snapshot Sheet ngày 08/11](reports/proposed_method/p04_sheet_snapshot_20261108.json) ghi P03 `Đang làm`, M03/M04/R02/P04 `Chưa bắt đầu`, B04 `Đang vướng`, các ô duyệt FALSE. Đây là mốc quan sát đã lưu, không phải đọc Sheet mới trong lượt dọn; source/test không thay nghiệm thu nhóm.

[E1 authorized protocol](../TV2/deliverables/E1_authorized_20261109/authorized_protocol.json) ghi P cutoff0.30, checkpoint cùng hash, pycocotools2.0.11 không fallback; [E3 manifest](../TV1/results/e3/evaluation/e3_run_manifest.json) ghi cùng hash/threshold. Metric chọn epoch lịch sử dùng `TV2/src/detector_metrics.py`; không tự thay evaluator của run hoặc dùng metric Evaluation chọn lại P. Hồ sơ tích hợp không tự chứng minh toàn bộ nghiệm thu B04/M04/P04.

Dữ liệu nhỏ, một seed/ngân sách, validation dùng chọn epoch; ba tầng khác cả lớp/số box/tỷ lệ ảnh âm. Chưa kiểm tái lập training/E2 trên máy nhận sạch, GPU hoặc native optimizer resume; Windows CI ở mục5 chỉ kiểm cài dependency/unit. Chưa dùng nội dung Evaluation để chọn lại P. E4 còn thiếu C định lượng, phép tạo mức và quy tắc gãy được nhóm duyệt; không dùng bbox làm mask nứt hoặc tự đặt alpha gãy sau kết quả.

P01 toàn file giữ SHA256 `29a9ba3aa80a88a88c00c0a90c84c02133024edb53ede6d86931d077fa2fd6fc`; nội dung giữa hai marker đăng ký trước giữ `3bb333040e5cee4e9316f424fe8b31d59af90f52ff4a31b7a3fa48f56af29b1a`. Git chứng minh P01 tồn tại trước run fine-tune07/11; timestamp/hash local không chứng minh trước code. Kế hoạch, báo cáo, kết quả và checkpoint lịch sử được giữ để đối chiếu.

### Đối chiếu tiêu chí P01 và phối hợp H3/E4 — 14/11/2026

Đây là trạng thái kiểm tra hiện tại, không phải đăng ký dự đoán mới. Không sửa P01/H1–H4 hoặc hash training để tạo bằng chứng hồi tố. Full-file guard vẫn kiểm P01 gốc khi đóng gói candidate.

| Tiêu chí | Kết quả kỹ thuật | Bằng chứng / phần cần người phụ trách xác nhận |
|---|---|---|
| C/F/P, công thức CLAHE/CA, liên hệ môn học, ranh giới kế thừa/đóng góp | ĐẠT | P01 mục1–5 khớp code; không nhận tự cài NumPy là tự chứng minh tính mới hay P thắng C |
| Bảo toàn lý thuyết và H1–H4 | ĐẠT | Toàn file/đoạn prereg giữ các SHA ở trên, bằng byte commit P01 đầu tiên |
| Chứng cứ dự đoán lưu trước triển khai | CHƯA ĐẠT về bằng chứng | Commit `7efd664aa3f1738a4837454d851caa1ffd3af7bd`, 05/11/2026 13:49:15 UTC+07:00, thêm cả P01 và source P02. Chứng minh trước training07/11, chưa chứng minh trước code; cần bằng chứng độc lập hoặc kết luận chính thức về giới hạn này |
| H3/rubric và E4 đã được chủ nhiệm chốt | CHƯA ĐẠT | P01 không dự đoán alpha số. Khoảng `[0.125,0.25]`/giả định ΔL₀ của TV5 không phải dự đoán P01 đã xác nhận |
| Nghiệm thu P01/YC06 | CHƯA ĐẠT chính thức | Sheet P01 và YC06 chưa duyệt; việc mô tả cơ chế đúng không thay đánh giá học thuật/nghiệm thu |

H3 gốc dùng `M(α) < 0.5 M(1)` tại **hai mức liền kề** trên lưới α giảm dần, với `M(1)>0`; nếu không có giao cắt hoặc `M(1)=0/N/A`, báo đúng chưa quan sát/không kiểm được. Huy/Tiến/Đạt cần xác nhận phép tạo stress, lưới, lát cắt đo ΔL₀, ánh xạ tầng, 18 Development/16 GT và tiêu chí trước khi chạy E4. Không coi bbox là crack mask, không suy gate phải về0.5 hoặc AP chắc chắn gãy tại alpha cụ thể. [Issue #13](https://github.com/KatoPan625/Computer_Vision_41/issues/13) còn yêu cầu hoàn thiện các phần này.

P02/P03 đạt các điều khoản kỹ thuật trong phạm vi đã kiểm; cột Duyệt của cả P01–P05 vẫn do người kiểm tra xác nhận. [Sheet](https://docs.google.com/spreadsheets/d/1U3eKPJvzB_JJO3hENR_-Q1INyRrexBu0mec9x0Op7AE/edit) hiện ghi P01/P02/P03 hoàn thành, P04 đang làm, P05 chưa bắt đầu, tất cả chưa duyệt. README không thay Sheet và không tự nghiệm thu thay nhóm.

## 11. Phụ lục sửa guard và tự triển khai CLAHE — 08/11/2026

Phụ lục này cập nhật trạng thái vận hành của các mục trên sau review; giữ nguyên
P01, checkpoint, log, kết quả và snapshot lịch sử. Không fine-tune hoặc chạy
E1–E4 trong lượt sửa này. Theo giới hạn hiện hành của Khôi, **không truy cập
Evaluation thật, kể cả metadata**. Các lệnh hiện hành ở mục4–5 dùng audit đã nhận và nhóm test được phép; không chạy full audit hoặc các ca audit/optimizer đã loại trong phạm vi giới hạn này.

### Source và thuật toán hiện tại

[`clahe.py`](src/proposed_method/clahe.py), định danh `tv3-numpy-clahe-v1`, tự tính
histogram 256 bin mỗi tile, cap `max(1,floor(clipLimit*tile_area/256))`, phân phối
đều phần vượt cap và rải phần dư, CDF/LUT, rồi nội suy song tuyến tính giữa các
tâm tile. Biên dùng phản xạ không lặp pixel biên, crop về H/W gốc sau nội suy;
LUT và output làm tròn nearest-even, bão hòa uint8. Quy tắc padding giữ hành vi
pipeline cũ, gồm trường hợp chỉ một chiều chia hết grid. `(8,8)` là số ô X/Y.

[`preprocessing.py`](src/proposed_method/preprocessing.py) vẫn chuyển BGR→LAB,
thay riêng L và giữ A/B trước khi chuyển về BGR. NumPy thực hiện CLAHE;
OpenCV chỉ chuyển màu/resize/đọc ghi ảnh trong luồng này. Các script chuẩn bị
dữ liệu và optimizer smoke cũng dùng hàm preprocessing chung. `cv2.createCLAHE`
chỉ còn làm oracle trong test. OFF giữ nguyên byte raw; API An, CLAHE trước
resize đúng một lần, graph YOLOv8-s/CA22/P3 và các nhánh P4/P5 không đổi.

CLAHE và Coordinate Attention đều là kỹ thuật kế thừa. TV3 tự viết các bước
CLAHE, tích hợp nhất quán train/inference và đặt CA tại P3; không nhận CLAHE
là phát minh mới. PDF trang 7 loại phần đóng gói tự giải quyết C khỏi đóng góp
được tính điểm. Dùng phép toán NumPy và chuyển màu không đồng nghĩa tự động
đạt YC06: phần đóng góp, lập luận, nguồn và thực nghiệm còn cần nhóm/giảng viên
xác nhận.

[`dataset_guard.py`](src/proposed_method/dataset_guard.py) preflight toàn bộ
candidate trước đọc byte ảnh, thay cho discovery upstream có speed probe đọc
ảnh sớm. Guard chặn namespace nguồn/Evaluation trước resolve/stat, symlink ở
từng component, hardlink và đường ngoài phạm vi. Ảnh production phải thuộc
derived Development, đúng manifest raw, split chung 45/18, ID/partition và hash
nguồn. Label/cache cũng qua preflight; cache không được thay danh sách ảnh đã
kiểm. `load_image` kiểm lại trước đọc hoặc trả buffer. Không nhận cache ảnh
disk/RAM và không dùng `.npy` cũ.

Fixture tổng hợp phải khai báo `synthetic_fixture_root` dưới một thư mục riêng
trong `TV3/.cache`, đúng layout `images/{train,val}`. Tên `pytest_*` không tự cấp
quyền. QA trong converter truyền context tường minh khi manifest chưa ready;
training bình thường vẫn từ chối manifest đó. Đây là guard alias tĩnh, không
là sandbox cho pickle không đáng tin hoặc cơ chế chống thay file đồng thời
giữa lần kiểm tra và mở file.

### Kiểm chứng và ảnh hưởng tới checkpoint

Trên đủ 63 derived raw Development, mỗi clip 1/2/4: **max absolute difference=0,
mean absolute difference=0, different fraction=0** cho cả L và từng kênh BGR.
Test còn bao phủ ảnh tối/sáng/phẳng/gradient/nhiễu, 600/1024, ảnh nhỏ/không chia
hết grid, grid bất đối xứng, clip lẻ, dtype/range/tính xác định và thứ tự kênh.
Oracle là phép so sánh kỹ thuật, không phải khảo sát E2 hoặc đánh giá detection.

Checkpoint `972fb4ac…0a3f0e` vẫn là kết quả fine-tune **với OpenCV CLAHE ngày
07/11**, không phải checkpoint vừa train bằng NumPy. Đối chiếu archive với
hash source trong training config xác nhận điều đó. Strict reload và predict
trên `Japan_000070`, `Japan_000087`, `Japan_000345` cho boxes/class/confidence
và input/P3/P4/P5/gate khớp từng phần tử giữa hai preprocessing; số box tương
ứng 49/22/23 ở floor .001. Không suy số box thành TP hoặc metric chất lượng.
Bốn tổ hợp CLAHE/CA giữ weights/BN, CA OFF là identity và không tác động nhánh
P4/P5 khi chỉ đổi CA. Chưa có bằng chứng sai khác đầu vào buộc fine-tune lại
trong miền đã kiểm; chưa bảo đảm bit-exact cho mọi ảnh/máy/phiên bản thư viện.

Bằng chứng máy hiện tại nằm trong `TV3/.cache/controlled_fix_4xxighhm/`: unit
và JUnit XML kiểm chứng cuối `verified.xml`, so sánh có timing ở `clahe_verified/comparison.json`,
P03 mới ở `clahe_verified/p03_preview/`. Đây là scratch không push; chia sẻ riêng
nếu cần đối chiếu. Timing đo pipeline BGR→LAB/CLAHE→BGR, không I/O, 4 threads,
warm-up và median ba lượt; NumPy chậm hơn OpenCV, cần xét chi phí CPU khi tích
hợp. Timing không phải benchmark chính thức và không có assertion tốc độ.

Lượt so sánh lưu lại: median ms/ảnh OpenCV/NumPy lần lượt
`2.65/26.59` (clip1), `3.32/27.31` (clip2), `2.69/26.57` (clip4). Môi trường và
các mẫu timing thô được ghi cùng kết quả; đo lại có thể dao động theo tải CPU.

Lệnh tái lập được phép (từ repo root, sau thiết lập môi trường ở mục 3):

```bash
TV3/.venv/bin/python -B -m pytest TV3/tests -m unit \
  -q -p no:cacheprovider --strict-markers

TV3/.venv/bin/python -B -m pytest TV3/tests \
  -m 'integration and not smoke' \
  -k 'not real_development_manifest_matches_the_frozen_population' \
  -q -p no:cacheprovider --strict-markers
```

Nhóm bị loại tường minh gồm audit thật có kiểm metadata Evaluation và ba ca
optimizer/fine-tune smoke. Không ghi các ca này là PASS/SKIP hoặc tự chạy lại
training. Muốn giữ so sánh/preview sau test, đặt `P_CLAHE_EVIDENCE_DIR` thành
**đường dẫn mới** dưới `TV3/.cache` khi chạy integration; mặc định fixture được
dọn. Không chọn tham số/cutoff từ lượt so sánh này.

Mốc lịch sử sau lượt sửa CLAHE/guard đầu tiên: **177 PASS = 172 unit + 5 integration**, 0 FAIL,
0 SKIP; **4 deselected/BLOCKED theo phạm vi** nêu trên. Trong đó có 36 ca
guard và hai regression metadata converter. Reviewer riêng đã tái hiện lỗi
cache mất/lặp ảnh và alias metadata bằng fixture, rồi xác nhận các bản sửa;
không dùng kết luận PASS trước cleanup để thay kiểm chứng mới. Kết quả nghiệm thu kỹ thuật mới hơn là221 PASS ở mục5/12 và biên bản, gồm các regression bổ sung sau mốc này.

### P01, P03, P04 và bàn giao

Git hiện có commit `7efd664` ngày 05/11/2026 13:49:15 +07:00 đưa P01 và source
P02 vào cùng commit. Nó chứng minh có trước run fine-tune 07/11, **không chứng
minh P01 được lưu trước khi viết code**: tiêu chí thời điểm này là NOT VERIFIED.
Không đổi dự đoán, timestamp hoặc hash để bổ sung chứng cứ giả. P01/YC06 chưa
đủ điều kiện tự nghiệm thu.

P03 mới ghi `preprocessing_implementation` trong metadata. Preview cũ vẫn là
minh chứng OpenCV/source cũ; kiểm chứng pixel tương đương không biến archive
đó thành snapshot source mới. Hai file CLAHE/guard, `tests/conftest.py`, lock
và chuỗi dependency TV2 cần thiết đã được inventory P04 bao phủ.

**Nguồn quyết định khóa:** [Issue #9 của leader](https://github.com/KatoPan625/Computer_Vision_41/issues/9),
công bố 13/11/2026 12:39:07 UTC+07:00; [P_LOCK](docs/proposed_method/P_LOCK.md) giữ cutoff0.30
và phân biệt ngày công bố với ngày khóa có hiệu lực chưa xác minh. Trạng thái chờ khóa của lượt08/11
đã được thay thế; nhiệm vụ TV3 triển khai theo Issue #11. Nghiệm thu toàn P04/M04/B04 và E4 cần xác nhận riêng. Snapshot lịch sử không sửa; kiểm nguyên
vẹn archive và đối chiếu checkout là hai phép kiểm khác nhau. Strict verify
snapshot cũ tiếp tục báo source mismatch; `create_candidate` cũng từ chối vì
core preprocessing/training đã đổi. Không nới guard hoặc tạo candidate mới
trong lượt này. Việc dùng bằng chứng tương đương để bàn giao phiên bản mới cần
quyết định provenance/nghiệm thu tường minh của nhóm; không sửa hash cũ.

An nhận cùng `load_checkpoint/predict` và bundle cũ kèm ghi chú tương thích,
phiên bản môi trường và chi phí CPU mới; Tiến đối chiếu evaluator/cutoff khóa
và báo cáo M04; Đạt/Huy xác nhận phần rubric C, R01 và protocol E3/E4 còn thiếu. Source,
test và README có thể đưa vào nhánh TV3 sau review diff; dataset, `.cache`,
log/train/preview/snapshot lớn vẫn bàn giao riêng. Checkpoint `best.pt` đã theo
dõi giữ nguyên; không thêm weights mới vào Git.

## 12. Tự nghiệm thu kỹ thuật và bàn giao — 08/11/2026

[Biên bản mới](reports/proposed_method/technical_acceptance_20261108.md) ghi
review độc lập, các lỗi đã sửa, **216 unit + 5 integration PASS**, bốn ca không
chạy theo phạm vi, trạng thái riêng P01–P04/YC06 và đầu việc nhận bàn giao.
Đây là kết quả lượt kiểm chứng mới; số177 ở phụ lục trước là mốc lịch sử.
Không nghiệm thu cuối P04 hoặc YC06 chỉ từ số test.

Shared path guard của P03/P04/trainer nay kiểm lexical/component trước metadata;
label cache còn phải khớp class/box/geometry với file YOLO nguồn. Verification
chấp nhận chuyển root repo nếu layout/ID/split và toàn bộ checksum nguồn,
audit, split, derived vẫn khớp; không sửa hoặc mở root cũ trong metadata.
Phép kiểm này không chứng minh cài sạch trên máy khác.

Khi nhận một bản copy đầy đủ artifact, kiểm chỉ Development, không chạy audit
toàn bộ có kiểm Evaluation:

```bash
TV3/.venv/bin/python -B - <<'PY'
from pathlib import Path
from TV3.scripts.proposed_method.finetune_p import verify_data
manifest, samples = verify_data(Path('TV3/derived/p02_development_v1'))
print({'images': len(samples), 'split': manifest['split_ids']})
PY
```

Nếu cần train sau khi chuyển máy, `data.yaml` lịch sử còn root cũ sẽ bị từ
chối trước dựng model. Export **derived mới** trên Development bằng converter
ở mục4 và audit đã nhận (không chạy lại full audit trong phạm vi cấm Evaluation);
truyền output/data mới cho launcher. Không sửa YAML/hash của artifact cũ.
Checkpoint cũ vẫn dùng cho inference đã kiểm; không train lại chỉ để làm P04
source mismatch biến mất. Đóng gói source mới/nghiệm thu candidate còn chờ M04/B04/protocol và
quyết định provenance rõ ràng của nhóm; production P đã khóa theo Issue #9 và [P_LOCK](docs/proposed_method/P_LOCK.md).

## 13. Bàn giao Git và bằng chứng lịch sử giữ từ nhánh TV3

Đưa source/test/config/docs, README, `.gitignore`, requirements/lock và biên bản kỹ thuật cần thiết vào gói source. Dataset, `derived/`, weights mới, kết quả chạy, `.venv/`, `.cache/`, log, ZIP và credentials nhận/chia sẻ riêng. Giữ ngoại lệ checkpoint `best.pt` đã theo dõi; không force-add weights mới hoặc toàn bộ `results/`. `.agents/` và `skills-lock.json` ở root không thuộc gói TV3.

Các file log/snapshot giai đoạn đầu ngày 04/11–09/11 vẫn được giữ nguyên trong Git để bảo toàn lịch sử truy vết đầy đủ của dự án.

Các số sau được giữ từ README tại commit `7efd664` làm lịch sử, không thay kết quả221 PASS của source mới và không phải lệnh cần chạy lại:

| Mốc lịch sử | Bằng chứng đã ghi | Giới hạn |
|---|---|---|
| Pre-push05/11/2026 | Source copy:70 PASS/2 deselected; TV3+TV2:143 PASS và84 subtest PASS; log tại `results/prepush_review/20261105T124016+0700/review.json` | Source/thời điểm cũ; không coi là kiểm chứng cài sạch hoặc kết quả hiện hành |
| Optimizer smoke05/11/2026 | Loss26.58458709716797; CA gradient8/8 tensor, cập nhật7/8; `conv1.bias` chưa đổi do float32; save/reload/predict khớp | Weights ngẫu nhiên, một SGD step; không là checkpoint fine-tuned hoặc metric accuracy |

Checkpoint smoke lịch sử SHA256 `6d69e1edb8e26a4e413abd93b5dfe736d94889c7ccade5db98e7ecd8de96226c`, tại `results/p02_optimizer_smoke/20261105T122718+0700/`; chỉ load khi opt-in technical. Mặc định inference bàn giao dùng checkpoint fine-tuned ở mục7/9. Converter đã có regression Python `-O` để bảo đảm checksum guard không bị vô hiệu khi tắt assert.

Nếu cần regression TV2, trước hết xin đúng phạm vi từ người phụ trách và kiểm tra fixture có ghi cạnh source hay không. Dùng bản sao source/test đã soát khi cần bảo vệ code An; không sao chép toàn bộ dataset/Evaluation/weights/output hoặc tự chạy nhóm test bị cấm. Không thay source của thành viên khác chỉ để chạy regression.

Trước khi chọn file bàn giao, kiểm tra chỉ đọc:

```bash
git status --short
git diff -- TV3/README.md
git diff --cached --name-only
git ls-files TV3
git ls-files --others --exclude-standard TV3
git check-ignore TV3/.venv/bin/python TV3/derived/p02_development_v1/data.yaml
```

README không tự xác nhận index trống, mọi file đã tracked hoặc nhánh đã sẵn sàng push; trạng thái Git phải đọc tại thời điểm bàn giao. Stage/commit/push là bước riêng theo chỉ dẫn của Khôi.
Pre-push review đã phát hiện converter dùng `assert` cho hàng rào checksum/geometry; đã thay bằng lỗi tường minh và thêm một test chạy Python `-O`, chứng minh nguồn thay sau QA vẫn bị từ chối. Không đổi thuật toán, kiến trúc, dữ liệu gốc, baseline, runner hoặc metric.
