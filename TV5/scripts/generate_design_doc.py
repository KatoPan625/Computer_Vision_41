import os
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

def set_cell_background(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    tcPr.append(shd)

def set_cell_margins(cell, top=120, bottom=120, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(f'<w:tcMar {nsdecls("w")}><w:top w:w="{top}" w:type="dxa"/><w:bottom w:w="{bottom}" w:type="dxa"/><w:left w:w="{left}" w:type="dxa"/><w:right w:w="{right}" w:type="dxa"/></w:tcMar>')
    tcPr.append(tcMar)

def create_document():
    doc = Document()
    
    # Page setup (A4, 1 inch margins)
    section = doc.sections[0]
    section.page_width = Inches(8.27)
    section.page_height = Inches(11.69)
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)
    
    # Base Normal Style
    normal_style = doc.styles['Normal']
    normal_style.font.name = 'Times New Roman'
    normal_style.font.size = Pt(12)
    normal_style.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
    normal_style.paragraph_format.line_spacing = 1.25
    normal_style.paragraph_format.space_after = Pt(4)

    # Document Header / Title
    p_header = doc.add_paragraph()
    p_header.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_sub = p_header.add_run("TRƯỜNG ĐẠI HỌC KHOA HỌC TỰ NHIÊN - ĐHQG-HCM\nKHOA CÔNG NGHỆ THÔNG TIN - BỘ MÔN THỊ GIÁC MÁY TÍNH\n---***---\n\n")
    r_sub.font.size = Pt(10)
    r_sub.font.bold = True
    r_sub.font.color.rgb = RGBColor(0x55, 0x55, 0x55)
    
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_title = p_title.add_run("TÀI LIỆU ĐẶC TẢ YÊU CẦU & THIẾT KẾ GIẢI PHÁP KỸ THUẬT\n(REQUIREMENTS & TECHNICAL SOLUTION DESIGN)")
    r_title.font.size = Pt(16)
    r_title.font.bold = True
    r_title.font.color.rgb = RGBColor(0x00, 0x33, 0x66)
    
    p_meta = doc.add_paragraph()
    p_meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_meta = p_meta.add_run("Đề tài: Phát hiện vết nứt có độ tương phản thấp trên mặt đường nhựa\nPhạm vi nhãn: D00 / D10 / D20 — Nhóm 41 | Thành viên: TV5 — Trần Gia Huy\n")
    r_meta.font.size = Pt(11)
    r_meta.font.italic = True
    r_meta.font.color.rgb = RGBColor(0x44, 0x44, 0x44)
    
    doc.add_paragraph().paragraph_format.space_after = Pt(8)

    # Helper function for Section Headings
    def add_section_heading(num_str, title_str):
        h = doc.add_paragraph()
        h.paragraph_format.space_before = Pt(14)
        h.paragraph_format.space_after = Pt(6)
        r = h.add_run(f"{num_str}. {title_str.upper()}")
        r.font.size = Pt(13.5)
        r.font.bold = True
        r.font.color.rgb = RGBColor(0x00, 0x33, 0x66)
        return h

    def add_subheading(num_str, title_str):
        h = doc.add_paragraph()
        h.paragraph_format.space_before = Pt(8)
        h.paragraph_format.space_after = Pt(3)
        r = h.add_run(f"{num_str} {title_str}")
        r.font.size = Pt(12)
        r.font.bold = True
        r.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)
        return h

    # ----------------------------------------------------
    # SECTION 1: BUSINESS UNDERSTANDING & USER REQUIREMENT
    # ----------------------------------------------------
    add_section_heading("1", "User Requirement (Business Understanding)")
    
    add_subheading("1.1.", "Bối cảnh thực tế & Bài toán nghiệp vụ (Business Context)")
    p = doc.add_paragraph(
        "Mặt đường nhựa (Asphalt Pavement) là hạ tầng huyết mạch trong giao thông đô thị và liên tỉnh. Dưới tác động "
        "kết hợp của tải trọng xe cộ liên tục và biến đổi khí hậu (nắng gắt, mưa lớn, chênh lệch nhiệt độ), kết cấu bê tông nhựa "
        "dễ dàng bị suy biến tạo thành các vết nứt bề mặt. Nếu không được phát hiện và xử lý sớm, nước mưa sẽ thấm qua khe nứt "
        "xuống lớp móng nền (subgrade), gây sụt lún nghiêm trọng, hình thành ổ gà (potholes) và tiềm ẩn nguy cơ tai nạn giao thông cao."
    )
    
    add_subheading("1.2.", "Khó khăn & Điểm nghẽn hiện tại (Pain Points)")
    bp1 = doc.add_paragraph(style='List Bullet')
    r1 = bp1.add_run("Phương pháp kiểm định thủ công: ")
    r1.bold = True
    bp1.add_run("Phụ thuộc hoàn toàn vào nhân công đi tuần tra hoặc lái xe chậm để quan sát bằng mắt thường. Quá trình này rất tốn kém nhân lực, thời gian kéo dài, mang tính chủ quan cao và đặc biệt nguy hiểm khi thực hiện trên các tuyến đường huyết mạch, cao tốc.")
    
    bp2 = doc.add_paragraph(style='List Bullet')
    r2 = bp2.add_run("Vấn đề vết nứt có độ tương phản thấp (Low-contrast Cracks): ")
    r2.bold = True
    bp2.add_run("Đây là thách thức cốt lõi. Các vết nứt mới hình thành (chân tóc), vết nứt bị bóng cây / bóng cầu vượt che khuất, hoặc vết nứt trên mặt nhựa đường mới thảm có màu sẫm gần như đồng nhất với hạt cốt liệu xung quanh. Các hệ thống thị giác máy tính truyền thống thường bỏ sót (False Negative) nhóm hư hại sơ khởi nguy hiểm này.")

    bp3 = doc.add_paragraph(style='List Bullet')
    r3 = bp3.add_run("Thiếu tính tự động hóa chuẩn hóa: ")
    r3.bold = True
    bp3.add_run("Dữ liệu thanh tra thu thập chưa được quy chuẩn về dạng bounding box và phân nhóm mã hư hại rõ ràng để tự động tích hợp vào các hệ thống quản lý bảo trì đường bộ (Pavement Management System - PMS).")

    add_subheading("1.3.", "Chân dung người dùng & Yêu cầu cốt lõi (User Persona & Core Requirements)")
    p_persona = doc.add_paragraph(
        "Đối tượng sử dụng chính là các Kỹ sư thanh tra giao thông, Cơ quan quản lý hạ tầng đô thị và các Đội thi công bảo dưỡng đường bộ. Hệ thống cần đáp ứng các kỳ vọng sau:\n"
        "• Tự động quét và phát hiện vết nứt từ hình ảnh chụp mặt đường.\n"
        "• Khả năng bắt nhạy các vết nứt mờ, độ tương phản cực thấp mà mắt người dễ bỏ sót.\n"
        "• Xuất kết quả trực quan (Bounding Box) kèm nhãn phân loại chuẩn xác (D00, D10, D20) để định vị hư hại trên thực địa."
    )

    # ----------------------------------------------------
    # SECTION 2: FEATURES
    # ----------------------------------------------------
    add_section_heading("2", "System Features (Tính năng hệ thống)")
    
    table_feat = doc.add_table(rows=5, cols=3)
    table_feat.alignment = WD_TABLE_ALIGNMENT.CENTER
    table_feat.autofit = False
    
    headers = ["Mã tính năng", "Tên tính năng", "Mô tả chi tiết & Nghiệp vụ giải quyết"]
    col_widths = [Inches(1.2), Inches(1.8), Inches(4.2)]
    
    for i, head in enumerate(headers):
        cell = table_feat.cell(0, i)
        cell.width = col_widths[i]
        set_cell_background(cell, "003366")
        set_cell_margins(cell, top=140, bottom=140, left=150, right=150)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(head)
        run.bold = True
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        run.font.size = Pt(10.5)

    feat_data = [
        ("FEAT-01", "Tăng cường tương phản thích ứng (Adaptive Enhancement)", "Module tiền xử lý phân tách không gian màu (LAB/Retinex), tự động cân bằng và khôi phục đường biên của vết nứt trong vùng tối/bóng râm mà không phóng đại nhiễu hạt nhựa đường."),
        ("FEAT-02", "Phát hiện & Định vị vết nứt (Crack Detection)", "Mô hình Deep Learning nhận dạng và bao bọc các vết nứt bằng bounding box chuẩn xác, cung cấp độ tin cậy (Confidence Score) cho từng vị trí phát hiện."),
        ("FEAT-03", "Phân loại chuẩn hóa hư hại (Standardized Classification)", "Gán nhãn chuẩn hóa cho từng bounding box theo danh mục: D00 (Vết nứt dọc/ngang), D10 (Vết nứt dạng lưới/mai rùa), D20 (Vết nứt phức hợp/khác)."),
        ("FEAT-04", "Kiểm thử bền bỉ & Cảnh báo điểm gãy (Robustness & Failure Stress)", "Đánh giá khả năng hoạt động của mô hình khi độ tương phản bị suy giảm nhân tạo theo hệ số alpha (stress testing E4), chỉ ra ngưỡng giới hạn an toàn alpha* mà hệ thống còn tin cậy.")
    ]

    for row_idx, data in enumerate(feat_data, start=1):
        bg_color = "F4F6F9" if row_idx % 2 == 1 else "FFFFFF"
        for col_idx, text in enumerate(data):
            cell = table_feat.cell(row_idx, col_idx)
            cell.width = col_widths[col_idx]
            set_cell_background(cell, bg_color)
            set_cell_margins(cell, top=100, bottom=100, left=130, right=130)
            p = cell.paragraphs[0]
            if col_idx == 0:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                r = p.add_run(text)
                r.bold = True
                r.font.size = Pt(10)
            elif col_idx == 1:
                r = p.add_run(text)
                r.bold = True
                r.font.size = Pt(10)
            else:
                r = p.add_run(text)
                r.font.size = Pt(10)

    doc.add_paragraph().paragraph_format.space_after = Pt(6)

    # ----------------------------------------------------
    # SECTION 3: SCOPE, OUT OF SCOPE & EDGE CASES
    # ----------------------------------------------------
    add_section_heading("3", "Scope, Out-of-Scope & Edge Cases (Phạm vi & Trường hợp góc)")

    add_subheading("3.1.", "Phạm vi thực hiện (In-Scope)")
    in_items = [
        "Định dạng dữ liệu: Ảnh kỹ thuật số 2D (RGB) chụp bề mặt đường bê tông nhựa từ camera khảo sát góc nhìn vuông góc hoặc nghiêng thấp.",
        "Danh mục nhãn đối tượng: Tập trung duy nhất vào 3 lớp vết nứt tiêu chuẩn đường bộ: D00 (nứt dọc/ngang), D10 (nứt lưới/mai rùa), D20 (nứt khác).",
        "Đầu ra kỹ thuật: Bounding Box 2D dạng [x_min, y_min, x_max, y_max], lớp nhãn dự đoán (Class ID) và điểm tin cậy (Confidence).",
        "Bộ chỉ số đánh giá: Đánh giá theo chuẩn COCO/PASCAL VOC: Precision, Recall, F1-score, mAP@0.5 và mAP@0.5:0.95 trên tập dữ liệu Development/Evaluation.",
        "Thực nghiệm độ bền (Stress Test E4): Đánh giá hành vi suy thoái của mô hình dưới các mức độ nén tương phản alpha in [0.2, 0.4, 0.6, 0.8, 1.0]."
    ]
    for it in in_items:
        bp = doc.add_paragraph(style='List Bullet')
        bp.add_run(it)

    add_subheading("3.2.", "Ngoài phạm vi (Out-of-Scope)")
    out_items = [
        "Phân đoạn ngữ nghĩa chi tiết từng pixel (Semantic/Instance Segmentation - Pixel-level Mask): Đề tài chốt đầu ra là Bounding Box nhằm tối ưu tốc độ và sự đơn giản khi tích hợp.",
        "Đo lường độ sâu và bề rộng vật lý tuyệt đối (mm): Hệ thống sử dụng ảnh 2D thông thường, không dùng cảm biến Laser 3D / LiDAR nên không đưa ra kích thước độ sâu tuyệt đối.",
        "Phát hiện các hư hại không phải vết nứt: Ổ gà (D40/potholes), nắp cống, vết lõm lún sâu, rác thải đường bộ hay vạch kẻ sơn mờ.",
        "Triển khai nhúng thời gian thực (Real-time embedded hardware): Chưa tối ưu hóa cho vi xử lý nhúng chi phí cực thấp (như Raspberry Pi), mà tập trung vào độ chính xác trên môi trường GPU máy trạm/server."
    ]
    for it in out_items:
        bp = doc.add_paragraph(style='List Bullet')
        bp.add_run(it)

    add_subheading("3.3.", "Các trường hợp biên / Trường hợp góc (Edge Cases & Failure Modes)")
    
    table_edge = doc.add_table(rows=5, cols=3)
    table_edge.alignment = WD_TABLE_ALIGNMENT.CENTER
    table_edge.autofit = False
    
    edge_headers = ["Trường hợp góc (Edge Case)", "Rủi ro / Hiện tượng gây lỗi", "Chiến lược xử lý (Mitigation Strategy)"]
    edge_widths = [Inches(1.8), Inches(2.5), Inches(2.9)]
    
    for i, head in enumerate(edge_headers):
        cell = table_edge.cell(0, i)
        cell.width = edge_widths[i]
        set_cell_background(cell, "4A607A")
        set_cell_margins(cell, top=140, bottom=140, left=150, right=150)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(head)
        run.bold = True
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        run.font.size = Pt(10)

    edge_data = [
        ("Bóng râm đè chéo (Cast Shadows)", "Bóng cột điện, bóng cây, gầm cầu vượt tạo ra sự phân tách sáng-tối đột ngột, làm đứt gãy cạnh vết nứt và dễ gây báo sai (False Positive) tại rìa bóng.", "Chuyển đổi sang không gian LAB/YCbCr để chuẩn hóa độ sáng L; áp dụng kỹ thuật cân bằng cục bộ CLAHE."),
        ("Vết dầu loang & vệt bánh xe phanh", "Vệt cao su đen hoặc vết dầu bám mặt đường có độ tương phản và hình dạng sẫm màu gây nhầm lẫn nghiêm trọng với vết nứt dạng D00.", "Tăng cường augmentations (Random Erasing, CoarseDropout) trong pha huấn luyện; trích xuất đặc trưng hình thái học dạng nhánh hẹp."),
        ("Mặt đường ẩm ướt sau mưa", "Nước đọng tạo hiện tượng phản xạ gương (Specular reflection), gây cháy sáng cục bộ hoặc xóa nhòa vân nứt.", "Lọc ngưỡng quá sáng và huấn luyện bổ sung mẫu ảnh ẩm ướt vào tập dữ liệu."),
        ("Độ tương phản cực tiểu (Extreme Low-contrast)", "Vết nứt mới sinh trên mặt nhựa sẫm màu có chênh lệch cường độ sáng delta L < 5 đơn vị; mô hình baseline hoàn toàn mù (mAP -> 0).", "Thiết lập module E4 để đo điểm gãy alpha*; đề xuất kiến trúc P tích hợp Edge Attention để khuếch đại gradient cục bộ.")
    ]

    for row_idx, data in enumerate(edge_data, start=1):
        bg_color = "F8F9FA" if row_idx % 2 == 1 else "FFFFFF"
        for col_idx, text in enumerate(data):
            cell = table_edge.cell(row_idx, col_idx)
            cell.width = edge_widths[col_idx]
            set_cell_background(cell, bg_color)
            set_cell_margins(cell, top=100, bottom=100, left=130, right=130)
            p = cell.paragraphs[0]
            if col_idx == 0:
                r = p.add_run(text)
                r.bold = True
                r.font.size = Pt(9.5)
            else:
                r = p.add_run(text)
                r.font.size = Pt(9.5)

    doc.add_paragraph().paragraph_format.space_after = Pt(6)

    # ----------------------------------------------------
    # SECTION 4: TECHNICAL SOLUTION
    # ----------------------------------------------------
    add_section_heading("4", "Technical Solution (Giải pháp công nghệ & Kiến trúc)")

    add_subheading("4.1.", "Kiến trúc Pipeline xử lý tổng thể (End-to-End Pipeline Architecture)")
    p_pipe = doc.add_paragraph(
        "Giải pháp kỹ thuật được xây dựng theo một luồng xử lý chặt chẽ gồm 4 tầng (Layered Pipeline):\n"
        "1. Tầng thu nhận & tiền xử lý ảnh (Preprocessing & Normalization Layer)\n"
        "2. Tầng tăng cường tương phản thích ứng (Contrast Enhancement Backbone - Proposed Method P)\n"
        "3. Tầng phát hiện đối tượng sâu (Deep Feature Detection & Bounding Box Head)\n"
        "4. Tầng đánh giá độ bền & Giám sát chất lượng (E4 Failure Stress & Quality Gate)"
    )

    add_subheading("4.2.", "Thuật toán tiền xử lý & Xử lý tương phản (Image Preprocessing)")
    p_alg = doc.add_paragraph(
        "Để giải quyết đặc thù vết nứt tương phản thấp, hệ thống không xử lý trực tiếp trên kênh màu RGB mà chuyển đổi sang không gian CIELAB:\n"
        "• Tách riêng kênh độ sáng (Luminance L) và hai kênh màu đối lập (a, b).\n"
        "• Kênh L được xử lý thông qua thuật toán Contrast-Limited Adaptive Histogram Equalization (CLAHE) với ngưỡng Clip Limit = 2.0 và kích thước ô gạch (8x8) hoặc thuật toán nén/khôi phục đa tỷ lệ Retinex.\n"
        "• Tái tổ hợp lại kênh màu để tránh biến dạng màu sắc nền nhựa đường tự nhiên."
    )

    add_subheading("4.3.", "Mô hình nhận dạng (Model Architecture)")
    p_model = doc.add_paragraph(
        "• Mô hình Baseline (Chuẩn so sánh TV2): Sử dụng các kiến trúc tiêu chuẩn công nghiệp gồm YOLOv8 / YOLOv11 (các phiên bản Nano/Small để kiểm soát tài nguyên) và Faster R-CNN với ResNet-50 FPN.\n"
        "• Phương pháp đề xuất P (Nhánh phát triển TV3): Tích hợp cơ chế Attention tăng cường cạnh biên (Edge-aware Attention) hoặc nhánh tần số cao (High-frequency guidance) giúp mô hình tập trung chú ý vào các dải gradient dốc mờ của vết nứt.\n"
        "• Hàm mất mát (Loss Function): Kết hợp CIoU / GIoU Loss cho độ chính xác định vị bounding box và Focal Loss để giải quyết triệt để sự mất cân bằng giữa mẫu âm (nền mặt đường rộng lớn) và mẫu dương (vết nứt hẹp)."
    )

    add_subheading("4.4.", "Phương pháp kiểm thử điểm gãy E4 (TV5 Contribution)")
    p_e4 = doc.add_paragraph(
        "Dựa trên thiết kế thực nghiệm E4 của thành viên TV5, khả năng chống chịu sự suy giảm tương phản được lượng hóa toán học bằng phép nén kênh L:\n"
        "    L_alpha = alpha * L + (1 - alpha) * L_mean,   với alpha in [0.2, 1.0]\n"
        "Điểm gãy alpha* được định nghĩa là giá trị suy giảm mà tại đó mAP@0.5 tụt xuống dưới 50% so với ảnh gốc (Metric(alpha*) < 0.5 * Metric(1.0)). Điều này cung cấp bằng chứng thực nghiệm rõ ràng về ngưỡng hoạt động tin cậy của giải pháp."
    )

    add_subheading("4.5.", "Công nghệ & Thư viện sử dụng (Technology Stack)")
    p_stack = doc.add_paragraph(
        "• Ngôn ngữ lập trình: Python 3.10+\n"
        "• Framework học sâu: PyTorch 2.x, Ultralytics YOLO, Torchvision\n"
        "• Xử lý ảnh & Dữ liệu: OpenCV (cv2), Albumentations, NumPy, Scikit-image\n"
        "• Kiểm thử tự động & CI: Pytest, Flake8\n"
        "• Quản lý mã nguồn & Quy chuẩn: Git, GitHub PR Workflow, Markdown, Python-docx"
    )

    # Output path
    out_dir = r"C:\Users\huytr\Desktop\New folder (2)\TV5\deliverables"
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "Dac_Ta_Yeu_Cau_Va_Giai_Phap_Ky_Thuat.docx")
    doc.save(out_path)
    print(f"Successfully generated: {out_path}")

if __name__ == "__main__":
    create_document()
