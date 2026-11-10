# Nhận phần TV2 từ GitHub

Bản bàn giao ngày 09/11/2026 gồm code baseline/tích hợp P, executor E1, kết quả E1, Word/slide và gói API cho Đạt làm E3. Repo private: [Computer Vision 41](https://github.com/KatoPan625/Computer_Vision_41); thành viên cần được mời và chấp nhận lời mời để truy cập.

## Lấy bản mới vào nhánh của mình

Bản TV2 này dùng nhánh `tv2/tv3-integration` và pull request vào `main`. Khi PR chưa merge, `git pull origin main` chưa lấy được thay đổi TV2 mới. Lưu/commit công việc đang làm trên nhánh riêng trước; sau đó, khi đang ở nhánh của mình, chạy:

```powershell
git status
git fetch origin
git merge origin/tv2/tv3-integration
```

Nếu có xung đột, giữ phần đang làm và trao đổi với An; không dùng reset hoặc force push để bỏ qua. Sau khi PR đã merge, lấy bản chung bằng `git switch main` và `git pull --ff-only origin main` theo [quy ước nhóm](../../CONTRIBUTING.md).

Mọi lệnh Python bên dưới chạy từ **gốc repo** `Computer_Vision_41`. Code của An nằm trong `TV2/`; dữ liệu/runtime đặt ở gốc repo. Xem [README TV2](../README.md) và [trạng thái E1](TV2_E1_RESULTS_2026-11-09.md).

[Báo cáo xác nhận bàn giao](TV2_HANDOFF_CONFIRMATIONS_2026-11-09.md) ghi rõ phần TV2 đã kiểm và các quyết định Đạt/Khôi/Tiến/TV5 cần chốt để làm tiếp.

## Phần mỗi bạn có thể dùng ngay

| Người | File hoặc thư mục nên đọc |
|---|---|
| Đạt làm E3 | [Gói tích hợp P và danh sách 27 ảnh](../deliverables/TV2_to_Dat_E3_20261109/README.md): API `set_ablation()`, checkpoint hash, cờ ON/OFF, thông số cố định, manifest ảnh/XML |
| Tiến kiểm metric/runner | [Báo cáo E1](../reports/tv2_e1_20261109/report.md), predictions A/B/C/P và `evaluation_samples.json` cùng thư mục; dùng `replay_e1.py` để tính lại metric |
| Khôi đối chiếu P | [Biên bản nhận P](P_HANDOFF_RECEIPT_2026-11-08.md), [hợp đồng tích hợp](p_handoff_contract.md), kết quả full P ở E1 và gói E3 |
| Người biên tập báo cáo/slide | [Word 6 trang và PPTX 9 slide](../deliverables/tv2_e1_20261109/README.md), CSV/hình và [3 ca lỗi thật](../reports/tv2_e1_20261109/case_analysis.md) |

E1 đã chấm 27 ảnh, 20 ảnh dương/7 ảnh âm và 42 GT. AP50 A/B/C/P là 4.2939%/7.8375%/2.1475%/3.2656%; P chưa vượt A/B. Các số Development trước đó vẫn là kết quả chọn tham số, không thay E1. Gói ngày 04/11 và các thư mục `E1_preparation_*`, `E1_confirmed_*`, `B04_review_*` là bản lưu lịch sử trước lần chấm này; các trạng thái chờ hoặc nhãn proposed trong đó mô tả thời điểm tạo.

## Tính lại metric E1 từ dự đoán đã lưu

Nhóm có thể kiểm lại số E1 mà không nhận weights, ảnh/XML gốc hoặc chạy model. Dữ liệu kèm repo gồm `predictions/A.json` đến `P.json`, `evaluation_samples.json`, CSV và `e1_replay_manifest.json` trong `TV2/reports/tv2_e1_20261109/`. Đây là chấm lại cùng dự đoán/GT đã lưu, không phải một lượt đánh giá độc lập mới.

Dùng Python 3.13 và môi trường riêng; phần replay chỉ cần thư viện dữ liệu/metric:

```powershell
python -m venv .venv
& '.\.venv\Scripts\python.exe' -m pip install -r TV2\requirements.txt pycocotools==2.0.11
& '.\.venv\Scripts\python.exe' -B TV2\replay_e1.py --output results\e1_replay_new
```

Output phải là thư mục mới. Replay kiểm manifest/hash và xuất lại metric tổng/tầng/lớp/từng ảnh; không sửa dự đoán, cutoff hoặc kết quả gốc. `--report-dir` cho phép chọn một thư mục báo cáo khác có cùng bộ artifact. So kết quả với CSV E1 đã công bố; lớp không GT giữ N/A. `.gitattributes` giữ nguyên bytes của các gói minh chứng, tránh đổi line endings làm sai SHA256 khi pull trên máy khác.

## Cài đầy đủ và chạy test TV2

Để dùng detector hoặc chạy toàn bộ unit test, cài bộ dependency đầy đủ:

```powershell
& '.\.venv\Scripts\python.exe' -m pip install -r TV2\requirements-detectors.txt
Push-Location TV2
& '..\.venv\Scripts\python.exe' -B -m unittest discover -s tests -q
Pop-Location
```

Test dùng fixture, không cần bộ ảnh/weights thật. Mốc trước E1 có 104 test đạt; thêm 6 test replay, tổng **110/110 test TV2 đạt** trong bản bàn giao này. Bổ sung ngày 09/11: đã cài mới bộ thư viện replay tối thiểu trong venv không dùng system-site-packages, chạy 6/6 test replay và tính lại ba CSV E1 khớp trên bản xuất Git không có ảnh/weights. Xem [biên bản kiểm môi trường sạch](TV2_REPLAY_CLEAN_ENV_2026-11-09.md). Chưa kiểm cài sạch bộ detector đầy đủ hoặc mọi máy thành viên.

Khi cần chạy `build_detector_report.py` để tổng hợp lại báo cáo Development từ các artifact thực nghiệm đầy đủ, cài thêm bộ phụ thuộc báo cáo:

```powershell
& '.\.venv\Scripts\python.exe' -m pip install -r TV2\requirements-report.txt
```

Bộ này bổ sung Matplotlib đã pin; không thay các file requirements dùng trong mốc khóa E1. Việc dựng lại báo cáo Development còn cần training logs/cache/checkpoint riêng, không chỉ các CSV E1 trong Git.

<a id="loi-thieu-torch-khi-chay-test"></a>

## Lỗi thiếu torch khi chạy test

Nếu log báo `ModuleNotFoundError: No module named 'torch'`, interpreter đang chạy test chưa có PyTorch. Cài bộ dependency detector vào cùng môi trường rồi dùng chính executable đó để chạy. Bộ tối thiểu `requirements.txt` cùng pycocotools dùng cho replay, không đủ chạy toàn bộ test. Không sửa test thành skip để che lỗi cài đặt.

Khi terminal đang ở trong `TV2`, có thể dùng các lệnh sau trong CMD hoặc PowerShell:

```text
cd ..
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r TV2\requirements-detectors.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -c "import sys, torch, torchvision; print(sys.executable); print(torch.__version__, torchvision.__version__)"
cd TV2
..\.venv\Scripts\python.exe -B -m unittest discover -s tests -q
```

Lệnh cuối dùng unittest có sẵn trong Python, không cần cài pytest. Hai cách chạy pytest/unittest đều cần đúng môi trường và đủ dependency. Nếu pip cài lỗi, giữ toàn bộ log cài đặt để xử lý; chưa đổi các phiên bản đã pin hoặc file khóa E1. Kiểm trên máy An ngày 10/11 tái hiện được lỗi thiếu torch trong venv replay tối thiểu; 11/11 test baseline đạt trong môi trường detector hiện có. Kết quả này chưa chứng minh môi trường máy nhận đã cài thành công.

## Những file nhận riêng khi chạy mô hình

1. **Dữ liệu:** nhận đúng split gốc 63 Development/27 Evaluation từ Đạt. Giữ nguyên ảnh/XML/tầng dưới `Du_lieu_thu_nghiem/Chia_tap_du_lieu/`. Chạy test và replay không cần bộ này.
2. **A/B/C:** nhận checkpoint fine-tuned tại `results/detector_training/{A,B,C}_run01/`. Nguồn/hash và epoch xem `TV2/reports/tv2_development/assets_required.json`. Khi huấn luyện lại mới cần weights COCO khởi tạo và metadata nguồn tương ứng.
3. **P:** nhận bundle `TV3_to_TV2_20261108` từ Khôi. Trained `best.pt` có SHA256 `972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e`; [biên bản P](P_HANDOFF_RECEIPT_2026-11-08.md) ghi đường dẫn, config/log và nguồn pretrained.
4. **Runtime đầy đủ:** nếu cần tái kiểm training hoặc những snapshot cũ, nhận các gói `results/`, logs và metadata đã ghi trong biên bản; các artifact này không nằm trong Git.

Không chép nguyên `derived/` rồi giả định manifest/YAML đã đúng đường máy mới. Trên máy có Development đầy đủ, dùng `TV2/run_detectors.py prepare` để tạo/kiểm dẫn xuất theo hướng dẫn, giữ split seed 42. Các file lịch sử có thể ghi đường tuyệt đối của máy An; chuyển vị trí cần có metadata/mốc khóa mới và giữ bản cũ để truy vết.

Protocol `E1_authorized_20261109/authorized_protocol.json` là bằng chứng cấu hình và quyền cho **lượt E1 đã chạy**, không phải giấy phép tự chạy lại sau mỗi lần clone. Hash nguồn/config/manifest và line endings phải khớp; không đổi hash để lách kiểm tra. `run_detectors.py` tiếp tục chỉ chấm Development. Lượt mở dữ liệu/đánh giá mới phải được thống nhất và tạo mốc tương ứng.

## Phối hợp E3 và phạm vi Git

Đạt dùng trực tiếp `PDetector.set_ablation()` rồi `predict(raw_bgr)` cho full, CLAHE OFF, CA OFF, both OFF. TV2 đã kiểm tích hợp 18 predict trên 3 ảnh Development, chưa chạy E3 thay Đạt. Giữ cùng YOLOv8-s/checkpoint và cutoff .30; không dùng baseline A(n) thay both OFF. Đây là ablation lúc suy luận trên weights đã train full, không đo hiệu ứng huấn luyện lại khi bỏ khối. Evaluation đã được mở E1; công bố việc này khi dùng cùng tập cho E3.

Git chứa code/test/config, các báo cáo nhỏ, predictions/GT phục vụ replay, Word/PPTX và minh chứng cần chia sẻ. Dataset đầy đủ, weights, `.venv`, cache, logs/QA/build và token tiếp tục nằm ngoài Git. Chưa có link Drive nội bộ được xác nhận; nhận gói từ người giữ file thay vì dùng link giả. Mỗi bạn tiếp tục làm trong thư mục/nhánh của mình và gửi PR theo [CONTRIBUTING](../../CONTRIBUTING.md).
