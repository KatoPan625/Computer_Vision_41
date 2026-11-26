"""Xuất bộ slide thuyết trình P05 (TV3) bằng python-pptx chuẩn.

Đọc ảnh trung gian trong TV3/deliverables/p05/assets/ và kết quả khảo sát độ nhạy E2 (3 mức CLAHE + 3 mức CA)
trong TV3/deliverables/e2_parameter_survey/ nếu đã tạo; không chạy model hay đọc Evaluation.
"""

import argparse
import csv
from pathlib import Path
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

TV3 = Path(__file__).resolve().parents[2]
REPO = TV3.parent
ASSET_DIR = TV3 / 'deliverables/p05/assets'
E2_DIR = TV3 / 'deliverables/e2_parameter_survey'
DEFAULT_OUTPUT = TV3 / 'deliverables/p05/TV3_P05_slides.pptx'

C_BG = RGBColor(0xFA, 0xFC, 0xFD)
C_NAVY = RGBColor(0x15, 0x38, 0x4D)
C_TEAL = RGBColor(0x00, 0x7E, 0x87)
C_TEXT = RGBColor(0x25, 0x3E, 0x4D)
C_MUTED = RGBColor(0x4F, 0x65, 0x71)
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
C_ROW_ALT = RGBColor(0xF0, 0xF5, 0xF6)
FONT = 'Noto Sans'


def _set_bg(slide, color=C_BG):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def _add_text(slide, text, left, top, width, height, *, size=18, color=C_TEXT, bold=False, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Pt(2)
    for idx, line in enumerate(text.split('\n')):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align
        run = p.add_run()
        run.text = line
        run.font.name = FONT
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = color
    return box


def _new_slide(prs, title, page_num, subtitle=''):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_bg(slide)
    _add_text(slide, title, 0.55, 0.35, 11.9, 0.65, size=28, color=C_NAVY, bold=True)
    if subtitle:
        _add_text(slide, subtitle, 0.55, 1.0, 11.9, 0.5, size=15, color=C_MUTED)
    _add_text(slide, f'{page_num:02d}', 12.2, 6.95, 0.65, 0.35, size=12, color=C_MUTED, align=PP_ALIGN.RIGHT)
    return slide


def _add_table(slide, rows, left, top, col_widths, height, *, font_size=13):
    n_rows, n_cols = len(rows), len(rows[0])
    total_w = sum(col_widths)
    shape = slide.shapes.add_table(n_rows, n_cols, Inches(left), Inches(top), Inches(total_w), Inches(height))
    tbl = shape.table
    for j, w in enumerate(col_widths):
        tbl.columns[j].width = Inches(w)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = tbl.cell(i, j)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = C_NAVY if i == 0 else (C_WHITE if i % 2 else C_ROW_ALT)
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
            run = p.add_run()
            run.text = str(val)
            run.font.name = FONT
            run.font.size = Pt(font_size)
            run.font.bold = i == 0
            run.font.color.rgb = C_WHITE if i == 0 else C_TEXT
    return shape


def _add_notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def _add_picture_fit(slide, img_path: Path, left, top, max_w, max_h):
    if not img_path.is_file():
        return None
    from PIL import Image
    with Image.open(img_path) as im:
        iw, ih = im.size
    ratio = min(max_w / iw, max_h / ih)
    w, h = iw * ratio, ih * ratio
    x = left + (max_w - w) / 2
    y = top + (max_h - h) / 2
    return slide.shapes.add_picture(str(img_path), Inches(x), Inches(y), width=Inches(w), height=Inches(h))


def _load_ca_summary_rows():
    csv_path = E2_DIR / 'ca_reduction_summary.csv'
    if not csv_path.is_file():
        return [
            ['r (m)', 'mAP@0.5', 'mAP50-95', 'F1 (.30)', 'TP/FP/FN'],
            ['r = 4 (m=32)', 'Chưa chạy', '—', '—', '—'],
            ['r = 8 (m=16, khóa)', '0.2300', '0.0738', '0.2857', '3 / 2 / 13'],
            ['r = 16 (m=8)', 'Chưa chạy', '—', '—', '—'],
        ]
    rows = [['r (m)', 'mAP@0.5', 'mAP50-95', 'F1 (.30)', 'TP/FP/FN']]
    with csv_path.open(encoding='utf-8') as f:
        for rec in csv.DictReader(f):
            tag = ' (khóa)' if int(rec['reduction']) == 8 else ''
            rows.append([
                f"r = {rec['reduction']} (m={rec['bottleneck_m']}){tag}",
                f"{float(rec['map50']):.4f}",
                f"{float(rec['map50_95']):.4f}",
                f"{float(rec['f1']):.4f}",
                f"{rec['tp']} / {rec['fp']} / {rec['fn']}",
            ])
    return rows


def build_slides(output: Path = DEFAULT_OUTPUT) -> dict:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    # Slide 1: Bài toán và phương pháp P
    s1 = _new_slide(prs, 'Bài toán và phương pháp đề xuất P', 1)
    _add_text(s1, 'Phát hiện bounding box\nD00 (dọc) / D10 (ngang) / D20 (lưới)', 0.55, 1.45, 5.8, 1.1, size=22, color=C_NAVY, bold=True)
    _add_text(s1, '• Tín hiệu vết nứt gần mức sáng nền nhựa.\n• Biên yếu khó tách khỏi texture và bóng đổ.', 0.55, 2.75, 5.8, 1.1, size=17)
    _add_text(s1, 'Phương pháp P:\nCLAHE NumPy trên kênh L (trước resize)\n+ Coordinate Attention tại P3 (YOLOv8-s)', 0.55, 4.1, 5.8, 1.5, size=19, color=C_TEAL, bold=True)
    _add_text(s1, 'Production P đã khóa 13/11/2026 (cutoff 0.30).\nE1 chưa cho thấy P dẫn đầu; phân tích rõ giới hạn.', 0.55, 5.85, 5.8, 0.9, size=14, color=C_MUTED)
    _add_picture_fit(s1, ASSET_DIR / 'Japan_000070_raw_bgr.png', 6.8, 1.35, 5.8, 4.9)
    _add_text(s1, 'Japan_000070 (600×600) — Development inner-validation', 6.8, 6.35, 5.8, 0.45, size=13, color=C_MUTED, align=PP_ALIGN.CENTER)
    _add_notes(s1, 'Bài toán Object Detection 3 lớp D00/D10/D20 theo nhãn VOC XML. CLAHE xử lý miền pixel (Chương 2), CA điều biến đặc trưng P3 (Chương 5).')

    # Slide 2: Kỹ thuật 1 - CLAHE NumPy trên kênh L
    s2 = _new_slide(prs, 'Kỹ thuật 1: CLAHE tự cài bằng NumPy trên kênh L', 2, 'Histogram cục bộ có clipping, phân phối phần dư, CDF/LUT và nội suy song tuyến')
    _add_text(s2, 'Kênh L trước CLAHE', 0.55, 1.65, 3.6, 0.35, size=15, color=C_NAVY, bold=True, align=PP_ALIGN.CENTER)
    _add_text(s2, 'Kênh L sau CLAHE (clip=2.0)', 4.35, 1.65, 3.6, 0.35, size=15, color=C_NAVY, bold=True, align=PP_ALIGN.CENTER)
    _add_picture_fit(s2, ASSET_DIR / 'Japan_000087_l_before.png', 0.55, 2.05, 3.6, 3.6)
    _add_picture_fit(s2, ASSET_DIR / 'Japan_000087_l_after.png', 4.35, 2.05, 3.6, 3.6)
    _add_text(
        s2,
        '• Lưới 8 × 8 ô (tile_grid_size), 256 mức L.\n'
        '• Ngưỡng cắt: τ_t = max(1, ⌊λ·N_t / 256⌋).\n'
        '• Tự cài 100% bằng NumPy (clahe.py), không gọi cv2.createCLAHE.\n'
        '• Áp dụng đúng 1 lần trước LetterBox; giữ nguyên a, b.',
        8.25, 2.0, 4.5, 3.6, size=15,
    )
    _add_text(s2, 'Japan_000087 (1024×1024, Development). Giãn tương phản làm rõ cả vết nứt lẫn texture nền nhựa.', 0.55, 6.0, 12.1, 0.6, size=14, color=C_MUTED)
    _add_notes(s2, 'Tuân thủ quy tắc hàm dựng sẵn (YC06): không gọi cv2.createCLAHE trong đường suy luận P; đã kiểm khớp bit-exact OpenCV trên 63 ảnh Development.')

    # Slide 3: Kỹ thuật 2 - Coordinate Attention tại P3
    s3 = _new_slide(prs, 'Kỹ thuật 2: Coordinate Attention tại nhánh P3', 3, 'Gộp trung bình 1D theo hai trục H/W, giữ tọa độ không gian và tạo hai cổng sigmoid')
    _add_picture_fit(s3, ASSET_DIR / 'coordinate_attention.png', 0.55, 1.55, 12.2, 4.1)
    _add_text(s3, 'Y_c(i, j) = X_c(i, j) · a_c^h(i) · a_c^w(j)      |      m = max(8, ⌊C / r⌋)', 0.55, 5.75, 12.2, 0.5, size=20, color=C_TEAL, bold=True, align=PP_ALIGN.CENTER)
    _add_text(s3, '• Nhánh P3 có C = 128 kênh (80×80 tại imgsz 640); r = 4 / 8 / 16 tương ứng bottleneck m = 32 / 16 / 8.\n• Khi CA OFF trả trực tiếp tensor X (identity), không thay đổi đồ thị PAN 15→16.', 0.55, 6.25, 12.2, 0.7, size=14, color=C_MUTED)
    _add_notes(s3, 'Kế thừa Hou et al. (CVPR 2021), cài đặt bằng toán tử cơ sở PyTorch tại attention.py; tổng tham số tăng đúng +4,256 tại r=8.')

    # Slide 4: Kiến trúc và Pipeline P
    s4 = _new_slide(prs, 'Kiến trúc và Pipeline hoàn chỉnh của phương pháp P', 4, 'CLAHE áp trước LetterBox 640; CA node 22 chèn riêng trên nhánh P3 trực tiếp vào Detect node 23')
    _add_picture_fit(s4, ASSET_DIR / 'pipeline.png', 0.55, 1.55, 12.2, 4.4)
    _add_text(s4, 'API chuẩn TV2/TV3: load_checkpoint(best.pt) → predict(raw_bgr) → boxes (XYXY 0-based), class_ids (0/1/2), scores (floor 0.001, NMS 0.5).', 0.55, 6.15, 12.2, 0.65, size=14, color=C_MUTED)
    _add_notes(s4, 'Đường PAN node 15→16 giữ nguyên để P4/P5 không bị nhiễu khi khởi tạo CA. Bắt buộc nạp bằng load_checkpoint của TV3.')

    # Slide 5: Khảo sát E2 - Kỹ thuật 1: CLAHE 3 giá trị (1.0 / 2.0 / 4.0)
    s5 = _new_slide(prs, 'Khảo sát độ nhạy E2 (1/2): CLAHE clip_limit ∈ {1.0, 2.0, 4.0}', 5, 'Đánh giá trên 18 ảnh Development inner-validation (16 GT, cutoff 0.30, bộ chấm TV4 pycocotools)')
    clahe_rows = [
        ['clip_limit (CA ON)', 'mAP@0.5', 'mAP50-95', 'F1 (.30)', 'TP/FP/FN'],
        ['clip = 1.0', '0.2073', '0.0624', '0.2105', '2 / 1 / 14'],
        ['clip = 2.0 (khóa)', '0.2300', '0.0738', '0.2857', '3 / 2 / 13'],
        ['clip = 4.0', '0.1309', '0.0541', '0.2000', '2 / 2 / 14'],
    ]
    _add_table(s5, clahe_rows, 0.55, 1.65, [2.05, 1.05, 1.1, 1.0, 1.25], 2.2, font_size=12)
    _add_text(
        s5,
        'Nhận xét độ nhạy & cơ chế lý thuyết:\n'
        '• clip = 1.0: Cắt histogram chặt → giữ FP ảnh âm = 0 nhưng biên nứt tầng trung bình chưa đủ nổi.\n'
        '• clip = 2.0 (khóa): Trùng điều kiện lúc huấn luyện; không suy ra tối ưu toàn cục.\n'
        '• clip = 4.0: Khuếch đại mạnh texture hạt nhựa đường, mAP50 giảm còn 0.1309.',
        0.55, 4.05, 6.45, 2.7, size=14,
    )
    clahe_fig = E2_DIR / 'figures/Japan_000070_clahe_3levels_pipeline.png'
    if clahe_fig.is_file():
        _add_picture_fit(s5, clahe_fig, 7.15, 1.55, 5.7, 5.3)
    else:
        _add_picture_fit(s5, ASSET_DIR / 'Japan_000087_l_after.png', 7.3, 1.8, 5.2, 4.5)
    _add_notes(s5, 'Số liệu khớp 100% báo cáo E2 của TV4 (TV4/docs/e2_parameter_survey_report.md). Lưu ý giới hạn inference-only train-test mismatch tại clip 1.0 và 4.0.')

    # Slide 6: Khảo sát E2 - Kỹ thuật 2: Coordinate Attention r ∈ {4, 8, 16}
    s6 = _new_slide(prs, 'Khảo sát độ nhạy E2 (2/2): CA reduction r ∈ {4, 8, 16}', 6, '18 ảnh Dev val (cutoff 0.30). Lưu ý: r=8 dùng best.pt 07/11 (OpenCV CLAHE), r=4/16 train mới (NumPy CLAHE)')
    ca_rows = _load_ca_summary_rows()
    _add_table(s6, ca_rows, 0.55, 1.65, [2.15, 1.05, 1.1, 1.0, 1.25], 2.2, font_size=12)
    _add_text(
        s6,
        'Nhận xét độ nhạy & giới hạn so sánh:\n'
        '• r = 4 (m = 32): Nút thắt rộng, nhiều tham số trên tập 45 ảnh (TP = 1 tại cutoff 0.30).\n'
        '• r = 8 (m = 16, khóa): Tái sử dụng best.pt 07/11 (OpenCV CLAHE).\n'
        '• r = 16 (m = 8): Nén mạnh 128 kênh P3 → điểm tin cậy giảm (TP = 0 tại 0.30).\n'
        '• Chênh lệch lẫn ảnh hưởng CLAHE/môi trường train → chỉ mô tả độ nhạy, không kết luận r=8 tốt nhất.',
        0.55, 4.0, 6.55, 2.85, size=13,
    )
    ca_fig = E2_DIR / 'figures/Japan_000091_ca_r4_r8_r16_pipeline.png'
    if ca_fig.is_file():
        _add_picture_fit(s6, ca_fig, 7.2, 1.55, 5.65, 5.3)
    else:
        _add_picture_fit(s6, ASSET_DIR / 'Japan_000345_p3_after_ca.png', 7.3, 1.8, 5.2, 4.5)
    _add_notes(s6, 'Khảo sát bổ sung 3 giá trị r ∈ {4, 8, 16} chỉ dùng mô tả độ nhạy vì r=8 dùng checkpoint khóa 07/11 (OpenCV CLAHE theo P_LOCK.md) còn r=4/16 train bằng NumPy CLAHE trên môi trường hiện tại. Không kết luận r=8 tối ưu.')

    # Slide 7: Kết quả E1 và E3 trên Evaluation
    s7 = _new_slide(prs, 'Kết quả đối chứng E1 và Ablation E3 trên Evaluation', 7, '27 ảnh Evaluation (42 GT), bộ chấm pycocotools 2.0.11; P không dẫn đầu E1')
    _add_text(s7, 'E1: So sánh A / B / C / P (TV2)', 0.55, 1.6, 5.4, 0.4, size=17, color=C_NAVY, bold=True)
    _add_text(s7, 'E3: Ablation trên cùng checkpoint P (TV1)', 6.35, 1.6, 6.3, 0.4, size=17, color=C_NAVY, bold=True)
    e1_rows = [
        ['Model', 'AP50', 'AP50–95', 'Cutoff'],
        ['A (YOLOv8-n raw)', '0.0429', '0.0195', '0.15'],
        ['B (YOLOv8-n+CLAHE)', '0.0784', '0.0257', '0.05'],
        ['C (Faster R-CNN)', '0.0215', '0.0075', '0.10'],
        ['P (YOLOv8-s+CLAHE+CA)', '0.0327', '0.0161', '0.30'],
    ]
    e3_rows = [
        ['Chế độ E3', 'AP50', 'F1 (.30)', 'TP/FP/FN'],
        ['full (CLAHE+CA)', '0.0327', '0.0833', '2 / 4 / 40'],
        ['clahe_off', '0.0691', '0.0000', '0 / 1 / 42'],
        ['ca_off', '0.0079', '0.0373', '3 / 116 / 39'],
        ['both_off', '0.0087', '0.0000', '0 / 191 / 42'],
    ]
    _add_table(s7, e1_rows, 0.55, 2.05, [2.4, 1.0, 1.1, 0.95], 2.75, font_size=12)
    _add_table(s7, e3_rows, 6.35, 2.05, [2.05, 1.1, 1.15, 1.9], 2.75, font_size=12)
    _add_text(s7, '• P dùng scale s, A/B dùng scale n nên E1 không tách riêng lợi ích CLAHE/CA.\n• Trên E3, tắt CA làm FP tăng vọt (4 → 116) do mô hình đã đồng thích nghi với CA.', 0.55, 5.05, 5.5, 1.4, size=14, color=C_MUTED)
    _add_text(s7, '• CLAHE OFF có AP50 cao nhất E3 (0.0691) nhưng P/R/F1 tại cutoff 0.30 đều bằng 0.\n• Không dùng kết quả Evaluation để chọn lại cấu hình hay cutoff.', 6.35, 5.05, 6.2, 1.4, size=14, color=C_TEAL, bold=True)
    _add_notes(s7, 'Nguồn: TV2/reports/tv2_e1_20261109/e1_results.csv và TV1/results/e3/evaluation/e3_run_manifest.json.')

    # Slide 8: Cấu hình khóa, đóng góp TV3 và hỗ trợ E4
    s8 = _new_slide(prs, 'Cấu hình khóa, đóng góp TV3 và hỗ trợ tích hợp', 8)
    _add_text(s8, 'Production P đã khóa (13/11/2026)', 0.55, 1.45, 5.8, 0.45, size=20, color=C_TEAL, bold=True)
    _add_text(
        s8,
        '• clip_limit = 2.0, tile = (8, 8), r = 8, imgsz = 640.\n'
        '• CLAHE = ON, CA = ON, cutoff khóa = 0.30.\n'
        '• Checkpoint SHA256: 972fb4ac...50a3f0e.\n'
        '• Khóa sau E1 theo Issue #9, không chọn lại theo Evaluation.',
        0.55, 2.0, 5.8, 2.0, size=15,
    )
    _add_text(s8, 'Đóng góp TV3 & Tách bạch kế thừa (YC06)', 6.7, 1.45, 5.9, 0.45, size=20, color=C_NAVY, bold=True)
    _add_text(
        s8,
        '• Tự cài CLAHE NumPy (không dùng cv2.createCLAHE).\n'
        '• Chèn CA trên nhánh P3 + công tắc E3 + kiểm chứng 320+ tests.\n'
        '• Kế thừa rõ ràng YOLOv8-s, thuật toán CLAHE và CA [1]–[5].\n'
        '• Cung cấp run_p_inference_e4.py hỗ trợ TV5 chạy E4 thật.',
        6.7, 2.0, 5.9, 2.0, size=15,
    )
    _add_text(
        s8,
        'Giới hạn công bố trung thực: (1) Tập dữ liệu nhỏ (45 train / 18 val / 27 eval); '
        '(2) Checkpoint khóa 07/11 train bằng OpenCV CLAHE (đã kiểm khớp bit-exact với NumPy CLAHE trên 63 ảnh Dev); '
        '(3) E4 thực đo (6 mức α ∈ {1.0..0.0}): P gãy cùng mức α* = 0.25 với tuyến A; giả thuyết đẩy điểm gãy xuống thấp hơn A không được ủng hộ.',
        0.55, 4.5, 12.1, 1.5, size=15, color=C_MUTED,
    )
    _add_text(s8, 'Gói P05 & E2 của TV3 đã đồng bộ 100% với main và sẵn sàng ghép báo cáo chung.', 0.55, 6.2, 12.1, 0.5, size=17, color=C_TEAL, bold=True)
    _add_notes(s8, 'Script dựng slide bằng python-pptx chuẩn (TV3/scripts/proposed_method/build_p05_slides.py).')

    output.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(output))
    return {'output': str(output), 'slide_count': len(prs.slides)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    info = build_slides(args.output)
    print(f"Wrote {info['output']} ({info['slide_count']} slides)")


if __name__ == '__main__':
    main()
