# R03 — Báo Cáo Quy Trình và Khung Thực Nghiệm E4: Khảo Sát Điểm Gãy Suy Giảm Tương Phản

**Người thực hiện:** TV5 (Trần Gia Huy)  
**Môn học:** Xử lý ảnh và Thị giác máy tính (121036) — Nhóm 41  
**Đề tài:** Phát hiện vết nứt có độ tương phản thấp trên mặt đường nhựa (Lớp D00, D10, D20)  
**Mã đầu việc liên quan:** R02, R03, P01, M03, E4, YC10  
**Trạng thái hiện tại:** Đã hoàn thiện pipeline suy luận & chấm điểm thực tế (`TV5/scripts/run_e4_experiment.py`), chờ chạy trên máy có đủ bộ ảnh `Du_lieu_thu_nghiem` (18 ảnh inner-validation Development) và checkpoint fine-tuned A/B của TV2.

---

## 1. Phạm Vi & Giao Thức Bắt Buộc của Thực Nghiệm E4

Thực nghiệm **E4 (Failure & Stress Analysis)** kiểm tra giới hạn chịu đựng của 3 tuyến mô hình trên tập **18 ảnh inner-validation Development** (`TV2/reports/tv2_development/split.json`, trường `val_ids`; tuyệt đối không truy cập tập `Evaluation`):

1. **Tuyến A (YOLOv8-n ảnh thô):** Nạp checkpoint fine-tuned từ TV2 (`TV2.src.yolo_baseline`), cutoff cố định **`0.15`**.
2. **Tuyến B (YOLOv8-n + CLAHE):** Nạp checkpoint fine-tuned từ TV2 (`TV2.src.yolo_baseline` với `preprocess="clahe"`), cutoff cố định **`0.05`**.
3. **Phương pháp P (YOLOv8-s + CLAHE + Coordinate Attention):** Nạp checkpoint khóa của TV3 (`TV3/results/p02_finetune/20261107T184550+0700/training/best.pt`, SHA256 `972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e`) qua helper chính thức `TV3/scripts/proposed_method/run_p_inference_e4.py`, cutoff cố định **`0.30`**.

Cả 3 mô hình được đánh giá trên 6 mức co nén tương phản $\alpha \in \{1.0, 0.75, 0.5, 0.25, 0.125, 0.0\}$ sinh bởi `TV5/scripts/stress_contrast.py`, chấm điểm thống nhất bằng `TV4.src.metrics.evaluate_detections` với cutoff cố định (không dùng `auto`), `iou_threshold=0.5`, `max_dets=100`.

---

## 2. Quy Trình Chạy Thực Nghiệm & Tái Tạo Kết Quả Thật

Khi máy chạy có đầy đủ dữ liệu Development (`TV1/Du_lieu_thu_nghiem`), checkpoint A/B (`results/detector_training/{A,B}_run01/best_common_map50.pt`), checkpoint P và môi trường PyTorch/Ultralytics/pycocotools, chạy từ gốc repo:

```powershell
python -B TV5/scripts/run_e4_experiment.py `
  --data-root TV1/Du_lieu_thu_nghiem `
  --checkpoint-a results/detector_training/A_run01/best_common_map50.pt `
  --checkpoint-b results/detector_training/B_run01/best_common_map50.pt `
  --checkpoint-p TV3/results/p02_finetune/20261107T184550+0700/training/best.pt `
  --output-dir results/e4
```

Hoặc nếu đã chạy suy luận riêng và lưu JSON predictions theo cấu trúc `<predictions-dir>/<A|B|P>/alpha_<val>.json`, chấm lại qua TV4 bằng:

```powershell
python -B TV5/scripts/run_e4_experiment.py `
  --data-root TV1/Du_lieu_thu_nghiem `
  --predictions-dir <thu_muc_predictions> `
  --output-dir results/e4
```

Toàn bộ kết quả thực đo được xuất vào `results/e4/` (nằm ngoài Git theo quy tắc nhóm):
- `results/e4/predictions/<A|B|P>/alpha_*.json`: Predictions thô cho từng mức $\alpha$.
- `results/e4/e4_breakdown_summary.csv`: Bảng tổng hợp `mAP@0.5`, `mAP@0.5:0.95`, `Precision`, `Recall`, `F1`, `TP/FP/FN`, `ratio_to_base` và `breakdown_alpha` thực đo.
- `results/e4/e4_by_stratum.csv`: Số liệu thực đo theo 3 tầng tương phản (`Tuong_phan_thap`, `Tuong_phan_trung_binh`, `Tuong_phan_cao`) từ `TV4Evaluator`.
- `results/e4/e4_breakdown_curve.png`: Đồ thị đường cong suy giảm và điểm gãy $\alpha^*$ thực đo.
- `results/e4/manifest.json`: Lưu vết `data_root`, `split.json` SHA256, 18 `val_ids`, SHA256 checkpoint A/B/P, backend `TV4Evaluator`/`pycocotools`, đường dẫn predictions và `breakdown_alphas`.

Sau khi có kết quả thực đo trong `results/e4/`, biên dịch báo cáo Word bằng:

```powershell
python -B TV5/scripts/generate_e4_docx.py `
  --summary-csv results/e4/e4_breakdown_summary.csv `
  --curve-png results/e4/e4_breakdown_curve.png `
  --manifest results/e4/manifest.json `
  --output TV5/deliverables/TV5_R03_Bao_Cao_Thuc_Nghiem_E4.docx
```

---

## 3. Lưu Ý Lý Thuyết về Cơ Chế Lượng Tử Hóa 8-bit (Cập nhật theo Review)

- Theo công thức $\Delta L_\alpha = \alpha \cdot \Delta L_0$ trong `R02_e4_design.md`:
  - Đối với các vết nứt thuộc tầng **độ tương phản thấp tự nhiên** ($\Delta L_0 \le 8$), khi nén xuống $\alpha = 0.125$, độ chênh sáng lý thuyết giảm về $\Delta L_\alpha \le 1.0$ mức xám (1 LSB trong biểu diễn `uint8`), làm pixel vết nứt dễ rơi vào cùng bin lượng tử hóa với nền xung quanh và làm suy giảm hiệu quả phân tách của CLAHE và Coordinate Attention.
  - Đối với các vết nứt thuộc tầng **trung bình/cao** ($\Delta L_0 \approx 15\text{--}30$), tại $\alpha = 0.125$ độ chênh lý thuyết vẫn còn khoảng $1.9\text{--}3.75$ LSB; do đó cơ chế suy giảm ở hai tầng này không chỉ do ngưỡng 1 LSB mà còn do cạnh tranh với phương sai nhiễu hạt cốt liệu ($\sigma_{\text{texture}}$) sau khi biên độ tín hiệu bị co hẹp.
- Kết luận thực nghiệm về giá trị $\alpha^*$ của A, B, P chỉ được ghi nhận sau khi chạy thực tế trên bộ 18 ảnh `val_ids` và chấm qua `TV4Evaluator`; nếu kết quả thật cho thấy P không bền hơn A/B thì vẫn báo cáo trung thực đúng số liệu đo được.
