import os
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

def set_cell_background(cell, hex_color):
    """Đặt màu nền cho ô trong bảng."""
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    tcPr.append(shd)

def set_cell_margins(cell, top=140, bottom=140, left=180, right=180):
    """Đặt lề trong (padding) cho ô trong bảng theo đơn vị dxa."""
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

def set_table_borders(table, color="B0C4DE", sz="6", val="single"):
    """Đặt viền thanh lịch cho bảng theo phong cách báo cáo học thuật."""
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

def add_callout(doc, text, title=""):
    """Thêm hộp ghi chú / điểm nhấn khoa học với viền trái dày nổi bật."""
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    
    cell = table.cell(0, 0)
    set_cell_background(cell, "F4F6F9")
    set_cell_margins(cell, top=140, bottom=140, left=220, right=200)
    
    tcPr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:top w:val="none"/>'
        f'<w:left w:val="single" w:sz="24" w:space="0" w:color="003366"/>'
        f'<w:bottom w:val="none"/>'
        f'<w:right w:val="none"/>'
        f'</w:tcBorders>'
    )
    tcPr.append(borders)
    
    p = cell.paragraphs[0]
    p.paragraph_format.line_spacing = 1.25
    p.paragraph_format.space_after = Pt(2)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    
    if title:
        r_t = p.add_run(f"📌 {title}\n")
        r_t.bold = True
        r_t.font.name = "Times New Roman"
        r_t.font.size = Pt(11)
        r_t.font.color.rgb = RGBColor(0, 51, 102)
        
    r_c = p.add_run(text)
    r_c.font.name = "Times New Roman"
    r_c.font.size = Pt(10.5)
    r_c.font.italic = True
    r_c.font.color.rgb = RGBColor(0x22, 0x22, 0x22)
    
    doc.add_paragraph() # Dãn cách sau callout

def add_styled_heading(doc, text, level):
    """Tạo tiêu đề chuẩn học thuật có mã màu và dãn dòng chuyên nghiệp."""
    h = doc.add_heading(level=level)
    h.paragraph_format.keep_with_next = True
    run = h.add_run(text)
    run.font.name = "Times New Roman"
    run.bold = True
    
    if level == 1:
        run.font.size = Pt(14)
        run.font.color.rgb = RGBColor(0x00, 0x33, 0x66) # Navy
        h.paragraph_format.space_before = Pt(14)
        h.paragraph_format.space_after = Pt(6)
    elif level == 2:
        run.font.size = Pt(12.5)
        run.font.color.rgb = RGBColor(0x1F, 0x49, 0x7D) # Slate Navy
        h.paragraph_format.space_before = Pt(10)
        h.paragraph_format.space_after = Pt(4)
    elif level == 3:
        run.font.size = Pt(11.5)
        run.font.color.rgb = RGBColor(0x33, 0x33, 0x33) # Charcoal
        h.paragraph_format.space_before = Pt(6)
        h.paragraph_format.space_after = Pt(2)
    return h

def add_body_paragraph(doc, text, bold_prefix="", italic=False):
    """Tạo đoạn văn nội dung căn đều hai bên (Justified), dãn dòng 1.25."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.25
    p.paragraph_format.space_after = Pt(5)
    
    if bold_prefix:
        r_pre = p.add_run(bold_prefix)
        r_pre.font.name = "Times New Roman"
        r_pre.font.size = Pt(11.5)
        r_pre.bold = True
        r_pre.font.color.rgb = RGBColor(0x11, 0x11, 0x11)
        
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(11.5)
    r.italic = italic
    r.font.color.rgb = RGBColor(0x22, 0x22, 0x22)
    return p

def build_academic_word_report():
    doc = Document()
    
    # 1. Cấu hình trang A4 và lề chuẩn học thuật (1 inch = 2.54 cm)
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
    p_head.text = "Bài tập lớn Xử lý ảnh và Thị giác máy tính — Nhóm 41 | Báo cáo R01 (TV5)"
    p_head.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_head.runs[0].font.name = "Times New Roman"
    p_head.runs[0].font.size = Pt(8.5)
    p_head.runs[0].font.color.rgb = RGBColor(0x88, 0x88, 0x88)
    
    # Base Normal Style
    normal_style = doc.styles['Normal']
    normal_style.font.name = 'Times New Roman'
    normal_style.font.size = Pt(11.5)
    normal_style.font.color.rgb = RGBColor(0x22, 0x22, 0x22)
    normal_style.paragraph_format.line_spacing = 1.25
    normal_style.paragraph_format.space_after = Pt(5)
    
    # 2. Khối tiêu đề cơ quan / học viện
    p_inst = doc.add_paragraph()
    p_inst.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_inst = p_inst.add_run(
        "TRƯỜNG ĐẠI HỌC KHOA HỌC TỰ NHIÊN — ĐHQG-HCM\n"
        "KHOA CÔNG NGHỆ THÔNG TIN — BỘ MÔN XỬ LÝ ẢNH & THỊ GIÁC MÁY TÍNH\n"
        "━━━━━━━ ★ ━━━━━━━\n\n"
    )
    r_inst.font.name = "Times New Roman"
    r_inst.font.size = Pt(10)
    r_inst.bold = True
    r_inst.font.color.rgb = RGBColor(0x44, 0x44, 0x44)
    
    # 3. Tiêu đề báo cáo
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_title = p_title.add_run("BÁO CÁO NGHIÊN CỨU & KHẢO SÁT CÔNG TRÌNH LIÊN QUAN\n(DELIVERABLE R01 — RELATED WORK SURVEY)\n")
    r_title.font.name = "Times New Roman"
    r_title.font.size = Pt(16)
    r_title.bold = True
    r_title.font.color.rgb = RGBColor(0x00, 0x33, 0x66) # Deep Navy
    
    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_sub = p_sub.add_run("Đề tài: Phát hiện vết nứt có độ tương phản thấp trên mặt đường nhựa\nPhạm vi phân loại nhãn: D00 (Nứt dọc) — D10 (Nứt ngang) — D20 (Nứt lưới)")
    r_sub.font.name = "Times New Roman"
    r_sub.font.size = Pt(12)
    r_sub.italic = True
    r_sub.bold = True
    r_sub.font.color.rgb = RGBColor(0x1F, 0x49, 0x7D)
    
    # 4. Hộp Metadata tác giả & đồ án
    table_meta = doc.add_table(rows=4, cols=2)
    table_meta.alignment = WD_TABLE_ALIGNMENT.CENTER
    table_meta.autofit = False
    
    meta_info = [
        ("Môn học & Nhóm:", "Xử lý ảnh và Thị giác máy tính (Mã HP: 121036) — Nhóm 41"),
        ("Người thực hiện:", "Trần Gia Huy (TV5 — Phụ trách Công trình liên quan & Thiết kế E4)"),
        ("Tiến độ đầu việc:", "R01 (Hoàn thành 100%) — Chuẩn bị số liệu đối sánh cho R03 & R04"),
        ("Ngày nộp báo cáo:", "08/11/2026 (Bàn giao cho TV1 tích hợp báo cáo tổng)")
    ]
    
    col_widths = [Inches(2.0), Inches(4.5)]
    for r_idx, (label, val) in enumerate(meta_info):
        row = table_meta.rows[r_idx]
        for c_idx, cell in enumerate(row.cells):
            cell.width = col_widths[c_idx]
            set_cell_background(cell, "F8FAFC" if r_idx % 2 == 0 else "FFFFFF")
            set_cell_margins(cell, top=80, bottom=80, left=120, right=120)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.space_after = Pt(2)
            if c_idx == 0:
                r_l = p.add_run(label)
                r_l.bold = True
                r_l.font.size = Pt(10)
                r_l.font.color.rgb = RGBColor(0x00, 0x33, 0x66)
            else:
                r_v = p.add_run(val)
                r_v.font.size = Pt(10)
                r_v.font.color.rgb = RGBColor(0x22, 0x22, 0x22)
                
    # Border viền xám nhẹ cho bảng meta
    tblPr = table_meta._tbl.tblPr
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
    
    doc.add_paragraph() # Dãn dòng sau bảng
    
    # 5. Tóm tắt nội dung (Executive Summary / Abstract)
    add_callout(
        doc,
        "Báo cáo này khảo sát chuyên sâu 4 công trình nghiên cứu khoa học tiêu biểu được công bố trên các diễn đàn quốc tế uy tín (IEEE Transactions, IEEE BigData, IEEE/CVF CVPR) về bài toán phát hiện hư hỏng mặt đường nhựa và cơ chế chú ý định hướng. Trọng tâm nghiên cứu là phân tích bản chất vật lý của thách thức độ tương phản thấp (C), chỉ ra điểm nghẽn của các phương pháp xử lý ảnh truyền thống (bùng nổ biên giả) và các mạng học sâu tiêu chuẩn (suy giảm đặc trưng qua downsampling). Trên cơ sở đó, báo cáo xác lập tính mới và giá trị khoa học của Giải pháp P (kết hợp cộng hưởng giữa CLAHE trên kênh chói L và khối chú ý tọa độ Coordinate Attention tại tầng P3) cho Nhóm 41.",
        "TÓM TẮT HỌC THUẬT (EXECUTIVE SUMMARY)"
    )
    
    # =========================================================================
    # PHẦN 1: BỐI CẢNH VẬT LÝ VÀ THÁCH THỨC CỐT LÕI
    # =========================================================================
    add_styled_heading(doc, "1. Bối cảnh Vật lý và Thách thức Cốt lõi về Độ Tương Phản Thấp (C)", level=1)
    
    add_body_paragraph(
        doc,
        "Trong lĩnh vực kiểm định kết cấu hạ tầng giao thông thông minh (Intelligent Transportation Systems - ITS), việc tự động hóa quá trình phát hiện vết nứt mặt đường bê tông nhựa (Asphalt Pavement Crack Detection) bằng thị giác máy tính đóng vai trò quyết định trong việc giảm thiểu chi phí bảo trì và bảo đảm an toàn giao thông. Tuy nhiên, môi trường mặt đường thực tế đặt ra một thách thức kỹ thuật cực kỳ hóc búa: Độ tương phản thấp (Low Contrast - C) giữa vùng nứt và bề mặt nhựa đường xung quanh."
    )
    
    add_body_paragraph(
        doc,
        "Bề mặt đường bê tông nhựa là tập hợp không đồng nhất của cốt liệu hạt đá (aggregates), nhựa bitum và chất chèn khe. Đặc tính quang học của bề mặt này thể hiện qua sự gồ ghề ngẫu nhiên, độ tán xạ ánh sáng mạnh và độ chói không đồng nhất theo không gian. Vết nứt thực tế là các rãnh hẹp, nông, thường bị bụi cát lấp đầy hoặc bị che khuất bởi bóng râm phức tạp (tán cây, công trình, gầm cầu). Khi đó, độ chênh lệch cường độ xám trung bình giữa pixel vết nứt (μ_c) và pixel nền xung quanh (μ_b) tiến dần về 0 (|μ_c - μ_b| → 0), khiến tỷ số tín hiệu trên nhiễu (Signal-to-Noise Ratio - SNR) suy biến nghiêm trọng.",
        bold_prefix="Đặc trưng cơ lý và phản xạ quang học: "
    )
    
    add_body_paragraph(
        doc,
        "Thách thức độ tương phản thấp dẫn đến hai trạng thái thất bại quan sát được (Failure Modes - F) trên các tiếp cận hiện có:\n"
        "1. Đối với phương pháp xử lý ảnh cổ điển (Classical Image Processing): Các thuật toán phân ngưỡng (Otsu, adaptive thresholding) hoặc lọc đạo hàm bậc một/hai (Sobel, Canny) bị nhiễu hạt đá kích hoạt nhầm, gây bùng nổ báo động giả (False Positives bùng nổ).\n"
        "2. Đối với mạng nơ-ron học sâu phát hiện vật thể tiêu chuẩn (YOLOv8-n, Faster R-CNN): Do vết nứt có dạng dải mảnh (thin-strip topology) với diện tích rất nhỏ, các phép tích chập (Convolution) và giảm mẫu (Downsampling/Pooling) liên tiếp qua các tầng sâu sẽ làm triệt tiêu tín hiệu biên mờ, khiến mạng hoàn toàn bỏ sót vết nứt (Recall suy giảm nghiêm trọng trên các ảnh tương phản kém).",
        bold_prefix="Hai cơ chế thất bại đối nghịch: "
    )
    
    # =========================================================================
    # PHẦN 2: KHẢO SÁT CHUYÊN SÂU 4 CÔNG TRÌNH LIÊN QUAN
    # =========================================================================
    add_styled_heading(doc, "2. Khảo Sát Chuyên Sâu Các Công Trình Nghiên Cứu Tiêu Biểu", level=1)
    
    # 2.1 Oliveira
    add_styled_heading(doc, "2.1. Công trình 1: Phân đoạn vết nứt bằng ngưỡng động cục bộ và phân tích hình thái học (Oliveira & Correia, IEEE T-ITS 2013)", level=2)
    add_body_paragraph(
        doc,
        "H. Oliveira and P. L. Correia, 'Automatic road crack detection and characterization,' IEEE Transactions on Intelligent Transportation Systems, vol. 14, no. 1, pp. 155–168, Mar. 2013, doi: 10.1109/TITS.2012.2208630.",
        bold_prefix="• Trích dẫn IEEE: "
    )
    add_body_paragraph(
        doc,
        "Tác giả đề xuất quy trình tự động hóa dựa trên phân tích khối ảnh cục bộ (non-overlapping blocks). Hệ thống tính toán độ biến thiên entropy và độ lệch chuẩn cường độ sáng trên từng khối để phát hiện các ô nghi ngờ chứa vết nứt (crack candidates). Sau đó, thuật toán áp dụng ngưỡng động cục bộ kết hợp với các toán tử hình thái học đóng (closing) và tỉa mảnh (thinning) để khôi phục cấu trúc hình học của vết nứt và ước tính chiều dài, độ rộng.",
        bold_prefix="• Cơ chế hoạt động cốt lõi: "
    )
    add_body_paragraph(
        doc,
        "Thuật toán dựa trên giả định bất biến rằng pixel vết nứt luôn có mức xám tối hơn rõ rệt so với nền trong cùng một khối. Khi gặp thách thức C thấp (|μ_c - μ_b| → 0), biểu đồ phân bố độ sáng cục bộ chuyển thành dạng đơn đỉnh (unimodal), thuật toán chọn sai ngưỡng cắt, làm đứt gãy hoàn toàn vết nứt hoặc nhận nhầm các hạt đá sẫm màu thành vết nứt, làm tỷ lệ báo động giả tăng mất kiểm soát.",
        bold_prefix="• Điểm nghẽn khi gặp tương phản thấp (C): "
    )
    add_body_paragraph(
        doc,
        "Nhóm kế thừa tư tưởng thích ứng cục bộ (Local Adaptation): Nhận thức rõ rằng điều kiện chiếu sáng mặt đường luôn biến thiên phi đồng nhất, việc biến đổi mức xám phải được thực hiện trên từng vùng không gian nhỏ. Nhóm đã cụ thể hóa nguyên lý này thông qua kỹ thuật cân bằng biểu đồ thích nghi giới hạn độ tương phản (CLAHE) chia theo lưới ô 8 × 8.",
        bold_prefix="• Bài học kế thừa của Nhóm 41: "
    )
    add_body_paragraph(
        doc,
        "Nhóm 41 kiên quyết từ bỏ phân ngưỡng điểm ảnh trực tiếp bằng quy tắc cứng (hard thresholding). Thay vào đó, nhóm chuyển sang sử dụng mô hình học sâu hiện đại để khai thác đặc trưng ngữ cảnh đa tầng, phát hiện trực tiếp Bounding Box phân loại chính xác 3 dạng tổn thất thực tế D00, D10, D20 theo tiêu chuẩn kiểm định hạ tầng.",
        bold_prefix="• Điểm làm khác / Đột phá của đề tài: "
    )
    
    # 2.2 Arya & Maeda
    add_styled_heading(doc, "2.2. Công trình 2: Chuẩn đánh giá hư hỏng mặt đường quy mô lớn (Arya, Maeda et al., IEEE BigData / IEEE T-ITS 2020–2021)", level=2)
    add_body_paragraph(
        doc,
        "D. Arya et al., 'Global Road Damage Detection: State-of-the-Art Solutions,' in Proc. IEEE Int. Conf. Big Data, 2020, pp. 5533–5539, doi: 10.1109/BigData50022.2020.9377790;\n"
        "H. Maeda et al., 'Road damage detection and classification using deep neural networks with smartphone images,' Comput.-Aided Civ. Infrastruct. Eng., vol. 33, no. 12, pp. 1127–1141, Dec. 2018, doi: 10.1111/mice.12387.",
        bold_prefix="• Trích dẫn IEEE: "
    )
    add_body_paragraph(
        doc,
        "Nhóm tác giả tiên phong xây dựng bộ dữ liệu benchmark hư hỏng mặt đường quy mô lớn (Road Damage Dataset - RDD Challenge) thu thập từ camera hành trình gắn trên xe tại Nhật Bản, Ấn Độ và Cộng hòa Séc. Nhóm nghiên cứu huấn luyện các bộ phát hiện vật thể học sâu tiêu chuẩn (Faster R-CNN, SSD, YOLOv3/v4) trực tiếp trên dữ liệu ảnh màu RGB thô để định vị 4 nhóm hư hỏng chính: nứt dọc (D00), nứt ngang (D10), nứt lưới (D20) và ổ gà/vạch mờ (D40).",
        bold_prefix="• Cơ chế hoạt động cốt lõi: "
    )
    add_body_paragraph(
        doc,
        "Các detector tiêu chuẩn được tối ưu hóa cho vật thể tổng quát (COCO) có biên dạng và khối thể tích rõ ràng. Trong khi đó, vết nứt mặt đường là đối tượng dạng dải mảnh (thin-strip topology). Khi đưa ảnh có độ tương phản thấp trực tiếp vào mạng, các lớp tích chập sâu và phép pooling liên tiếp làm triệt tiêu gradient của vết nứt mờ, dẫn đến chỉ số mAP@0.5 tụt dốc thảm hại trên các tập ảnh thực tế thiếu sáng hoặc mặt đường nhẵn bóng.",
        bold_prefix="• Điểm nghẽn khi gặp tương phản thấp (C): "
    )
    add_body_paragraph(
        doc,
        "Nhóm kế thừa trọn vẹn quy chuẩn bài toán Object Detection và hệ thống phân loại nhãn chuẩn quốc tế RDD (D00, D10, D20), áp dụng thước đo COCO mAP (mAP@0.5 và mAP@0.5:0.95) để bảo đảm tính chuẩn tắc và khách quan tuyệt đối trong việc so sánh hiệu năng.",
        bold_prefix="• Bài học kế thừa của Nhóm 41: "
    )
    add_body_paragraph(
        doc,
        "Arya et al. chỉ huấn luyện các detector chuẩn trên ảnh thô mà không giải quyết bài toán suy hao đặc trưng. Nhóm 41 thực hiện hai cải tiến đồng thời: (1) Tiền xử lý phục hồi tương phản vi mô CLAHE trên kênh chói L trong không gian màu LAB (giữ nguyên sắc độ a, b); (2) Tái thiết kế mạng bằng cách cấy khối chú ý tọa độ Coordinate Attention tại tầng feature map P3 để cứu đặc trưng vết nứt mảnh.",
        bold_prefix="• Điểm làm khác / Đột phá của đề tài: "
    )
    
    # 2.3 Yang et al.
    add_styled_heading(doc, "2.3. Công trình 3: Mạng kim tự tháp đặc trưng phân cấp FPHBN (Yang et al., IEEE T-ITS 2020)", level=2)
    add_body_paragraph(
        doc,
        "F. Yang, L. Zhang, S. Yu, D. V. Prokhorov, X. Mei, and H. Ling, 'Feature Pyramid and Hierarchical Boosting Network for Pavement Crack Detection,' IEEE Transactions on Intelligent Transportation Systems, vol. 21, no. 4, pp. 1525–1535, Apr. 2020, doi: 10.1109/TITS.2019.2910595.",
        bold_prefix="• Trích dẫn IEEE: "
    )
    add_body_paragraph(
        doc,
        "Đề xuất kiến trúc mạng FPHBN chuyên biệt cho bài toán phân đoạn điểm ảnh vết nứt (pixel-level segmentation). Kiến trúc sử dụng Feature Pyramid Network (FPN) để dung hợp đặc trưng biên chi tiết ở các tầng nông (low-level layers) với ngữ cảnh ngữ nghĩa ở tầng sâu (high-level layers), đồng thời áp dụng cơ chế Hierarchical Boosting để ép mô hình tập trung tính toán loss trên các pixel khó phân loại (low-contrast crack pixels).",
        bold_prefix="• Cơ chế hoạt động cốt lõi: "
    )
    add_body_paragraph(
        doc,
        "Mô hình FPHBN hướng tới phân đoạn điểm ảnh nên có cấu trúc cồng kềnh, khối lượng tham số lớn và độ trễ suy luận cao, hoàn toàn không khả thi để triển khai trên các thiết bị biên gắn trên phương tiện tuần tra. Ngoài ra, khi tương phản cực thấp (d' < 1.0), kết cấu hạt đá và bóng đổ gồ ghề cũng kích hoạt các kênh đặc trưng tầng nông, khiến bộ giải mã phân đoạn bị nhiễu nghiêm trọng.",
        bold_prefix="• Điểm nghẽn khi gặp tương phản thấp (C): "
    )
    add_body_paragraph(
        doc,
        "Nhóm tiếp thu kết luận lý thuyết nền tảng của Yang et al.: Đối với vật thể mảnh và tương phản thấp, các tầng đặc trưng nông (low-level feature map với stride nhỏ) chứa đựng tín hiệu sống còn, tuyệt đối không được để tiêu biến trong quá trình nén biểu diễn của mạng nơ-ron.",
        bold_prefix="• Bài học kế thừa của Nhóm 41: "
    )
    add_body_paragraph(
        doc,
        "Thay vì xây dựng mạng phân đoạn điểm ảnh cồng kềnh, Nhóm 41 giải quyết bài toán phát hiện Bounding Box gọn nhẹ, đạt tốc độ suy luận thời gian thực (Real-time FPS). Nhóm tận dụng ngay tầng P3 (stride-8) của YOLOv8 — tầng có độ phân giải cao nhất trong 3 đầu ra của PAN/FPN — và cấy trực tiếp khối Coordinate Attention vào P3 nhằm tăng cường chọn lọc vết nứt mà hầu như không làm tăng tải tính toán.",
        bold_prefix="• Điểm làm khác / Đột phá của đề tài: "
    )
    
    # 2.4 Hou et al.
    add_styled_heading(doc, "2.4. Công trình 4: Cơ chế chú ý tọa độ định hướng cho mạng nơ-ron hiệu quả (Hou, Zhou, and Feng, IEEE/CVF CVPR 2021)", level=2)
    add_body_paragraph(
        doc,
        "Q. Hou, D. Zhou, and J. Feng, 'Coordinate Attention for Efficient Mobile Network Design,' in Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. (CVPR), 2021, pp. 13713–13722, doi: 10.1109/CVPR46437.2021.01350.",
        bold_prefix="• Trích dẫn IEEE: "
    )
    add_body_paragraph(
        doc,
        "Khắc phục khiếm khuyết của SE-Net và CBAM (vốn nén toàn bộ không gian 2D thành một giá trị vô hướng làm mất thông tin vị trí), Hou et al. đề xuất khối Coordinate Attention (CA) phân tách không gian 2D thành hai phép tích lũy trung bình 1D song song dọc theo trục hoành X (1 × W) và trục tung Y (H × 1). Hai vector định hướng này được biến đổi qua phép tích chập 1 × 1, chuẩn hóa BatchNorm và kích hoạt phi tuyến để tạo thành hai mặt nạ chú ý định hướng độc lập g^h và g^w, tái đánh trọng số lên tensor đặc trưng gốc.",
        bold_prefix="• Cơ chế hoạt động cốt lõi: "
    )
    add_body_paragraph(
        doc,
        "Coordinate Attention nguyên bản được thiết kế cho dữ liệu tổng quát (ImageNet, COCO). Nếu đưa ảnh vết nứt tương phản thấp vào mạng mà không qua tiền xử lý, các giá trị kích hoạt x_c(i, j) của vùng nứt quá mờ nhạt so với nền, khiến các phép tính tích lũy trung bình 1D bị san phẳng bởi cường độ nền, làm mất đi tính sắc nét của bản đồ chú ý.",
        bold_prefix="• Điểm nghẽn khi gặp tương phản thấp (C): "
    )
    add_body_paragraph(
        doc,
        "Kế thừa toàn diện mô hình toán học phân tách pooling 1D theo hai phương trục toạ độ và cấu trúc giảm chiều không gian với hệ số nén r = 8 để tối ưu hóa chi phí tính toán.",
        bold_prefix="• Bài học kế thừa của Nhóm 41: "
    )
    add_body_paragraph(
        doc,
        "Đóng góp khoa học then chốt của Nhóm 41 là thiết lập cơ chế ghép nối cộng hưởng (Synergistic Coupling) hai pha:\n"
        "• Pha 1: Tiền xử lý CLAHE trên kênh L khôi phục biên độ vi sai quang học (|μ_c - μ_b|) tại miền không gian ảnh.\n"
        "• Pha 2: Khối Coordinate Attention tại P3 tận dụng tính định hướng hình học đặc thù của vết nứt (D00 kéo dài theo trục dọc Y, D10 kéo dài theo trục ngang X). Hai vector tích lũy 1 × W và H × 1 khóa chặt vùng nứt theo phương kéo dài của nó, triệt tiêu hoàn toàn các kích hoạt nhiễu từ hạt đá đẳng hướng trên bề mặt nhựa đường.",
        bold_prefix="• Điểm làm khác / Đột phá của đề tài: "
    )
    
    # =========================================================================
    # PHẦN 3: BẢNG MA TRẬN ĐỐI SÁNH KỸ THUẬT
    # =========================================================================
    add_styled_heading(doc, "3. Bảng Ma Trận Đối Sánh Kỹ Thuật Đa Chiều với Giải Pháp P", level=1)
    
    add_body_paragraph(
        doc,
        "Dưới đây là bảng ma trận đối sánh tổng hợp giữa 3 công trình tiêu biểu trong văn hiến và Giải pháp P của Nhóm 41 trên 6 tiêu chí kỹ thuật cốt lõi:"
    )
    
    table_comp = doc.add_table(rows=7, cols=5)
    table_comp.alignment = WD_TABLE_ALIGNMENT.CENTER
    table_comp.autofit = False
    set_table_borders(table_comp)
    
    headers = [
        "Tiêu chí Kỹ thuật",
        "Oliveira & Correia\n(IEEE T-ITS 2013)",
        "Arya et al. (RDD)\n(IEEE BigData 2020)",
        "Yang et al. (FPHBN)\n(IEEE T-ITS 2020)",
        "Giải pháp P\n(Đề tài Nhóm 41)"
    ]
    
    widths = [Inches(1.5), Inches(1.2), Inches(1.2), Inches(1.2), Inches(1.4)]
    
    # Header Row
    hdr_row = table_comp.rows[0]
    for c_idx, title in enumerate(headers):
        cell = hdr_row.cells[c_idx]
        cell.width = widths[c_idx]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_background(cell, "003366") # Navy Header
        set_cell_margins(cell, top=140, bottom=140, left=100, right=100)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(title)
        run.bold = True
        run.font.name = "Times New Roman"
        run.font.size = Pt(10)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        
    matrix_data = [
        ("Bản chất phương pháp", "Xử lý ảnh truyền thống\n(Entropy + Ngưỡng động)", "Học sâu thuần túy\n(YOLOv3/v4 trên ảnh thô)", "Học sâu phân cấp\n(FPN + Hierarchical Boosting)", "Kiến trúc lai cộng hưởng:\nCLAHE kênh L + YOLOv8-s + CA tại P3"),
        ("Tác vụ & Định dạng đầu ra", "Phân đoạn điểm ảnh\n(Pixel-level binary mask)", "Bounding Box Object Detection\n(Chuẩn bộ nhãn RDD)", "Phân đoạn điểm ảnh\n(Pixel-level segmentation)", "Bounding Box chuẩn RDD:\nD00 (dọc), D10 (ngang), D20 (lưới)"),
        ("Cơ chế xử lý tương phản thấp (C)", "Ngưỡng thích nghi cục bộ\n(Thất bại khi chênh sáng nhỏ)", "Không xử lý riêng\n(Chấp nhận mất mẫu mờ)", "Tái đánh trọng số mẫu khó\n(Trong hàm loss của mạng)", "Tiền xử lý CLAHE trên kênh chói L\n(Khôi phục vi sai vi mô |ΔL|)"),
        ("Khả năng duy trì vết nứt mảnh", "Kém; đứt đoạn do hạt đá\nvà bóng râm bề mặt", "Kém ở tầng sâu; pooling\nlàm tiêu biến biên mảnh", "Tốt nhờ kết hợp đa tầng FPN\nnhưng tính toán quá nặng", "Rất tốt và gọn nhẹ nhờ Coordinate Attention tại tầng P3"),
        ("Chi phí tính toán & Tốc độ", "Thấp nhưng độ chính xác kém\ntrên ảnh mặt đường thực", "Trung bình / Cao\ntùy thuộc kích thước backbone", "Rất cao; tốc độ suy luận chậm,\nkhông khả thi thời gian thực", "Tối ưu; duy trì tốc độ Real-time của YOLOv8, sẵn sàng cho thiết bị biên"),
        ("Vị trí trên thang đo tính mới", "Mức 0:\nKỹ thuật kinh điển tham chiếu", "Mức 1:\nHuấn luyện detector chuẩn", "Mức 2:\nKiến trúc mạng phân cấp mới", "Mức 2 & Mức 3:\nGhép nối thích nghi 2 cơ chế bù trừ kèm suy dẫn điểm gãy thực nghiệm E4")
    ]
    
    for r_idx, row_values in enumerate(matrix_data, start=1):
        row = table_comp.rows[r_idx]
        bg_color = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(row_values):
            cell = row.cells[c_idx]
            cell.width = widths[c_idx]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_background(cell, "EDF4FA" if c_idx == 4 else bg_color) # Highlight cột nhóm 41
            set_cell_margins(cell, top=100, bottom=100, left=90, right=90)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c_idx in [1, 2, 3] else (WD_ALIGN_PARAGRAPH.LEFT if c_idx == 0 else WD_ALIGN_PARAGRAPH.JUSTIFY)
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.space_after = Pt(0)
            run = p.add_run(val)
            run.font.name = "Times New Roman"
            run.font.size = Pt(9.5)
            if c_idx == 0:
                run.bold = True
                run.font.color.rgb = RGBColor(0x00, 0x33, 0x66)
            elif c_idx == 4:
                run.bold = (r_idx in [3, 4, 6])
                run.font.color.rgb = RGBColor(0x00, 0x22, 0x44)
            else:
                run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
                
    doc.add_paragraph() # Dãn cách sau bảng
    
    # =========================================================================
    # PHẦN 4: MA TRẬN BÀN GIAO VÀ PHỐI HỢP
    # =========================================================================
    add_styled_heading(doc, "4. Kế Hoạch Bàn Giao và Phối Hợp Kỹ Thuật Liên Thành Viên", level=1)
    
    add_body_paragraph(
        doc,
        "Nhằm bảo đảm tính đồng bộ toàn diện giữa các phân hệ nghiên cứu trong Nhóm 41, kết quả khảo sát R01 được chuyển giao trực tiếp cho các thành viên phụ trách các mắt xích tương ứng như sau:"
    )
    
    handover_tasks = [
        ("Chuyển giao cho TV1 (Đạt — Trưởng nhóm & Báo cáo tổng hợp):", 
         "Bàn giao trọn vẹn nội dung Mục 2 (Khảo sát công trình liên quan), Mục 3 (Bảng ma trận đối sánh) và Mục 5 (Danh mục 6 tài liệu tham khảo chuẩn IEEE kèm DOI) để tích hợp trực tiếp vào Chương 2 của Thuyết minh Đồ án tổng thể và chuẩn bị slide bảo vệ."),
        
        ("Chuyển giao cho TV2 (An — Phụ trách Baseline & Thực nghiệm E1):", 
         "Cung cấp cơ sở lý thuyết chứng minh nguyên nhân Baseline A (YOLOv8-n ảnh thô) bị suy giảm Recall nghiêm trọng trên tập con độ tương phản thấp; đồng thời giải thích vì sao Baseline B (YOLOv8-n + CLAHE toàn cục) bị tăng False Positives do khuếch đại nhiễu hạt đá, làm luận cứ biện minh cho kết quả thực nghiệm E1."),
         
        ("Chuyển giao cho TV3 (Khôi — Phụ trách Phương pháp P & Ablation):", 
         "Củng cố thiết kế kiến trúc P: Khối Coordinate Attention cấy tại tầng P3 (stride-8) là điểm then chốt để nắm bắt tính dị hướng của vết nứt D00 (dọc) và D10 (ngang). Thống nhất công thức suy giảm tương phản L_alpha để phục vụ thiết kế thực nghiệm E4 trong tài liệu R02."),
         
        ("Chuyển giao cho TV4 (Tiến — Phụ trách Metrics Runner & Thực nghiệm E2):", 
         "Thống nhất định dạng lưu trữ đầu ra và giao diện tương thích với bộ chấm metric chung (M03), chuẩn bị sẵn sàng dữ liệu biến thể nén tương phản từ script stress_contrast.py để đưa vào runner chạy thực nghiệm E4 khi hệ thống hoàn tất tích hợp.")
    ]
    
    for title, desc in handover_tasks:
        add_body_paragraph(doc, desc, bold_prefix=f"• {title} ")
        
    # =========================================================================
    # PHẦN 5: DANH MỤC TÀI LIỆU THAM KHẢO CHUẨN IEEE
    # =========================================================================
    add_styled_heading(doc, "5. Danh Mục Tài Liệu Tham Khảo Chuẩn IEEE (Phục vụ R04 & Báo Cáo)", level=1)
    
    add_body_paragraph(
        doc,
        "Toàn bộ tài liệu tham khảo dưới đây đều được thẩm định, xuất bản trên các tạp chí và kỷ yếu hội nghị chuyên ngành hàng đầu quốc tế thuộc danh mục IEEE, Elsevier và Springer, có định danh số DOI đầy đủ theo chuẩn trích dẫn IEEE:"
    )
    
    references = [
        "[1] H. Oliveira and P. L. Correia, 'Automatic road crack detection and characterization,' IEEE Transactions on Intelligent Transportation Systems, vol. 14, no. 1, pp. 155–168, Mar. 2013, doi: 10.1109/TITS.2012.2208630.",
        "[2] D. Arya, H. Maeda, S. K. Ghosh, D. Toshniwal, H. Omata, T. Kashiyama, and Y. Sekimoto, 'Global Road Damage Detection: State-of-the-Art Solutions,' in 2020 IEEE International Conference on Big Data (Big Data), Atlanta, GA, USA, 2020, pp. 5533–5539, doi: 10.1109/BigData50022.2020.9377790.",
        "[3] H. Maeda, Y. Sekimoto, T. Seto, T. Kashiyama, and H. Omata, 'Road damage detection and classification using deep neural networks with smartphone images,' Computer-Aided Civil and Infrastructure Engineering, vol. 33, no. 12, pp. 1127–1141, Dec. 2018, doi: 10.1111/mice.12387.",
        "[4] F. Yang, L. Zhang, S. Yu, D. V. Prokhorov, X. Mei, and H. Ling, 'Feature Pyramid and Hierarchical Boosting Network for Pavement Crack Detection,' IEEE Transactions on Intelligent Transportation Systems, vol. 21, no. 4, pp. 1525–1535, Apr. 2020, doi: 10.1109/TITS.2019.2910595.",
        "[5] Q. Hou, D. Zhou, and J. Feng, 'Coordinate Attention for Efficient Mobile Network Design,' in Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. (CVPR), 2021, pp. 13713–13722, doi: 10.1109/CVPR46437.2021.01350.",
        "[6] R. Fan, M. J. Bocus, Y. Zhu, J. Jiao, L. Wang, F. J. Ma, S. Liu, and M. Liu, 'Road Crack Detection Using Deep Convolutional Neural Network and Adaptive Thresholding,' in 2019 IEEE Intelligent Vehicles Symposium (IV), Paris, France, 2019, pp. 474–479, doi: 10.1109/IVS.2019.8814000."
    ]
    
    for ref in references:
        p_ref = doc.add_paragraph()
        p_ref.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p_ref.paragraph_format.left_indent = Inches(0.3)
        p_ref.paragraph_format.first_line_indent = Inches(-0.3)
        p_ref.paragraph_format.line_spacing = 1.15
        p_ref.paragraph_format.space_after = Pt(4)
        run_ref = p_ref.add_run(ref)
        run_ref.font.name = "Times New Roman"
        run_ref.font.size = Pt(10)
        run_ref.font.color.rgb = RGBColor(0x22, 0x22, 0x22)
        
    out_dir = Path("TV5/deliverables")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "TV5_R01_Cong_Trinh_Lien_Quan.docx"
    try:
        doc.save(str(out_file))
        print(f"SUCCESS: Generated academic publication-grade Word docx at: {out_file.resolve()}")
    except PermissionError:
        alt_file = out_dir / "TV5_R01_Cong_Trinh_Lien_Quan_Chuan_Khoa_Hoc.docx"
        doc.save(str(alt_file))
        print(f"WARNING: File {out_file.name} is currently open in Word. Saved to: {alt_file.resolve()}")

if __name__ == "__main__":
    build_academic_word_report()
