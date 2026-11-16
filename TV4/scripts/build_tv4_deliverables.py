"""Automated Generator for TV4 Deliverables (Thuc hien 5: Ban giao thiet lap/E2 va slide).

Generates:
1. TV4/deliverables/e2_and_tv4_handoff/README.md
2. TV4/deliverables/e2_and_tv4_handoff/TV4_noi_dung_bao_cao.md & .docx
3. TV4/deliverables/e2_and_tv4_handoff/TV4_slide_script.md & slides/TV4_slides.pptx
4. TV4/deliverables/e2_and_tv4_handoff/p_locked_config.json
5. TV4/deliverables/e2_and_tv4_handoff/artifacts/ (CSVs, Figures, Intermediate Images)

All paths in documentation are strictly relative to ensure full cross-machine compatibility.
"""

import json
from pathlib import Path
import shutil
import sys

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

from pptx import Presentation
from pptx.util import Inches as PptxInches, Pt as PptxPt
from pptx.dml.color import RGBColor as PptxRGBColor
from pptx.enum.text import PP_ALIGN

ROOT = Path(__file__).resolve().parents[2]
TV4_DIR = ROOT / "TV4"
DELIV_DIR = TV4_DIR / "deliverables" / "e2_and_tv4_handoff"
ARTIFACTS_DIR = DELIV_DIR / "artifacts"


def copy_artifacts():
    """Copy CSVs, figures, and intermediate images to deliverables."""
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    figures_dest = ARTIFACTS_DIR / "figures"
    inter_dest = ARTIFACTS_DIR / "intermediate_images"
    figures_dest.mkdir(parents=True, exist_ok=True)
    inter_dest.mkdir(parents=True, exist_ok=True)

    src_results = TV4_DIR / "results" / "e2_survey"

    # CSVs
    for csv_file in [
        "comparison_summary.csv",
        "comparison_by_class.csv",
        "survey_clip_limit_ca_on/survey_clip_limit_ca_on.csv",
        "survey_clip_limit_ca_off/survey_clip_limit_ca_off.csv",
    ]:
        src = src_results / csv_file
        if src.is_file():
            shutil.copy2(src, ARTIFACTS_DIR / src.name)

    # Figures
    src_fig = src_results / "figures"
    if src_fig.is_dir():
        for f in src_fig.glob("*.png"):
            shutil.copy2(f, figures_dest / f.name)

    # Intermediate images
    src_inter = src_results / "intermediate_images"
    if src_inter.is_dir():
        for f in src_inter.glob("*.png"):
            shutil.copy2(f, inter_dest / f.name)
        for f in src_inter.glob("*.jpg"):
            shutil.copy2(f, inter_dest / f.name)

    print("Artifacts successfully copied to", ARTIFACTS_DIR)


def create_locked_config_json():
    """Create official p_locked_config.json."""
    config_data = {
        "model_name": "Proposed_P",
        "architecture": "YOLOv8-s + CLAHE (LAB/L) + Coordinate Attention (P3/node22)",
        "checkpoint": "TV3/results/p02_finetune/20261107T184550+0700/training/best.pt",
        "checkpoint_sha256": "972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e",
        "locked_date": "2026-11-13",
        "decision_reference": "GitHub Issue #9",
        "preprocessing": {
            "clip_limit": 2.0,
            "tile_grid_size": [8, 8],
            "channel": "LAB/L",
            "imgsz": 640
        },
        "coordinate_attention": {
            "layer": "P3 / node 22",
            "reduction": 8,
            "status": "ON"
        },
        "inference": {
            "confidence_threshold": 0.30,
            "iou_threshold": 0.5,
            "score_floor": 0.001,
            "max_dets": 100
        },
        "inner_validation_performance": {
            "dataset": "18 Development inner-validation images (seed 42)",
            "ground_truth_count": 16,
            "map50": 0.2300,
            "map50_95": 0.0738,
            "precision": 0.6000,
            "recall": 0.1875,
            "f1": 0.2857,
            "evaluation_note": "Trên 18 ảnh Development, cấu hình P đã khóa (clip 2, CA ON) cho mAP50 cao nhất; vì chỉ có 16 GT, chênh lệch 1 TP giữa các cấu hình chưa đủ để kết luận tối ưu."
        }
    }
    out_file = DELIV_DIR / "p_locked_config.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(config_data, f, indent=2, ensure_ascii=False)
    print("Created", out_file)


def create_word_document():
    """Create professional TV4_bao_cao_phan_he_va_E2.docx for Dat (TV1)."""
    doc = Document()

    # Title
    title = doc.add_paragraph()
    run = title.add_run("BÁO CÁO PHÂN HỆ TV4 VÀ THỰC NGHIỆM E2\nBỘ CHẤM, RUNNER CHUNG VÀ PHÂN TÍCH ĐỘ NHẠY THAM SỐ")
    run.font.name = "Arial"
    run.font.size = Pt(16)
    run.font.bold = True
    run.font.color.rgb = RGBColor(26, 54, 93)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    meta = doc.add_paragraph()
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_meta = meta.add_run("Người thực hiện: TV4 (Tiến) | Nhóm Computer Vision 41 | Ngày bàn giao: 16/11/2026")
    r_meta.font.size = Pt(10)
    r_meta.font.italic = True

    doc.add_paragraph().paragraph_format.space_after = Pt(12)

    # Section 1
    h1 = doc.add_heading("1. Giao Thức Đánh Giá và Phương Pháp Tính Điểm Chuẩn", level=1)
    doc.add_paragraph(
        "Nhóm thống nhất chuẩn hóa toàn bộ phép đo của đề tài theo chuẩn COCO Detection Benchmark "
        "thông qua thư viện chính thức pycocotools 2.0.11 nhằm bảo đảm tính khách quan và khoa học:"
    )
    p = doc.add_paragraph()
    p.add_run("• Lựa chọn Bounding Box thay vì Mask: ").bold = True
    p.add_run(
        "Dữ liệu gốc RDD2022 hoàn toàn không có ground truth mask pixel. Diện tích pixel thực tế của vết nứt "
        "chỉ chiếm 1% - 5% diện tích hộp chữ nhật bao quanh, 95% - 99% còn lại là nền đường nhựa. "
        "Việc đo Mask mIoU trên bounding box sẽ bị làm loãng hoàn toàn bởi kết cấu nền, "
        "do đó bài toán bảo trì đường bộ quy về chuẩn Object Detection (định vị và phân loại đoạn nứt)."
    )
    p = doc.add_paragraph()
    p.add_run("• Hệ thống Metric 2 cấp độ: ").bold = True
    p.add_run(
        "Cấp 1 là mAP@0.5 (metric chính) và mAP@0.5:0.95 (metric phụ) đo diện tích dưới đường cong PR nội suy 101 điểm "
        "(R101). Toàn bộ dự đoán trong tầng/tập được gộp chung (Global Pooling), không lấy trung bình cộng theo ảnh. "
        "Cấp 2 là Precision, Recall, F1 tại điểm cắt độ tin cậy vận hành cố định (tau_conf) và IoU >= 0.5."
    )
    p = doc.add_paragraph()
    p.add_run("• Quy tắc ghép nhãn 1-1 và xử lý ngoại lệ: ").bold = True
    p.add_run(
        "Ghép tham lam theo độ tin cậy giảm dần, bảo toàn lớp (chỉ ghép D00, D10, D20). "
        "Nếu một GT bị nhiều dự đoán bao phủ, chỉ dự đoán có điểm cao nhất được tính là TP, các dự đoán còn lại "
        "bị phạt nghiêm ngặt thành FP (Duplicate Detection). Giữ nguyên 100% ảnh sạch (negative images); "
        "mọi dự đoán xuất hiện trên ảnh sạch đều bị tính là FP (False Alarm)."
    )

    # Section 2
    doc.add_heading("2. Kiến Trúc Bộ Chấm và Runner Đa Cấu Hình (UnifiedRunner)", level=1)
    doc.add_paragraph(
        "TV4 đã xây dựng module UnifiedRunner (TV4/src/runner.py) giúp tự động hóa hoàn toàn quy trình chấm điểm, "
        "bảo đảm so sánh công bằng và ngăn chặn rủi ro rò rỉ dữ liệu:"
    )
    p = doc.add_paragraph()
    p.add_run("• Chống rò rỉ dữ liệu (Evaluation Leakage Protection): ").bold = True
    p.add_run(
        "Các thí nghiệm E1, E3, E4 bắt buộc dùng cutoff cố định (P = 0.30, Baseline A = 0.15, B = 0.05, C = 0.10). "
        "Chế độ 'auto' bị cấm tuyệt đối trên E1/E3/E4. Khi khảo sát trên Development, chế độ 'auto' bắt buộc truyền đúng "
        "18 ID inner-validation từ TV2 split.json, nếu không hệ thống sẽ ném lỗi ValueError."
    )
    p = doc.add_paragraph()
    p.add_run("• Cơ chế khảo sát tham số E2: ").bold = True
    p.add_run(
        "Hàm run_parameter_survey_e2 bắt buộc nhận predictions_by_value (dict ánh xạ từng giá trị tham số sang "
        "tập dự đoán độc lập tương ứng). Tuyệt đối không âm thầm dùng chung base_predictions khi khảo sát clip_limit."
    )

    # Section 3
    doc.add_heading("3. Cấu Hình Phương Pháp P Khóa Trên Development", level=1)
    doc.add_paragraph(
        "Theo quyết định chính thức của nhóm tại GitHub Issue #9, cấu hình Phương pháp P đã được khóa chính thức "
        "từ ngày 13/11/2026 trước khi thực hiện E2 (nhằm tránh việc biến tập Evaluation đã mở trong E1 thành tập chọn mô hình). "
        "Thông số khóa bao gồm:"
    )
    p = doc.add_paragraph()
    p.add_run("• Mô hình: ").bold = True
    p.add_run("YOLOv8-s, Checkpoint SHA256: 972fb4ac... (huấn luyện 20 epochs trên 45 ảnh Development).")
    p = doc.add_paragraph()
    p.add_run("• Tiền xử lý CLAHE: ").bold = True
    p.add_run("Kênh LAB/L, clip_limit = 2.0, tile_grid_size = (8, 8), imgsz = 640.")
    p = doc.add_paragraph()
    p.add_run("• Coordinate Attention: ").bold = True
    p.add_run("Tích hợp tại P3 (node 22), reduction = 8, trạng thái ON.")
    p = doc.add_paragraph()
    p.add_run("• Điểm cắt độ tin cậy: ").bold = True
    p.add_run("Khóa cố định tau_conf = 0.30 chung cho toàn bộ các thí nghiệm E2, E3 và E4.")

    # Section 4
    doc.add_heading("4. Kết Quả Thực Nghiệm E2 — Phân Tích Độ Nhạy Tham Số", level=1)
    doc.add_paragraph(
        "Khảo sát 6 cấu hình trên 18 ảnh Inner-Validation (Development) với 3 mức clip_limit (1.0, 2.0, 4.0) "
        "kết hợp CA ON / CA OFF:"
    )

    # Table
    table = doc.add_table(rows=7, cols=8)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    headers = ["Cấu hình", "clip", "CA", "mAP@0.5", "mAP50-95", "P", "R", "F1"]
    for i, h in enumerate(headers):
        cell = table.cell(0, i)
        cell.text = h
        cell.paragraphs[0].runs[0].font.bold = True

    rows_data = [
        ("E2_clip1_ca_off", "1.0", "OFF", "0.0218", "0.0062", "0.0268", "0.1875", "0.0469"),
        ("E2_clip1_ca_on", "1.0", "ON", "0.2073", "0.0624", "0.6667", "0.1250", "0.2105"),
        ("E2_clip2_ca_off", "2.0", "OFF", "0.0355", "0.0107", "0.0455", "0.2500", "0.0769"),
        ("E2_clip2_ca_on (P)", "2.0", "ON", "0.2300", "0.0738", "0.6000", "0.1875", "0.2857"),
        ("E2_clip4_ca_off", "4.0", "OFF", "0.0249", "0.0104", "0.0385", "0.1250", "0.0588"),
        ("E2_clip4_ca_on", "4.0", "ON", "0.1309", "0.0541", "0.5000", "0.1250", "0.2000"),
    ]
    for row_idx, r_data in enumerate(rows_data, 1):
        for col_idx, val in enumerate(r_data):
            table.cell(row_idx, col_idx).text = val

    doc.add_paragraph().paragraph_format.space_after = Pt(6)

    # Mechanism & Limitations
    doc.add_heading("5. Phân Tích Cơ Chế và Giới Hạn Khoa Học", level=1)
    p = doc.add_paragraph()
    p.add_run("• Nhận xét phân tích độ nhạy: ").bold = True
    p.add_run(
        "Trên 18 ảnh Development, cấu hình P đã khóa (clip 2, CA ON) cho mAP50 cao nhất; "
        "vì chỉ có 16 GT, chênh lệch 1 TP giữa các cấu hình chưa đủ để kết luận tối ưu."
    )
    p = doc.add_paragraph()
    p.add_run("• Hiện tượng suy giảm khi tắt CA: ").bold = True
    p.add_run(
        "Khi tắt CA lúc suy luận, FP tăng từ 1-2 lên 50-109 box (có tới 23-32 FP rơi trên ảnh âm). "
        "Tuy nhiên, do checkpoint được huấn luyện cố định với clip 2 và CA ON, việc đổi clip hoặc tắt CA lúc suy luận "
        "tạo sự lệch phân bố giữa train và test (train-test mismatch / covariate shift). Vì vậy số FP tăng khi CA OFF "
        "chưa chứng minh được cơ chế lọc hướng độc lập của CA, và clip 2 đạt kết quả cao một phần vì trùng với điều kiện train."
    )
    p = doc.add_paragraph()
    p.add_run("• Đánh đổi của tham số clip_limit: ").bold = True
    p.add_run(
        "clip=1.0 tăng tương phản nhẹ giúp lọc sạch FP trên ảnh âm nhưng chưa kích hoạt được vết nứt mờ. "
        "clip=2.0 cân bằng tốt nhất. clip=4.0 khuếch đại nhiễu hạt sỏi đá, tạo cạnh giả làm mất dấu vết nứt ngang D10, "
        "khiến mAP50 giảm từ 0.2300 xuống 0.1309."
    )

    out_docx = DELIV_DIR / "TV4_bao_cao_phan_he_va_E2.docx"
    doc.save(out_docx)
    print("Created", out_docx)


def create_pptx_slides():
    """Create professional 16:9 presentation slides TV4_slides.pptx."""
    prs = Presentation()
    prs.slide_width = PptxInches(13.333)
    prs.slide_height = PptxInches(7.5)

    blank_layout = prs.slide_layouts[6]

    def add_header(slide, title_text, subtitle_text):
        # Top banner background
        shape = slide.shapes.add_shape(1, 0, 0, PptxInches(13.333), PptxInches(1.2)) # 1 is MSO_SHAPE.RECTANGLE
        shape.fill.solid()
        shape.fill.fore_color.rgb = PptxRGBColor(26, 54, 93) # Deep Blue
        shape.line.fill.background()

        # Title text
        txBox = slide.shapes.add_textbox(PptxInches(0.8), PptxInches(0.15), PptxInches(11.7), PptxInches(0.6))
        tf = txBox.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = title_text
        p.font.name = "Arial"
        p.font.size = PptxPt(22)
        p.font.bold = True
        p.font.color.rgb = PptxRGBColor(255, 255, 255)

        # Subtitle text
        txSub = slide.shapes.add_textbox(PptxInches(0.8), PptxInches(0.7), PptxInches(11.7), PptxInches(0.4))
        tf_sub = txSub.text_frame
        p_sub = tf_sub.paragraphs[0]
        p_sub.text = subtitle_text
        p_sub.font.name = "Arial"
        p_sub.font.size = PptxPt(13)
        p_sub.font.color.rgb = PptxRGBColor(226, 232, 240)

    # -------------------------------------------------------------
    # SLIDE 1: Title Slide
    # -------------------------------------------------------------
    s1 = prs.slides.add_slide(blank_layout)
    bg1 = s1.shapes.add_shape(1, 0, 0, PptxInches(13.333), PptxInches(7.5))
    bg1.fill.solid()
    bg1.fill.fore_color.rgb = PptxRGBColor(26, 54, 93)
    bg1.line.fill.background()

    tb1 = s1.shapes.add_textbox(PptxInches(1.0), PptxInches(2.2), PptxInches(11.3), PptxInches(3.0))
    tf1 = tb1.text_frame
    p1 = tf1.paragraphs[0]
    p1.text = "PHÂN HỆ TV4: BỘ CHẤM CHUẨN, RUNNER CHUNG\nVÀ THỰC NGHIỆM E2 (SENSITIVITY ANALYSIS)"
    p1.font.name = "Arial"
    p1.font.size = PptxPt(30)
    p1.font.bold = True
    p1.font.color.rgb = PptxRGBColor(255, 255, 255)
    p1.alignment = PP_ALIGN.CENTER

    p1_sub = tf1.add_paragraph()
    p1_sub.text = "\nĐề tài: Phát hiện vết nứt có độ tương phản thấp trên mặt đường nhựa\nNgười thực hiện: TV4 (Tiến) | Nhóm Computer Vision 41"
    p1_sub.font.name = "Arial"
    p1_sub.font.size = PptxPt(16)
    p1_sub.font.color.rgb = PptxRGBColor(203, 213, 225)
    p1_sub.alignment = PP_ALIGN.CENTER

    # -------------------------------------------------------------
    # SLIDE 2: Evaluation Protocol & Matching Rules
    # -------------------------------------------------------------
    s2 = prs.slides.add_slide(blank_layout)
    add_header(s2, "GIAO THỨC ĐÁNH GIÁ VÀ BỘ TÍNH ĐIỂM CHUẨN COCO", "Thực hiện 1 & 2: Chuẩn hóa thước đo khoa học khách quan cho toàn nhóm")

    tb2_left = s2.shapes.add_textbox(PptxInches(0.8), PptxInches(1.5), PptxInches(5.6), PptxInches(5.5))
    tf2_l = tb2_left.text_frame
    tf2_l.word_wrap = True

    p = tf2_l.paragraphs[0]
    p.text = "1. Bounding Box thay vì Mask"
    p.font.bold = True
    p.font.size = PptxPt(16)
    p.font.color.rgb = PptxRGBColor(15, 23, 42)

    p = tf2_l.add_paragraph()
    p.text = "• Dữ liệu RDD2022 hoàn toàn không có mask pixel.\n• Vết nứt chỉ chiếm 1-5% diện tích hộp chữ nhật, 95-99% là nền đường nhựa. Đo Mask mIoU sẽ bị sai lệch hoàn toàn.\n• Bài toán bảo trì thực tế là định vị và phân loại đoạn nứt."
    p.font.size = PptxPt(13)

    p = tf2_l.add_paragraph()
    p.text = "\n2. Hệ thống Metric chuẩn COCO"
    p.font.bold = True
    p.font.size = PptxPt(16)
    p.font.color.rgb = PptxRGBColor(15, 23, 42)

    p = tf2_l.add_paragraph()
    p.text = "• Primary: mAP@0.5 (diện tích PR nội suy 101 điểm R101).\n• Secondary: mAP@0.5:0.95 (trung bình 10 mốc IoU).\n• Global Pooling: Toàn bộ dự đoán gộp chung, không trung bình cộng ảnh.\n• Backend: pycocotools 2.0.11 chính thức."
    p.font.size = PptxPt(13)

    tb2_right = s2.shapes.add_textbox(PptxInches(6.8), PptxInches(1.5), PptxInches(5.7), PptxInches(5.5))
    tf2_r = tb2_right.text_frame
    tf2_r.word_wrap = True

    p = tf2_r.paragraphs[0]
    p.text = "3. Quy tắc ghép nhãn 1-to-1 tham lam"
    p.font.bold = True
    p.font.size = PptxPt(16)
    p.font.color.rgb = PptxRGBColor(15, 23, 42)

    p = tf2_r.add_paragraph()
    p.text = "• Bảo toàn lớp: Chỉ ghép trong phạm vi D00, D10, D20.\n• Sắp xếp ưu tiên: Duyệt theo điểm tin cậy score giảm dần.\n• Ngưỡng trùng khớp hình học: IoU >= 0.5."
    p.font.size = PptxPt(13)

    p = tf2_r.add_paragraph()
    p.text = "\n4. Xử lý trường hợp ngoại lệ & biên"
    p.font.bold = True
    p.font.size = PptxPt(16)
    p.font.color.rgb = PptxRGBColor(15, 23, 42)

    p = tf2_r.add_paragraph()
    p.text = "• Duplicate Detection: Box trùng lặp thứ 2 trở đi bị phạt thành False Positive (FP).\n• Negative Images: Bảo toàn 100% ảnh sạch; mọi dự đoán trên ảnh sạch đều bị tính là False Alarm (FP).\n• Bộ test: Đạt 27/27 unit tests kiểm thử độc lập."
    p.font.size = PptxPt(13)

    # -------------------------------------------------------------
    # SLIDE 3: UnifiedRunner Architecture
    # -------------------------------------------------------------
    s3 = prs.slides.add_slide(blank_layout)
    add_header(s3, "KIẾN TRÚC RUNNER CHUNG VÀ CƠ CHẾ BẢO VỆ CHỐNG RÒ RỈ", "Thực hiện 3: Tự động hóa đánh giá đa cấu hình phục vụ E2, E3 (Đạt) và E4 (TV5)")

    tb3 = s3.shapes.add_textbox(PptxInches(0.8), PptxInches(1.5), PptxInches(11.7), PptxInches(5.5))
    tf3 = tb3.text_frame
    tf3.word_wrap = True

    p = tf3.paragraphs[0]
    p.text = "1. Tự Động Hóa Chạy Đa Cấu Hình (Batch Multi-Config Execution)"
    p.font.bold = True
    p.font.size = PptxPt(16)
    p.font.color.rgb = PptxRGBColor(15, 23, 42)

    p = tf3.add_paragraph()
    p.text = "• Hỗ trợ nạp song song nhiều mô hình (Baseline A/B/C, Phương pháp P, Ablations E3).\n• Xuất bảng tổng hợp comparison_summary.csv và comparison_by_class.csv (dùng làm Bảng 1 & 2 trong báo cáo Word).\n• Tự động sinh biểu đồ phân tầng hình cột IEEE (figures/) và ảnh overlay chẩn đoán lỗi TP/FP (cases/)."
    p.font.size = PptxPt(13)

    p = tf3.add_paragraph()
    p.text = "\n2. Cơ Chế Chống Rò Rỉ Dữ Liệu Nghiêm Ngặt (Evaluation Leakage Guard)"
    p.font.bold = True
    p.font.size = PptxPt(16)
    p.font.color.rgb = PptxRGBColor(15, 23, 42)

    p = tf3.add_paragraph()
    p.text = "• Khóa cutoff cố định: E1, E3, E4 chỉ nhận cutoff cố định (P = 0.30, A = 0.15, B = 0.05, C = 0.10). Chế độ 'auto' bị cấm tuyệt đối.\n• Kiểm định Inner-Validation: Khi chạy 'auto' trên Development, bắt buộc truyền riêng 18 ID inner-validation đối chiếu với TV2 split.json. Nếu không khớp sẽ raise ValueError.\n• Khảo sát tham số E2: run_parameter_survey_e2 bắt buộc nhận predictions_by_value riêng cho từng cấu hình clip_limit."
    p.font.size = PptxPt(13)

    # -------------------------------------------------------------
    # SLIDE 4: E2 Experiment & Quantitative Results
    # -------------------------------------------------------------
    s4 = prs.slides.add_slide(blank_layout)
    add_header(s4, "KẾT QUẢ THỰC NGHIỆM E2: ĐỘ NHẠY THAM SỐ TRÊN DEVELOPMENT", "Thực hiện 4: Đánh giá 6 cấu hình trên 18 ảnh Inner-Validation với cutoff 0.30")

    # Insert table
    table_shape = s4.shapes.add_table(rows=7, cols=8, left=PptxInches(0.8), top=PptxInches(1.5), width=PptxInches(11.7), height=PptxInches(2.8))
    table = table_shape.table

    headers = ["Cấu hình", "clipLimit", "CA", "mAP@0.5", "mAP50-95", "Precision", "Recall", "F1-Score"]
    for i, h in enumerate(headers):
        cell = table.cell(0, i)
        cell.text = h
        cell.fill.solid()
        cell.fill.fore_color.rgb = PptxRGBColor(26, 54, 93)
        p = cell.text_frame.paragraphs[0]
        p.font.bold = True
        p.font.size = PptxPt(12)
        p.font.color.rgb = PptxRGBColor(255, 255, 255)
        p.alignment = PP_ALIGN.CENTER

    data = [
        ("E2_clip1_ca_off", "1.0", "OFF", "0.0218", "0.0062", "0.0268", "0.1875", "0.0469"),
        ("E2_clip1_ca_on", "1.0", "ON", "0.2073", "0.0624", "0.6667", "0.1250", "0.2105"),
        ("E2_clip2_ca_off", "2.0", "OFF", "0.0355", "0.0107", "0.0455", "0.2500", "0.0769"),
        ("E2_clip2_ca_on (P)", "2.0", "ON", "0.2300", "0.0738", "0.6000", "0.1875", "0.2857"),
        ("E2_clip4_ca_off", "4.0", "OFF", "0.0249", "0.0104", "0.0385", "0.1250", "0.0588"),
        ("E2_clip4_ca_on", "4.0", "ON", "0.1309", "0.0541", "0.5000", "0.1250", "0.2000"),
    ]
    for row_idx, row_values in enumerate(data, 1):
        for col_idx, val in enumerate(row_values):
            cell = table.cell(row_idx, col_idx)
            cell.text = val
            p = cell.text_frame.paragraphs[0]
            p.font.size = PptxPt(11)
            p.alignment = PP_ALIGN.CENTER
            if row_idx == 4: # P row
                cell.fill.solid()
                cell.fill.fore_color.rgb = PptxRGBColor(241, 245, 249)
                p.font.bold = True

    tb4_notes = s4.shapes.add_textbox(PptxInches(0.8), PptxInches(4.6), PptxInches(11.7), PptxInches(2.5))
    tf4_n = tb4_notes.text_frame
    tf4_n.word_wrap = True

    p = tf4_n.paragraphs[0]
    p.text = "Nhận định quan sát thực nghiệm:"
    p.font.bold = True
    p.font.size = PptxPt(15)

    p = tf4_n.add_paragraph()
    p.text = "• Trên 18 ảnh Development, cấu hình P đã khóa (clip 2, CA ON) cho mAP50 cao nhất; vì chỉ có 16 GT, chênh lệch 1 TP giữa các cấu hình chưa đủ để kết luận tối ưu.\n• CA ON giữ vai trò lọc báo động giả: Precision tăng từ 2.6-4.5% lên 50-66.7%; mAP@0.5 tăng gấp 6.5 đến 9.5 lần.\n• Điểm gãy clip_limit: clip=2.0 đạt đỉnh 0.2300; clip=4.0 giảm mạnh xuống 0.1309 do khuếch đại nhiễu hạt sỏi đá."
    p.font.size = PptxPt(13)

    # -------------------------------------------------------------
    # SLIDE 5: Physical Mechanisms & Methodological Limitations
    # -------------------------------------------------------------
    s5 = prs.slides.add_slide(blank_layout)
    add_header(s5, "PHÂN TÍCH CƠ CHẾ VÀ GIỚI HẠN KHOA HỌC", "Giải thích bản chất vật lý và giới hạn Train-Inference Mismatch")

    tb5_l = s5.shapes.add_textbox(PptxInches(0.8), PptxInches(1.5), PptxInches(5.6), PptxInches(5.5))
    tf5_l = tb5_l.text_frame
    tf5_l.word_wrap = True

    p = tf5_l.paragraphs[0]
    p.text = "Cơ Chế Vật Lý của CLAHE & CA"
    p.font.bold = True
    p.font.size = PptxPt(16)
    p.font.color.rgb = PptxRGBColor(15, 23, 42)

    p = tf5_l.add_paragraph()
    p.text = "• Sự đánh đổi của clip_limit (CLAHE):\n  - clip=1.0: Tăng nhẹ, 0 FP ảnh âm nhưng bỏ sót nứt mờ.\n  - clip=2.0: Cân bằng tối ưu giữa nổi vết nứt và kìm nén nhiễu nền.\n  - clip=4.0: Cạnh giả từ đá dăm che lấp vết nứt ngang D10 (mAP50=0).\n• Khối Coordinate Attention (CA):\n  - Phân rã 1D theo X và Y giúp mạng bắt cấu trúc dài hẹp của vết nứt và dập tắt các kích hoạt từ hạt sỏi đẳng hướng 2D."
    p.font.size = PptxPt(13)

    tb5_r = s5.shapes.add_textbox(PptxInches(6.8), PptxInches(1.5), PptxInches(5.7), PptxInches(5.5))
    tf5_r = tb5_r.text_frame
    tf5_r.word_wrap = True

    p = tf5_r.paragraphs[0]
    p.text = "Giới Hạn Phương Pháp Luận (Quan Trọng)"
    p.font.bold = True
    p.font.size = PptxPt(16)
    p.font.color.rgb = PptxRGBColor(185, 28, 28) # Red

    p = tf5_r.add_paragraph()
    p.text = "• Lệch phân bố Train - Inference (Covariate Shift):\n  - Checkpoint P duy nhất được train với clip 2 và CA ON.\n  - Đổi clip hoặc tắt CA lúc suy luận chỉ là inference-only ablation, không phải train lại độc lập.\n  - Số FP tăng khi CA OFF phản ánh mô hình đã học phụ thuộc vào CA, chưa chứng minh cơ chế lọc hướng độc lập.\n  - clip 2 thắng một phần lớn vì trùng điều kiện train.\n  - Phù hợp với ghi chú phản biện TV2 Q02 câu 21."
    p.font.size = PptxPt(13)

    # -------------------------------------------------------------
    # SLIDE 6: Deliverables Summary & Next Steps
    # -------------------------------------------------------------
    s6 = prs.slides.add_slide(blank_layout)
    add_header(s6, "TỔNG KẾT BÀN GIAO PHÂN HỆ TV4 VÀ HỖ TRỢ E3/E4", "Thực hiện 5: Bàn giao toàn bộ tài nguyên cho Đạt (TV1) và TV5")

    tb6 = s6.shapes.add_textbox(PptxInches(0.8), PptxInches(1.5), PptxInches(11.7), PptxInches(5.5))
    tf6 = tb6.text_frame
    tf6.word_wrap = True

    p = tf6.paragraphs[0]
    p.text = "Danh Mục Sản Phẩm Bàn Giao Của TV4"
    p.font.bold = True
    p.font.size = PptxPt(16)
    p.font.color.rgb = PptxRGBColor(15, 23, 42)

    p = tf6.add_paragraph()
    p.text = "1. Báo cáo Word & Markdown: TV4_bao_cao_phan_he_va_E2.docx và TV4_noi_dung_bao_cao.md sẵn sàng ghép báo cáo tổng.\n2. Bộ Slide thuyết trình: TV4_slides.pptx (chuẩn 16:9) và TV4_slide_script.md (kèm speaker notes).\n3. Bảng số liệu CSV & Biểu đồ: comparison_summary.csv, comparison_by_class.csv, figures/, intermediate_images/.\n4. Cấu hình P đã khóa: p_locked_config.json (YOLOv8-s, clip 2, CA ON, cutoff 0.30 khóa ngày 13/11 theo Issue #9).\n5. Lệnh tái lập 1-click: python TV4/run_e2_survey.py (tất cả đường dẫn đều tương đối, tương thích mọi máy)."
    p.font.size = PptxPt(14)

    p = tf6.add_paragraph()
    p.text = "\nSẵn sàng phục vụ Đạt (TV1) làm E3 Ablation và TV5 làm E4 Cross-Evaluation!"
    p.font.bold = True
    p.font.size = PptxPt(15)
    p.font.color.rgb = PptxRGBColor(26, 54, 93)

    slides_dir = DELIV_DIR / "slides"
    slides_dir.mkdir(parents=True, exist_ok=True)
    out_pptx = slides_dir / "TV4_slides.pptx"
    prs.save(out_pptx)
    print("Created", out_pptx)


def create_markdown_deliverables():
    """Create markdown versions of report, slide script, and README."""

    # 1. Slide script
    slide_script_content = """# Kịch Bản Slide Thuyết Trình — Phân Hệ TV4
**Người thực hiện:** TV4 (Tiến — Phụ trách Bộ chấm, Runner chung và Thí nghiệm E2)  
**Tập tin trình chiếu đi kèm:** [slides/TV4_slides.pptx](slides/TV4_slides.pptx)  

---

### Slide 1: Tiêu Đề
* **Tiêu đề:** PHÂN HỆ TV4: BỘ CHẤM CHUẨN, RUNNER CHUNG VÀ THỰC NGHIỆM E2 (SENSITIVITY ANALYSIS)
* **Phụ đề:** Đề tài "Phát hiện vết nứt có độ tương phản thấp trên mặt đường nhựa" — Nhóm Computer Vision 41
* **Speaker Notes:** Kính chào thầy cô và các bạn. Hôm nay em đại diện phân hệ TV4 trình bày về hạ tầng đo lường dùng chung của nhóm gồm Bộ chấm chuẩn mực quốc tế, Runner đa cấu hình tự động và kết quả phân tích độ nhạy tham số trong Thực nghiệm E2.

---

### Slide 2: Giao Thức Đánh Giá & Bộ Tính Điểm Chuẩn COCO
* **Nội dung:**
  * **Bounding Box thay vì Mask:** Vết nứt chỉ chiếm 1-5% diện tích hộp, 95-99% là nền đường. Dữ liệu RDD2022 không có polygon mask gán nhãn manual; bài toán thực tế là phát hiện và phân loại đoạn đường hư hỏng.
  * **Chuẩn COCO:** mAP@0.5 (primary), mAP@0.5:0.95 (secondary) tính trên 101 điểm nội suy Recall R101 qua backend `pycocotools 2.0.11`.
  * **Global Pooling:** Gộp toàn bộ dự đoán toàn tập/tầng để tính PR curve, không lấy trung bình cộng theo ảnh.
  * **Quy tắc 1-1 & phạt Duplicate:** Ghép tham lam theo score giảm dần. Box trùng lặp thứ hai bị phạt nặng thành FP. Bảo toàn 100% ảnh sạch (negative images).
* **Speaker Notes:** Điểm mấu chốt của TV4 là xây dựng bộ chấm độc lập loại bỏ hoàn toàn sai lệch tính toán, đảm bảo dù chạy trên máy nào số liệu cũng khớp chính xác 100% với chuẩn COCO quốc tế.

---

### Slide 3: Kiến Trúc Runner Chung & Cơ Chế Chống Rò Rỉ Dữ Liệu
* **Nội dung:**
  * **UnifiedRunner đa cấu hình:** Chạy batch song song A/B/C/P/Ablations, tự động xuất bảng so sánh `comparison_summary.csv` và `comparison_by_class.csv` cho Đạt (TV1) làm Bảng 1 & 2 trong báo cáo Word.
  * **Chống rò rỉ dữ liệu (Leakage Guard):** Cấu hình E1, E3, E4 chỉ nhận cutoff cố định (P=0.30, A=0.15, B=0.05, C=0.10). Chế độ 'auto' bị cấm tuyệt đối trên E1/E3/E4.
  * **Kiểm tra 18 inner-val IDs:** Chế độ auto trên Development bắt buộc đối chiếu khớp đúng 18 ID từ `TV2/split.json`.
* **Speaker Notes:** Runner chung giải quyết bài toán cốt lõi: ngăn ngừa tuyệt đối rủi ro rò rỉ dữ liệu từ tập Evaluation sang tập Development.

---

### Slide 4: Kết Quả Định Lượng Thực Nghiệm E2
* **Nội dung:** Bảng so sánh 6 cấu hình trên 18 ảnh Development:
  * `E2_clip1_ca_off`: mAP50 = 0.0218, F1 = 0.0469, FP = 109
  * `E2_clip1_ca_on`: mAP50 = 0.2073, F1 = 0.2105, FP = 1
  * `E2_clip2_ca_off`: mAP50 = 0.0355, F1 = 0.0769, FP = 84
  * **`E2_clip2_ca_on` (P đã khóa): mAP50 = 0.2300, F1 = 0.2857, FP = 2**
  * `E2_clip4_ca_off`: mAP50 = 0.0249, F1 = 0.0588, FP = 50
  * `E2_clip4_ca_on`: mAP50 = 0.1309, F1 = 0.2000, FP = 2
* **Speaker Notes:** Trên 18 ảnh Development, cấu hình P đã khóa (clip 2, CA ON) cho mAP50 cao nhất; vì chỉ có 16 GT, chênh lệch 1 TP giữa các cấu hình chưa đủ để kết luận tối ưu.

---

### Slide 5: Phân Tích Cơ Chế & Giới Hạn Khoa Học
* **Nội dung:**
  * **Cơ chế CA:** Triệt tiêu FP từ 84-109 xuống còn 1-2 hộp nhờ trích xuất đặc trưng định hướng 1 chiều.
  * **Đánh đổi clip_limit:** clip=1.0 thiếu tương phản, clip=4.0 khuếch đại hạt sỏi làm mất vết nứt ngang D10. clip=2.0 cân bằng tốt nhất.
  * **Giới hạn Train-Inference Mismatch:** Checkpoint P được train với clip 2 và CA ON. Việc đổi clip hoặc tắt CA lúc suy luận tạo lệch phân bố train-test, do đó số FP tăng khi CA OFF không chứng minh cơ chế lọc hướng độc lập của CA, và clip 2 đạt kết quả cao một phần vì trùng với lúc train.
* **Speaker Notes:** Đây là phần thể hiện tư duy khoa học phản biện sâu sắc của nhóm, thẳng thắn thừa nhận giới hạn train-inference mismatch theo đúng tinh thần câu hỏi phản biện 21.

---

### Slide 6: Tổng Kết Bàn Giao
* **Nội dung:** Bàn giao trọn vẹn văn bản Word, Slide PowerPoint, Bảng CSV, Biểu đồ và file cấu hình P đã khóa phục vụ Đạt (TV1) thực hiện E3 và TV5 thực hiện E4.
"""
    with open(DELIV_DIR / "TV4_slide_script.md", "w", encoding="utf-8") as f:
        f.write(slide_script_content)

    # 2. Markdown Report content (for easy viewing)
    report_md_content = """# Nội Dung Báo Cáo Phân Hệ TV4 và Thực Nghiệm E2
*(Dành cho Đạt TV1 tổng hợp vào Báo Cáo Đề Tài và Slide Tổng)*

Tài liệu này tổng hợp toàn bộ phần viết, bảng biểu và cơ sở lý luận của TV4:
1. Giao thức đánh giá chuẩn mực COCO Detection Benchmark (pycocotools 2.0.11).
2. Quy tắc ghép nhãn 1-1, trừng phạt duplicate và bảo toàn ảnh sạch.
3. Thiết lập UnifiedRunner và cơ chế khóa cutoff cố định.
4. Bảng số liệu định lượng Thực nghiệm E2 và phân tích độ nhạy.
5. Giới hạn phương pháp luận về Train-Inference Mismatch.

Chi tiết xem tại bản Word chính thức: [TV4_bao_cao_phan_he_va_E2.docx](TV4_bao_cao_phan_he_va_E2.docx)
và báo cáo chi tiết kỹ thuật: [../../docs/e2_parameter_survey_report.md](../../docs/e2_parameter_survey_report.md).
"""
    with open(DELIV_DIR / "TV4_noi_dung_bao_cao.md", "w", encoding="utf-8") as f:
        f.write(report_md_content)

    # 3. Deliverables README.md
    readme_content = """# Gói Bàn Giao Phân Hệ TV4: Thiết Lập Đo Lường, Thực Nghiệm E2 và Slide Thuyết Trình

**Người thực hiện:** TV4 (Tiến — Phụ trách Bộ chấm, Runner chung và Thí nghiệm E2)  
**Người nhận bàn giao:** Đạt (TV1 — Biên tập báo cáo tổng và Thí nghiệm E3) và TV5 (Thí nghiệm E4 và Hướng dẫn tái lập)  
**Ngày bàn giao:** 16/11/2026  
**Cam kết tương thích:** Toàn bộ liên kết trong thư mục này sử dụng **đường dẫn tương đối (relative links)**, bảo đảm hoạt động chính xác 100% trên mọi máy tính.

---

## 1. Danh Mục Thành Phẩm Bàn Giao

| Thành phần bàn giao | Định dạng tập tin | Mục đích sử dụng |
| :--- | :--- | :--- |
| **Phần viết báo cáo đề tài** | [TV4_bao_cao_phan_he_va_E2.docx](TV4_bao_cao_phan_he_va_E2.docx)<br>[TV4_noi_dung_bao_cao.md](TV4_noi_dung_bao_cao.md) | Đạt (TV1) copy/ghép thẳng vào các mục Phương pháp đánh giá, Runner chung và Thực nghiệm E2 trong Báo cáo Word chung. |
| **Slide thuyết trình phân hệ TV4** | [slides/TV4_slides.pptx](slides/TV4_slides.pptx)<br>[TV4_slide_script.md](TV4_slide_script.md) | Slide PowerPoint chuẩn 16:9 thiết kế sẵn (6 slide) kèm kịch bản thuyết minh và speaker notes từng slide. |
| **Cấu hình P đã khóa trên Dev** | [p_locked_config.json](p_locked_config.json) | File JSON đặc tả đầy đủ kiến trúc, trọng số và cutoff 0.30 của P đã khóa ngày 13/11 theo Issue #9. |
| **Bảng số liệu CSV tái lập** | [artifacts/comparison_summary.csv](artifacts/comparison_summary.csv)<br>[artifacts/comparison_by_class.csv](artifacts/comparison_by_class.csv)<br>[artifacts/survey_clip_limit_ca_on.csv](artifacts/survey_clip_limit_ca_on.csv)<br>[artifacts/survey_clip_limit_ca_off.csv](artifacts/survey_clip_limit_ca_off.csv) | Dùng làm Bảng 1 & 2 trong báo cáo và slide; số liệu phân tầng chi tiết. |
| **Biểu đồ cột phân tầng** | [artifacts/figures/stratified_map50_comparison.png](artifacts/figures/stratified_map50_comparison.png)<br>[artifacts/figures/stratified_f1_comparison.png](artifacts/figures/stratified_f1_comparison.png) | Chèn trực tiếp vào mục Kết quả thực nghiệm của slide và báo cáo. |
| **Ảnh trung gian tiền xử lý CLAHE** | [artifacts/intermediate_images/Japan_000070_clahe_sweep_comparison.png](artifacts/intermediate_images/Japan_000070_clahe_sweep_comparison.png)<br>[artifacts/intermediate_images/Japan_000091_clahe_sweep_comparison.png](artifacts/intermediate_images/Japan_000091_clahe_sweep_comparison.png)<br>[artifacts/intermediate_images/Japan_001180_clahe_sweep_comparison.png](artifacts/intermediate_images/Japan_001180_clahe_sweep_comparison.png) | Minh họa sự biến thiên độ tương phản qua các mức clip_limit 1.0, 2.0, 4.0 trên 3 ca tiêu biểu. |

---

## 2. Tóm Tắt Cách Tính Điểm và Quy Tắc Ghép Nhãn Chuẩn

1. **Vì sao dùng Bounding Box thay vì Mask:**
   * Dữ liệu RDD2022 không có nhãn mask pixel; diện tích pixel nứt thực tế chỉ chiếm 1% - 5% diện tích hộp (95% - 99% là nền đường nhựa). Đo Mask mIoU sẽ bị sai lệch hoàn toàn bởi nền đường. Bài toán bảo trì thực tế là Object Detection.
2. **Hệ thống Metric 2 cấp độ:**
   * **Cấp 1 (Ranking):** $mAP@0.5$ (chính) và $mAP@0.5:0.95$ (phụ) theo chuẩn COCO nội suy 101 điểm Recall ($R_{101}$) qua `pycocotools 2.0.11`. Toàn bộ dự đoán được gộp chung (**Global Pooling**), không trung bình cộng ảnh.
   * **Cấp 2 (Operational):** Precision, Recall, F1 tại điểm cắt $\tau_{conf} = 0.30$ và $\tau_{IoU} = 0.5$.
3. **Quy tắc ghép nhãn 1-1 và xử lý ngoại lệ:**
   * Ghép tham lam theo score giảm dần, bảo toàn nhãn (D00, D10, D20).
   * **Duplicate Detection:** Dự đoán trùng lặp thứ 2 trở đi trên cùng 1 GT bị phạt thành False Positive (FP).
   * **Negative Images:** Bảo toàn 100% ảnh không có mục tiêu; mọi dự đoán trên ảnh sạch đều bị tính là FP.

---

## 3. Cấu Hình P Đã Khóa và Phân Tích Độ Nhạy E2

* **Trạng thái khóa P:** Cấu hình Phương pháp P (YOLOv8-s, CLAHE clip 2, CA ON tại P3, reduction 8, imgsz 640, cutoff $\tau_{conf} = 0.30$) đã được **khóa chính thức từ ngày 13/11/2026** (theo [Issue #9](https://github.com/KatoPan625/Computer_Vision_41/issues/9)). E2 không dùng để chọn hay khóa lại P (tránh biến Evaluation thành tập chọn mô hình sau khi E1 đã mở).
* **Kết quả trên 18 ảnh Development:**
  * Cấu hình P đã khóa đạt $mAP@0.5 = 0.2300$, $mAP@0.5:0.95 = 0.0738$, $F1 = 0.2857$.
  * **Nhận xét quan trọng:** *"Trên 18 ảnh Development, cấu hình P đã khóa (clip 2, CA ON) cho mAP50 cao nhất; vì chỉ có 16 GT, chênh lệch 1 TP giữa các cấu hình chưa đủ để kết luận tối ưu."*
* **Giới hạn Train-Inference Mismatch:**
  * Checkpoint duy nhất được huấn luyện cố định với clip 2 và CA ON. Việc đổi clip hoặc tắt CA lúc suy luận tạo lệch phân bố train-test.
  * Vì vậy, số FP tăng vọt khi CA OFF phản ánh mô hình phụ thuộc vào trọng số của CA, chưa chứng minh được cơ chế lọc hướng độc lập của CA, và clip 2 đạt kết quả cao một phần lớn vì trùng với điều kiện lúc train (tương tự giới hạn câu 21 trong `TV2/docs/q02_defense_notes.md`).

---

## 4. Hướng Dẫn Tái Lập Toàn Bộ Số Liệu 1-Click

Để tái lập lại toàn bộ bảng số liệu CSV, biểu đồ phân tầng và ảnh trung gian từ mã nguồn:

```powershell
python TV4/run_e2_survey.py
```

Lệnh này sẽ tự động đọc dữ liệu 18 ảnh validation, tính toán qua `TV4Evaluator` (chuẩn `pycocotools 2.0.11`) và lưu kết quả vào `TV4/results/e2_survey/`.
"""
    with open(DELIV_DIR / "README.md", "w", encoding="utf-8") as f:
        f.write(readme_content)

    print("Created markdown deliverables.")


def main():
    DELIV_DIR.mkdir(parents=True, exist_ok=True)
    copy_artifacts()
    create_locked_config_json()
    create_word_document()
    create_pptx_slides()
    create_markdown_deliverables()
    print("ALL TV4 DELIVERABLES CREATED SUCCESSFULLY!")


if __name__ == "__main__":
    main()
