# Yêu cầu 1 — Kiểm tra repository

Phiên bản 1.2 — snapshot gốc lúc **04/11/2026 16:25:06 UTC+07:00**; xác nhận của Khôi lúc **16:41:06 UTC+07:00**; bổ sung kết quả cài môi trường TV3 cùng ngày. Inventory và các log lỗi ban đầu giữ nguyên để truy vết.
Nhánh: `TV3`. Commit: `4cf332f25711c2426c2b88d4fdca3c7b7b437ed3`.
Run audit: `20261104T162506+0700_requirement1`.

**Kết luận hiện tại:** đã hoàn tất phạm vi **kiểm tra và tài liệu hóa Yêu cầu 1**: kiểm kê repo, đọc baseline/contract/config/test/runner, xác định I/O và chỉ rõ tài sản thiếu. Khôi đã chốt Bounding Box, A/B/C/P và metric. **Môi trường đã cài trong `TV3/.venv`:71test methods +84subtest đạt, không failures/errors/skipped; runner `--help` hoạt động.** Code/config của An giữ nguyên. Vẫn **thiếu weights/cache A/B/C**, chưa xác minh inference hoặc tích hợp P. Yêu cầu 1 không đồng nghĩa đã chạy toàn pipeline. **Phase 0 toàn bộ và P01 chưa hoàn thành**.

Xác nhận trực tiếp của Khôi: **A=YOLOv8-n raw; B=YOLOv8-n+CLAHE; C=Faster R-CNN ResNet-50; P=YOLOv8-s+CLAHE+Coordinate Attention**. Đầu ra Bounding Box; hai thành phần xử lý tương phản thấp trong P là CLAHE và Coordinate Attention. **mAP@0.5 chính; mAP@0.5:0.95 và P/R/F1 phụ.** Các nội dung này thay trạng thái lựa chọn ứng viên trong bản đặc tả; chưa phải bằng chứng cơ chế P có hiệu quả hay P đã được nghiệm thu.

**Cập nhật bố cục 04/11/2026:** gộp bảng interface vào mục9 và hướng dẫn môi trường vào README để giảm hai file tài liệu. Các kết quả, inventory và JSON minh chứng bên dưới giữ mốc lịch sử của lượt audit; inventory không phải danh sách file hiện tại sau gộp. P01 hiện có tại [tài liệu lý thuyết](../../docs/proposed_method/P01_theory.md); xem [audit dữ liệu](dataset_audit.md) cho bước đã thực hiện tiếp theo.

## 1. Việc thực sự đã làm và phạm vi

- Đọc toàn bộ `TV3/Codex_Dac_ta_Khoi_CV41.md` trước kiểm tra repo; dùng nội dung tài liệu làm đầu vào đối chiếu, tuân theo yêu cầu hiện tại chỉ làm Yêu cầu 1.
- Kiểm tra git status/branch/HEAD, hướng dẫn README/CONTRIBUTING, gitignore, cấu trúc file cả tracked/untracked/ignored và môi trường Python.
- Đọc hai contract thật, 7 module `TV2/src`, 4 config, 12 file test, runner, công cụ freeze/báo cáo và tài liệu bàn giao/baseline Development.
- Đối chiếu API, màu/dtype/shape, tọa độ, lớp, ngưỡng, metric, cache/provenance và giới hạn runner; lưu [mapping giao diện ở mục9](#giao-dien).
- Chỉ kiểm kê đường dẫn/stat dữ liệu; **chưa audit 90 ảnh/XML/split/nhãn/kích thước của Yêu cầu 2**. Không đọc pixel hay nội dung nhãn Evaluation; không chạy prepare/train/evaluate/score/calibrate hoặc P.
- Chạy thử bộ test hiện có và CLI help; giữ nguyên các lỗi môi trường trong log. Không tạo lại baseline/metric/runner, không sửa phần thành viên khác.

## 2. Cấu trúc và file hiện có

Kiểm kê ban đầu: **704 file**, trong đó **72 tracked**. Số file này gồm 80 file skill tại `.agents/` và 548 file trong dữ liệu giải nén; không phải số ảnh nghiên cứu. `.git/` là metadata Git; `.aws/`, `.codex/` là cấu hình môi trường, không đọc nội dung vào báo cáo.

```text
Computer_Vision_41/
├── README.md, CONTRIBUTING.md, .gitignore
├── skills-lock.json                  # untracked trước audit
├── .agents/                          # 80 file skill, untracked trước audit
├── TV1/README.md                     # Đạt: chưa có source bàn giao
├── TV2/                              # 65 file, đều tracked
│   ├── src/                          # 7 module: data, I/O, IoU, metric, YOLO, Faster R-CNN
│   ├── configs/                      # A/B/C + detector_experiment
│   ├── tests/                        # 12 file, 71 test methods đếm từ AST
│   ├── docs/                         # protocol, P contract, baseline, bàn giao, kế hoạch E1
│   ├── reports/tv2_development/       # CSV, Markdown, ảnh, 3 case XML, split, asset metadata
│   ├── deliverables/tv2_20261104/     # Word và PPTX của An
│   ├── scripts/build_tv2_documents.py
│   ├── run_detectors.py, build_detector_report.py, freeze_tv2.py
│   └── requirements.txt, requirements-detectors.txt, .python-version
├── TV3/                              # 552 file trước audit
│   ├── README.md                     # tracked
│   ├── Codex_Dac_ta_Khoi_CV41.md      # untracked trước audit
│   ├── Computer_Vision 41.pdf        # untracked trước audit
│   ├── debai.md                      # untracked trước audit
│   └── Du_lieu_thu_nghiem/           # 548 file, ignored; không sửa/di chuyển
├── TV4/README.md                     # Tiến: chưa có source runner/evaluator được bàn giao
└── TV5/README.md                     # chưa có R01/E4 source trong thư mục này
```

Danh sách đầy đủ tới từng file và kích thước: [repository_inventory.tsv](repository_inventory.tsv). Snapshot này được lấy trước khi tạo tài liệu audit; không liệt kê chính các đầu ra mới.

Không có root `src/`, `configs/`, `docs/`, `run_detectors.py`, `pyproject.toml`, `pytest.ini`, `conftest.py` hoặc `AGENTS.md` khi kiểm tra. Đường dẫn rút gọn trong đặc tả phải map về `TV2/`, không phải dấu hiệu code An bị thiếu. Không tạo skeleton P trong lượt này.

## 3. Baseline và tài sản cần nhận

| Tuyến | Code thật | Cấu hình | Vai trò đã công bố |
|---|---|---|---|
| A | `TV2/src/yolo_baseline.py` | `TV2/configs/detector_A.json` | YOLOv8-n raw; mốc chính trong tài liệu Development của An |
| B | Cùng YOLO + `detector_data.apply_clahe` | `TV2/configs/detector_B.json` | YOLOv8-n + CLAHE LAB/L clip2/grid8 ở train và inference |
| C | `TV2/src/faster_rcnn_baseline.py` | `TV2/configs/detector_C.json` | Faster R-CNN ResNet50-FPN, head4 lớp gồm background |
| P | Chưa có source P; thuộc P02 của Khôi | Chưa có cấu hình P thực thi | Đã chốt YOLOv8-s + CLAHE + Coordinate Attention; không chuyển sang phương án chuẩn hóa nền |

Theo báo cáo đã có của An, A được dùng làm mốc chính và có AP50 validation cao nhất trong ba cấu hình; C cao hơn về AP50–95. Không suy một tuyến thắng mọi tiêu chí. A/B huấn luyện20 epoch; C8 epoch với kiến trúc/optimizer khác; chưa phải so sánh riêng tác động kiến trúc trong cùng ngân sách.

Checkpoint cần nhận theo `TV2/reports/tv2_development/assets_required.json`:

| Tuyến | Đường dẫn tương đối root | Bytes / epoch | SHA256 được An công bố | Có trên máy này? |
|---|---|---|---|---|
| A | `results/detector_training/A_run01/best_common_map50.pt` | 21529677 / 12 | `d87e3994df2b716efbd4fa9422caa9f458b389fdf44b2e6e698244fe952932be` | Không |
| B | `results/detector_training/B_run01/best_common_map50.pt` | 21528781 / 5 | `1e60e9d15f223905a55af7608b71cbd455224455b93f0d039ce61296d5aef567` | Không |
| C | `results/detector_training/C_run01/best.pt` | 165751521 / 3 | `c9a9a015b6e384a98cd48e6567b1162037889104905fc75545163f8e5cd68d24` | Không |

Hash trên là metadata bàn giao, **chưa thể đối chiếu bytes weights**. Không có file `.pt/.pth/.onnx` trong workspace ở snapshot đầu. Weights COCO khởi tạo và `weights/pretrained/sources.json` cũng chưa có; metadata nguồn đã có tại `TV2/reports/tv2_development/pretrained_sources.json`. Không tải model khởi tạo để giả thay checkpoint fine-tune.

Thiếu thêm `derived/detection/development_v1/{manifest,split}.json`, toàn bộ predictions/run_config/training logs trong `results/detector_{training,development,calibration,summary}/`, cùng freeze manifest của máy An. Báo cáo/CSV/3 case trong Git giúp đọc kết quả, không thay cache đầy đủ hay chứng minh chạy lại inference. Các thư mục này chưa tồn tại ở root trước audit.

Dữ liệu có thật ở `TV3/Du_lieu_thu_nghiem/`; đường mặc định `<repo>/Du_lieu_thu_nghiem/` không có. Giải quyết bằng `--data-root`, không chuyển/chia lại dữ liệu. Chưa kết luận tính đầy đủ/hợp lệ của dữ liệu trong Yêu cầu 1.

## 4. Interface phải tuân theo

Chi tiết và nguồn code trong [bảng mapping ở mục9](#giao-dien). Các ràng buộc chính:

- Input P: ảnh BGR uint8 `(H,W,3)` gốc, không XML/GT. Output: `boxes/class_ids/scores`; caller thêm `image_id`.
- Box XYXY half-open, pixel trên ảnh gốc; lớp D00/D10/D20=0/1/2, score hữu hạn; giữ record rỗng. Handoff cache `predictions.json` là list đủ63 ID Development.
- Inference floor0.001, NMS IoU0.5, cap100; P/R/F1 cutoff của A/B/C=0.15/0.05/0.10. Cutoff P chờ chọn/xác nhận trên Development.
- Bộ chấm có sẵn `evaluate_detections` dùng COCO AP gộp và matching class-aware một-một. Loader bỏ qua nhãn ngoài phạm vi nhưng giữ ảnh zero-target. Không viết metric khác của TV3.
- XML đang theo giả định VOC1-based inclusive →0-based half-open; cần Đạt/Tiến xác nhận nguồn.
- Runner chỉ inference A/B/C. `score --model P` nhận cache và hash/checkpoint thật, không nạp P. Chưa có hook inference P hoặc giao diện load P đã thực thi; B04 vẫn chờ tác giả phối hợp.
- `ensure_data` kiểm nguồn/derived kể cả luồng score. Không coi chấm cache là chức năng chạy được khi chỉ có vài ảnh case hoặc thiếu dataset/derived/weights.
- Split metadata có45train/18val, không trùng ID, tổng63; chỉ kiểm consistency của file này, chưa audit dữ liệu gốc. Không chia lại63/27.

**Đã giải quyết khác biệt lựa chọn P:** Khôi xác nhận YOLOv8-s+CLAHE+Coordinate Attention, phù hợp contract An và `TV3/README.md`. Không cần hỏi lại An để quyết định tên phương pháp. P01 vẫn cần giải thích cơ chế/nguồn và vị trí attention, P02/P03 cần code, cấu hình và bypass đúng thành phần. Với E3, A(n) vs P(s) không đủ giữ cùng detector/weights. Tên metric đã chốt; xác nhận implementation chung của Tiến và cutoff P vẫn là việc riêng còn chờ.

## 5. Ba ca lỗi Development đã có

Nguồn: `TV2/docs/baseline_development.md`, `TV2/reports/tv2_development/report.md`, `case_diagnostics.csv`. **Đây là trích kết quả An đã công bố, chưa tái chạy trên máy Khôi**, không phải output mới của P.

| ID / tầng | Dữ kiện trong artifact của An | Ý nghĩa cho P01 sau này |
|---|---|---|
| `Japan_000070` / thấp | 2 D10, TP/FP/FN=0/0/2; GT0 có đúng lớp IoU0.648758, score0.002748; GT1 best IoU0.036332 | Phân biệt confidence và hình học; nền/vạch sơn có thể gây nhiễu |
| `Japan_000091` / trung bình | 1 D00, 0/0/1; có đúng lớp IoU0.677122, score0.013368, dưới cutoff A0.15 | Confidence, kích thước/góc nhìn; chưa chứng minh C là nguyên nhân duy nhất |
| `Japan_001180` / cao | 1 D20, 0/1/1; đúng lớp IoU0.875084 nhưng score0.097759; box D00 qua ngưỡng có IoU0.039135 | Có lỗi lớp/định vị/confidence; đổi class của box qua ngưỡng chưa làm khớp GT |

Cả ba ID có trong `val_ids` của split metadata. Case gốc/overlay/XML đã kèm Git. Không suy từ một ca/tầng thành quy luật nhân quả riêng về tương phản hoặc thành E1 chính thức.

## 6. Lệnh đã chạy và kiểm thử thực tế

Các lệnh đọc/kiểm kê `git status --short --branch`, `git branch --show-current`, `git rev-parse HEAD`, `git ls-files`, `rg --files` (gồm lượt `--no-ignore`), `cat`/`sed` tài liệu/source/config/test, `python --version`, kiểm package/assets bằng Python, đều trả exit0. `git check-ignore -v` xác nhận dataset TV3 bị bỏ qua bởi `.gitignore:6`. Không cài dependency hoặc thay Python trong lượt kiểm tra repo.

| Lệnh thực thi | CWD | Exit | Kết quả |
|---|---|---:|---|
| `python -B -m pytest -q -p no:cacheprovider tests` | `TV2/` | 1 | `/usr/bin/python: No module named pytest`; 0 collected; passed/failed/skipped **chưa có** vì framework không khởi động |
| `python -B -m unittest discover -s tests -v` | `TV2/` | 1 | **22 test methods passed, 0 assertion failures, 0 skipped, 9 module import errors**; unittest báo31 gồm9 loader placeholders; 49/71 test methods chưa chạy |
| `python -B TV2/run_detectors.py --help` | root | 1 | `ModuleNotFoundError: No module named 'cv2'` trước parser |
| `git diff --exit-code -- TV2 TV1 TV4 TV5 README.md CONTRIBUTING.md .gitignore` | root | 0 | Không có thay đổi phần nguồn chung/thành viên khác tại lúc kiểm tra |

Đã chạy lại ba lệnh pytest/unittest/runner help sau xác nhận của Khôi lúc16:41:06; cả ba vẫn exit1 với cùng nguyên nhân. Kết quả mới: unittest22passed,0assertion failures,0skipped,9module import errors; pytest chưa khởi động. Log mới và kiểm tra assets tại [recheck.json](../../../results/proposed_method/repository_audit/20261104T164106+0700_requirement1_confirmation/recheck.json); bản tóm tắt được lưu vào `followup_confirmation` trong evidence JSON. Không ghi đè log/snapshot gốc.

22 test chạy được thuộc `test_box_utils` (3), `test_dataset` (11), `test_freeze_tv2` (8). Chín module còn lại lỗi import NumPy/OpenCV trước khi chạy assertion, không được đổi thành skipped hoặc pass. Static AST đếm71 test trong12file; con số “71 đạt” ở tài liệu TV2 là kết quả trên máy An, chưa được xác nhận tại đây. Fixtures/mock của test hiện có chỉ kiểm logic/contract, không phải thí nghiệm detection thật.

Môi trường ở **hai lượt audit đầu trước cài đặt**: `/usr/bin/python`, Python3.15.0, thiếu numerical/detector dependencies và pytest. Traceback dừng ở import, chưa có bằng chứng lỗi logic detector. Requirements detector pin NumPy2.5.3, OpenCV5.0.0.93, torch2.15.0, torchvision0.29.2, ultralytics8.4.201, pycocotools2.0.11, PyYAML6.0.3. Tình trạng thiếu dependency này đã được giải quyết bằng môi trường riêng3.13; không thay Python hệ thống hoặc sửa pin của An.

**Cập nhật cài đặt:** Python3.13.18 tại `TV3/.venv`, đúng các pin trên với torch/torchvision CPU, thêm pytest9.2.0 và Matplotlib3.11.2. `pip check`, import thư viện, Torchvision NMS, runner/report `--help` đều exit0. Pytest đạt **71passed +84subtests passed,0failures,0errors,0skipped**. Đã chạy trên bản sao65file TV2 được đối chiếu SHA256 trong `TV3/.cache/environment_test_workspace/TV2/` để các temporary fixtures cũng nằm trong TV3. Không dùng các pass này thay kiểm chứng checkpoint/inference. Requirements, bản lock, tài liệu và bằng chứng xem [hướng dẫn môi trường trong README](../../README.md#moi-truong) và [environment_setup_evidence.json](environment_setup_evidence.json).

Sau kiểm thử đã dọn cache cài đặt và bản sao test tạm theo yêu cầu Khôi, giải phóng398.1MiB. Giữ nguyên môi trường dùng thật, log và hash bằng chứng; kiểm tra lại pip check và import OpenCV/PyTorch đều exit0. Không tạo thêm file báo cáo cho lượt dọn này.

Log đầy đủ, argv/CWD/exit code/timestamp: [commands.json](../../../results/proposed_method/repository_audit/20261104T162506+0700_requirement1/commands.json), [pytest](../../../results/proposed_method/repository_audit/20261104T162506+0700_requirement1/pytest_existing.log), [unittest](../../../results/proposed_method/repository_audit/20261104T162506+0700_requirement1/unittest_existing.log), [runner help](../../../results/proposed_method/repository_audit/20261104T162506+0700_requirement1/runner_help.log). Runtime logs ở root `results/` được Git bỏ qua; bản tóm tắt kiểm tra và hash log có trong [repository_audit_evidence.json](repository_audit_evidence.json).

Kiểm tra bảo toàn sau audit: SHA256 của **72/72 file tracked** giữ nguyên; kích thước và `mtime_ns` của **548/548 file dữ liệu** giữ nguyên. Kiểm tra dữ liệu này chỉ so stat, không đọc bytes Evaluation và không thay kiểm chứng checksum dữ liệu ở bước sau. Parse AST **23 file Python** và parse **4 config JSON** không lỗi; đây là kiểm tra tĩnh, không thay test/inference. Các link tới file trong hai tài liệu audit đã được kiểm tra tồn tại. `git diff --check` trả exit0.

## 7. File tạo mới, output thật và phụ thuộc

File của lượt audit đầu trong phần TV3; lần cập nhật1.1 chỉ sửa hai tài liệu Markdown và evidence JSON, giữ nguyên inventory gốc:

- `TV3/docs/proposed_method/interface_mapping.md`: mapping source/contract ở lượt đầu; nay gộp nguyên nội dung vào mục9 của báo cáo này.
- `TV3/reports/proposed_method/repository_audit.md`: báo cáo này.
- `TV3/reports/proposed_method/repository_inventory.tsv`: inventory path/stat trước thay đổi.
- `TV3/reports/proposed_method/repository_audit_evidence.json`: metadata, checksum, lệnh/test và đối chiếu bảo toàn file.

Runtime mới: `results/proposed_method/repository_audit/20261104T162506+0700_requirement1/` chứa inventory JSON/TSV trước audit, test logs, commands, test summary và verification. Không sửa file sẵn có, không commit/push/cập nhật Sheet/gửi tin thành viên.

**Output Development mới: không có.** Chưa chạy detector/P, chưa tạo ảnh trung gian, prediction, CSV metric hoặc kết quả E1–E4. Không tái sử dụng số của An dưới tên run của Khôi.

| Ưu tiên | Blocker/phụ thuộc | Cần giao/nhận |
|---|---|---|
| P0 trước inference/P02 | Thiếu checkpoint A/B/C fine-tune và metadata/cache để đối chiếu | **An:** giao đúng3weights + hash, training_config/run_config/predictions và lệnh dùng trên máy nhận |
| P1 thuộc P02/B04 | P đã chốt kiến trúc nhưng chưa có source/weights P và API load/inference P trong CLI | **Khôi:** tạo P sau P01; **An:** ghép call thật, kiểm import và contract khi nhận bàn giao. Không đợi code P để kết thúc audit Yêu cầu1 |
| P1 trước tích hợp chấm/E2 | Metric đã chốt tên; TV4 chỉ README, chưa có xác nhận implementation chung hoặc cutoff P | **Tiến:** xác nhận M01/M02/M03, tái dùng/đối chiếu evaluator TV2 và nguyên tắc chọn cutoff Development |
| P1 trước tuyên bố dữ liệu/protocol đã khóa | Cần audit dataset, xác nhận VOC coordinate convention, provenance/giấy phép và tiêu chí C | **Đạt:** nhận issue/manifest audit ở Yêu cầu2; không sửa XML/split tại đây |
| P1 cho P01 | Không có R01 trong TV5 ở snapshot, chưa đối chiếu công trình liên quan/E4 | **Huy:** cung cấp R01 và cách tăng C/tiêu chí điểm gãy để phối hợp; không tự làm E4 thay Huy |
| P1 trước xác nhận deadline/status mới nhất | Các mốc được lấy từ đặc tả04/11 và tài liệu TV2, chưa đọc Sheet live | **Nhóm:** đối chiếu Sheet khi bước công việc cần triển khai; không coi bản audit là nghiệm thu trên Sheet |

Nhóm P0 weights/cache còn chặn **inference/replay baseline thực tế**. Blocker môi trường đã được gỡ trong bản1.2. Các mục dữ liệu, R01, P02/B04, E3 và cutoff là phụ thuộc của bước sau, không phải lý do giữ Yêu cầu1 ở trạng thái chưa kiểm tra xong. Manifest derived thiếu có thể tạo lại bằng công cụ sẵn có sau audit dữ liệu; không yêu cầu viết runner/loader mới hoặc sao chép đường tuyệt đối từ máy An.

## 8. Bước tiếp theo

Dừng sau Yêu cầu1 theo chỉ dẫn hiện tại. Bước kế là **Yêu cầu2: audit dữ liệu chỉ đọc** từ đường thật đã tìm được; xác nhận ảnh/XML/split và ghi issue, không tuning Evaluation. Sau đó mới P01: đọc PDF18/20/23/27/41, đối chiếu R01/B01, ghi cơ chế/nguồn/dự đoán có phiên bản trước khi code/chạy P. Mốc P01 **08/11**, P02/P03 **15/11**, P04 **19/11**, P05 **23/11**, Q03 **28/11** là mốc trong đặc tả, chưa xác minh Sheet live. Chưa chốt lý thuyết, cấu hình mặc định, dự đoán điểm gãy hoặc triển khai P trong lượt này.

<a id="giao-dien"></a>

## 9. Giao diện detector với phần TV3

Phiên bản: 1.2, ngày 04/11/2026: giữ xác nhận của Khôi lúc16:41:06 UTC+07:00, bổ sung môi trường TV3 đã cài/kiểm thử. Snapshot audit gốc: `20261104T162506+0700_requirement1`.
Commit được kiểm tra: `4cf332f25711c2426c2b88d4fdca3c7b7b437ed3`, nhánh `TV3`.

Trạng thái: đã đối chiếu tài liệu với source hiện có; **chưa kiểm chứng tích hợp/inference thật trên máy Khôi**. Khôi đã chốt đầu ra Bounding Box; A=YOLOv8-n raw, B=YOLOv8-n+CLAHE, C=Faster R-CNN ResNet-50, P=YOLOv8-s+CLAHE+Coordinate Attention. Code C hiện có sử dụng ResNet50-FPN. Hai thành phần xử lý tương phản thấp của P là CLAHE và Coordinate Attention. Metric chính mAP@0.5; phụ mAP@0.5:0.95 và P/R/F1. Không còn blocker về lựa chọn kiến trúc hoặc tên metric.

Đây là đầu ra Yêu cầu 1, chưa phải P01: vị trí chèn attention, cơ chế chi tiết, cấu hình và thiết kế E3 còn thuộc bước sau. Đã đọc toàn bộ [đặc tả TV3](../../Codex_Dac_ta_Khoi_CV41.md) trước khi đối chiếu repo. Xác nhận trực tiếp của Khôi thay trạng thái ứng viên phương pháp trong đặc tả; không triển khai nhánh chuẩn hóa nền thay cho P đã chốt. Các ví dụ JSON dưới đây chỉ mô tả schema.

### 9.1. Mapping đường dẫn theo repo thực tế

Repo đã tổ chức theo thành viên. Tái sử dụng phần TV2 tại chỗ; không tạo lại source, bộ chấm hoặc runner ở root.

| Đường dẫn trong đặc tả | Đường dẫn thật / xử lý của TV3 |
|---|---|
| `docs/detector_protocol.md` | [TV2/docs/detector_protocol.md](../../../TV2/docs/detector_protocol.md) |
| `docs/p_handoff_contract.md` | [TV2/docs/p_handoff_contract.md](../../../TV2/docs/p_handoff_contract.md) |
| `run_detectors.py` | [TV2/run_detectors.py](../../../TV2/run_detectors.py), chạy CLI từ root |
| `src/` baseline | [TV2/src/](../../../TV2/src), giữ nguyên |
| `configs/detector_*.json` | [TV2/configs/](../../../TV2/configs), giữ nguyên |
| Bộ test hiện có | [TV2/tests/](../../../TV2/tests), chạy từ `TV2/` |
| Bộ chấm | [TV2/src/detector_metrics.py](../../../TV2/src/detector_metrics.py); chờ Tiến nghiệm thu bản dùng chung |
| `data/external/Du_lieu_thu_nghiem/` | Dữ liệu hiện ở `TV3/Du_lieu_thu_nghiem/`, Git bỏ qua; không sao chép/di chuyển |
| Module/config/test/script P chưa có | Khi tới P02/P03, đặt dưới `TV3/src/`, `TV3/configs/`, `TV3/tests/`, `TV3/scripts/`; chưa tạo ở lượt audit |
| Tài liệu/bàn giao TV3 | `TV3/docs/`, `TV3/reports/`, sau này `TV3/deliverables/` |
| Runtime chung | Runner mặc định dùng root `derived/`, `weights/`, `results/`; audit dùng root `results/proposed_method/repository_audit/` |

Runner mặc định đọc `<repo>/Du_lieu_thu_nghiem/`. Dữ liệu hiện tại cần được truyền qua global option `--data-root TV3/Du_lieu_thu_nghiem` **trước subcommand**. Đây là đối chiếu parser, chưa phải lệnh đã chạy thành công. Không cần sửa mặc định của An hay tạo cây dữ liệu thứ hai.

### 9.2. Đầu vào và preprocessing

| Nội dung | Contract/source xác định được | Trạng thái |
|---|---|---|
| API nhận P của An | `predict(image_bgr)`; không nhận XML/GT | Có trong handoff contract; P chưa có implementation |
| Kiểu ảnh public | `numpy.ndarray`, BGR, `uint8`, shape `(H, W, 3)`, không rỗng, miền 0–255 | `predict_yolo`, `image_to_tensor`, `apply_clahe` kiểm tra; không nhận grayscale/RGB/float ở ranh giới này |
| Đọc đường dẫn ảnh | `src.image_io.read_image(path)` dùng `np.fromfile` + `cv2.imdecode(..., IMREAD_COLOR)` | Trả BGR; hỗ trợ đường Unicode theo code và test hiện có |
| Metadata | ID và GT nằm trong `Sample`; detector chỉ nhận ảnh | Caller gắn `image_id`, không truyền nhãn vào inference |
| YOLO A/B | `load_yolo(checkpoint)`; `predict_yolo(model, image_bgr, imgsz=640, preprocess="raw")` | Chỉ `raw`/`clahe`; kiểm tên lớp đúng D00/D10/D20 |
| CLAHE B | `apply_clahe`: BGR → LAB, chỉ L, clip=2.0, grid=8×8 → BGR; đúng một lần trước model | B dùng cả train và inference; giữ H/W, uint8; inference A không dùng CLAHE |
| Resize YOLO | Truyền ảnh gốc vào `model.predict(..., imgsz=640)`; lấy trực tiếp `result.boxes.xyxy` | Resize/letterbox và trả box về ảnh gốc giao Ultralytics; source TV2 không tự đảo scale; cần test thật với weights |
| Faster R-CNN C | `build_model(None, min_size=640, max_size=1024)` rồi nạp state dict; `predict_faster(model, image_bgr, device="cpu")` | BGR → RGB, float /255, CHW; resize nội bộ Torchvision, adapter lấy box output |
| Thiết bị | CPU, cấu hình threads=4, seed=42 | `load_config` chỉ chấp nhận CPU cho protocol hiện tại |

Không hard-code ảnh 600×600. P phải giữ hình học ở ranh giới này hoặc có phép biến đổi tọa độ đã thống nhất; chưa có bằng chứng chạy lại trên ảnh 540/600/1024 ở máy Khôi. Repo chưa có package cài đặt/`pyproject.toml`; source TV2 dùng import tuyệt đối `src.*`. Cách import module TV3 khi ghép phải được kiểm thử cùng An, tránh tạo thêm namespace `src` gây che module TV2.

### 9.3. Output mỗi ảnh và cache

Hàm detector trả dictionary có ba **list** cùng độ dài:

```json
{"boxes": [], "class_ids": [], "scores": []}
```

Caller thêm `image_id`. Cache là một **JSON list trong `predictions.json`**, không phải JSONL:

```json
[{"image_id": "ID_ANH", "boxes": [], "class_ids": [], "scores": []}]
```

| Trường / điều kiện | Quy tắc thật |
|---|---|
| `image_id` | Chuỗi không rỗng, từ `image_path.stem`; mỗi ID đúng một record, kể cả ảnh âm hoặc không dự đoán |
| ID population | Handoff yêu cầu đủ 63 ID Development trong manifest; code kiểm khớp toàn bộ samples đã load. Không coi một phần cache là cache đầy đủ |
| `boxes` | XYXY pixel float, **0-based half-open trên ảnh gốc**, không normalized/xywh; `0 <= x1 < x2 <= W`, `0 <= y1 < y2 <= H`; hữu hạn |
| `class_ids` | Số nguyên: D00=0, D10=1, D20=2; bool/float không hợp lệ trong evaluator |
| Torchvision labels | Nội bộ background=0, D00/D10/D20=1/2/3; adapter C trừ 1 trước xuất |
| `scores` | Hữu hạn, [0,1] ở evaluator; cache runner còn yêu cầu >=0.001 |
| Cap/NMS | Floor=0.001; NMS IoU=0.5; tối đa 100 box/ảnh. YOLO đặt `agnostic_nms=False`; C cấu hình trong model |
| Thứ tự | Metric đối chiếu bằng ID, không đòi JSON record theo một thứ tự cố định. P/R/F1 sắp score giảm dần, hòa score giữ index dự đoán; hòa IoU chọn GT index nhỏ hơn |
| Dự đoán lặp | Metric không tự dedup/NMS lại; một GT chỉ ghép một lần, duplicate còn lại là FP. Cache kiểm cap/floor nhưng không chứng minh NMS đã được áp đúng |

Nguồn: `TV2/src/dataset.py`, `detector_metrics._validate/_pr_image`, `run_detectors.load_prediction_cache`, `yolo_baseline.predict_yolo`, `faster_rcnn_baseline.build_model/predict_faster`.

### 9.4. Dữ liệu và metric tái sử dụng

Loader `load_samples(data_root, split="Development", classes=("D00","D10","D20"))` đọc cặp:

```text
<data-root>/Chia_tap_du_lieu/Development/<tầng>/<ID>.<jpg|jpeg|png>
<data-root>/Chia_tap_du_lieu/Development/XML_tuong_ung/<tầng>/<ID>.xml
```

`Sample` chứa `image_id`, `stratum`, `image_path`, `annotation_path`, `width`, `height`, `boxes`, `labels`. Loader duyệt tầng cao/thấp/trung bình, filename được sort; kiểm ID trùng giữa tầng và filename trong XML. Duyệt từ ảnh nên không tự phát hiện XML dư. Đây là giới hạn cần xử lý trong audit dữ liệu Yêu cầu 2.

Box XML hiện được **giả định VOC 1-based inclusive**, đổi `(xmin,ymin,xmax,ymax)` thành `(xmin-1,ymin-1,xmax,ymax)`. Đạt/Tiến chưa xác nhận quy ước nguồn trong các tài liệu bàn giao. Không sửa XML để ép khớp giả định.

Nhãn ngoài D00/D10/D20 bị loader bỏ qua, kể cả tọa độ box của chúng. Ảnh không còn target vẫn được giữ. Những box ngoài phạm vi không trở thành ignore regions trong evaluator; dự đoán lớp mục tiêu không ghép được GT mục tiêu sẽ là FP.

API đang có:

```python
evaluate_detections(samples, predictions,
                    confidence_threshold=0.25,
                    iou_threshold=0.5,
                    max_dets=100)
```

- COCO bbox/pycocotools: AP50 chính, AP50–95 phụ (IoU 0.50:0.05:0.95, 101 recall points), gộp predictions toàn tập/tầng. Không trung bình AP từng ảnh hoặc trung bình ba tầng để ra overall.
- AP dùng mọi score đã xuất sau floor; **không cắt theo confidence của P/R/F1**. Lớp không GT trả `None`/N/A; tập không GT không có AP xác định.
- P/R/F1: class-aware, score giảm dần, ghép một-một ở IoU≥0.5, giữ ảnh âm và FP duplicate. Mẫu số rỗng của các tỷ lệ này trả 0 theo implementation.
- COCO `max_dets=100` là cap mỗi ảnh/category; adapter giới hạn 100 toàn ảnh. P/R/F1 đếm mọi prediction được cung cấp qua confidence, không tự cap thêm.
- Config A/B/C dùng cutoff P/R/F1 lần lượt **0.15/0.05/0.10**; config thí nghiệm mặc định 0.25. Cutoff P chưa có, không lấy cutoff baseline làm giá trị tối ưu cho P.
- Return: `overall`, `by_stratum`, `by_class`, `per_image`.

Metadata split có sẵn tại [split.json](../../../TV2/reports/tv2_development/split.json): 45 train + 18 val, seed42, 6 val/tầng. Đã kiểm metadata có 63 ID riêng biệt, train/val không giao nhau; **chưa xác minh với ảnh/XML thực trong lượt Yêu cầu 1**. Không chạy lại script chia Development/Evaluation. Không gọi 18 ảnh tuning là Evaluation; 63 Development gồm 45 ảnh train.

TV4 hiện chỉ có README; công cụ trên là phần TV2 Tiến có thể nghiệm thu/tái dùng, chưa có bằng chứng M02/M03 đã được Tiến duyệt.

### 9.5. Runner và ranh giới tích hợp P

Parser `TV2/run_detectors.py` hiện có:

| Subcommand | Models / chức năng |
|---|---|
| `prepare` | Tạo/kiểm derived Development và manifest; không chạy trong lượt này |
| `train` | Chỉ A/B/C; không hỗ trợ P |
| `evaluate` | Chỉ A/B/C, cần checkpoint; vẫn là **Development** |
| `calibrate` | Cache A/B/C trên inner-validation |
| `score` | A/B/C/**P**, chỉ chấm cache + xuất overlay/metric, **không load hoặc inference P** |

Không có `evaluate --model P`, plugin registration P, hay `--split Evaluation`. `--config`, `--data-root`, `--derived` là global options. `main()` luôn gọi `ensure_data()` trước dispatch, kể cả `score`: chấm cache vẫn cần Development thật và derived hợp lệ. `--help` đã chạy được bằng `TV3/.venv/bin/python`; lỗi thiếu `cv2` chỉ còn trong log lịch sử trước cài đặt.

Handoff cache P yêu cầu `provenance.json`:

- `status="complete"`, `split="Development"`, `model_id="P"`, `inner_split` bằng nguyên `manifest["split_ids"]`.
- `checkpoint`: file thật có thể đọc trên máy chấm, `checkpoint_sha256` đúng; `prediction_sha256` tường minh của bytes `predictions.json`.
- `source_inputs_unchanged=true` chỉ khi đã thực sự xác minh.
- `config.classes`, `config.inference`, `config.metrics` khớp config chấm. Với A/B/C runner còn đòi toàn bộ config khớp; với P ghi preprocessing/phương pháp thật riêng trong provenance.

CLI chấm P theo tài liệu sẵn có, **chỉ là mẫu chưa thực thi**:

```text
python TV2/run_detectors.py --config <config-cham-P> --data-root TV3/Du_lieu_thu_nghiem score --model P --predictions <predictions-that.json> --provenance <provenance-that.json> --output <thu-muc-moi>
```

`load_config` vẫn khóa trường `clahe` của config nền ở 2.0/8; trường này không tự mô tả thuật toán P. Luồng score không áp CLAHE lên ảnh trước khi chấm predictions. Config P, cutoff và cấu trúc provenance mở rộng chưa được chốt; không tạo file mẫu có `complete=true` khi chưa có run.

Output sẵn có: `predictions.json`, `run_config.json`, `overlays/`, `cases/`, `failure_candidates.csv`, cùng `all_development/`, `inner_train/`, `inner_validation/`, mỗi phần có CSV và `metrics.json`. `score` ghi `source_mode="cached_predictions"`, `inference_performed=false`. Hash/cache đúng không chứng minh kiến trúc hoặc provenance train đã khai báo.

### 9.6. Xác nhận đã nhận và phần còn chờ

Khôi đã xác nhận trực tiếp trong hội thoại: Bounding Box, bốn tuyến A/B/C/P, CLAHE và Coordinate Attention là hai thành phần xử lý C, cùng thứ tự ưu tiên metric nêu đầu tài liệu. Không yêu cầu xác nhận lại những nội dung này. Việc chốt tên metric không đồng nghĩa Tiến đã nghiệm thu implementation runner/evaluator, hoặc cutoff P đã được chọn.

| Điểm còn chờ | Người nhận / điều kiện giải quyết |
|---|---|
| Trọng số A/B/C chưa có trên máy này | An giao đúng checkpoint, hash và metadata; không thay bằng COCO hoặc train mới |
| Cách load/inference trực tiếp P chưa có trong runner | Sau P01, TV3 bàn giao hàm/code thật; An nhận B04, thống nhất vị trí gọi/import; không tự viết runner cuối |
| Chi tiết cơ chế P: vị trí chèn Coordinate Attention, preprocessing train/inference, tham số và cách tắt CLAHE/attention trong E3 | Thuộc P01/P02/P03 sau audit dữ liệu; Khôi thiết kế, An/Đạt phối hợp. Giữ cùng YOLOv8-s, weights, dữ liệu, ngưỡng, seed; A(n) vs P(s) không phải ablation sạch |
| Cutoff P và nghiệm thu implementation runner/evaluator chung | Tên metric đã chốt; Tiến xác nhận M01/M02/M03 và cấu hình chấm. Tái dùng evaluator TV2, không viết lại |
| Quy ước tọa độ XML, manifest và phân tầng C | Đạt/Tiến xác nhận; Yêu cầu 2 audit đọc dữ liệu trước |

Hạ tầng đã bổ sung: `TV3/.venv/bin/python` dùng Python3.13.18, dependencies baseline pin + PyTorch CPU + pytest. Đã kiểm71test methods và84subtest đạt trên bản sao nguyên mã TV2 trong `TV3/.cache`; runner gốc `--help` chạy được. Python hệ thống3.15 giữ nguyên. Xem [hướng dẫn môi trường](../../README.md#moi-truong). Thiếu môi trường không còn là blocker; checkpoint/cache A/B/C vẫn thiếu.

Không coi bảng mapping này là nghiệm thu của An/Tiến. Tình trạng assets, test log và ba ca lỗi được ghi trong [báo cáo audit](repository_audit.md).
