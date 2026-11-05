# TV3 — Phương pháp P phát hiện vết nứt tương phản thấp

Khôi phụ trách **YOLOv8-s + CLAHE + Coordinate Attention (CA)**, phát hiện bounding box ba lớp D00/D10/D20 trên mặt đường nhựa. Bản bàn giao hiện tại gồm P01 để review và **P02 kỹ thuật với weights ngẫu nhiên**; chưa có checkpoint P fine-tuned, chưa chứng minh hiệu quả detection và chưa nghiệm thu P02/P03.

```text
Raw BGR uint8 → LAB → CLAHE trên L → BGR → resize/letterbox → RGB/CHW/float01
                                                               ↓
                                                        YOLOv8-s neck
                                            P3 → CA ─┐
                                            P4 ──────┼→ Detect → NMS → box trên ảnh gốc
                                            P5 ──────┘
```

CA chỉ nối node15/P3 đến Detect: CA22, Detect23 nhận `[22,18,21]`. Giữ đường PAN node15→16 và P4/P5. CLAHE áp dụng **một lần trước resize**, cùng hàm cho training/inference. Đây là phương án chọn để thử nghiệm, chưa phải phương án tối ưu đã được chứng minh.

Các lệnh dưới đây chạy từ **repository root**, giữ nguyên cả `TV2/` và `TV3/`. TV3 dùng namespace package Python, không cần cài package hoặc thêm `__init__.py` để import từ root.

## 1. Cấu trúc và tài liệu

```text
TV3/
├── README.md, .gitignore
├── requirements.txt, requirements-lock-linux-cpu.txt
├── Codex_Dac_ta_Khoi_CV41.md, debai.md
├── docs/proposed_method/P01_theory.md
├── src/proposed_method/{preprocessing,attention,detector,training}.py
├── scripts/proposed_method/{audit_dataset,prepare_p_data,smoke_optimizer}.py
├── tests/proposed_method/{test_dataset_audit,test_prepare_p_data,test_p_pipeline}.py
├── reports/proposed_method/                 # audit lịch sử, không phải trạng thái mới nhất
├── Du_lieu_thu_nghiem/                      # dữ liệu nhận riêng, Git ignore
├── derived/                                # YOLO raw dẫn xuất, Git ignore
└── results/, .cache/, .venv/                # output/runtime cục bộ, Git ignore
```

Đọc [P01: cơ chế, nguồn, tham số và dự đoán](docs/proposed_method/P01_theory.md), [đặc tả phân công](Codex_Dac_ta_Khoi_CV41.md), [đề bài dạng văn bản](debai.md), [audit dữ liệu](reports/proposed_method/dataset_audit.md) và [mapping interface](reports/proposed_method/repository_audit.md#giao-dien). Hợp đồng nhận P của An: [p_handoff_contract.md](../TV2/docs/p_handoff_contract.md), [detector_protocol.md](../TV2/docs/detector_protocol.md).

<a id="moi-truong"></a>

## 2. Cài môi trường

Kiểm tra trên **Linux x86_64, Python 3.13.18, CPU**: torch 2.15.0+cpu, torchvision 0.29.2+cpu, Ultralytics 8.4.201, OpenCV 5.0.0.93, NumPy 2.5.3, pytest 9.2.0. Graph/loss/trainer phụ thuộc phiên bản Ultralytics này; không tự nâng phiên bản rồi coi kết quả tương đương.

Máy nhận cần có Python 3.13. Khi chưa có môi trường tại đường đích:

```bash
python3.13 -m venv TV3/.venv
TV3/.venv/bin/python -m pip install --cache-dir TV3/.cache/pip -r TV3/requirements.txt
```

`requirements.txt` tái sử dụng requirements của TV2 theo đường dẫn tương đối và chọn CPU wheels. Để khôi phục đầy đủ phiên bản đã lưu trên Linux/Python 3.13, dùng **thay cho lệnh cài requirements ở trên**:

```bash
TV3/.venv/bin/python -m pip install --cache-dir TV3/.cache/pip -r TV3/requirements-lock-linux-cpu.txt
```

Đặt môi trường cho các đoạn Python/API/test để cache ở trong TV3 và không tự tải weights:

```bash
export YOLO_CONFIG_DIR="$PWD/TV3/.cache/ultralytics"
export MPLCONFIGDIR="$PWD/TV3/.cache/matplotlib"
export YOLO_OFFLINE=True
export YOLO_AUTOINSTALL=False
TV3/.venv/bin/python -m pip check
```

`pip check` và import trên môi trường hiện có đã đạt. **Chưa kiểm chứng lại cài dependencies từ đầu trên môi trường sạch**, Windows hoặc GPU; không nhận test bằng interpreter hiện có là kiểm chứng cài sạch. Không sao chép `.venv` giữa các máy; môi trường cục bộ hiện tại còn phụ thuộc runtime Python trong `.cache/python/`.

<a id="p02-data"></a>

## 3. Chuẩn bị Development và YOLO dẫn xuất

Nhận đúng bộ dữ liệu gốc từ Đạt/nhóm, giải nén giữ nguyên cấu trúc vào `TV3/Du_lieu_thu_nghiem/`. Công cụ audit cần các tầng ảnh/XML gốc và nhánh `Chia_tap_du_lieu/{Development,Evaluation}`. Với Evaluation, audit chỉ kiểm đường dẫn/ID/stat, **không mở nội dung ảnh/XML**; converter và training chỉ dùng Development. Không dùng ảnh CLAHE hoặc overlay trong ZIP làm raw.

Split nguồn duy nhất: [`TV2/reports/tv2_development/split.json`](../TV2/reports/tv2_development/split.json), SHA256 `751c98bc9a442635c9257f818a13a8908157f687fbbc9f450bd5759e1d881fb8`. Giữ đúng **45 train / 18 validation**, mỗi tầng 15/6. Không chạy script chia tập lại.

**Trên máy mới hoặc sau khi đổi đường dẫn dataset, tạo audit mới trước.** Audit/manifest/data.yaml cũ ghi đường dẫn tuyệt đối để truy vết máy chạy; không copy chúng sang máy khác rồi sửa hash cho qua kiểm tra. Chúng không phải file cấu hình bắt buộc phải dùng lại.

```bash
TV3/.venv/bin/python -B TV3/scripts/proposed_method/audit_dataset.py \
  --data-root TV3/Du_lieu_thu_nghiem \
  --output TV3/results/dataset_audit/local.json

TV3/.venv/bin/python -B TV3/scripts/proposed_method/prepare_p_data.py \
  --data-root TV3/Du_lieu_thu_nghiem \
  --split-file TV2/reports/tv2_development/split.json \
  --audit-manifest TV3/results/dataset_audit/local.json \
  --output TV3/derived/p02_development_v1 --imgsz 640
```

Cả hai công cụ từ chối ghi đè output cũ. Nếu đã có dữ liệu được kiểm chứng ở `p02_development_v1`, dùng lại; muốn tạo lượt mới phải đổi output và truyền đúng `--data` khi smoke. Integration test hiện dùng cố định `p02_development_v1`.

Converter tái sử dụng loader/đổi box của TV2, copy ảnh raw byte-identical, chỉ xuất target **0=D00, 1=D10, 2=D20**, giữ ảnh âm với nhãn rỗng. Không CLAHE khi export; CLAHE thực hiện ở `PDataset.load_image`/`PDetector.predict`.

| Tập | Ảnh | Zero-target | D00 box | D10 box | D20 box |
|---|---:|---:|---:|---:|---:|
| Train | 45 | 11 | 17 | 14 | 29 |
| Validation | 18 | 8 | 6 | 5 | 5 |
| Tổng | 63 | 19 | 23 | 19 | 34 |

Output: `images/{train,val}/`, `labels/{train,val}/`, `data.yaml`, `manifest.json`. `data.yaml` khai báo `p_input_stage: raw`; manifest ghi ID, nhãn, hash, nguồn split, config và kiểm hình học. Chỉ chấp nhận manifest `ready_data_only` và `source_inputs_unchanged=true` để smoke.

Kiểm tra thật: 0 XML thiếu/hỏng và 0 box target sai; một cảnh báo D50 ngoài phạm vi ở `Japan_000076` với xmin=0. Giữ nguyên nguồn. Quy ước kế thừa loader là **VOC 1-based inclusive → XYXY 0-based half-open → YOLO XYWH normalized**, còn cần Đạt/Tiến xác nhận convention nguồn. Đã kiểm resize/train-affine/validation-LetterBox và horizontal flip xác định; chưa kiểm toàn bộ augmentation ngẫu nhiên của một cấu hình train cuối.

## 4. Chạy test

Không cần dữ liệu thật cho các unit test độc lập sau:

```bash
TV3/.venv/bin/python -B -m pytest -q -p no:cacheprovider TV3/tests \
  -k 'not real_development_manifest_matches_the_frozen_population and not optimizer_smoke_updates_ca_and_reloads_real_development'
```

Sau bước chuẩn bị dữ liệu, chạy đầy đủ TV3:

```bash
TV3/.venv/bin/python -B -m pytest -q -p no:cacheprovider TV3/tests
```

Hai test dữ liệu thật cần dataset gốc và derived đã tạo; thiếu chúng sẽ báo lỗi, không giả pass/skip. Fixture toy chỉ thử nhánh lỗi, chuyển nhãn và hình học; không dùng để báo accuracy. Test import source thật, chạy graph/loss/backward/optimizer thật; hook và wrapper chỉ quan sát đường xử lý.

Pre-push ngày 05/11/2026: unit test trên source copy sang đường repo khác đạt **70 passed, 2 deselected**; full suite TV3 + regression TV2 đạt **143 passed, 84 subtests passed, 0 failed, 0 skipped** trong 9.68s (72 test TV3 + 71 test TV2). Deselect là hai test cần dữ liệu thật khi kiểm source ở repo copy không mang dataset; full suite không deselect/skip. `pip check`, ba CLI `--help`, audit thật và export/QA lại 63 ảnh đều exit 0. Log/lệnh/hash nằm cục bộ tại `results/prepush_review/20261105T124016+0700/review.json`; không phải artifact tự có sau clone GitHub.

Test TV2 có fixture ghi cạnh file test. Khi cần regression, chạy bản sao để giữ nguyên phần An:

```bash
TV3/.venv/bin/python -B - <<'PY'
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

root = Path.cwd()
(root / 'TV3/.cache').mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory(prefix='regression_', dir=root / 'TV3/.cache') as temp:
    copied = Path(temp) / 'TV2'
    shutil.copytree(root / 'TV2', copied)
    for original in (root / 'TV2').rglob('*'):
        if original.is_file():
            assert hashlib.sha256(original.read_bytes()).digest() == hashlib.sha256(
                (copied / original.relative_to(root / 'TV2')).read_bytes()).digest()
    env = dict(os.environ, PYTHONPATH=str(copied))
    result = subprocess.run([sys.executable, '-B', '-m', 'pytest', '-q', '-p', 'no:cacheprovider',
                             '--basetemp', str(Path(temp) / 'pytest'),
                             str(copied / 'tests'), str(root / 'TV3/tests')], env=env)
    raise SystemExit(result.returncode)
PY
```

<a id="p02--source-và-kiểm-tra-kỹ-thuật"></a>
<a id="p02-optimizer-smoke"></a>

## 5. Optimizer smoke bằng weights ngẫu nhiên

Cần derived Development ở bước 3; output phải là thư mục mới:

```bash
TV3/.venv/bin/python -B TV3/scripts/proposed_method/smoke_optimizer.py \
  --data TV3/derived/p02_development_v1 \
  --output TV3/results/p02_optimizer_smoke/my_new_run --imgsz 640 --seed 42
```

Script dùng `PTrainer.get_model/build_dataset/preprocess_batch/build_optimizer/optimizer_step`, chạy **forward → detection loss → backward → một SGD step** trên `Japan_000006`, `Japan_000009` trong inner-train. CPU 4 threads, batch 2, SGD lr=0.001/momentum=0.9/decay=0, clip gradient norm=10; tắt augmentation, AMP, multi-scale và EMA. Đây là cấu hình smoke, chưa phải config fine-tuning.

Output gồm `smoke.json` và `p_random_one_step_technical.pt`; JSON lưu loss, gradient/delta từng tensor CA, shape, config, seed, argv, Git HEAD, SHA256 và package versions. CLI in log ra stdout; có thể lưu riêng khi cần bàn giao.

Bằng chứng 640 ngày 05/11/2026: batch `[2,3,640,640]`, 4 box D00/D10/D20=1/1/2; CA `[2,128,80,80]`; loss tổng **26.58458709716797**, hữu hạn; 8/8 tensor tham số CA có gradient khác 0, 7/8 tensor đổi sau step; max delta `conv1.weight`=1.0348856449127197e-5. `conv1.bias` có gradient quá nhỏ để đổi giá trị float32, không nhận mọi tensor đều đổi. Save/reload strict và predict giống nhau; CLAHE một lần/ảnh. Không tính precision, recall, F1 hoặc mAP.

Bằng chứng cục bộ nằm ở `results/p02_optimizer_smoke/20261105T122718+0700/`; checkpoint SHA256 `6d69e1edb8e26a4e413abd93b5dfe736d94889c7ccade5db98e7ecd8de96226c`. `results/` không đi cùng Git; nhóm cần tự chạy lại hoặc nhận artifact riêng. Smoke bypass constructor/vòng epoch bằng trạng thái CPU tối thiểu, **chưa kiểm toàn bộ `trainer.train()`, warmup/scheduler, EMA, AMP, DDP, native checkpoint hoặc resume optimizer**.

## 6. Load checkpoint và inference để An tích hợp

Module: `TV3.src.proposed_method.detector`. Ví dụ dưới đây dùng checkpoint smoke ở bước 5 và ảnh Development thật, không nhận XML/GT:

```bash
TV3/.venv/bin/python -B - <<'PY'
from pathlib import Path
import cv2
import numpy as np
from TV3.src.proposed_method.detector import load_checkpoint

checkpoint = Path('TV3/results/p02_optimizer_smoke/my_new_run/p_random_one_step_technical.pt')
image_path = Path('TV3/derived/p02_development_v1/images/train/Japan_000006.jpg')
image = cv2.imdecode(np.fromfile(image_path, dtype=np.uint8), cv2.IMREAD_COLOR)
model = load_checkpoint(checkpoint, allow_technical=True)
prediction = model.predict(image)
record = {'image_id': image_path.stem, **prediction}
print(record)  # Chỉ kiểm API; box/score từ random weights không dùng đánh giá chất lượng.
PY
```

| API | Input / hành vi | Output |
|---|---|---|
| `load_checkpoint(path, *, allow_technical=False)` | `str`/`Path` bundle P local; không tự tải weights, rebuild graph rồi strict load | `PDetector` |
| `PDetector.predict(image_bgr)` | `np.ndarray`, H×W×3, BGR uint8, raw chưa CLAHE; mọi kích thước dương | `dict` với `boxes`, `class_ids`, `scores` là ba list cùng độ dài |
| `PDetector.set_ablation(...)` | keyword bool: `enable_c_block`, `enable_clahe`, `enable_ca`; không đổi weights | cập nhật cờ runtime |
| `save_checkpoint(path, model, *, training_metadata=None)` | `PModel`; từ chối ghi đè; mặc định technical | bundle `tv3-yolov8s-ca-p3-v1` |

`boxes`: XYXY float, pixel 0-based half-open trên **ảnh gốc**; `class_ids`: int 0/1/2=D00/D10/D20; `scores`: float [0,1]. Score floor=0.001, NMS class-aware IoU=0.5, tối đa 100 box/ảnh. Ba list rỗng hợp lệ. Caller gắn `image_id` như ví dụ; P không lấy ID từ pixel và không nhận nhãn. Preprocessing giữ nguyên input caller.

An có thể kiểm API qua smoke rồi nối `load_checkpoint`/`predict` vào adapter của mình. **Runner TV2 hiện nhận cache P để score, chưa có lệnh inference `--model P` được tích hợp.** Chưa xuất cache/provenance `complete` cho 63 ảnh và chưa chọn confidence P/R/F1 của P; không đưa random predictions vào evaluator để nhận bàn giao hoàn chỉnh.

## 7. Cấu hình, ablation và checkpoint

`PConfig` nằm ở `TV3.src.proposed_method.preprocessing`, là dataclass bất biến có validate:

| Tham số | Mặc định | Miền / ý nghĩa |
|---|---|---|
| `clip_limit` | 2.0 | hữu hạn >0; dự kiến khảo sát 1/2/4 |
| `tile_grid_size` | `(8,8)` | tuple hai số nguyên dương; trên kênh L |
| `reduction` | 8 | nguyên >0; dự kiến 4/8/16, bottleneck `max(8,128//r)` |
| `imgsz` | 640 | nguyên ≥32, chia hết 32 |
| `enable_c_block` | True | master switch CLAHE và CA |
| `enable_clahe`, `enable_ca` | True | tắt/bật riêng từng khối |

Sau khi đã load detector `model` như ví dụ, gọi `model.set_ablation(enable_clahe=False, enable_ca=True)` để tắt CLAHE riêng; `model.set_ablation(enable_c_block=False)` bypass cả hai; bật lại bằng `model.set_ablation(enable_c_block=True, enable_clahe=True, enable_ca=True)`. Giữ cùng YOLOv8-s/checkpoint/dữ liệu/NMS khi E3; không dùng A YOLOv8-n làm ablation sạch của P. Chưa chạy E3 chính thức. Thay reduction đổi shape weights nên phải dựng/train biến thể tương ứng, không đổi r khi reload cùng checkpoint.

| Loại checkpoint | Cách dùng / trạng thái |
|---|---|
| YOLOv8-s pretrained | **Chưa có artifact được chốt nguồn/hash.** `PModel.initialize_from_model(source)` nhận unfused `DetectionModel`; kiểm key/shape đầy đủ, đổi Detect22→23, CA mới; classifier cuối lệch nc được liệt kê bỏ qua. Chỉ đã kiểm bằng model random s/COCO80 và từ chối n; chưa xác minh pretrained thật. |
| Bundle technical | Random/one-step smoke; `load_checkpoint` mặc định từ chối, phải opt-in `allow_technical=True`; không dùng báo accuracy. |
| Bundle fine-tuned | **Chưa có.** Sau train thật phải export đúng `PModel`/EMA bằng `save_checkpoint(..., training_metadata=metadata_thật)` rồi kiểm strict load/predict. Metadata `trained` là khai báo cần đối chiếu log/provenance, không tự chứng minh chất lượng. |
| Native Ultralytics `.pt` | Khác định dạng bundle P; không truyền thẳng vào `load_checkpoint` TV3. Native resume/export chưa được kiểm chứng. |

**Chưa cung cấp lệnh train/fine-tune** vì chưa có CLI/lifecycle đã kiểm chứng và nguồn weights được chốt. `PTrainer` là điểm nối dự kiến, không thay bằng `YOLO(...).train()` mặc định vì có thể làm mất graph CA.

## 8. Trạng thái bàn giao và giới hạn

| Mã | Trạng thái thực tế | Còn thiếu / người phối hợp |
|---|---|---|
| P01 — 08/11 | Có lý thuyết, công thức, nguồn, thiết kế và dự đoán đăng ký trước; gửi review, chưa nghiệm thu | Huy/nhóm xác nhận R01/rubric C/E4; P01 chưa có commit riêng khóa phiên bản |
| P02 — 15/11 | Source, data conversion, technical forward/backward/optimizer/save-reload/predict đã chạy | Weights s có provenance, train/validation lifecycle, config/ngân sách/chọn epoch và checkpoint fine-tuned; An nhận API, Tiến xác nhận chấm |
| P03 — 15/11 | Có tham số ở P01, công tắc và test; đã có preview technical cho hai ảnh Development ở run cũ | Chưa có công cụ export ảnh trung gian tái lập hoàn chỉnh, gate hàng/cột riêng và output P đã train; Đạt nhận E3, Tiến nhận E2 |

Deadline lấy từ đặc tả trong repo, chưa kiểm Sheet trực tuyến. P04/P05/Q03 và E1–E4 chưa được nghiệm thu. Preview feature từ random weights không chứng minh CA chú ý đúng vết nứt; không ghi thành ảnh phục hồi hoặc kết quả cải thiện detection.

P01 được giữ **nguyên toàn file** trong lượt pre-push: SHA256 `29a9ba3aa80a88a88c00c0a90c84c02133024edb53ede6d86931d077fa2fd6fc`. Hash nội dung giữa hai marker đăng ký trước, không gồm marker: `3bb333040e5cee4e9316f424fe8b31d59af90f52ff4a31b7a3fa48f56af29b1a`. Có timestamp/hash local gốc; chưa có commit trước code để chứng minh thứ tự qua Git. Các dòng trạng thái cũ trong P01 là snapshot của lượt review P01; trạng thái sử dụng hiện tại đọc ở README này, không sửa dự đoán sau thực nghiệm.

Pre-push review đã phát hiện converter dùng `assert` cho hàng rào checksum/geometry; đã thay bằng lỗi tường minh và thêm một test chạy Python `-O`, chứng minh nguồn thay sau QA vẫn bị từ chối. Không đổi thuật toán, kiến trúc, dữ liệu gốc, baseline, runner hoặc metric.

## 9. File đưa lên Git và minh chứng

Nên bàn giao `README.md`, `.gitignore`, hai requirements, `src/`, `scripts/`, `tests/`, `docs/proposed_method/P01_theory.md`; kèm đặc tả/đề bài và các báo cáo Markdown khi nhóm cần đối chiếu. Các báo cáo audit là lịch sử, không dùng dòng trạng thái cũ thay kết luận hiện tại.

Không đưa `.venv/`, `.cache/`, `__pycache__/`, dữ liệu gốc/ZIP, `derived/`, `results/`, credentials/`.env`, checkpoint chưa duyệt lên GitHub. Hai JSON lịch sử `reports/proposed_method/environment_setup_evidence.json` và `repository_audit_evidence.json` có đường dẫn riêng của máy chạy; hiện chưa tracked, nên để ngoài lần stage bàn giao hoặc làm bản lược thông tin riêng sau khi review. Không sửa bằng chứng gốc chỉ để đổi hash. Không phát hiện file bàn giao rỗng, bản trùng byte hoặc secret theo các mẫu quét phổ biến; đây không phải bảo đảm phát hiện mọi loại secret.

Minh chứng nhỏ để review đã được tóm tắt ở mục smoke cùng hash checkpoint; nếu cần JSON/log gốc, chia sẻ artifact riêng đã bỏ đường dẫn riêng tư, không force-add cả `results/` hoặc checkpoint. Bản raw cục bộ vẫn giữ để truy vết.

Trước thao tác Git của người bàn giao, kiểm tra bằng các lệnh chỉ đọc:

```bash
git status --short
git diff -- TV3/README.md
git diff --cached --name-only
git ls-files TV3
git ls-files --others --exclude-standard TV3
git check-ignore TV3/.venv/bin/python TV3/derived/p02_development_v1/data.yaml
```

Snapshot pre-push: nhánh `TV3`, remote `origin` là repository chung, chưa có upstream cho nhánh TV3. Chỉ `TV3/README.md` đã tracked; source/P01 và các file mới còn untracked, index trống. Không có commit local mới so với `origin/main` lưu tại máy; chưa fetch để xác minh remote mới nhất. Vì vậy push ngay hiện tại **chưa đưa P01/P02 lên GitHub**; cần chọn đúng file TV3 để stage/commit trong bước riêng sau review. `.agents/` và `skills-lock.json` ngoài TV3 không thuộc gói bàn giao này.
