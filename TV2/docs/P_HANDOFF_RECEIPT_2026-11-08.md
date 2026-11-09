# Nhận gói Khôi và kiểm P trên Development — 08/11/2026

## Kết quả tiếp nhận

Đã tìm và nhận `D:\Downloads\deliverables.zip` vào thư mục mới `results/tv2_p_handoff_20261108/`. Giữ nguyên file tải xuống, source hiện hành, dữ liệu/split và artifact lịch sử. Gói có checkpoint trained thật, nguồn/hash pretrained, config/result/history/log, manifest,8 source lúc train và bằng chứng CLAHE/P03. Không còn vướng thiếu weights/log để chạy phần tiếp nhận P của TV2.

**Đã kiểm kỹ thuật B04:** load bundle nguyên bytes, class/tọa độ/cấu hình, suy luận đủ63 ảnh Development, suy luận lặp độc lập, đối chiếu với tác giả và bộ metric TV4. **Chưa nghiệm thu toàn bộ B04/TV2:** ngưỡng P mới là đề xuất chờ Tiến xác nhận, protocol/evaluator và bản P cuối còn cần nhóm khóa; E1 chưa được phép chạy.

## Integrity và provenance

| Đối tượng | Kết quả |
|---|---|
| Outer ZIP | SHA256 `c73c26c85451afeec2391e1be72f8d6074af33c3a9271bbad0e8f98637353412` |
| Inner ZIP TV3_to_TV2 | SHA256 `0c7f1a1848ecbf9efc82adf0608dbe493fd7611cfebbf2dd5bf7f5f27e83ccb2`, khớp file checksum |
| SHA256SUMS | 117/117 file khớp; manifest kiểm115/115 bản sao đúng size/hash |
| best.pt | 44.774.115bytes; SHA256 `972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e` |
| Pretrained | 22.588.772bytes; SHA256 `1f47a78bf100391c2a140b7ac73a1caae18c32779be7d310658112f7ac9aa78a`, khớp provenance |
| Source lúc train | 8/8 file archive khớp training_config; manifest/P01 khớp hash |
| Source hiện tại trong gói | TV2 dependency và TV3 src/scripts/configs trùng checkout;4 inference source trùng Git HEAD |
| P03 | 30/30 artifact và8/8 source hash khớp metadata |

Đã kiểm archive path traversal, symlink, tên trùng khác hoa/thường và thành phần Evaluation trước khi giải nén. Không có Evaluation trong gói. Chỉ giải nén vào thư mục mới dưới results; không ghi đè TV2/TV3 bằng source trong ZIP. Không cài lại môi trường hoặc chạy script đóng gói của tác giả.

History20 epoch,240 optimizer steps, loss hữu hạn; log/config/resolved args/result/lệnh train nhất quán. Split45train/18validation trùng danh sách TV2, không giao nhau. Best epoch20 có AP50 cao nhất; quy tắc hòa chọn epoch sớm. Bundle khai `trained`, EMA_FP32, epoch20/240steps, class D00/D10/D20 đúng thứ tự; strict load thành công.

Đây là kiểm tính nhất quán artifact và tái lập inference/metric, chưa phải tái huấn luyện độc lập hoặc chứng minh toàn bộ lịch sử train. `last.pt` không được gửi; khai báo cùng hash với best được giữ trong metadata. Archive8file không phải một môi trường lịch sử hoàn chỉnh. `training_provenance_verified=false` trong run_config của loader vẫn là trạng thái tự động; kết quả audit thủ công nằm riêng trong receipt, không sửa bundle để đổi trường này.

## Tái kiểm preprocessing và suy luận

- Checkpoint07/11 được train với OpenCV CLAHE; hiện tại TV3 dùng CLAHE NumPy. Kiểm lại cả63 ảnh Development ở clip2/grid8: **pixel BGR khớp tuyệt đối, max delta0**, ảnh raw không bị sửa. Ba raw PNG P03 khớp ảnh nguồn decode. Không suy kết quả này thành bảo đảm mọi ảnh/máy/clip đều bit-exact; clip1/4 trong gói mới được kiểm integrity bằng chứng tác giả.
- Hai process CLI độc lập suy luận đủ63 ảnh từ cùng checkpoint, lần đầu P/R/F1 ởconfidence.25, lần sau ởconfidence.30 đề xuất: **mọi list box/class/score bằng nhau chính xác**. Confidence chấm P/R/F1 không thay score floor/NMS/predictions/AP.
- So ba ảnh với dự đoán Linux tác giả: cùng số box, class và thứ tự; max delta tọa độ0.00018310546875pixel, score2.980232238769531e-7. Ghi tolerance cross-platform1e-3pixel/1e-6score vì float32 CPU; kiểm ban đầu1e-4pixel quá chặt và đã dừng đúng ở delta0.000122. Không nhận bit-exact giữa hai hệ điều hành. Hai lượt trên máy An vẫn đòi bằng nhau chính xác.
- AP50 trên18 ảnh validation **0.23004002527912368**, khớp chính xác record train của Khôi. Backend TV4 pycocotools đối chiếu cả3partition P; mọi trường chung khớp trong1e-12, max delta5.551115123125783e-17. TV2 vẫn giữ backend pycocotools bắt buộc; lỗi fallback TV4 trong [review trước](TV2_TEAM_UPDATE_2026-11-08.md) chưa được sửa.
- `ensure_data` kiểm lại63 ảnh/XML, nhãn/pixel/YAML/split dẫn xuất trước/sau các lượt CLI. Không đọc/chạy dataset Evaluation, không crop GT và giữ đủ ảnh âm.

## Kết quả Development và đề xuất confidence

P thử cùng12 ngưỡng và quy tắc A/B/C: tối đa micro-F1 trên18 inner-validation, hòa lấy cutoff cao hơn. Kết quả đề xuất **0.30**, chưa được Tiến xác nhận/khóa. Config runtime có `p_confidence_status=proposed_pending_Tien_confirmation`. Không thay config A/B/C hoặc chọn riêng ngưỡng theo tầng.

| Model | Confidence | AP50 | AP50–95 | Precision | Recall | F1 | TP/FP/FN |
|---|---:|---:|---:|---:|---:|---:|---|
| A | .15 | .253881 | .085471 | .750000 | .187500 | .300000 | 3/1/13 |
| B | .05 | .096671 | .019011 | .066667 | .312500 | .109890 | 5/70/11 |
| C | .10 | .168588 | .106915 | .153846 | .250000 | .190476 | 4/22/12 |
| P, đề xuất | .30 | .230040 | .073770 | .600000 | .187500 | .285714 | 3/2/13 |

Ở ngưỡng cố định.25, P có TP3/FP3/FN13, F1.272727; AP không đổi. Với.30, tầng tương phản thấp vẫn TP0/FN3 trên2ảnh dương/6ảnh tổng; low AP50=.112211 do AP dùng cả score dưới ngưỡng P/R/F1. D00 AP50=0, D10=.069307, D20=.620813 trên toàn validation. Chưa có bằng chứng P cải thiện metric chính so với A ở lượt này. A(n) và P(s) khác kiến trúc/freeze nên đây không phải ablation tách riêng CLAHE/CA.

18 ảnh/16GT đã dùng chọn epoch và confidence; validation nhỏ, phân bố lớp theo tầng lệch. **Toàn bộ số này là tuning diagnostics Development, không phải E1.** Không thay ca lỗi Development thành ca lỗi Evaluation, không chỉnh dữ liệu/tầng hoặc train lại để nâng điểm.

## Artifact và lệnh tái chạy

Trong `results/tv2_p_handoff_20261108/`:

- `received/`: ZIP gốc bên trong, checksum và biên bản tác giả; `bundle/TV3_to_TV2_20261108/`: gói giải nén nguyên cấu trúc.
- `integrity.json`, `provenance_audit.json`, `evidence_audit.json`: đối chiếu checksum/config/log/source/P03.
- `preprocessing_comparison.json` + `verify_preprocessing.py`:63ảnh so pixel ở cấu hình train.
- `P_fixed025/`, `P_proposed030_repeat/`: mỗi lượt có63prediction records, overlay/case, metric train/val/all và provenance đầy đủ.
- `P_confidence_trials.csv`, `P_confidence_proposal.json`, `P_proposed_config.json`: khảo sát/đề xuất chưa khóa.
- `inference_verification.json` + `verify_inference.py`: lặp63ảnh, sender checks và parity P; `ABCP_inner_validation.csv`: bảng4tuyến.

Lệnh inference đã chạy từ repo root; khi tái chạy chọn output mới:

```powershell
& '.\.venv\Scripts\python.exe' -B TV2\run_detectors.py evaluate --model P --checkpoint results\tv2_p_handoff_20261108\bundle\TV3_to_TV2_20261108\TV3\results\p02_finetune\20261107T184550+0700\training\best.pt --output results\tv2_p_handoff_20261108\P_fixed025
& '.\.venv\Scripts\python.exe' -B TV2\run_detectors.py --config results\tv2_p_handoff_20261108\P_proposed_config.json evaluate --model P --checkpoint results\tv2_p_handoff_20261108\bundle\TV3_to_TV2_20261108\TV3\results\p02_finetune\20261107T184550+0700\training\best.pt --output results\tv2_p_handoff_20261108\P_proposed030_repeat
```

Các thư mục/script receipt ghi exclusive để không ghi đè kết quả. Runtime và weights ở results nằm ngoài Git. Số87 unittest TV2 là mốc adapter đã kiểm trước khi nhận gói; lượt nhận này không sửa source production nên không chạy lại toàn bộ unit. Các kiểm chứng model/ảnh/metric ở trên đã chạy thật. Không dùng số221PASS Linux của tác giả để thay các coverage limit Windows còn lại.

## Bước còn lại

Tiến đối chiếu receipt và xác nhận evaluator/cutoff P; nhóm chốt biến thể/cấu hình P sau phần E2–E4 do các chủ nhiệm phụ trách, rồi khóa source/config/checkpoint cuối. An giữ phần B04 đã kiểm kỹ thuật để nghiệm thu, chuẩn bị E1 khi được cho mở Evaluation. B06 có thêm bảng P Development này; Word/PPTX04/11 là snapshot cũ, chờ kết quả E1 cuối. Q02 còn diễn tập.

Không sửa Sheet, source TV3/TV4, checkpoint, dữ liệu/split/tầng hoặc snapshot lịch sử; không huấn luyện lại A/B/C/P, không mở Evaluation và không commit/push. P01/YC06 và P04 cuối vẫn có giới hạn đã ghi trong biên bản Khôi; nhận đủ ZIP không tự giải quyết các điều kiện học thuật/nhóm đó.
