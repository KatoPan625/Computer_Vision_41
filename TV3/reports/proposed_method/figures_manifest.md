# Danh mục hình P05 và nguồn minh chứng

## Danh mục hiện hành — 14/11/2026

**P05 sẵn review kỹ thuật, chưa nghiệm thu chính thức.** Production đã khóa theo [P_LOCK](../../docs/proposed_method/P_LOCK.md): clip2/grid8/r8/input640, Full ON, cutoff 0.30, checkpoint SHA256 `972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e`. Ngày khóa: **13/11/2026**, theo [leader xác nhận](https://github.com/KatoPan625/Computer_Vision_41/issues/11#issuecomment-6879378184). **Khóa sau E1, không chọn lại theo Evaluation.** Trạng thái chờ khóa ở mục lịch sử bên dưới đã được thay thế.

Tám PNG A01–A08 giữ nguyên byte/hash của preview 08/11. Gói hiện có thêm metadata nguyên byte, năm PNG Japan_000345 và một NPZ excerpt. Tổng cộng **13 PNG P03**; bảy file bổ sung đã được commit trong PR #20. Không chạy lại model/export để tạo minh chứng. Đọc [bàn giao P02/P03](../../deliverables/TV3_to_TV2_20261108_BAN_GIAO.md) và [index ánh xạ/hash](../../deliverables/TV3_to_TV2_20261108_verification.json), trường `current_review_20261114.p03_shareable`.

Metadata chia sẻ: [P03_metadata_20261108.json](../../deliverables/p05/assets/P03_metadata_20261108.json), SHA256 `8cd75f0cbef506de10aa6e1607e0fcb83f0188fbc6496286f4c8d21643d87c03`. Metadata vẫn giữ đường máy xuất và liệt kê cả 30 artifact lịch sử; không có nghĩa tất cả được kèm gói nhỏ. Khi nhận/biên tập dùng đường `assets/` dưới đây, không dựa vào cache riêng.

| Mã bổ sung | File tại `TV3/deliverables/p05/assets/` | Ngữ nghĩa |
|---|---|---|
| A09 | `Japan_000345_l_before.png` | L uint8 gốc, 600×600, Development inner-validation |
| A10 | `Japan_000345_l_after.png` | L sau CLAHE, cùng thang uint8, 600×600 |
| A11 | `Japan_000345_letterbox_bgr.png` | BGR sau LetterBox, 640×640, trước RGB/CHW/float01 |
| A12 | `Japan_000345_gate_h.png` | Trung bình kênh gate theo H, thang [0,1] → [0,255] |
| A13 | `Japan_000345_gate_w.png` | Trung bình kênh gate theo W, cùng quy tắc hiển thị |
| T01 | `Japan_000345_tensor_excerpt.npz` | Array thật giữ dtype từ NPZ 08/11: full gates và lát cắt input/P3/P4/P5/LAB; không phải full tensor NPZ |

T01 SHA256 `e6fe95320e343d8abb7284c6adec2a87fb7a5d20a51bb90daa8a0388ef5c745b`. Chỉ số lát cắt, shape, dtype và equality với source có trong index bàn giao; mở bằng `numpy.load(..., allow_pickle=False)`. Không suy tensor/gate thành mask nứt, chất lượng detection hoặc giải thích nhân quả.

| Nơi dùng hiện hành (26/11/2026) | Nội dung |
|---|---|
| DOCX (7 hình) | Pipeline (Hình 1), cặp L A03/A04 (Hình 2), cặp P3 A07/A08 (Hình 3), hình khảo sát độ nhạy E2 CLAHE 3 mức `Japan_000070_clahe_3levels_pipeline.png` (Hình 4) và CA 3 mức `Japan_000091_ca_r4_r8_r16_pipeline.png` (Hình 5) |
| PPTX slide 1–2 | Raw A01 (Slide 1); cặp L A03/A04 (Slide 2) |
| PPTX slide 3–4 | Sơ đồ CA (Slide 3) và sơ đồ pipeline P (Slide 4) |
| PPTX slide 5–6 | Khảo sát độ nhạy E2: bảng + hình CLAHE 3 mức (Slide 5) và CA `r=4/8/16` kèm giới hạn điều kiện train (Slide 6) |
| PPTX slide 7 | Hai bảng E1/E3 native từ CSV/manifest đã có |
| PPTX slide 8 | Cấu hình khóa, đóng góp TV3 và kết quả E4 thực đo (`α* = 0.25` cùng tuyến A) |
| Assets để biên tập | A02, A05/A06, A09–A13/T01 và 7 hình trong `TV3/deliverables/e2_parameter_survey/figures/` |

[Checklist hiện hành](../../deliverables/p05/checklist_acceptance.md) và `current_review_20261114` trong [inventory](../../deliverables/p05/evidence_inventory.json) ghi kiểm Office/hash hiện tại. [verification_20261109.json](../../deliverables/p05/verification_20261109.json) bên dưới chỉ là biên bản 09/11, không dùng checksum cũ để xác nhận Office mới.

## Danh mục và kiểm lịch sử ngày 09/11/2026

Các mục 1–5 dưới đây giữ nguồn/hash/caption đã ghi ngày 09/11. Vị trí slide 5 và số ảnh nhúng của bản đó là lịch sử; dùng bảng hiện hành ở trên khi ghép bản mới.

Khôi, TV3, 09/11/2026. Danh mục phục vụ ghép báo cáo và sáu slide; trạng thái `P05_VERIFIED_DRAFT_PENDING_P04`. Mã hình dưới đây dùng để truy vết, độc lập với số hình cuối do Đạt biên tập. Nguồn máy đọc được là [evidence_inventory.json](../../deliverables/p05/evidence_inventory.json).

## 1 Phạm vi và nguồn chung

- Tám PNG là bản sao nguyên byte của **ảnh minh họa P03 đã có**, không sao chép file dataset raw/derived, XML hoặc checkpoint. Chỉ dùng ảnh Development. P05 không chạy lại train, inference, evaluator hay E1–E4 để tạo các hình này.
- Preview nguồn: `TV3/.cache/acceptance_fc1p4xis/development_check/p03_preview/`; nhận diện lượt export bằng `acceptance_fc1p4xis/development_check`, gắn với run train `20261107T184550+0700`.
- Metadata gốc: `TV3/.cache/acceptance_fc1p4xis/development_check/p03_preview/metadata.json`, tạo lúc `2026-11-08T15:07:38.540202+07:00`, SHA256 `8cd75f0cbef506de10aa6e1607e0fcb83f0188fbc6496286f4c8d21643d87c03`.
- Metadata ghi `status=trained`, `split=Development`, `preprocessing_implementation=tv3-numpy-clahe-v1`; `accuracy_metrics_computed=false`, `predictions_exported=false`. Nhãn trained chỉ liên hệ preview với checkpoint thật, không phải nghiệm thu hiệu quả detection.
- Checkpoint tham chiếu: `TV3/results/p02_finetune/20261107T184550+0700/training/best.pt`, 44,774,115 byte, SHA256 `972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e`. Run07/11 train bằng **OpenCV CLAHE**. Preview08/11 dùng **NumPy CLAHE hiện tại** trên checkpoint đó; bằng chứng tương đương Development không đổi nguồn gốc run thành train NumPy.
- Metadata/source đã ghi và phép so sánh cũ cho phép mô tả tương thích trong miền đã kiểm. Không suy bit-exact trên mọi ảnh/máy hoặc P cải thiện detection. Checkpoint chỉ được kiểm byte/hash trong P05, không nạp model mới.
- Bản transport đã có trong `TV3/deliverables/TV3_to_TV2_20261108.zip`, nhánh `TV3_to_TV2_20261108/evidence/clahe_opencv_numpy/p03_preview/`. ZIP không thay xác nhận An tiếp nhận B04 hoặc khóa P04 cuối.

## 2 Tác vụ và cấu hình chung

Input của P là raw BGR uint8 H×W×3; đầu ra detection là bbox XYXY 0-based half-open trên ảnh gốc, class0/1/2=D00/D10/D20 và scores. Tám PNG dưới đây không có GT/prediction overlay. CLAHE xử lý L đúng một lần trước resize; CA nằm riêng nhánh P3, node22 từ node15, Detect23 nhận [22,18,21], giữ đường PAN15→16/P4/P5.

| Trường | Giá trị của preview | Miền / cách hiểu |
|---|---|---|
| clip_limit | 2.0 | Hữu hạn >0; production khóa2; khảo sát inference1/2/4 chưa chứng minh tối ưu |
| tile_grid_size | (8,8) | Hai số nguyên dương, số ô mỗi chiều; không phải ô8×8pixel |
| reduction | 8 | Số nguyên >0; với P3 C=128, m=max(8,128//r)=16; đổi r cần checkpoint tương thích |
| imgsz | 640 | Số nguyên ≥32, chia hết32; P3/P4/P5 80/40/20 tại input này |
| enable_c_block / enable_clahe / enable_ca | true / true / true | Cả tám hình thuộc full ON, không minh họa bốn chế độ E3 |
| Inference contract | floor0.001, class-aware NMS IoU0.5, max100 | Không dùng các hình để suy TP/FP/FN; floor khác cutoff P/R/F1 đã khóa0.30 |

Japan_000087 thuộc train, 1024×1024. Japan_000070 và Japan_000345 thuộc val, 600×600; đây là inner-validation đã dùng chọn epoch, không phải tập test độc lập. Japan_000345 là zero-target đối với D00/D10/D20 theo báo cáo P02; không có nghĩa ảnh không có bất kỳ hư hỏng nào.

## 3 Từng PNG, đường nguồn và SHA256

Kiểm lịch sử ngày09/11: cả tám asset P05 và tám PNG preview nguồn đều khớp SHA256 trong inventory; không ghi lại hoặc sửa ảnh nguồn. Kích thước pixel PNG cũng được đọc từ header. `original_shape` trong inventory là kích thước ảnh đầu vào, không phải shape của mọi stage.

### A01 — Japan_000070 / raw_bgr

- `image_id=Japan_000070`, `partition=val`, `split=Development`, `training_run_id=20261107T184550+0700`; cấu hình chung ở mục2.
- Asset P05: `TV3/deliverables/p05/assets/Japan_000070_raw_bgr.png`.
- Preview nguồn chính xác: `TV3/.cache/acceptance_fc1p4xis/development_check/p03_preview/Japan_000070/raw_bgr.png`.
- SHA256 của cả bản nguồn và bản P05: `56249418b17625499d0eac44b3d8eef7f3adcb5c6bb0afd696cd653e6c3dabe8`.
- Ngữ nghĩa: Ảnh BGR đã decode, xuất PNG giữ nguyên pixel của preview; không có box.

### A02 — Japan_000070 / output_bgr

- `image_id=Japan_000070`, `partition=val`, `split=Development`, `training_run_id=20261107T184550+0700`; cấu hình chung ở mục2.
- Asset P05: `TV3/deliverables/p05/assets/Japan_000070_output_bgr.png`.
- Preview nguồn chính xác: `TV3/.cache/acceptance_fc1p4xis/development_check/p03_preview/Japan_000070/output_bgr.png`.
- SHA256 của cả bản nguồn và bản P05: `fa17ce4df2e66d12a84d06ce3594ac00483d18f7df6fce8eabdc7fc60099f70b`.
- Ngữ nghĩa: BGR sau CLAHE trên L và chuyển lại từ LAB; chưa phải kết quả detection.

### A03 — Japan_000087 / l_before

- `image_id=Japan_000087`, `partition=train`, `split=Development`, `training_run_id=20261107T184550+0700`; cấu hình chung ở mục2.
- Asset P05: `TV3/deliverables/p05/assets/Japan_000087_l_before.png`.
- Preview nguồn chính xác: `TV3/.cache/acceptance_fc1p4xis/development_check/p03_preview/Japan_000087/l_before.png`.
- SHA256 của cả bản nguồn và bản P05: `fd2a395b7fdb51755a5c1c287451c35e2b48e1e559701afea0f5e0c13281cccc`.
- Ngữ nghĩa: Kênh L trước CLAHE, hiển thị giá trị uint8 gốc, không auto-normalize.

### A04 — Japan_000087 / l_after

- `image_id=Japan_000087`, `partition=train`, `split=Development`, `training_run_id=20261107T184550+0700`; cấu hình chung ở mục2.
- Asset P05: `TV3/deliverables/p05/assets/Japan_000087_l_after.png`.
- Preview nguồn chính xác: `TV3/.cache/acceptance_fc1p4xis/development_check/p03_preview/Japan_000087/l_after.png`.
- SHA256 của cả bản nguồn và bản P05: `ce1557d9d0307831fc650b9309586ec541dbaafb2b7e544ba85f75df395d3ed8`.
- Ngữ nghĩa: Kênh L sau CLAHE, cùng thang uint8 với l_before; không phải ảnh phân đoạn.

### A05 — Japan_000345 / raw_bgr

- `image_id=Japan_000345`, `partition=val`, `split=Development`, `training_run_id=20261107T184550+0700`; cấu hình chung ở mục2.
- Asset P05: `TV3/deliverables/p05/assets/Japan_000345_raw_bgr.png`.
- Preview nguồn chính xác: `TV3/.cache/acceptance_fc1p4xis/development_check/p03_preview/Japan_000345/raw_bgr.png`.
- SHA256 của cả bản nguồn và bản P05: `fc3d65589811dc329ca260b8bd0e27d0dda98269a21c9c40db983fd5334f5305`.
- Ngữ nghĩa: Ảnh BGR đã decode, xuất PNG giữ nguyên pixel của preview; không có box.

### A06 — Japan_000345 / output_bgr

- `image_id=Japan_000345`, `partition=val`, `split=Development`, `training_run_id=20261107T184550+0700`; cấu hình chung ở mục2.
- Asset P05: `TV3/deliverables/p05/assets/Japan_000345_output_bgr.png`.
- Preview nguồn chính xác: `TV3/.cache/acceptance_fc1p4xis/development_check/p03_preview/Japan_000345/output_bgr.png`.
- SHA256 của cả bản nguồn và bản P05: `11be40ab8317a55dd286580b2801728a87d7680877087222aa8d7690c51a43b1`.
- Ngữ nghĩa: BGR sau CLAHE trên L và chuyển lại từ LAB; chưa phải kết quả detection.

### A07 — Japan_000345 / p3_before_ca

- `image_id=Japan_000345`, `partition=val`, `split=Development`, `training_run_id=20261107T184550+0700`; cấu hình chung ở mục2.
- Asset P05: `TV3/deliverables/p05/assets/Japan_000345_p3_before_ca.png`.
- Preview nguồn chính xác: `TV3/.cache/acceptance_fc1p4xis/development_check/p03_preview/Japan_000345/p3_before_ca.png`.
- SHA256 của cả bản nguồn và bản P05: `9873478079531427600da440a6bdec8abe8854e8e0633722139c402b38aec7e0`.
- Ngữ nghĩa: mean(abs(feature), channel) của P3 trước CA; feature128×80×80 → PNG80×80.

### A08 — Japan_000345 / p3_after_ca

- `image_id=Japan_000345`, `partition=val`, `split=Development`, `training_run_id=20261107T184550+0700`; cấu hình chung ở mục2.
- Asset P05: `TV3/deliverables/p05/assets/Japan_000345_p3_after_ca.png`.
- Preview nguồn chính xác: `TV3/.cache/acceptance_fc1p4xis/development_check/p03_preview/Japan_000345/p3_after_ca.png`.
- SHA256 của cả bản nguồn và bản P05: `b5cfd8a663b448aa183d6fe58366da84892d86c7366b3b4630bdb94af9a1068f`.
- Ngữ nghĩa: mean(abs(feature), channel) của P3 sau CA; cùng thang tuyến tính với trước CA.

## 4 Nhóm hình, caption và nơi dùng

| Mã truy vết | Hình và caption đề nghị | Nơi dùng đã dự kiến |
|---|---|---|
| F01 | **Pipeline P hiện tại.** Raw BGR → LAB/L CLAHE NumPy → BGR → resize/LetterBox → RGB/CHW/float01 → YOLOv8-s; P3→CA→Detect, P4/P5 giữ nguyên. Sơ đồ tác giả từ code, không phải output chạy hay số liệu. | method_section Hình1; DOCX; PPTX slide4 bằng sơ đồ native |
| F02 | **Coordinate Attention trên P3.** Pool riêng theo W/H, ghép descriptor, Conv1×1/BN/Hardswish, tách và tạo hai gate sigmoid; Y=X×a^h×a^w. Cơ chế kế thừa Hou và cộng sự, hình do TV3 dựng từ code. | Sơ đồ phụ để biên tập; PPTX slide3 bằng sơ đồ native |
| F03 | **Japan_000070 — raw và BGR sau CLAHE, Development val, 600×600.** A01/A02 cùng ID và hình học, clip2/grid8. Minh họa đổi tương phản có thể làm nổi cả tín hiệu và texture, không xác nhận ca TP/FN hoặc P tốt hơn. | PPTX slide1 dùng riêng A01 raw; A02 giữ làm hình phụ cho biên tập, không nhúng trong DOCX |
| F04 | **Japan_000087 — L trước/sau CLAHE, Development train, 1024×1024.** A03/A04 dùng thang uint8 gốc và preview NumPy08/11. Đây là mẫu train minh họa phép đổi mức sáng, không phải kiểm độc lập. | method_section Hình2; DOCX; PPTX slide2 |
| F05 | **Japan_000345 — raw và BGR sau CLAHE, Development val, 600×600.** A05/A06 là ảnh zero-target của ba lớp mục tiêu; không có matching hoặc box dự đoán để kết luận FP. | PPTX slide5; giữ ảnh riêng để biên tập, không nhúng trong DOCX |
| F06 | **Japan_000345 — P3 trước/sau CA, Development val, full ON.** A07/A08 hiển thị mean(abs(feature), channel), cùng thang tuyến tính [0,0.6510775089263916] cho cặp này. Feature là biểu diễn của model, không phải ảnh phục hồi, crack mask hay bằng chứng nhân quả. | method_section Hình3; DOCX; PPTX slide5 |

Các cặp trước/sau được đặt cạnh nhau khi biên tập. Giữ ID/partition/stage và cùng vùng ảnh; nếu crop/resize để trình bày phải ghi rõ trong caption và không thay file gốc. Hình P3 dùng chung scale trong cùng ID; không so độ sáng tuyệt đối giữa các ID có scale khác nhau. Các hình hiện có đều full ON, không gán cho ca_off/clahe_off/both_off.

## 5 Sơ đồ tác giả và kiểm cuối

| Artifact sơ đồ | Cơ sở dựng | Kiểm cuối P05 |
|---|---|---|
| `TV3/deliverables/p05/assets/pipeline.svg` và `pipeline.png` | `preprocessing.py`, `detector.py`, `training.py`; graph/config hiện tại | Đã xem render, kiểm hash; SHA256 trong biên bản kiểm cuối |
| `TV3/deliverables/p05/assets/coordinate_attention.svg` và `coordinate_attention.png` | `attention.py`, CA paper/code tác giả trong references.md | Đã xem render, kiểm hash; SHA256 trong biên bản kiểm cuối |

SVG là sơ đồ do tác giả dựng, PNG là bản render để ghép tài liệu. Chúng không lấy từ dataset và không có image_id/run thí nghiệm. [Biên bản kiểm cuối](../../deliverables/p05/verification_20261109.json) ghi checksum bốn file sơ đồ và kết quả xem từng trang DOCX/slide PPTX. Các phép kiểm này không thay nghiệm thu khoa học hoặc việc thử bằng Word/PowerPoint desktop.

Không tái dùng contact sheet cũ ở `TV3/results/p03_review/20261107T174258+0700/final/` làm feature đã học: các contact sheet đó dựa trên checkpoint technical_only. Danh mục này chỉ dùng tám PNG trained preview08/11 có truy vết ở trên.

Nguồn diễn giải: [method_section.md](method_section.md), [development_observations.md](development_observations.md), [references.md](references.md), [P02 fine-tune](P02_finetune_20261107.md), [biên bản kỹ thuật08/11](technical_acceptance_20261108.md). Production/cutoff đã khóa theo P_LOCK; E1, E2 (CLAHE + CA độ nhạy), E3 và E4 đều đã có kết quả thực đo trên `main`. Hình minh họa không thay thế kiểm định định lượng.
