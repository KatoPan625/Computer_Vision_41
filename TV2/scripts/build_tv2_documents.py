"""Build the TV2 Development report from saved, verified artifacts only."""

import csv
import hashlib
import json
from pathlib import Path

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parent
OUT = ROOT / "deliverables/tv2_20261104"
SUMMARY = WORKSPACE / "results/detector_summary/final01"
REFERENCES = [
    ("RDD2022 và nguồn ảnh", "https://arxiv.org/abs/2209.08538"),
    ("YOLOv8", "https://docs.ultralytics.com/models/yolov8/"),
    ("Faster R-CNN ResNet50 FPN", "https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.detection.fasterrcnn_resnet50_fpn.html"),
    ("CLAHE trong OpenCV", "https://docs.opencv.org/4.x/d5/daf/tutorial_py_histogram_equalization.html"),
    ("COCO bbox evaluator", "https://github.com/cocodataset/cocoapi/blob/master/PythonAPI/pycocotools/cocoeval.py"),
]
CASES = [
    ("Japan_000070", "Tương phản thấp", "D10", "0 / 0 / 2",
     "Hai khung D10 bị bỏ sót tại confidence 0,15. Một GT có ứng viên đúng lớp IoU 0,648758 nhưng score chỉ 0,002748; GT còn lại có best IoU đúng lớp 0,036332. Có cả vấn đề confidence và định vị; không thể quy toàn bộ lỗi cho độ tương phản thấp."),
    ("Japan_000091", "Tương phản trung bình", "D00", "0 / 0 / 1",
     "Vết nứt nhỏ theo phối cảnh bị bỏ sót. Ứng viên đúng lớp có IoU 0,677122 nhưng score 0,013368, dưới cutoff 0,15. Kích thước, góc nhìn và confidence là các yếu tố cần phân biệt với tương phản."),
    ("Japan_001180", "Tương phản cao", "D20", "0 / 1 / 1",
     "Ứng viên D20 có IoU 0,875084 nhưng score 0,097759, dưới cutoff 0,15. Box qua ngưỡng là D00, score 0,396662, IoU chỉ 0,039135 với GT. Lỗi class và hình học cũng xuất hiện ở tầng cao; việc sửa riêng tên lớp vẫn chưa làm box khớp GT."),
]


def shade(cell, fill):
    prop = cell._tc.get_or_add_tcPr()
    node = OxmlElement("w:shd")
    node.set(qn("w:fill"), fill)
    prop.append(node)


def table(doc, headers, rows, widths):
    result = doc.add_table(rows=1, cols=len(headers))
    result.autofit = False
    for column, width in zip(result.columns, widths):
        column.width = Inches(width)
    for cell, title in zip(result.rows[0].cells, headers):
        cell.text = title
        shade(cell, "17365D")
    repeat = OxmlElement("w:tblHeader")
    result.rows[0]._tr.get_or_add_trPr().append(repeat)
    for values in rows:
        for cell, value in zip(result.add_row().cells, values):
            cell.text = str(value)
    for r, row in enumerate(result.rows):
        for c, cell in enumerate(row.cells):
            cell.width = Inches(widths[c])
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            prop = cell._tc.get_or_add_tcPr()
            borders = OxmlElement("w:tcBorders")
            for edge in ("top", "left", "bottom", "right"):
                line = OxmlElement(f"w:{edge}")
                for key, value in {"val": "single", "sz": "4", "color": "D9D9D9"}.items():
                    line.set(qn(f"w:{key}"), value)
                borders.append(line)
            prop.append(borders)
            margins = OxmlElement("w:tcMar")
            for edge in ("top", "left", "bottom", "right"):
                item = OxmlElement(f"w:{edge}")
                item.set(qn("w:w"), "90")
                item.set(qn("w:type"), "dxa")
                margins.append(item)
            prop.append(margins)
            if r and r % 2 == 0:
                shade(cell, "F2F5F8")
            for p in cell.paragraphs:
                p.paragraph_format.space_after = Pt(2)
                p.paragraph_format.line_spacing = 1.05
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT if c == 0 else WD_ALIGN_PARAGRAPH.CENTER
                for run in p.runs:
                    run.font.size = Pt(10)
                    if r == 0:
                        run.bold = True
                        run.font.color.rgb = RGBColor(255, 255, 255)
    doc.add_paragraph().paragraph_format.space_after = Pt(1)
    return result


def paragraph(doc, text, bold=False):
    p = doc.add_paragraph()
    p.add_run(text).bold = bold
    return p


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    output = OUT / "TV2_bao_cao_Development.docx"
    if output.exists():
        raise FileExistsError(output)
    models = list(csv.DictReader((SUMMARY / "model_summary.csv").open(encoding="utf-8-sig")))
    tiers = list(csv.DictReader((SUMMARY / "validation_comparison.csv").open(encoding="utf-8-sig")))
    assert [row["model"] for row in models] == ["A", "B", "C"]
    assert all(int(row["validation_images"]) == 18 and int(row["tp"]) + int(row["fn"]) == 16 for row in models)
    low = [row for row in tiers if row["stratum"] == "Tuong_phan_thap"]
    assert len(low) == 3 and all(int(row["tp"]) == 0 and int(row["gt_count"]) == 3 for row in low)
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.5), Inches(11)
    sec.top_margin = sec.bottom_margin = Inches(0.7)
    sec.left_margin = sec.right_margin = Inches(0.8)
    for name in ["Normal", "Title", "Subtitle", "Heading 1", "Heading 2", "Caption"]:
        style = doc.styles[name]
        style.font.name = "Arial"
        style.font.color.rgb = RGBColor(0, 0, 0)
    doc.styles["Normal"].font.size = Pt(11)
    doc.styles["Normal"].paragraph_format.line_spacing = 1.12
    doc.styles["Normal"].paragraph_format.space_after = Pt(6)
    doc.styles["Title"].font.size = Pt(22)
    doc.styles["Heading 1"].font.size = Pt(15)
    doc.styles["Heading 2"].font.size = Pt(12)
    doc.styles["Caption"].font.size = Pt(9)
    header = sec.header.paragraphs[0]
    header.text = "Computer Vision 41   |   TV2 An   |   Development   |   04/11/2026"
    header.runs[0].font.size = Pt(9)
    footer = sec.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    footer.add_run("TV2   ·   ").font.size = Pt(9)
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    footer._p.append(field)

    doc.add_heading("Baseline phát hiện vết nứt mặt đường", 0)
    paragraph(doc, "Phần viết của An để ghép báo cáo nhóm", True)
    paragraph(doc, "Ba baseline A/B/C đã được huấn luyện và kiểm tra trên Development. A có mAP@0.5 cao nhất trong ba cấu hình đã chạy; B chưa cải thiện với CLAHE ở cấu hình này. Kết quả hiện tại chưa chứng minh giải quyết tốt vết nứt tương phản thấp và chưa thay E1 chính thức.")
    doc.add_heading("Phạm vi và dữ liệu", 1)
    paragraph(doc, "Tác vụ là phát hiện khung bao ba lớp D00, D10, D20 trên ảnh mặt đường nhựa ban ngày, xử lý toàn ảnh. Đầu ra gồm box XYXY trên ảnh gốc, class và confidence. Không dùng nhãn XML để crop đầu vào hoặc tạo dự đoán.")
    paragraph(doc, "Giữ nguyên 90 ảnh, XML và split 63 Development/27 Evaluation của Đạt. Trong 63 ảnh Development, seed 42 tạo bản dẫn xuất 45 train/18 validation, mỗi tầng 15/6. Validation có 16 GT gồm D00=6, D10=5, D20=5; 10 ảnh dương và 8 ảnh âm. Không mở hoặc chạy Evaluation trong lượt này.")
    doc.add_heading("Các baseline và huấn luyện", 1)
    table(doc, ["Tuyến", "Mô hình và đầu vào", "Ngân sách", "Epoch chọn"], [
        ["A", "YOLOv8-n ảnh gốc", "20 epoch", "12"],
        ["B", "YOLOv8-n với CLAHE", "20 epoch", "5"],
        ["C", "Faster R-CNN ResNet50-FPN ảnh gốc", "8 epoch", "3"],
    ], [0.7, 3.3, 1.3, 1.4])
    paragraph(doc, "Cả ba khởi tạo bằng COCO chính thức rồi fine-tune trên 45 ảnh. A/B cùng seed, khởi tạo, AdamW lr0=0,001, batch 4, ảnh 640 và freeze 10; augmentation màu/hình học đã tắt. B áp CLAHE một lần trên kênh L của LAB, clip limit 2, grid 8×8 ở cả train và inference. C đóng băng backbone, train RPN/ROI heads bằng SGD lr=0,005, batch 2, min_size 640/max_size 1024. Chạy CPU bốn threads.")
    paragraph(doc, "Chọn checkpoint theo AP50 của cùng evaluator trên 18 ảnh validation, hòa lấy epoch sớm nhất. Do C khác optimizer và số epoch, so sánh hiện tại không tách riêng tác động kiến trúc hoặc bảo đảm ngân sách hội tụ tương đương.")

    doc.add_page_break()
    doc.add_heading("Protocol và kết quả Development", 1)
    paragraph(doc, "Một backend COCO bbox pycocotools cho mọi tuyến. Metric chính mAP@0.5; phụ mAP@0.5:0.95 và P/R/F1. AP dùng các score đã xuất với floor 0,001, NMS IoU 0,5 và tối đa 100 dự đoán/ảnh. P/R/F1 ghép đúng lớp, một-một, theo score giảm dần với IoU≥0,5. Ảnh âm được giữ; lớp không có GT trong tầng trả N/A.")
    paragraph(doc, "Ngưỡng P/R/F1 được chọn bằng micro-F1 trên 18 ảnh validation trong lưới 12 ngưỡng; hòa lấy ngưỡng cao hơn. Một ngưỡng cho toàn bộ tầng của mỗi model: A=0,15, B=0,05, C=0,10. Validation đã dùng chọn cả checkpoint và ngưỡng nên các điểm dưới đây là kết quả tuning, không phải kiểm thử độc lập.")
    table(doc, ["Tuyến", "AP50", "AP50–95", "P", "R", "F1", "TP/FP/FN"], [
        [r["model"], *[f'{float(r[k]):.4f}' for k in ["map50", "map50_95", "precision", "recall", "f1"]], f'{r["tp"]}/{r["fp"]}/{r["fn"]}'] for r in models
    ], [0.7, 0.85, 1.05, 0.8, 0.8, 0.8, 1.7])
    paragraph(doc, "Các chỉ số ở thang [0,1]. FP trên ảnh âm lần lượt A=0, B=27, C=8. Tại confidence 0,25 ban đầu, F1 lần lượt 0,210526; 0,066667; 0. Thay cutoff chỉ đổi P/R/F1, không đổi weights, predictions hoặc AP.")
    table(doc, ["Tầng", "Ảnh", "GT D00/D10/D20", "AP50 A", "AP50 B", "AP50 C"], [
        ["Thấp", "6", "0/3/0", "0,112211", "0,016832", "0"],
        ["Trung bình", "6", "5/2/2", "0,461877", "0,205431", "0,234323"],
        ["Cao", "6", "1/0/3", "0,084541", "0,058797", "0,332927"],
    ], [1.1, 0.5, 1.65, 0.95, 0.95, 1.55])
    paragraph(doc, "Tầng thấp chỉ có hai ảnh dương, ba GT đều D10; cả A/B/C có TP=0 tại ngưỡng đã chọn. AP của A/B vẫn >0 vì tính từ các dự đoán score thấp. Tầng cao không có D10. Phân bố loại nứt, ảnh âm, quy mô vết nứt và nền khác nhau khiến chênh lệch điểm theo tầng chưa chứng minh quan hệ nhân quả với tương phản.")
    paragraph(doc, "A cao nhất theo AP50; C cao hơn A theo AP50–95. B thấp hơn A trong lượt này, không suy ra CLAHE luôn có hại hoặc P sẽ cải thiện. Toàn Development chứa 45 ảnh train nên chỉ được dùng chẩn đoán, không trình bày điểm trên 63 ảnh như kết quả tổng quát hóa.")

    doc.add_page_break()
    doc.add_heading("Ba ca lỗi trên validation nội bộ", 1)
    paragraph(doc, "Các ảnh dưới thuộc B03 Development, không thay ít nhất ba ca lỗi Evaluation mà E1 yêu cầu. Viền xanh lá là GT; đỏ là dự đoán A qua confidence 0,15. Bố cục giữ toàn ảnh để không che yếu tố nền.")
    for image_id, tier, label, counts, analysis in CASES:
        doc.add_heading(f"{image_id} {tier.lower()}", 2)
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(WORKSPACE / f"results/detector_development/A_calibrated01/overlays/{image_id}.png"), width=Inches(1.65))
        paragraph(doc, f"GT {label}; TP/FP/FN = {counts}. {analysis}")

    doc.add_page_break()
    doc.add_heading("Bàn giao và giới hạn", 1)
    paragraph(doc, "TV2 đã có code baseline A/B/C, ba checkpoint được chọn, bảng theo tầng/lớp, overlays và phân tích Development. P=YOLOv8-s+CLAHE+Coordinate Attention thuộc Khôi và chưa được bàn giao. Chưa có kết quả P, tích hợp P thật hoặc E1 chính thức; không gắn trạng thái hoàn thành toàn bộ TV2 cho bộ tài liệu này.")
    paragraph(doc, "Trước E1 cần nhóm xác nhận protocol, quy ước tọa độ XML và hồ sơ chia tầng; nhận code/weights/config/class mapping P; khóa snapshot code, config, weights và môi trường; sau đó An cho phép mở Evaluation rõ ràng. E1 phải dùng cấu hình đã khóa, giữ đủ ảnh âm, báo cáo từng tầng/tổng/lớp và phân tích ít nhất ba ca lỗi Evaluation thật. Không chọn lại cutoff trên Evaluation.")
    paragraph(doc, "Kết quả hiện mới có một seed và validation nhỏ. Backbone đóng băng cùng ngân sách ngắn hạn chế mức fine-tune. Môi trường hiện kế thừa system-site-packages, chưa kiểm tra cài sạch trên máy khác; seed cố định không bảo đảm bitwise giống trên mọi phần cứng. Các tiêu chí tương phản do Đạt bàn giao chưa được nghiên cứu này xác nhận là chỉ số đo tương phản cục bộ riêng của nét nứt.")
    doc.add_heading("Tái lập từ artifact", 1)
    paragraph(doc, "Từ repo root, vào TV2 để chạy test bằng ..\\.venv\\Scripts\\python.exe -m unittest discover -s tests -v, rồi trở về repo root. Lệnh tổng hợp: .venv\\Scripts\\python.exe TV2\\build_detector_report.py --output results\\detector_summary\\report_recheck_moi. Output phải mới. Bộ tổng hợp đọc kết quả đã lưu, không huấn luyện hoặc chạy inference; metric kiểm chứng nằm ở results/detector_development/{A,B,C}_calibrated01/inner_validation/metrics.json.")
    paragraph(doc, "Nguồn các số: results/detector_summary/final01/model_summary.csv, validation_comparison.csv, validation_by_class.csv và case_diagnostics.csv. Metadata/checkpoint ở results/detector_training/{A,B,C}_run01; cutoff ở TV2/configs/detector_A.json, detector_B.json, detector_C.json. Cách chạy từng model trong TV2/docs/detector_handoff.md.")
    doc.add_heading("Tài liệu tham khảo", 1)
    for i, (title, url) in enumerate(REFERENCES, 1):
        p = paragraph(doc, f"[{i}] {title}. {url}")
        p.paragraph_format.space_after = Pt(4)
        for run in p.runs:
            run.font.size = Pt(9)
    for element in [doc.styles.element, doc.element]:
        for border in element.xpath('.//w:pBdr'):
            border.getparent().remove(border)
    doc.save(output)
    assert len(Document(output).tables) == 3
    assert len(Document(output).inline_shapes) == 3
    inputs = [SUMMARY / n for n in ["model_summary.csv", "validation_comparison.csv", "case_diagnostics.csv"]]
    provenance = {str(p.relative_to(WORKSPACE)): hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    (OUT / "document_sources.json").write_text(json.dumps({"scope": "Development only, not official E1", "inputs": provenance, "source_script": str(Path(__file__).relative_to(WORKSPACE)), "docx_sha256": hashlib.sha256(output.read_bytes()).hexdigest(), "docx_render_status": "pending"}, indent=2), encoding="utf-8")
    print(output)


if __name__ == "__main__":
    build()
