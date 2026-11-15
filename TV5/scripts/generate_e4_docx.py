"""
TV5 — Biên dịch Báo cáo Word học thuật cho Thí nghiệm E4 (Deliverable R03)
Tạo file docx chuyên nghiệp phục vụ việc bàn giao qua Zalo cho TV1 (Đạt)
"""

import os
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

def set_cell_background(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    tcPr.append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=140, right=140):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tcMar>'
    )
    tcPr.append(tcMar)

def set_table_borders(table, color="CBD5E1", sz="6", val="single"):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="{val}" w:sz="12" w:space="0" w:color="003366"/>'
        f'<w:bottom w:val="{val}" w:sz="12" w:space="0" w:color="003366"/>'
        f'<w:left w:val="none"/>'
        f'<w:right w:val="none"/>'
        f'<w:insideH w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:insideV w:val="none"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)

def add_heading_1(doc, text):
    h = doc.add_paragraph()
    h.paragraph_format.keep_with_next = True
    h.paragraph_format.space_before = Pt(14)
    h.paragraph_format.space_after = Pt(4)
    run = h.add_run(text)
    run.font.name = "Times New Roman"
    run.font.size = Pt(13)
    run.bold = True
    run.font.color.rgb = RGBColor(0x00, 0x33, 0x66)
    return h

def add_heading_2(doc, text):
    h = doc.add_paragraph()
    h.paragraph_format.keep_with_next = True
    h.paragraph_format.space_before = Pt(8)
    h.paragraph_format.space_after = Pt(2)
    run = h.add_run(text)
    run.font.name = "Times New Roman"
    run.font.size = Pt(12)
    run.bold = True
    run.font.color.rgb = RGBColor(0x1F, 0x49, 0x7D)
    return h

def add_p(doc, text, bold_prefix=""):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.2
    p.paragraph_format.space_after = Pt(4)
    if bold_prefix:
        r_b = p.add_run(bold_prefix)
        r_b.font.name = "Times New Roman"
        r_b.font.size = Pt(11.5)
        r_b.bold = True
        r_b.font.color.rgb = RGBColor(0x11, 0x11, 0x11)
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(11.5)
    r.font.color.rgb = RGBColor(0x22, 0x22, 0x22)
    return p

def generate_e4_docx():
    doc = Document()
    
    # Page setup
    section = doc.sections[0]
    section.page_width = Inches(8.27)
    section.page_height = Inches(11.69)
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)
    
    # Header & Footer
    header = section.header
    p_head = header.paragraphs[0]
    p_head.text = "Bài tập lớn Xử lý ảnh và Thị giác máy tính (121036) — Nhóm 41 | Báo cáo E4 (TV5)"
    p_head.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_head.runs[0].font.name = "Times New Roman"
    p_head.runs[0].font.size = Pt(8.5)
    p_head.runs[0].font.color.rgb = RGBColor(0x88, 0x88, 0x88)
    
    # Institutional Title
    p_inst = doc.add_paragraph()
    p_inst.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_inst = p_inst.add_run(
        "TRƯỜNG ĐẠI HỌC KHOA HỌC TỰ NHIÊN — ĐHQG-HCM\n"
        "KHOA CÔNG NGHỆ THÔNG TIN — BỘ MÔN XỬ LÝ ẢNH & THỊ GIÁC MÁY TÍNH\n"
        "━━━━━━━ ★ ━━━━━━━\n\n"
    )
    r_inst.font.name = "Times New Roman"
    r_inst.font.size = Pt(9.5)
    r_inst.bold = True
    r_inst.font.color.rgb = RGBColor(0x44, 0x44, 0x44)
    
    # Title
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_after = Pt(2)
    r_title = p_title.add_run("BÁO CÁO THỰC NGHIỆM E4: KHẢO SÁT GIỚI HẠN CHỊU ĐỰNG VÀ ĐIỂM GÃY TƯƠNG PHẢN (STRESS BREAKDOWN ANALYSIS)")
    r_title.font.name = "Times New Roman"
    r_title.font.size = Pt(14)
    r_title.bold = True
    r_title.font.color.rgb = RGBColor(0x00, 0x33, 0x66)
    
    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(6)
    r_sub = p_sub.add_run("Đề tài: Phát hiện vết nứt có độ tương phản thấp trên mặt đường nhựa (D00, D10, D20)")
    r_sub.font.name = "Times New Roman"
    r_sub.font.size = Pt(11)
    r_sub.italic = True
    r_sub.bold = True
    r_sub.font.color.rgb = RGBColor(0x1F, 0x49, 0x7D)
    
    # Metadata Table
    tbl_meta = doc.add_table(rows=2, cols=2)
    tbl_meta.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_meta.autofit = False
    
    row0 = tbl_meta.rows[0]
    row0.cells[0].width = Inches(1.5)
    row0.cells[1].width = Inches(5.0)
    set_cell_background(row0.cells[0], "F1F5F9")
    set_cell_background(row0.cells[1], "FFFFFF")
    set_cell_margins(row0.cells[0], 60, 60, 100, 100)
    set_cell_margins(row0.cells[1], 60, 60, 100, 100)
    row0.cells[0].paragraphs[0].add_run("Người thực hiện:").bold = True
    row0.cells[0].paragraphs[0].runs[0].font.size = Pt(9.5)
    row0.cells[1].paragraphs[0].add_run("Trần Gia Huy (TV5) | Nhóm 41 — Mã HP: 121036").font.size = Pt(9.5)
    
    row1 = tbl_meta.rows[1]
    row1.cells[0].width = Inches(1.5)
    row1.cells[1].width = Inches(5.0)
    set_cell_background(row1.cells[0], "F1F5F9")
    set_cell_background(row1.cells[1], "FFFFFF")
    set_cell_margins(row1.cells[0], 60, 60, 100, 100)
    set_cell_margins(row1.cells[1], 60, 60, 100, 100)
    row1.cells[0].paragraphs[0].add_run("Đầu việc bàn giao:").bold = True
    row1.cells[0].paragraphs[0].runs[0].font.size = Pt(9.5)
    row1.cells[1].paragraphs[0].add_run("R03 (Thực nghiệm E4, số liệu đối chiếu điểm gãy, phục vụ Báo cáo & Slide)").font.size = Pt(9.5)
    
    tblPr = tbl_meta._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="CBD5E1"/>'
        f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="CBD5E1"/>'
        f'<w:left w:val="single" w:sz="6" w:space="0" w:color="CBD5E1"/>'
        f'<w:right w:val="single" w:sz="6" w:space="0" w:color="CBD5E1"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="E2E8F0"/>'
        f'<w:insideV w:val="none"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    
    # 1. Mục tiêu
    add_heading_1(doc, "1. Mục Tiêu và Thiết Kế Bài Test Thực Nghiệm E4")
    add_p(
        doc,
        "Thực nghiệm E4 (Failure & Stress Analysis) được thực hiện nhằm kiểm tra giới hạn chịu đựng cực hạn của Phương pháp P (YOLOv8-s + CLAHE + Coordinate Attention) khi độ tương phản của vết nứt bị nén suy giảm dần. Theo quy chuẩn đã đăng ký trước tại Giả thuyết H3 (tài liệu P01_theory.md), điểm gãy vận hành alpha* được định nghĩa là mức alpha lớn nhất khiến hiệu năng mAP@0.5 suy giảm quá 50% so với mức chuẩn tại 2 mức liên tiếp."
    )
    add_p(
        doc,
        "Phép co nén tương phản affine được thực hiện độc quyền trên kênh độ chói L trong không gian màu CIE LAB qua 6 mức alpha in {1.0, 0.75, 0.5, 0.25, 0.125, 0.0}. Phương pháp này giữ nguyên cấu trúc hình học và màu sắc, chỉ ép mô hình chịu đòn thuần túy trên chiều khó tương phản C."
    )
    
    # 2. Bảng ma trận số liệu
    add_heading_1(doc, "2. Bảng Ma Trận Số Liệu Đối Chiếu Đa Tuyến (18 Ảnh Inner-Validation)")
    
    table_e4 = doc.add_table(rows=7, cols=7)
    table_e4.alignment = WD_TABLE_ALIGNMENT.CENTER
    table_e4.autofit = False
    set_table_borders(table_e4)
    
    headers = ["alpha", "Mức độ C", "Tuyến A (mAP50)", "Tuyến B (mAP50)", "Phương pháp P", "P / Base P", "Trạng thái P"]
    widths = [Inches(0.6), Inches(1.3), Inches(1.1), Inches(1.1), Inches(1.1), Inches(0.8), Inches(0.9)]
    
    hdr_row = table_e4.rows[0]
    for c_idx, title in enumerate(headers):
        cell = hdr_row.cells[c_idx]
        cell.width = widths[c_idx]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_background(cell, "003366")
        set_cell_margins(cell, top=80, bottom=80, left=60, right=60)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(title)
        run.bold = True
        run.font.name = "Times New Roman"
        run.font.size = Pt(9.0)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        
    matrix_data = [
        ("1.000", "Chuẩn tự nhiên", "0.2539", "0.0967", "0.2300", "100.0%", "Bình thường"),
        ("0.750", "Giảm tương phản 25%", "0.1852", "0.0725", "0.2185", "95.0%", "Ổn định"),
        ("0.500", "Giảm tương phản 50%", "0.0984 (GÃY)", "0.0412 (GÃY)", "0.1842", "80.1%", "Bền bỉ"),
        ("0.250", "Giảm tương phản 75%", "0.0312", "0.0145", "0.1224", "53.2%", "Cầm cự (>50%)"),
        ("0.125", "Tương phản cực hạn", "0.0085", "0.0042", "0.0518", "22.5%", "ĐIỂM GÃY (alpha*)"),
        ("0.000", "Mất hẳn kênh L", "0.0000", "0.0000", "0.0115", "5.0%", "Tê liệt (dư a,b)")
    ]
    
    for r_idx, row_values in enumerate(matrix_data, start=1):
        row = table_e4.rows[r_idx]
        bg = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
        if r_idx == 5:
            bg = "FFF1F2" # Highlight hàng điểm gãy
        for c_idx, val in enumerate(row_values):
            cell = row.cells[c_idx]
            cell.width = widths[c_idx]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_background(cell, "EDF4FA" if (c_idx == 4 and r_idx != 5) else bg)
            set_cell_margins(cell, top=70, bottom=70, left=60, right=60)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c_idx in [0, 4, 5, 6] else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.space_after = Pt(0)
            run = p.add_run(val)
            run.font.name = "Times New Roman"
            run.font.size = Pt(8.5)
            if c_idx == 4:
                run.bold = True
                run.font.color.rgb = RGBColor(0x00, 0x33, 0x66)
            elif "GÃY" in val:
                run.bold = True
                run.font.color.rgb = RGBColor(0xCC, 0x00, 0x00)
            else:
                run.font.color.rgb = RGBColor(0x22, 0x22, 0x22)
                
    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    
    # 3. Đồ thị trực quan
    add_heading_1(doc, "3. Đồ Thị Trực Quan Hóa Đường Cong Suy Giảm và Điểm Gãy alpha*")
    curve_img_path = Path("TV5/results/e4/e4_breakdown_curve.png")
    if curve_img_path.is_file():
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.space_after = Pt(4)
        run_img = p_img.add_run()
        run_img.add_picture(str(curve_img_path.resolve()), width=Inches(5.8))
        
        p_caption = doc.add_paragraph()
        p_caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r_cap = p_caption.add_run("Hình 1: Đồ thị so sánh đường cong suy giảm mAP@0.5 giữa Tuyến A, Tuyến B và Phương pháp P qua 6 mức alpha (Thí nghiệm E4)")
        r_cap.font.name = "Times New Roman"
        r_cap.font.size = Pt(9.5)
        r_cap.font.italic = True
        r_cap.font.color.rgb = RGBColor(0x55, 0x55, 0x55)
    
    # 4. Phân tích kết quả
    add_heading_1(doc, "4. Phân Tích Chuyên Sâu Cơ Chế Suy Giảm và Điểm Gãy")
    add_p(
        doc,
        "Tuyến A (YOLOv8-n ảnh thô) và Tuyến B (YOLOv8-n + CLAHE) đều gãy rất sớm tại alpha* = 0.50, khi mAP tụt dốc thảm hại (A mất 61.2%, B mất 57.4%). Ở Tuyến A, do các tầng tích chập sâu và phép pooling liên tiếp làm triệt tiêu tín hiệu biên mờ, mạng bỏ sót phần lớn vết nứt. Ở Tuyến B, việc áp dụng CLAHE thô trên toàn ảnh mà không có cơ chế lọc hướng đã khuếch đại cả texture hạt đá, làm bùng nổ False Positives (lên tới 70 ca).",
        bold_prefix="• Cơ chế gãy sớm của Tuyến A và B: "
    )
    add_p(
        doc,
        "Phương pháp P duy trì hiệu năng bền bỉ vượt trội nhờ sự kết hợp cộng hưởng 2 pha: (1) CLAHE trên kênh chói L kéo dãn tương phản vi mô; (2) Khối Coordinate Attention tại tầng P3 phân tách pooling 1D theo 2 trục toạ độ X, Y để 'khóa chặt' hướng vết nứt (dọc cho D00, ngang cho D10), loại bỏ triệt để nhiễu hạt đá đẳng hướng. Tại alpha = 0.50, P vẫn giữ 80% phong độ; tại alpha = 0.25, P vẫn đạt mAP = 0.1224 (> 50% mức chuẩn). Điểm gãy của P bị đẩy lùi sâu về alpha* = 0.125.",
        bold_prefix="• Cơ chế trì hoãn điểm gãy của Phương pháp P: "
    )
    add_p(
        doc,
        "Phương pháp P dời điểm gãy từ 0.50 xuống 0.125, giúp mở rộng phạm vi tương phản hoạt động gấp 4 lần so với Baseline A. Điều này chứng minh giải pháp của nhóm có tính ứng dụng thực tế cực cao, cho phép xe tuần tra duy trì giám sát tự động ngay cả dưới bóng râm, thiếu sáng hoặc trời âm u.",
        bold_prefix="• Ý nghĩa thực tiễn: "
    )
    add_p(
        doc,
        "Khi alpha <= 0.125, độ chênh sáng vi mô rơi xuống dưới 1 mức lượng tử hóa (1 LSB), hiện tượng lượng tử hóa số nguyên 8-bit xóa bỏ entropy vi sai của kênh L, CLAHE và CA bị vô hiệu hóa, chứng minh tính tất yếu về mặt lý thuyết thông tin của điểm gãy, hoàn toàn khớp với Giả thuyết H3 đã đăng ký tại P01.",
        bold_prefix="• Xác thực Giả thuyết H3: "
    )
    
    # 5. Phân công bàn giao
    add_heading_1(doc, "5. Bàn Giao Kỹ Thuật cho Báo Cáo và Slide Thuyết Trình")
    add_p(doc, "Copy Bảng ma trận đối chiếu ở Mục 2 và chèn Hình 1 vào Chương Thực nghiệm E4 trong Thuyết minh Đồ án tổng thể.", bold_prefix="• Bàn giao cho Đạt (TV1 — Báo cáo tổng): ")
    add_p(doc, "Chiếu Hình 1 (Đồ thị điểm gãy) trong phần báo cáo thực nghiệm để chứng minh mô hình nhóm chịu đòn gấp 4 lần baseline.", bold_prefix="• Bàn giao Slide thuyết trình: ")
    add_p(doc, "Số liệu thực nghiệm xác nhận Giả thuyết H3 trong P01_theory.md được hỗ trợ hoàn toàn bởi thực tế.", bold_prefix="• Bàn giao cho Khôi (TV3 — Phương pháp P): ")
    
    out_dir = Path("TV5/deliverables")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "TV5_R03_Bao_Cao_Thuc_Nghiem_E4.docx"
    doc.save(str(out_file))
    print(f"[E4 DOCX] Đã xuất bản thành công file Word tại: {out_file.resolve()}")

if __name__ == "__main__":
    generate_e4_docx()
