> **Lưu ý lịch sử:** Đặc tả ngày 04/11 dưới đây còn các phương án ứng viên và cấu trúc dự kiến. P hiện tại là **CLAHE trên LAB/L + YOLOv8-s + CA tại P3**; xem [P01](docs/proposed_method/P01_theory.md) và [README vận hành](README.md). Giữ nguyên toàn bộ nội dung gốc để truy vết.

# ĐẶC TẢ THỰC THI DÀNH CHO CODEX — TV3 KHÔI, COMPUTER VISION 41

> Phiên bản đặc tả: 04/11/2026. Nguồn: Google Sheet `BT lớn ` (tab Tổng quan, Công việc, Yêu cầu 41), 5 PDF `Computer_Vision 18/20/23/27/41.pdf`, và `Du_lieu_thu_nghiem.zip` do nhóm cung cấp. Tài liệu này là **chỉ dẫn triển khai đề xuất** cho Codex, không phải bằng chứng mã nguồn của Khôi đã có hoặc P đã được chốt. Google Sheet có thể thay đổi; trước khi triển khai, đối chiếu lại bản mới nhất.

## A. MỤC TIÊU, PHẠM VI VÀ NGUYÊN TẮC

Bạn là Codex đang hỗ trợ **TV3 Khôi** trong bài tập lớn môn Xử lý ảnh và Thị giác máy tính 121036, đề tài: **Phát hiện vết nứt có độ tương phản thấp trên mặt đường nhựa**. Làm đúng 6 mã việc của Khôi, không chiếm quyền chủ trì của thành viên khác.

- **P01 — 08/11:** Viết cơ chế giải pháp P, liên hệ lý thuyết môn học, đóng góp riêng và **dự đoán điểm gãy trước khi triển khai/chạy P**. Phụ thuộc B01 (An, đã nghiệm thu) và R01 (Huy, đang làm).
- **P02 — 15/11:** Triển khai P, **tái sử dụng pipeline/giao diện chung**, chạy thật trên Development, kiểm tra logic chính. Phụ thuộc P01 và B02 (An, đã nghiệm thu).
- **P03 — 15/11:** Ảnh trung gian theo từng bước, tên/miền tham số, công tắc tắt **đúng khối giải quyết C** để E3 chạy công bằng. Phụ thuộc P02.
- **P04 — 19/11:** Phối hợp TV4 E2, Đạt E3, TV5 E4; sửa lỗi trên Development; **khóa code/config và lưu phiên bản** trước đánh giá. Phụ thuộc P03 và M04 (TV4).
- **P05 — 23/11:** Bàn giao phần lý thuyết/phương pháp cho báo cáo, sơ đồ, ảnh trung gian, tài liệu nguồn và nội dung slide; chỉ dùng số liệu đã được người chạy xác minh.
- **Q03 — 28/11:** Diễn tập, trình bày phần P, giải thích bộ dữ liệu, metric và E1–E4, trả lời phản biện.

**YC06** là yêu cầu nghiệm thu chính của TV3: giải thích đại lượng ảnh bị C tác động, cơ chế P, phần kế thừa/thay đổi, nối với kiến thức môn học, và quy định không coi hàm/model hộp đen dựng sẵn là đóng góp chính. P03 cũng cung cấp đầu vào cho YC09 (E3) và P01 hỗ trợ YC10 (E4).

**Phân vai không được nhầm:** An phụ trách baseline, E1, CLI hợp nhất B04; Tiến phụ trách metric/runner/E2; Đạt phụ trách E3 chính thức, tổng hợp báo cáo/slide; Huy phụ trách công trình liên quan, E4, README cuối. TV3 phát triển P và cung cấp đầu ra cho họ; không viết lại các module đã có.

## B. THÔNG TIN ĐÃ KIỂM TRA VÀ ĐIỂM CẦN CẢNH GIÁC

1. ZIP `Du_lieu_thu_nghiem.zip` chứa 90 ảnh gốc thật RDD2022 (phân vùng Japan), 3 tầng thủ công: `Tuong_phan_thap` / `Tuong_phan_trung_binh` / `Tuong_phan_cao`; mỗi tầng 30 ảnh.
2. `Chia_tap_du_lieu/Development`: 21 ảnh + 21 XML mỗi tầng, tổng **63**; `.../Evaluation`: 9 ảnh + 9 XML mỗi tầng, tổng **27**. Hai tập không trùng ID. Bản chia này cố định, **không chạy lại script chia tập và không xáo lại ngẫu nhiên**.
3. Nhãn mục tiêu: **D00 = nứt dọc, D10 = nứt ngang, D20 = nứt dạng mai rùa**; XML còn có D40/D43/D44/D50. Cần theo hợp đồng metric chung để quyết định bỏ qua hay xử lý dự đoán ngoài phạm vi. XML là **bounding box**, không phải mask segmentation do người gán sẵn.
4. 90 ảnh gốc bao gồm 88 ảnh 600×600, 1 ảnh 1024×1024, 1 ảnh 540×540; **không giả định kích thước cố định** và phải kiểm soát phép scale box khi resize/letterbox.
5. Thư mục `XML_tuong_ung/Tuong_phan_trung_binh/` có **31 XML** trong khi chỉ có 30 ảnh; XML dư `Japan_000225.xml` (không có ảnh tương ứng trong nhóm). Không được nhập cặp sai; ghi cảnh báo có chứng cứ và chỉ dùng manifest split hợp lệ.
6. Trong XML có những ảnh không chứa **bất kỳ nhãn mục tiêu** D00/D10/D20. Metric phải xử lý dự đoán rỗng, ground truth rỗng, nhãn ngoài phạm vi, duplicate detections; không coi mọi ảnh là positive.
7. ZIP có thư mục ảnh CLAHE tham khảo và overlay box; **không thay ảnh gốc bằng CLAHE khi đánh giá** nếu nghiên cứu chính là tương phản thấp. CLAHE có thể là đối chứng/biện pháp so sánh, không tự xưng là đóng góp nếu chỉ gọi API mặc định.
8. `baocao_1.docx` trong ZIP mô tả phân tầng theo nhóm nhưng chưa chứng minh **ngưỡng tương phản định lượng**. Mức độ C cần rubric/định lượng do D02/M01 phê duyệt; tránh gán mọi khác biệt metric cho C khi các tầng có phân bố số hộp/loại vết nứt khác nhau.
9. Theo Sheet, An đã có `run_detectors.py`, `src/`, `configs/detector_*.json`, `docs/detector_protocol.md`, `docs/p_handoff_contract.md`, baseline A/B/C và báo cáo Development. **Các file này chỉ được nhắc bằng đường dẫn trên máy An; chúng KHÔNG có trong ZIP này.** Nếu workspace Codex chưa có chúng, yêu cầu đồng bộ repository/nhận file trước khi viết adapter tích hợp; không bịa nội dung hợp đồng.
10. M02 metric và M03 runner của Tiến chưa nghiệm thu vào lúc đọc Sheet; B04 của An đang bị chặn vì chưa có P và M03. Vì vậy ưu tiên xuất bản giao diện P rõ ràng, chạy/kiểm thử nội bộ trên dev trước; không tự thay metric Tiến.

## C. NỀN TẢNG HỌC THUẬT — DÙNG ĐÚNG CƠ CHẾ

### C1. Những điều PDF thực sự yêu cầu

- PDF 41 trang 1–2: thách thức C và hạn chế F; giải pháp P và cơ chế; dự đoán điểm gãy viết **trước**; baseline và metric kiểm chứng.
- PDF 41 trang 6–7: kết nối về kiến thức môn học. Mức mới 2: thích nghi/kết hợp có lý luận; mức 3: dự đoán định lượng trước và kiểm chứng. API/model dựng sẵn không được nhận là đóng góp mới chỉ vì đã chạy được.
- PDF 41 trang 8: E1–E4 bắt buộc. E2: ít nhất **3 giá trị** của **ít nhất 1 tham số quan trọng cho mỗi kỹ thuật chính**, ảnh trung gian + chỉ số. E3: tắt đúng thành phần xử lý C, giữ nguyên còn lại. E4: tăng C có kiểm soát cho tới điểm gãy.
- PDF 41 trang 5: dữ liệu thật, nguồn/giấy phép/nhãn, development–evaluation tách biệt, ít nhất 3 tầng C.
- PDF 41 trang 9–11: Python, README, cả baseline/P, chạy lại E1–E4, dữ liệu mẫu/link + file phân tầng, báo cáo 6–15 trang văn bản, nguồn IEEE; phần P được lồng vào báo cáo chung, không làm một báo cáo riêng thay toàn bộ nhóm.

### C2. Kiến thức hỗ trợ cơ chế P

- PDF **18** (Bài 1), tr. 37–43, 47–60: điểm ảnh và toán tử `g = alpha*I + beta`, gamma, histogram equalization/CDF, tích chập, Gaussian, lọc trung vị; phân biệt toán tử điểm (không dùng hàng xóm) với lọc có ngữ cảnh không gian. Không giả định tăng tương phản sẽ chỉ tăng vết nứt; nền có thể tăng đồng thời.
- PDF **20**, tr. 10–15, 23–35: thành phần nền chậm thường liên quan tần số thấp, cạnh/chi tiết thường thuộc tần số cao; Gaussian lọc thấp, high-pass, wavelet cục bộ/đa tỉ lệ. Lọc cao có thể khuếch đại nhiễu; chọn theo cơ chế và thử nghiệm.
- PDF **23**, tr. 4–7, 19–28, 34: gradient Sobel, Canny = Gaussian → gradient → NMS → hysteresis; ngưỡng cao có thể bỏ cạnh yếu, ngưỡng thấp có thể giữ cạnh giả, blur quá mạnh làm mất nứt mảnh. Nếu backend có Canny, sử dụng giải thích này.
- PDF **27**, tr. 5–11, 30–43, 48–50: Snakes phụ thuộc gradient và khởi tạo, GVF/GrabCut và region growing có các giả định riêng. Không triển khai thêm Snakes/GrabCut chỉ để 'có nhiều thuật toán'; chỉ dùng khi đúng tác vụ, nhãn và kiểm chứng.

### C3. Phương án P ưu tiên nghiên cứu — KHÔNG ĐƯỢC COI LÀ ĐÃ CHỐT

Nghiên cứu một mô-đun **chuẩn hóa nền / tăng đáp ứng vết nứt có tương phản cục bộ thấp** trước bộ phát hiện chung, giữ nguyên hình học ảnh và hợp đồng dự đoán. Một mô hình lý thuyết ứng viên (chỉ để khảo sát):

- Ảnh độ sáng `I` (float chuẩn hóa). Nền mượt `B_sigma = G_sigma * I` bằng Gaussian low-pass.
- Phần tối hơn nền địa phương `R_sigma = max(B_sigma - I, 0)`. Có thể xét chuẩn hóa theo dao động cục bộ `S_sigma = R_sigma / (local_std_sigma + epsilon)` để tránh ngưỡng toàn cục bị ảnh hưởng bởi sáng/tối; phải thiết kế cẩn thận khi nền có texture và khi `local_std` gần 0.
- Tạo đầu vào `I_P` từ I và S theo tham số gain/weight và phép clip có kiểm soát, **giữ kích thước, dtype/miền giá trị, số kênh theo contract của backend**. Đừng tự quyết mô hình nhận grayscale hay RGB nếu chưa đọc code.
- **Ablation:** `enable_c_block=false` phải bỏ qua đúng bước `R/S/enhance`, mọi thành phần khác giữ nguyên. Nếu mục tiêu là so trực tiếp baseline, kiểm tra đầu vào downstream của chế độ off trùng với baseline; nếu không trùng phải lý giải và đổi thiết kế.
- Đề xuất kiểm chứng điểm yếu: nền nhựa nhiều texture tạo false positives; ánh sáng/bóng tạo `B-I` lớn không phải nứt; rãnh quá mảnh biến mất khi sigma lớn; clipping gây mất chi tiết; kích thước vết nứt đổi. Dự đoán ngưỡng điểm gãy được ghi thành mệnh đề đo được **trước khi code**.

So sánh các ứng viên: (a) raw baseline, (b) CLAHE tham khảo, (c) P tự thiết kế; các phép so sánh phải cùng ảnh, cùng detector/backend và cùng metric nếu mục tiêu là đo giá trị của preprocessing. Không được gọi thuần `cv2.createCLAHE` là phần đóng góp độc lập. Chỉ chọn một phương án chính đủ sức giải thích; có thể loại bỏ các nhánh dư thừa sau Development.

> Không cứng hóa công thức trên thành 'thuật toán bắt buộc': trước hết phải kiểm tra B01, `p_handoff_contract`, đặc điểm detector A/B/C và 3 ca lỗi Development của An. Nếu cấu trúc backend làm phương án này bất hợp lý, đề xuất phương án khác có cơ chế tương đương và ghi lý do trong `methods_decision.md`.

## D. CẤU TRÚC THƯ MỤC ĐỀ XUẤT

**QUY TẮC:** Đây là **cấu trúc mục tiêu trong repository chung**, không phải yêu cầu tạo repo mới hoặc di chuyển file của An/Đạt. Chỉ tạo nhánh thư mục còn thiếu. Nếu code thực tế có cấu trúc khác, tạo bảng mapping và ưu tiên tái sử dụng. Dùng tên trung tính theo chức năng, không cá nhân hóa tên file.

```text
Computer_Vision_41/                            # repository chung, hiện có hay tên thực tế tương ứng
├── run_detectors.py                            # [HIỆN CÓ / AN] chỉ tích hợp sau khi thống nhất contract
├── README.md                                   # [HUY] không viết đè
├── requirements.txt / pyproject.toml           # [CHUNG] chỉ đề xuất thêm dependency nếu cần
├── .gitignore                                  # [CHUNG] không commit dataset lớn/results tạm
│
├── src/                                        # [CHUNG] giữ mọi module của An/Tiến
│   └── proposed_method/                       # [KHÔI] module P mới
│       ├── __init__.py
│       ├── config.py                           # parse/validate config và bounds
│       ├── image_ops.py                        # Gaussian/local statistics/residual... theo P đã chốt
│       ├── enhancement.py                      # đúng khối C, có enable/disable
│       ├── pipeline.py                         # compose P; không tính metric ở đây
│       ├── detector_adapter.py                 # bọc backend theo contract hiện hữu
│       └── artifacts.py                        # ảnh trung gian + metadata, không chứa số liệu bịa
│
├── configs/
│   ├── detector_*.json                         # [HIỆN CÓ / AN], không sửa ngầm
│   └── proposed_method/                       # [KHÔI]
│       ├── p_default.json                     # mặc định CHỈ SAU chốt trên Development
│       ├── p_ablation.json                    # cùng cấu hình, tắt đúng khối C
│       └── p_sweep_grid.json                  # dải tham số để Tiến E2 chạy >=3 giá trị
│
├── scripts/
│   └── proposed_method/                       # [KHÔI] công cụ tạm/ hỗ trợ, không thay runner TV4
│       ├── audit_dataset.py                   # rà soát ảnh, XML, split, nhãn, kích cỡ
│       ├── run_dev_smoke.py                   # smoke P trên Development (theo contract thật)
│       ├── export_intermediates.py            # xuất hình các bước trên ID dev chỉ định
│       └── verify_ablation.py                # kiểm tra off/full trên cùng đầu vào
│
├── tests/
│   ├── fixtures/                              # ảnh toy TỰ TẠO chỉ để unit-test, KHÔNG dùng báo cáo accuracy
│   └── proposed_method/                       # [KHÔI]
│       ├── test_dataset_manifest.py
│       ├── test_xml_target_labels.py
│       ├── test_image_shapes.py
│       ├── test_config_validation.py
│       ├── test_image_ops.py
│       ├── test_enable_disable_identity.py
│       ├── test_detector_contract.py
│       ├── test_intermediate_artifacts.py
│       ├── test_dev_smoke.py
│       └── test_reproducibility.py
│
├── data/                                       # [CHUNG / ĐẠT] cấu trúc hiện có là nguồn chuẩn
│   ├── external/                               # nếu chưa có đường dẫn data dùng chung
│   │   └── Du_lieu_thu_nghiem/                # giải nén GIỮ NGUYÊN tên/nhánh từ ZIP
│   │       ├── Tuong_phan_thap/
│   │       ├── Tuong_phan_trung_binh/
│   │       ├── Tuong_phan_cao/
│   │       ├── XML_tuong_ung/
│   │       ├── Anh_tien_xu_ly_CLAHE/          # minh họa/đối chứng, không thay ảnh thô
│   │       └── Chia_tap_du_lieu/
│   │           ├── Development/
│   │           └── Evaluation/                # khóa, không dùng trong P01-P04
│   └── manifests/                              # manifest do Đạt/TV4 phê duyệt; Khôi có thể xuất dự thảo
│       ├── development_manifest.csv
│       └── dataset_audit.json
│
├── docs/
│   ├── detector_protocol.md                   # [HIỆN CÓ / AN]
│   ├── p_handoff_contract.md                  # [HIỆN CÓ / AN]
│   └── proposed_method/                       # [KHÔI]
│       ├── P01_theory.md                      # C/F/P, cơ chế, mức mới, DỰ ĐOÁN trước code
│       ├── lecture_mapping.md                 # từng kỹ thuật -> PDF/trang/định lý/giới hạn
│       ├── methods_decision.md                # chọn P, các ứng viên loại bỏ, lý do
│       ├── parameters.md                      # tên, miền, tác động, tham số để E2 sweep
│       ├── interface_mapping.md               # đối chiếu contract An với module P
│       ├── e3_ablation_protocol.md             # điều kiện on/off bất biến
│       ├── handoff.md                          # cách chạy, phụ thuộc, người nhận
│       └── qna.md                              # câu trả lời Q03 về cơ chế/thất bại/E1-E4
│
├── reports/
│   └── proposed_method/                       # [KHÔI] nội dung đầu vào cho báo cáo nhóm
│       ├── method_section.md                  # văn bản: cơ sở lý thuyết + phương pháp
│       ├── development_observations.md         # chỉ kết quả CHẠY THẬT trên Development
│       ├── failure_analysis.md                # ảnh lỗi/hiện tượng và giả thuyết nguyên nhân
│       ├── figures_manifest.md                # caption + đường dẫn + nguồn mỗi hình
│       └── references_draft.md                # IEEE, chỉ nguồn đã kiểm tra
│
├── results/
│   └── proposed_method/
│       └── development/                       # outputs máy chạy, tách biệt source
│           └── <run_id>/                     # ví dụ thời gian/hash; không overwrite run cũ
│               ├── run_manifest.json         # git hash, cấu hình, seed, data manifest hash
│               ├── resolved_config.json
│               ├── run.log
│               ├── predictions.jsonl         # format giống contract chung
│               ├── per_image.csv             # nếu runner chung đã hỗ trợ
│               ├── summary_by_contrast.csv   # nếu metric chung đã nghiệm thu
│               ├── intermediates/
│               │   └── <image_id>/
│               │       ├── 00_original.png
│               │       ├── 01_luminance.png
│               │       ├── 02_background.png
│               │       ├── 03_local_response.png
│               │       ├── 04_enhanced.png
│               │       └── stages.json       # chỉ lưu các bước thực sự được P sử dụng
│               └── overlays/                  # bounding box dự đoán/GT, có nhãn nguồn
│
└── deliverables/
    └── tv3/
        ├── HANDOFF.md                         # P01-P05, lệnh chạy/test, giới hạn
        ├── slide_outline.md                   # nội dung phần slide của Khôi
        └── checklist_acceptance.md            # bằng chứng nghiệm thu theo mã việc
```

**Lưu ý cấu trúc:** `data/`, `run_detectors.py`, `src/`, `configs/` có thể đã tồn tại và không nhất thiết trùng cây trên. KHÔNG tự tạo một cây song song trùng chức năng. `reports/` chứa nội dung viết, nhận xét, bảng/hình đã xác minh; `results/` chứa output do code chạy tự động; `tests/` chứa test thật; `src/` là mã thuật toán. Không lưu ảnh/CSV được sinh ra vào `src/` hoặc `tests/`.

## E. HỢP ĐỒNG I/O BẮT BUỘC — KIỂM TRA TRƯỚC KHI IMPLEMENT

Mở đọc các file THỰC TẾ: `docs/detector_protocol.md`, `docs/p_handoff_contract.md`, `run_detectors.py`, `src/`, `configs/detector_*.json`; liệt kê:

1. Các đối tượng/class nhận vào: đường dẫn hay `ndarray`, RGB/BGR/grayscale, uint8/float, H×W×C, resize/letterbox, có các metadata gì.
2. ID ảnh lấy từ đâu, danh sách ảnh Dev có cố định không, cách đặt nhãn/đường dẫn XML.
3. Bộ phát hiện A/B/C được chọn làm baseline chính theo tiêu chí nào; backend là traditional CV hay model học máy; weight/config lưu nơi nào.
4. Output dự đoán: box dạng `xyxy`/`xywh`, pixel hoặc normalized, `label`, `confidence`, `image_id`, cách NMS/dedup, thứ tự và định dạng file; xác nhận trước khi viết adapter.
5. Thước đo/khớp nhãn của Tiến: IoU threshold, TP/FP/FN, class-aware, ảnh không có nhãn mục tiêu, score threshold, ảnh trùng dự đoán, trật tự bboxes.
6. Runner/CLI dùng chung đọc P thế nào; owner An phải chấp nhận interface qua P02. **Không tự phát minh CLI cuối**: có thể có CLI nội bộ `run_dev_smoke.py` tạm thời nhưng không thay `run_detectors.py`.

Tạo `docs/proposed_method/interface_mapping.md` với bảng hiện trạng và mapping, ghi rõ điểm nào chưa được xác nhận. Nếu thiếu contract hoặc repo An, dừng tại ranh giới interface và báo blocker; vẫn có thể hoàn thiện tài liệu cơ chế P01 cùng dữ liệu dev.

## F. THỨ TỰ THỰC THI CỤ THỂ

### Phase 0 — AUDIT (làm đầu tiên 04/11)

- Chạy `git status`, `git branch --show-current`, liệt kê cây, xem pyproject/requirements, `python --version`; không sửa code chưa biết.
- Kiểm tra thật các file/weights của An, tóm tắt 3 ca lỗi Development từ `docs/baseline_development.md`/`results/detector_summary/.../report.md` nếu đã được sync.
- Kiểm tra ZIP hoặc dữ liệu giải nén, không động vào Evaluation để tuning. Dùng `scripts/proposed_method/audit_dataset.py` chỉ đọc, nhận diện orphan XML, loại nhãn, kích thước, split overlap, mã hash, zero-GT.
- Xác định các phụ thuộc chưa có (R01/Huy, M01/M02/TV4, B04/An). Báo các blocker trong bảng có mức ưu tiên.
- Kết thúc Phase 0: bảng mapping interface; danh sách dev IDs hợp lệ; đề xuất 1–3 phương án P và đánh đổi; **không công bố thành công metric**.

### Phase 1 — P01 (đến 08/11; PHẢI TRƯỚC P02)

Soạn `docs/proposed_method/P01_theory.md` với các phần:

1. Tác vụ/phạm vi: phát hiện D00/D10/D20 bounding box trên ảnh nhựa, C=độ tương phản thấp; phân biệt độ tương phản với bóng/nhiễu/mờ/kích thước.
2. Hạn chế F: mô tả định tính + dẫn tới ca lỗi baseline cụ thể đã chạy trên Development, tuyệt đối không khẳng định chưa kiểm chứng.
3. Mô tả P rõ từng bước, thứ tự tiền xử lý → detection → postprocess; chỉ rõ **khối xử lý C**, các input/output, công thức và tham số.
4. Cơ chế: định nghĩa đại lượng ảnh, liên hệ point operators/Gaussian/frequency/gradient theo PDF 18,20,23; giải thích tại sao tăng khả năng thấy nứt và vì sao có thể làm nổi texture giả.
5. Phần kế thừa và phần tự sửa: nếu dùng ý tưởng từ nguồn nào thì trích; CLAHE/OpenCV dùng sẵn không phải tính mới.
6. Dự đoán điểm gãy có thể bác bỏ: ví dụ một biến tương phản định lượng C cố định bởi nhóm; ngưỡng/quan hệ kỳ vọng và lý do; viết ngày và commit hash **trước khi chạy P**; nếu chưa định lượng được thì đánh dấu DỰ THẢO, không bịa ngưỡng.
7. Cách đo (metric chung đã chốt), 3 tầng C và tiêu chí kiểm tra; biến gây nhiễu có thể tồn tại.
8. E2 cần tham số gì, tối thiểu 3 giá trị/thuật toán chính; E3 toggle nào; E4 tăng C bằng thao tác nào do Huy và nhóm phê duyệt.
9. Hạn chế và điều kiện mà giả thuyết có thể sai.

Cập nhật `methods_decision.md`, `lecture_mapping.md` và `parameters.md`. Ghi thời điểm P01 được duyệt trong Git; không sửa lại dự đoán nguyên bản sau khi thấy kết quả, chỉ ghi phụ lục bổ sung.

### Phase 2 — P02 (đến 15/11)

- Triển khai module P theo P01 và I/O contract thật. Chỉ thay đổi chức năng thuộc P. Giữ baseline weights/thresholds/pipeline giống nhau khi kiểm chứng đóng góp riêng của khối P; nếu buộc huấn luyện lại detector, ghi nhận biến này là một yếu tố gây nhiễu và thiết kế phép so sánh phù hợp.
- Implement `enable_c_block` trong `enhancement.py` hoặc API tương đương. `OFF` trả ảnh downstream về đường đi baseline tương ứng với cùng kích thước, dtype, kênh; `ON` áp dụng đúng P. Không vô tình thay backend, NMS, thang ảnh hay random seed.
- Tất cả tham số đọc từ JSON/dataclass có validate miền và lưu snapshot; không hard-code đường dẫn máy An.
- Giải quyết chính xác ảnh 540/600/1024, box scale/letterbox, RGB/BGR, empty input và ảnh không có target.
- Chạy smoke trên 3+ ảnh **Development** thuộc nhiều tầng, ghi lệnh chạy, config, ID ảnh, duration, log lỗi; kiểm tra output contract.
- Giao `src/proposed_method` và cấu hình sớm để An tích hợp B04; nếu interface chưa xác nhận thì đóng gói adapter nhỏ + tài liệu mapping, KHÔNG tự sửa code An.

### Phase 3 — P03 (đến 15/11)

- Xuất ảnh trung gian thật theo mỗi bước chính trên ít nhất một nhóm ảnh Development tiêu biểu, không chỉ ảnh cuối. Ví dụ `00_original`, `01_luminance`, `02_background`, `03_local_response`, `04_enhanced`, và overlay sau detector; bỏ các stage không có trong P thật.
- Cùng image ID và cùng crop/shape hoặc ghi rõ phép resize; lưu `stages.json` gồm config, range trước/sau, dtype, timestamp/run_id, backend version.
- Test toggle `OFF/ON`: input same, detector same, metric same, seed same; chỉ khác đúng c-block, có test chứng minh `OFF` là đường baseline kỳ vọng.
- Xuất bảng tên/định nghĩa/miền tham số, tác động dự kiến; gửi Tiến đủ thông tin để sweep E2 và Đạt để chạy E3.

### Phase 4 — P04 (đến 19/11)

- Cùng Tiến chạy E2 trên **Development**, chọn tham số theo metric đã chốt. Tối thiểu 3 giá trị của >=1 tham số quan trọng cho mỗi kỹ thuật chính trong pipeline P; không cố nhồi nhiều tham số không có ý nghĩa.
- Cùng Đạt kiểm tra E3 thử nghiệm trên Dev: full P vs ablate c-block; dữ liệu, backend, weight, scoring, threshold giống nhau. Nếu metric không giảm như giả thuyết thì ghi thẳng cơ chế chưa được chứng minh.
- Cùng Huy thống nhất phép tăng C có kiểm soát cho E4 và tiêu chí failure **trước khi chạy E4**; không lấy kết quả Evaluation để điều chỉnh lý thuyết.
- Sửa lỗi theo Development, xác nhận `git commit`, `config hash`, dependency version, data manifest hash, cách chạy. **Freeze** P và tham số trước khi An/Đạt/Huy đánh giá chính thức.
- Cấm Codex tự mở/run Evaluation để tìm bộ thông số tốt nhất. Nếu có lệnh `Evaluation`, phải chờ nhóm chốt và quyền chủ trì chỉ định.

### Phase 5 — P05, Q03

- `reports/proposed_method/method_section.md`: phần cơ sở lý thuyết + phương pháp, quy trình, sơ đồ, giả thiết, điểm gãy dự đoán, nguồn IEEE.
- `development_observations.md` và `failure_analysis.md`: chỉ số/hình từ run đã xác minh, ghi rõ đây là **Development**. Không đổi nhãn thành `Evaluation`.
- `figures_manifest.md`: nguồn ảnh, run_id, image_id, caption, bước chính, nguyên nhân được quan sát và hạn chế.
- `deliverables/tv3/HANDOFF.md`: module, lệnh cài/chạy, tests, config, toggle, phụ thuộc, người bàn giao/nhận, blockers còn lại.
- `slide_outline.md`, `docs/proposed_method/qna.md`: ngắn gọn nêu C→F→P→cơ chế→dự đoán→E2/E3/E4→giới hạn. Khi có báo cáo chính thức, cập nhật số liệu người chạy xác nhận.
- Đạt ghép báo cáo/slide chung, Huy hoàn thiện root README; Khôi hỗ trợ nội dung của mình, không sửa thay toàn bộ.

## G. TEST PLAN BẮT BUỘC CHO MODULE P

Thực hiện pytest cho những nhóm sau (nếu có module đã có, tái sử dụng, không trùng lặp):

1. `test_dataset_manifest.py`: đúng 63/27, 21/9 mỗi tầng, không ID trùng, ảnh+XML khớp split, bản split giữ nguyên, audit cảnh báo orphan original XML `Japan_000225.xml` trong tầng trung bình.
2. `test_xml_target_labels.py`: chỉ D00/D10/D20 là target; xử lý nhãn D40/D43/D44/D50, zero-target, XML thiếu field/bbox lỗi, box nằm trong kích thước ảnh. **Không tự loại bỏ ảnh zero-target.**
3. `test_image_shapes.py`: 540×540, 600×600, 1024×1024, BGR/RGB, grayscale nếu contract cho phép, input invalid, map box sau resize/letterbox, dtype/range.
4. `test_config_validation.py`: sigma > 0, epsilon > 0, kernel hợp lệ, gain/weight trong miền đã định nghĩa, JSON thiếu/thừa khóa xử lý rõ ràng, config snapshot bất biến trong run.
5. `test_image_ops.py`: ảnh hằng không NaN/Inf/chia 0; float/uint8 clip đúng; biên ảnh/border handling xác định; synthetic toy ảnh dùng CHỈ trong unit test để kiểm tra logic, **không tính điểm học thuật**.
6. `test_enable_disable_identity.py`: OFF bypass đúng khối, cùng backend/weights/thresholds, đầu vào downstream so với baseline đạt điều kiện equality hoặc sai số số học được giải thích; ON có tác động kiểm soát được.
7. `test_detector_contract.py`: mỗi prediction có image_id/class/box/confidence đúng schema thực tế, tọa độ hợp lệ, không box NaN/outside range, empty predictions không crash.
8. `test_intermediate_artifacts.py`: on/off lưu các stage tồn tại, cùng ID, file mở được, stage metadata/caption khớp, không sinh ảnh rỗng, không ghi đè run khác.
9. `test_dev_smoke.py`: chạy input ảnh thật từ Development và verify inference không crash; skip có giải thích nếu thiếu weights/dependencies; không thay skip bằng hardcoded pass.
10. `test_reproducibility.py`: cùng config, seed, sample, weights cho đầu ra như nhau trong sai số xác định; config và run manifest có commit/hash; so sánh run độc lập.

**Mệnh lệnh khuyến nghị sau khi code đã được tạo:**

```bash
python -m pytest -q tests/proposed_method
python scripts/proposed_method/audit_dataset.py --help
python scripts/proposed_method/run_dev_smoke.py --help
python scripts/proposed_method/export_intermediates.py --help
python scripts/proposed_method/verify_ablation.py --help
```

Không báo 100% pass trước khi chạy. Nếu thiếu file weights của An/runner Tiến, unit test độc lập vẫn chạy và integration test báo `blocked`/`skipped` có lý do cụ thể; không bịa metric/ảnh/result.

## H. QUY ƯỚC RESULT, REPORT, VÀ MINH CHỨNG

- `results/proposed_method/development/<run_id>` là output sinh ra theo mỗi run, **không bao giờ ghi đè**. Tất cả metric phải có nguồn là evaluator chung của Tiến sau khi được xác nhận; nếu chưa có metric thì chỉ lưu prediction + ảnh trung gian, `summary_by_contrast.csv` không được tạo với trị số giả.
- `run_manifest.json`: thời gian UTC+TZ, git commit, data manifest checksum, code/config checksum, dataset split=`Development`, model/backend weights hash hoặc lý do không có, environment package versions, params, seed, stage enable_c_block, lệnh chạy.
- `per_image.csv` nên có image_id, stratum, n_gt_target, n_pred_target, TP/FP/FN hoặc metric tương ứng khi evaluator sẵn; không tự đặt công thức metric khác với TV4.
- `summary_by_contrast.csv` phải có n_images, metric theo 3 tầng, chia rõ low/medium/high và P ON/OFF khi có phép chấm đáng tin cậy.
- `reports/proposed_method/` viết lý giải, không tính từ ảnh thủ công và không mượn số chưa kiểm chứng.
- `deliverables/tv3/checklist_acceptance.md`: mỗi P01–P05/Q03 có `status`, đường dẫn file commit/run minh chứng, reviewer, blockers. **Chỉ người kiểm tra tick Duyệt trên Sheet**; Khôi cập nhật E/J/K, không sửa cột G tự tính.

## I. TIÊU CHÍ NGHIỆM THU (DEFINITION OF DONE)

| Mã | Điều kiện bắt buộc trước khi gọi hoàn thành |
|---|---|
| P01 | File lý thuyết có C/F/P, cơ chế và công thức, nguồn, phần mới, metric, dự đoán điểm gãy có timestamp/commit trước chạy; đối chiếu R01 nếu đã có |
| P02 | P chạy thật trên Development; detector I/O contract đúng; code unit tests pass; báo lệnh chạy và log |
| P03 | Có ảnh trung gian từ ảnh thật, metadata config, toggle đúng khối C, tests on/off chứng minh điều kiện giữ nguyên |
| P04 | Hỗ trợ E2–E4 trên Development, sweep/ablation có bằng chứng hợp lệ; P code/weights/config khóa và giao người phụ trách |
| P05 | Sơ đồ, phần báo cáo, hình, nguồn IEEE và slide outline có thể tích hợp; số liệu đúng nguồn, không giả |
| Q03 | Chuẩn bị thuyết trình và QA về P, data/metric/E1–E4; cập nhật sau diễn tập thật |
| YC06 | Giảng giải được đại lượng ảnh, lý do P xử lý C, sự khác biệt với baseline, giới hạn và quy định về pretrained/black-box |

## J. QUY TẮC BẢO VỆ DỮ LIỆU VÀ PHỐI HỢP

1. Không đổi `Evaluation` thành `Development`, không dùng ảnh Evaluation hay nội dung nhãn của nó để chọn tham số, thiết kế tính năng hay chọn ảnh minh họa nhằm tối ưu P. `audit_dataset.py` chỉ có thể xác nhận split path/đếm ID, không được đưa kết quả Evaluation vào pipeline phát triển.
2. Không tạo ảnh tổng hợp để làm thí nghiệm E1–E4; ảnh tổng hợp được phép ở `tests/fixtures/` để kiểm tra toán học đơn vị, gắn nhãn rõ ràng.
3. Không chỉnh sửa ground truth, XML, tên ảnh, split để giúp metric tăng; nếu phát hiện lỗi ghi issue cho Đạt quyết định.
4. Không dùng ảnh CLAHE tham khảo làm input 'raw', và không gắn nhãn tăng chất lượng tương đương tăng detection accuracy khi chưa đo.
5. Không sửa `run_detectors.py`, code baseline, metric, runner của người khác nếu chưa thống nhất và chưa có test hồi quy.
6. Không dùng `eval` hay lệnh hệ thống nguy hiểm, không hardcode path `D:\...`; mọi paths đi qua config/CLI.
7. Dùng test thật, không `assert True`, không test trên data fake để giả vờ E2/E3/E4, không đánh tráo báo cáo Development sang Evaluation.
8. Nếu độ chính xác của P không hơn baseline, vẫn báo trung thực, phân tích cơ chế và trường hợp thất bại; không chỉnh sau khi nhìn Evaluation.
9. Giữ repo hiện có; không xóa hoặc rename hàng loạt. Trước mỗi sửa lớn dùng git diff, test hiện hữu, rồi mới patch nhỏ.

## K. ĐẦU RA MÀ CODEX PHẢI TRẢ VỀ SAU MỖI PHASE

```
PHASE: 0 | 1 | 2 | 3 | 4 | 5
DONE:
  - danh sách việc thực sự đã làm
FILES CREATED/MODIFIED:
  - đường dẫn, lý do
COMMANDS EXECUTED:
  - lệnh + exit code
TESTS:
  - số passed/failed/skipped, lỗi nguyên văn hoặc nguyên nhân
REAL DEVELOPMENT OUTPUTS:
  - image IDs/run_id, đường dẫn ảnh/CSV (nếu có)
BLOCKERS:
  - thiếu input nào, cần An/Tiến/Đạt/Huy cung cấp gì
HANDOFF:
  - link/file nào giao cho ai
NEXT:
  - đúng bước tiếp theo trong dependency graph
```

**Bắt đầu ngay:** Phase 0, kiểm tra repo, contract và ZIP; sau đó hoàn thành P01 bằng lập luận, lựa chọn P và lưu trước code. Không được tuyên bố đã hoàn thành bất kỳ pha nào trước khi có code/file/run minh chứng.
