import os
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

doc = Document()

# Set margins
sections = doc.sections
for section in sections:
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)

# Title
title_p = doc.add_paragraph()
title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = title_p.add_run("BÁO CÁO NGHIÊN CỨU CÔNG TRÌNH LIÊN QUAN (R01)\n")
run.bold = True
run.font.size = Pt(16)
run.font.color.rgb = RGBColor(0, 51, 102)

subtitle_p = doc.add_paragraph()
subtitle_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run_sub = subtitle_p.add_run("Đề tài: Phát hiện vết nứt có độ tương phản thấp trên mặt đường nhựa\nBài tập lớn Xử lý ảnh và Thị giác máy tính (121036) — Nhóm 41\n")
run_sub.font.size = Pt(12)
run_sub.italic = True

meta_p = doc.add_paragraph()
meta_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run_meta = meta_p.add_run("Người thực hiện: TV5 — Trần Gia Huy | Ngày nộp: 08/11/2026\n")
run_meta.font.size = Pt(11)
run_meta.bold = True

doc.add_paragraph("―" * 50).alignment = WD_ALIGN_PARAGRAPH.CENTER

# 1. Bối cảnh
h1 = doc.add_heading("1. Bối cảnh và Thách thức cốt lõi C", level=1)
doc.add_paragraph(
    "Trong bài toán phát hiện hư hỏng mặt đường nhựa (Road Pavement Damage Detection), thách thức trọng tâm mà Nhóm 41 tập trung giải quyết là Độ tương phản thấp (C) giữa vết nứt và bề mặt bê tông nhựa xung quanh.\n"
    "Vết nứt trên đường nhựa thường có bề rộng hẹp, nông, bị ảnh hưởng bởi bóng râm, kết cấu hạt đá gồ ghề (aggregate texture) và độ chênh lệch mức xám rất nhỏ (|mu_c - mu_b| -> 0). Điều này làm các phương pháp phân ngưỡng truyền thống bị bùng nổ biên giả (False Positives), trong khi các detector học sâu chuẩn (YOLOv8-n, Faster R-CNN) bị tiêu biến đặc trưng ở các tầng sâu, dẫn đến bỏ sót vết nứt (tụt Recall)."
)

# 2. Khảo sát 4 công trình
doc.add_heading("2. Khảo sát chuyên sâu các công trình nghiên cứu liên quan", level=1)

# 2.1
doc.add_heading("2.1. Công trình 1: Phân đoạn vết nứt bằng ngưỡng động cục bộ (Oliveira & Correia, IEEE T-ITS 2013)", level=2)
doc.add_paragraph(
    "• Trích dẫn: H. Oliveira and P. L. Correia, 'Automatic road crack detection and characterization,' IEEE Transactions on Intelligent Transportation Systems, vol. 14, no. 1, pp. 155–168, 2013.\n"
    "• Cơ chế: Phân chia ảnh thành các khối không chồng lấp, tính toán entropy cục bộ và áp dụng phân ngưỡng động kết hợp hình thái học (morphological operations) để nối vết nứt.\n"
    "• Giới hạn khi gặp C: Thuật toán thất bại khi chênh lệch sáng nứt/nền nhỏ; các hạt đá gồ ghề tạo ra entropy cao tương tự nứt mờ, gây bùng nổ báo động giả.\n"
    "• Nhóm kế thừa / làm khác: Nhóm kế thừa nguyên lý thích nghi cục bộ (local adaptation) qua thuật toán CLAHE; đồng thời nhóm làm khác bằng cách không dùng ngưỡng cứng mà dùng học sâu trích xuất đặc trưng đa quy mô để định vị Bounding Box (D00, D10, D20)."
)

# 2.2
doc.add_heading("2.2. Công trình 2: Benchmark Road Damage Detection quy mô lớn (Arya, Maeda et al., IEEE 2020–2021)", level=2)
doc.add_paragraph(
    "• Trích dẫn: D. Arya et al., 'Global Road Damage Detection: State-of-the-Art Solutions,' IEEE BigData, pp. 5533–5539, 2020; H. Maeda et al., Computer-Aided Civil and Infrastructure Engineering, 2018.\n"
    "• Cơ chế: Xây dựng tập dữ liệu thực tế lớn RDD thu thập từ camera hành trình với 4 nhóm hư hỏng chính (D00 nứt dọc, D10 nứt ngang, D20 nứt lưới, D40 ổ gà); huấn luyện detector tiêu chuẩn (Faster R-CNN, SSD, YOLOv3/v4).\n"
    "• Giới hạn khi gặp C: Các detector chuẩn chỉ dựa vào backbone tổng quát; đối với vết nứt mờ, các phép tích chập và pooling liên tiếp làm triệt tiêu tín hiệu biên yếu ở các tầng sâu.\n"
    "• Nhóm kế thừa / làm khác: Kế thừa toàn bộ bài toán phân loại và bộ nhãn chuẩn RDD (D00, D10, D20) cùng thước đo COCO mAP. Khác biệt cốt lõi: Nhóm can thiệp tiền xử lý CLAHE trên kênh L (LAB) và cấy khối Coordinate Attention tại P3 để cứu đặc trưng vết nứt mảnh."
)

# 2.3
doc.add_heading("2.3. Công trình 3: Mạng kim tự tháp đặc trưng phân cấp FPHBN (Yang et al., IEEE T-ITS 2020)", level=2)
doc.add_paragraph(
    "• Trích dẫn: F. Yang et al., 'Feature Pyramid and Hierarchical Boosting Network for Pavement Crack Detection,' IEEE Transactions on Intelligent Transportation Systems, vol. 21, no. 4, pp. 1525–1535, 2020.\n"
    "• Cơ chế: Kết hợp Feature Pyramid Network với Hierarchical Boosting nhằm dung hợp đặc trưng biên chi tiết ở tầng nông với ngữ cảnh ở tầng sâu, đồng thời tái đánh trọng số để phạt nặng lỗi trên pixel nứt khó/mờ.\n"
    "• Giới hạn khi gặp C: Mạng hướng tới bài toán phân đoạn điểm ảnh (segmentation) có cấu trúc cực kỳ phức tạp và suy luận chậm; khi tương phản quá thấp, nhiễu hạt đá mặt đường vẫn kích hoạt phản ứng tầng nông.\n"
    "• Nhóm kế thừa / làm khác: Kế thừa bài học về tầm quan trọng của tầng đặc trưng nông (low-level feature map); làm khác bằng cách giải quyết bài toán Bounding Box gọn nhẹ với Coordinate Attention chèn vào P3 (stride 8) của YOLOv8-s."
)

# 2.4
doc.add_heading("2.4. Công trình 4: Cơ chế Coordinate Attention cho mạng nơ-ron hiệu quả (Hou et al., CVPR 2021)", level=2)
doc.add_paragraph(
    "• Trích dẫn: Q. Hou, D. Zhou, and J. Feng, 'Coordinate Attention for Efficient Mobile Network Design,' CVPR, pp. 13713–13722, 2021.\n"
    "• Cơ chế: Phân tách pooling không gian 2D thành hai phép pooling định hướng 1D theo trục ngang X (1xW) và trục dọc Y (Hx1), nắm bắt quan hệ phụ thuộc tầm xa theo một hướng và giữ chính xác vị trí theo hướng còn lại.\n"
    "• Giới hạn khi gặp C: Nếu đưa ảnh vết nứt tương phản thấp trực tiếp vào mạng, đáp ứng kích hoạt quá yếu sẽ bị san phẳng bởi trung bình nền, attention không định hình được trọng số sắc nét.\n"
    "• Nhóm kế thừa / làm khác: Nhóm ghép nối cộng hưởng: dùng CLAHE kéo dãn tương phản cục bộ trước, sau đó Coordinate Attention tại P3 khóa chặt hướng kéo dài hình học của vết nứt (dọc cho D00, ngang cho D10), loại bỏ nhiễu hạt nền."
)

# 3. Bảng đối sánh
doc.add_heading("3. Bảng đối sánh tổng hợp các phương pháp với Giải pháp P", level=1)
table = doc.add_table(rows=5, cols=5)
table.alignment = WD_TABLE_ALIGNMENT.CENTER
headers = ["Tiêu chí", "Oliveira (2013)", "Arya et al. (RDD)", "Yang et al. (FPHBN)", "Giải pháp P (Nhóm 41)"]
for col_idx, text in enumerate(headers):
    cell = table.cell(0, col_idx)
    cell.text = text
    cell.paragraphs[0].runs[0].bold = True

rows_data = [
    ("Bản chất", "Xử lý ảnh truyền thống", "Học sâu thuần túy (ảnh thô)", "Học sâu phân cấp (FPN)", "Kiến trúc lai: CLAHE + YOLOv8-s + CA"),
    ("Tác vụ", "Phân đoạn điểm ảnh", "Bounding Box (D00/D10/D20)", "Phân đoạn điểm ảnh", "Bounding Box chuẩn RDD"),
    ("Xử lý C", "Ngưỡng thích nghi khối", "Không xử lý riêng", "Boosting mẫu khó trong loss", "Kéo dãn tương phản CLAHE trên kênh L"),
    ("Bắt vết nứt mảnh", "Kém, dễ đứt đoạn", "Kém ở tầng sâu", "Tốt nhưng tính toán nặng", "Rất tốt nhờ CA tại tầng P3"),
]

for row_idx, row in enumerate(rows_data, start=1):
    for col_idx, val in enumerate(row):
        table.cell(row_idx, col_idx).text = val

# 4. Tài liệu tham khảo IEEE
doc.add_heading("4. Danh mục tài liệu tham khảo chuẩn IEEE (Tối thiểu 5 nguồn)", level=1)
refs = [
    "[1] H. Oliveira and P. L. Correia, 'Automatic road crack detection and characterization,' IEEE Trans. Intell. Transp. Syst., vol. 14, no. 1, pp. 155–168, Mar. 2013, doi: 10.1109/TITS.2012.2208630.",
    "[2] D. Arya, H. Maeda, S. K. Ghosh, D. Toshniwal, H. Omata, T. Kashiyama, and Y. Sekimoto, 'Global Road Damage Detection: State-of-the-Art Solutions,' in Proc. IEEE Int. Conf. Big Data, 2020, pp. 5533–5539, doi: 10.1109/BigData50022.2020.9377790.",
    "[3] H. Maeda, Y. Sekimoto, T. Seto, T. Kashiyama, and H. Omata, 'Road damage detection and classification using deep neural networks with smartphone images,' Comput.-Aided Civ. Infrastruct. Eng., vol. 33, no. 12, pp. 1127–1141, Dec. 2018, doi: 10.1111/mice.12387.",
    "[4] F. Yang, L. Zhang, S. Yu, D. V. Prokhorov, X. Mei, and H. Ling, 'Feature Pyramid and Hierarchical Boosting Network for Pavement Crack Detection,' IEEE Trans. Intell. Transp. Syst., vol. 21, no. 4, pp. 1525–1535, Apr. 2020, doi: 10.1109/TITS.2019.2910595.",
    "[5] Q. Hou, D. Zhou, and J. Feng, 'Coordinate Attention for Efficient Mobile Network Design,' in Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. (CVPR), 2021, pp. 13713–13722, doi: 10.1109/CVPR46437.2021.01350.",
    "[6] R. Fan et al., 'Road Crack Detection Using Deep Convolutional Neural Network and Adaptive Thresholding,' in IEEE Intell. Veh. Symp. (IV), 2019, pp. 474–479, doi: 10.1109/IVS.2019.8814000."
]
for ref in refs:
    p = doc.add_paragraph(ref)
    p.paragraph_format.left_indent = Inches(0.25)

out_dir = Path("TV5/deliverables")
out_dir.mkdir(parents=True, exist_ok=True)
out_file = out_dir / "TV5_R01_Cong_Trinh_Lien_Quan.docx"
doc.save(str(out_file))
print("SUCCESS: Generated Word docx deliverable")
