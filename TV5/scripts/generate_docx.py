import os
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

def set_cell_background(cell, hex_color):
    """Đặt màu nền cho ô trong bảng."""
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    tcPr.append(shd)

def set_cell_margins(cell, top=120, bottom=120, left=150, right=150):
    """Đặt lề trong (padding) cho ô trong bảng."""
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
    """Đặt viền thanh lịch cho bảng."""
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
    h.paragraph_format.space_before = Pt(12)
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

def generate_compact_academic_doc():
    doc = Document()
    
    # 1. Cấu hình lề trang tiêu chuẩn 1 inch
    section = doc.sections[0]
    section.page_width = Inches(8.27)
    section.page_height = Inches(11.69)
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)
    
    # Header & Footer gọn gàng
    header = section.header
    p_head = header.paragraphs[0]
    p_head.text = "Bài tập lớn Xử lý ảnh và Thị giác máy tính (121036) — Nhóm 41 | TV5"
    p_head.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_head.runs[0].font.name = "Times New Roman"
    p_head.runs[0].font.size = Pt(8.5)
    p_head.runs[0].font.color.rgb = RGBColor(0x88, 0x88, 0x88)
    
    # 2. Tiêu đề báo cáo
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_after = Pt(2)
    r_title = p_title.add_run("BÁO CÁO KHẢO SÁT CÔNG TRÌNH LIÊN QUAN (R01)")
    r_title.font.name = "Times New Roman"
    r_title.font.size = Pt(15)
    r_title.bold = True
    r_title.font.color.rgb = RGBColor(0x00, 0x33, 0x66)
    
    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(6)
    r_sub = p_sub.add_run("Đề tài: Phát hiện vết nứt có độ tương phản thấp trên mặt đường nhựa (D00, D10, D20)")
    r_sub.font.name = "Times New Roman"
    r_sub.font.size = Pt(11.5)
    r_sub.italic = True
    r_sub.bold = True
    r_sub.font.color.rgb = RGBColor(0x1F, 0x49, 0x7D)
    
    # Thẻ thông tin ngắn gọn
    tbl_meta = doc.add_table(rows=2, cols=2)
    tbl_meta.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_meta.autofit = False
    
    meta_data = [
        ("Học phần / Nhóm:", "Xử lý ảnh và Thị giác máy tính (121036) — Nhóm 41", "Người thực hiện:", "Trần Gia Huy (TV5 — Phụ trách R01 & E4)"),
        ("Ngày bàn giao:", "08/11/2026", "Tình trạng:", "Hoàn thành 100% (Sẵn sàng tích hợp báo cáo)")
    ]
    col_w = [Inches(1.5), Inches(2.2), Inches(1.2), Inches(2.3)]
    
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
    row1.cells[0].paragraphs[0].add_run("Mã công việc:").bold = True
    row1.cells[0].paragraphs[0].runs[0].font.size = Pt(9.5)
    row1.cells[1].paragraphs[0].add_run("R01 (Khảo sát ≥3 công trình IEEE) & Chuẩn bị cơ sở đối sánh cho E4").font.size = Pt(9.5)
    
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
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    
    # =========================================================================
    # 1. BỐI CẢNH VÀ THÁCH THỨC ĐỘ TƯƠNG PHẢN THẤP (C)
    # =========================================================================
    add_heading_1(doc, "1. Bối cảnh và Thách thức Cốt lõi về Độ Tương Phản Thấp (C)")
    
    add_p(
        doc,
        "Trong bài toán phát hiện hư hỏng mặt đường nhựa, thách thức kỹ thuật trọng tâm là độ tương phản thấp (C) giữa vết nứt và bề mặt bê tông nhựa xung quanh. Mặt đường nhựa có kết cấu gồ ghề (aggregate texture) và độ chói không đồng nhất; các vết nứt nông hoặc bị bóng râm che khuất có độ chênh sáng trung bình giữa nứt và nền rất nhỏ (|μ_c - μ_b| → 0)."
    )
    add_p(
        doc,
        "Hiện tượng này dẫn đến 2 hạn chế đối nghịch: (1) Các phương pháp phân ngưỡng truyền thống bị nhiễu hạt đá kích hoạt nhầm, gây bùng nổ biên giả (False Positives); (2) Các mạng học sâu tiêu chuẩn (YOLOv8-n, Faster R-CNN) khi qua các tầng tích chập và pooling liên tiếp làm triệt tiêu đặc trưng vết nứt mảnh, dẫn đến bỏ sót vết nứt nghiêm trọng (tụt Recall)."
    )
    
    # =========================================================================
    # 2. KHẢO SÁT CÁC CÔNG TRÌNH LIÊN QUAN
    # =========================================================================
    add_heading_1(doc, "2. Khảo Sát Chuyên Sâu Các Công Trình Nghiên Cứu Tiêu Biểu")
    
    # 2.1 Oliveira
    add_heading_2(doc, "2.1. Phân loại khối và đặc trưng hóa vết nứt (Oliveira & Correia, IEEE T-ITS 2013 [1])")
    add_p(doc, "Hệ thống chia ảnh thành các khối không chồng lấp, phân loại khối nghi ngờ dựa trên thống kê cường độ sáng cục bộ và phân tích thành phần liên thông để trích xuất hình học vết nứt (kế thừa nền tảng phân ngưỡng động và entropy từ công trình EUSIPCO 2009 của cùng nhóm tác giả).", bold_prefix="• Cơ chế: ")
    add_p(doc, "Khi tương phản thấp (|μ_c - μ_b| → 0), phân bố histogram khối chuyển thành đơn đỉnh, thuật toán phân loại và ngưỡng cắt cục bộ bị nhiễu gây đứt gãy vết nứt hoặc nhận nhầm hạt đá sẫm màu thành vết nứt (False Positives cao).", bold_prefix="• Giới hạn khi gặp C thấp: ")
    add_p(doc, "Kế thừa nguyên lý thích ứng cục bộ (Local Adaptation). Nhóm hiện thực hóa qua thuật toán CLAHE trên lưới ô 8 × 8.", bold_prefix="• Nhóm kế thừa: ")
    add_p(doc, "Không dùng ngưỡng cứng hay phân đoạn điểm ảnh; nhóm dùng mô hình học sâu trích xuất đặc trưng đa tầng để dự đoán trực tiếp Bounding Box (D00, D10, D20).", bold_prefix="• Nhóm làm khác: ")
    
    # 2.2 Arya & Maeda
    add_heading_2(doc, "2.2. Benchmark phát hiện hư hại mặt đường thực tế (Arya et al., 2020 [2]; Maeda et al., 2018 [3])")
    add_p(doc, "Xây dựng tập dữ liệu quy mô lớn RDD từ camera hành trình thực tế và huấn luyện các mô hình Object Detection tiêu chuẩn (Faster R-CNN, SSD, YOLOv3/v4) trực tiếp trên ảnh RGB thô để phát hiện các nhóm tổn thất: D00 (nứt dọc), D10 (nứt ngang), D20 (nứt lưới) và D40 (ổ gà; tách biệt rõ ràng với hư hại mờ vạch kẻ đường D43/D44).", bold_prefix="• Cơ chế: ")
    add_p(doc, "Các detector chuẩn thiết kế cho vật thể thông thường có biên rõ. Vết nứt là dạng dải mảnh; khi ảnh mờ hoặc tương phản kém, downsampling ở backbone làm tiêu biến đặc trưng biên, dẫn đến tụt mAP trên tập ảnh khó.", bold_prefix="• Giới hạn khi gặp C thấp: ")
    add_p(doc, "Kế thừa trọn vẹn định dạng dữ liệu chuẩn RDD (3 lớp nứt: D00 nứt dọc, D10 nứt ngang, D20 nứt lưới) cùng giao thức đánh giá COCO mAP.", bold_prefix="• Nhóm kế thừa: ")
    add_p(doc, "Arya et al. chỉ huấn luyện trên ảnh thô. Nhóm 41 can thiệp 2 pha: (1) Tiền xử lý CLAHE trên kênh chói L (không gian LAB); (2) Cấy khối Coordinate Attention tại tầng P3 để bảo tồn đặc trưng vết nứt mảnh.", bold_prefix="• Nhóm làm khác: ")
    
    # 2.3 Yang et al.
    add_heading_2(doc, "2.3. Mạng kim tự tháp đặc trưng phân cấp FPHBN (Yang et al., 2020 [4])")
    add_p(doc, "Kiến trúc kết hợp Feature Pyramid Network với Hierarchical Boosting nhằm dung hợp đặc trưng biên chi tiết ở tầng nông với ngữ cảnh tầng sâu, đồng thời ép mô hình tối ưu loss trên các pixel nứt khó/mờ.", bold_prefix="• Cơ chế: ")
    add_p(doc, "Thuộc bài toán phân đoạn điểm ảnh (segmentation) có cấu trúc phức tạp, tốc độ suy luận chậm (không đạt real-time). Khi tương phản cực thấp (d' < 1.0), nhiễu hạt đá vẫn kích hoạt phản ứng ở tầng nông.", bold_prefix="• Giới hạn khi gặp C thấp: ")
    add_p(doc, "Tiếp thu bài học lý thuyết then chốt: Tầng đặc trưng nông (low-level feature map với stride nhỏ) chứa đựng tín hiệu sống còn của vết nứt mảnh, không được để suy biến qua downsampling.", bold_prefix="• Nhóm kế thừa: ")
    add_p(doc, "Nhóm giải quyết bài toán Bounding Box gọn nhẹ thay vì phân đoạn điểm ảnh; tận dụng ngay tầng P3 (stride-8) của YOLOv8 và cấy Coordinate Attention vào P3 để tái định hướng sự chú ý mà không gây quá tải tính toán.", bold_prefix="• Nhóm làm khác: ")
    
    # 2.4 Hou et al.
    add_heading_2(doc, "2.4. Cơ chế chú ý tọa độ Coordinate Attention (Hou et al., CVPR 2021 [5])")
    add_p(doc, "Phân tách pooling 2D thành hai phép tích lũy 1D song song theo trục ngang X (1 × W) và trục dọc Y (H × 1) để tạo hai mặt nạ chú ý định hướng g^h và g^w, tái đánh trọng số lên đặc trưng gốc.", bold_prefix="• Cơ chế: ")
    add_p(doc, "Thiết kế cho ảnh tổng quát. Nếu đưa ảnh vết nứt tương phản thấp vào mạng mà không tăng cường trước, đáp ứng tín hiệu của vết nứt bị chìm vào nền, khiến attention không tạo được trọng số tập trung sắc nét.", bold_prefix="• Giới hạn khi gặp C thấp: ")
    add_p(doc, "Kế thừa công thức phân tách pooling 1D theo 2 trục toạ độ và cấu trúc bottleneck giảm chiều với tỉ lệ nén r = 8.", bold_prefix="• Nhóm kế thừa: ")
    add_p(doc, "Đóng góp của Nhóm 41 là cơ chế kết hợp cộng hưởng (Synergistic Coupling): Dùng CLAHE kéo dãn tương phản cục bộ kênh L trước, sau đó Coordinate Attention tại P3 khóa chặt hướng kéo dài hình học của vết nứt (dọc cho D00, ngang cho D10), loại bỏ triệt để nhiễu hạt đá.", bold_prefix="• Nhóm làm khác: ")
    
    # =========================================================================
    # 3. BẢNG ĐỐI SÁNH KỸ THUẬT VỚI GIẢI PHÁP P
    # =========================================================================
    add_heading_1(doc, "3. Bảng Đối Sánh Kỹ Thuật Tổng Hợp với Giải Pháp P")
    
    table_comp = doc.add_table(rows=6, cols=5)
    table_comp.alignment = WD_TABLE_ALIGNMENT.CENTER
    table_comp.autofit = False
    set_table_borders(table_comp)
    
    headers = [
        "Tiêu chí",
        "Oliveira (2013) [1]",
        "Arya et al. (2020) [2]",
        "Yang et al. (2020) [4]",
        "Giải pháp P (Nhóm 41)"
    ]
    widths = [Inches(1.4), Inches(1.2), Inches(1.2), Inches(1.2), Inches(1.5)]
    
    hdr_row = table_comp.rows[0]
    for c_idx, title in enumerate(headers):
        cell = hdr_row.cells[c_idx]
        cell.width = widths[c_idx]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_background(cell, "003366")
        set_cell_margins(cell, top=100, bottom=100, left=80, right=80)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(title)
        run.bold = True
        run.font.name = "Times New Roman"
        run.font.size = Pt(9.5)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        
    matrix_data = [
        ("Bản chất", "Xử lý ảnh truyền thống\n(Entropy + Ngưỡng động)", "Học sâu thuần túy\n(YOLOv3/v4 ảnh thô)", "Học sâu phân cấp\n(FPN + Boosting mẫu khó)", "Kiến trúc lai cộng hưởng:\nCLAHE kênh L + YOLOv8-s + CA tại P3"),
        ("Tác vụ", "Phân đoạn điểm ảnh\n(Binary mask)", "Bounding Box\n(Chuẩn nhãn RDD)", "Phân đoạn điểm ảnh\n(Pixel segmentation)", "Bounding Box chuẩn RDD:\nD00 (dọc), D10 (ngang), D20 (lưới)"),
        ("Xử lý C thấp", "Ngưỡng thích nghi cục bộ\n(Thất bại khi chênh sáng nhỏ)", "Không can thiệp\n(Mất mẫu mờ)", "Tái đánh trọng số\ntrong hàm loss", "Kéo dãn tương phản CLAHE trên kênh chói L (LAB)"),
        ("Bắt nứt mảnh", "Kém; đứt đoạn do hạt đá\nvà bóng râm", "Kém ở tầng sâu\ndo pooling liên tiếp", "Tốt nhờ FPN đa tầng\nnhưng tính toán quá nặng", "Rất tốt và gọn nhẹ nhờ Coordinate Attention tại tầng P3"),
        ("Tốc độ & FPS", "Thấp trên ảnh thực", "Tùy kích thước mạng", "Chậm, không real-time", "Tối ưu, duy trì thời gian thực (Real-time FPS) trên thiết bị biên")
    ]
    
    for r_idx, row_values in enumerate(matrix_data, start=1):
        row = table_comp.rows[r_idx]
        bg = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(row_values):
            cell = row.cells[c_idx]
            cell.width = widths[c_idx]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_background(cell, "EDF4FA" if c_idx == 4 else bg)
            set_cell_margins(cell, top=80, bottom=80, left=80, right=80)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c_idx in [1, 2, 3] else (WD_ALIGN_PARAGRAPH.LEFT if c_idx == 0 else WD_ALIGN_PARAGRAPH.JUSTIFY)
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.space_after = Pt(0)
            run = p.add_run(val)
            run.font.name = "Times New Roman"
            run.font.size = Pt(9.0)
            if c_idx == 0:
                run.bold = True
                run.font.color.rgb = RGBColor(0x00, 0x33, 0x66)
            elif c_idx == 4:
                run.bold = (r_idx in [3, 4])
                run.font.color.rgb = RGBColor(0x00, 0x22, 0x44)
            else:
                run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
                
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    
    # =========================================================================
    # 4. DANH MỤC TÀI LIỆU THAM KHẢO CHUẨN IEEE
    # =========================================================================
    add_heading_1(doc, "4. Danh Mục Tài Liệu Tham Khảo Chuẩn IEEE")
    
    references = [
        "[1] H. Oliveira and P. L. Correia, 'Automatic road crack detection and characterization,' IEEE Trans. Intell. Transp. Syst., vol. 14, no. 1, pp. 155–168, Mar. 2013, doi: 10.1109/TITS.2012.2208630.",
        "[2] D. Arya et al., 'Global Road Damage Detection: State-of-the-Art Solutions,' in Proc. IEEE Int. Conf. Big Data, 2020, pp. 5533–5539, doi: 10.1109/BigData50022.2020.9377790.",
        "[3] H. Maeda, Y. Sekimoto, T. Seto, T. Kashiyama, and H. Omata, 'Road damage detection and classification using deep neural networks with smartphone images,' Comput.-Aided Civ. Infrastruct. Eng., vol. 33, no. 12, pp. 1127–1141, Dec. 2018, doi: 10.1111/mice.12387.",
        "[4] F. Yang, L. Zhang, S. Yu, D. V. Prokhorov, X. Mei, and H. Ling, 'Feature Pyramid and Hierarchical Boosting Network for Pavement Crack Detection,' IEEE Trans. Intell. Transp. Syst., vol. 21, no. 4, pp. 1525–1535, Apr. 2020, doi: 10.1109/TITS.2019.2910595.",
        "[5] Q. Hou, D. Zhou, and J. Feng, 'Coordinate Attention for Efficient Mobile Network Design,' in Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. (CVPR), 2021, pp. 13708–13717, doi: 10.1109/CVPR46437.2021.01350.",
        "[6] R. Fan et al., 'Road Crack Detection Using Deep Convolutional Neural Network and Adaptive Thresholding,' in Proc. IEEE Intell. Veh. Symp. (IV), 2019, pp. 474–479, doi: 10.1109/IVS.2019.8814000."
    ]
    
    for ref in references:
        p_ref = doc.add_paragraph()
        p_ref.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p_ref.paragraph_format.left_indent = Inches(0.3)
        p_ref.paragraph_format.first_line_indent = Inches(-0.3)
        p_ref.paragraph_format.line_spacing = 1.15
        p_ref.paragraph_format.space_after = Pt(3)
        run_ref = p_ref.add_run(ref)
        run_ref.font.name = "Times New Roman"
        run_ref.font.size = Pt(9.5)
        run_ref.font.color.rgb = RGBColor(0x22, 0x22, 0x22)
        
    out_dir = Path("TV5/deliverables")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "TV5_R01_Cong_Trinh_Lien_Quan.docx"
    try:
        doc.save(str(out_file))
        print(f"SUCCESS: Generated compact academic docx at: {out_file.resolve()}")
    except PermissionError:
        alt_file = out_dir / "TV5_R01_Cong_Trinh_Lien_Quan_Compact.docx"
        doc.save(str(alt_file))
        print(f"WARNING: File {out_file.name} is open in Word. Saved to: {alt_file.resolve()}")

if __name__ == "__main__":
    generate_compact_academic_doc()
