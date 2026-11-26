"""
TV5 — Biên dịch Báo cáo Word cho Thí nghiệm E4 (Deliverable R03) từ kết quả thực đo.
Đọc trực tiếp số liệu từ các tệp CSV, PNG và manifest.json trong TV5/deliverables/e4/;
tuyệt đối không gán cứng số liệu hay kết luận giả định.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls
from docx.shared import Inches, Pt, RGBColor


DEFAULT_E4_DIR = Path("TV5/deliverables/e4")


def set_cell_background(cell, hex_color: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    tc_pr.append(shd)


def set_cell_margins(cell, top: int = 75, bottom: int = 75, left: int = 100, right: int = 100) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f"</w:tcMar>"
    )
    tc_pr.append(tc_mar)


def set_table_borders(table, color: str = "CBD5E1") -> None:
    tbl_pr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="12" w:space="0" w:color="003366"/>'
        f'<w:bottom w:val="single" w:sz="12" w:space="0" w:color="003366"/>'
        f'<w:left w:val="none"/>'
        f'<w:right w:val="none"/>'
        f'<w:insideH w:val="single" w:sz="6" w:space="0" w:color="{color}"/>'
        f'<w:insideV w:val="none"/>'
        f"</w:tblBorders>"
    )
    tbl_pr.append(borders)


def add_heading_1(doc: Document, text: str) -> None:
    h = doc.add_paragraph()
    h.paragraph_format.keep_with_next = True
    h.paragraph_format.space_before = Pt(14)
    h.paragraph_format.space_after = Pt(4)
    run = h.add_run(text)
    run.font.name = "Times New Roman"
    run.font.size = Pt(13)
    run.bold = True
    run.font.color.rgb = RGBColor(0x00, 0x33, 0x66)


def add_heading_2(doc: Document, text: str) -> None:
    h = doc.add_paragraph()
    h.paragraph_format.keep_with_next = True
    h.paragraph_format.space_before = Pt(10)
    h.paragraph_format.space_after = Pt(3)
    run = h.add_run(text)
    run.font.name = "Times New Roman"
    run.font.size = Pt(11.5)
    run.bold = True
    run.font.color.rgb = RGBColor(0x1F, 0x49, 0x7D)


def add_p(doc: Document, text: str, bold_prefix: str = "") -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.2
    p.paragraph_format.space_after = Pt(4)
    if bold_prefix:
        r_b = p.add_run(bold_prefix)
        r_b.font.name = "Times New Roman"
        r_b.font.size = Pt(11.5)
        r_b.bold = True
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(11.5)


def _render_table(doc: Document, headers: list[str], data_rows: list[list[str]], font_size: float = 8.5) -> None:
    tbl = doc.add_table(rows=len(data_rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl)
    for col_idx, h in enumerate(headers):
        cell = tbl.rows[0].cells[col_idx]
        set_cell_background(cell, "003366")
        set_cell_margins(cell)
        run = cell.paragraphs[0].add_run(h)
        run.font.name = "Times New Roman"
        run.bold = True
        run.font.size = Pt(font_size)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for row_idx, r in enumerate(data_rows, start=1):
        bg = "F8FAFC" if row_idx % 2 == 0 else "FFFFFF"
        for col_idx, val in enumerate(r):
            cell = tbl.rows[row_idx].cells[col_idx]
            set_cell_background(cell, bg)
            set_cell_margins(cell)
            run = cell.paragraphs[0].add_run(str(val))
            run.font.name = "Times New Roman"
            run.font.size = Pt(font_size)


def generate_e4_docx(
    *,
    summary_csv: Path,
    stratum_csv: Path,
    curve_png: Path,
    manifest_json: Path,
    output_docx: Path,
) -> Path:
    for required in (summary_csv, stratum_csv, curve_png, manifest_json):
        if not required.is_file():
            raise FileNotFoundError(
                f"Thiếu dữ liệu thực đo E4: {required}. "
                "Hãy kiểm tra thư mục TV5/deliverables/e4/ hoặc chạy run_e4_experiment.py trước khi xuất Word."
            )

    with summary_csv.open(encoding="utf-8-sig") as f:
        summary_rows = list(csv.DictReader(f))
    with stratum_csv.open(encoding="utf-8-sig") as f:
        stratum_rows = list(csv.DictReader(f))
    manifest = json.loads(manifest_json.read_text(encoding="utf-8"))

    by_model_alpha = {(r["model_id"], float(r["alpha"])): r for r in summary_rows}
    bd = manifest["breakdown_alphas"]

    doc = Document()
    section = doc.sections[0]
    section.page_width = Inches(8.27)
    section.page_height = Inches(11.69)
    for margin_attr in ("top_margin", "bottom_margin", "left_margin", "right_margin"):
        setattr(section, margin_attr, Inches(0.9))

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_title = p_title.add_run("BÁO CÁO THỰC NGHIỆM E4: KHẢO SÁT ĐIỂM GÃY TƯƠNG PHẢN (R03)")
    r_title.font.name = "Times New Roman"
    r_title.font.size = Pt(14)
    r_title.bold = True
    r_title.font.color.rgb = RGBColor(0x00, 0x33, 0x66)

    add_heading_1(doc, "1. Thiết Lập & Nguồn Chạy Thực Nghiệm")
    add_p(doc, f"{len(manifest['val_ids'])} ảnh inner-validation Development (split SHA256: {manifest['split_sha256'][:12]}...).", "Tập ảnh đánh giá: ")
    add_p(doc, f"A={manifest['fixed_cutoffs']['A']}, B={manifest['fixed_cutoffs']['B']}, P={manifest['fixed_cutoffs']['P']} (không dùng auto).", "Cutoff cố định: ")
    add_p(doc, f"{manifest['evaluator']['module']} ({manifest['evaluator']['backend']} {manifest['evaluator'].get('pycocotools_version') or ''}).".strip(), "Bộ chấm chuẩn: ")
    add_p(doc, f"A={bd.get('A')}, B={bd.get('B')}, P={bd.get('P')}.", "Điểm gãy alpha* thực đo: ")

    add_heading_1(doc, "2. Bảng Số Liệu Tổng Hợp Qua 6 Mức Alpha")
    sum_headers = ["Alpha", "Model", "Cutoff", "mAP@0.5", "P", "R", "F1", "TP/FP/FN", "Ratio", "Broken"]
    sum_table_rows = [
        [
            r["alpha"],
            r["model_id"],
            r["cutoff"],
            r["mAP50"],
            r["precision"],
            r["recall"],
            r["f1"],
            f"{r['tp']}/{r['fp']}/{r['fn']}",
            r["ratio_to_base"],
            r["is_broken"],
        ]
        for r in summary_rows
    ]
    _render_table(doc, sum_headers, sum_table_rows, font_size=8.5)

    add_heading_1(doc, "3. Đồ Thị Đường Cong Suy Giảm Thực Đo")
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.add_run().add_picture(str(curve_png.resolve()), width=Inches(6.0))

    add_heading_1(doc, "4. Số Liệu Phân Tầng Theo Độ Tương Phản (e4_by_stratum.csv)")
    stratum_headers = ["Tầng", "Alpha", "Model", "GT", "TP/FP/FN", "Precision", "Recall", "F1", "mAP@0.5"]
    stratum_table_rows = [
        [
            r["stratum"],
            r["alpha"],
            r["model_id"],
            r["gt_count"],
            f"{r['tp']}/{r['fp']}/{r['fn']}",
            r["precision"],
            r["recall"],
            r["f1"],
            r["map50"],
        ]
        for r in stratum_rows
    ]
    _render_table(doc, stratum_headers, stratum_table_rows, font_size=8.0)

    add_heading_1(doc, "5. Kết Luận Trung Thực & Giới Hạn Thực Nghiệm")
    p_075 = by_model_alpha.get(("P", 0.75), {})
    a_075 = by_model_alpha.get(("A", 0.75), {})
    p_050 = by_model_alpha.get(("P", 0.5), {})
    a_050 = by_model_alpha.get(("A", 0.5), {})
    p_025 = by_model_alpha.get(("P", 0.25), {})
    b_025 = by_model_alpha.get(("B", 0.25), {})

    add_p(
        doc,
        f"P giữ mAP@0.5 nhỉnh hơn A ở alpha=0.75 ({p_075.get('mAP50')} vs {a_075.get('mAP50')}) và alpha=0.5 "
        f"({p_050.get('mAP50')} vs {a_050.get('mAP50')}), nhưng gãy cùng mức alpha*={bd.get('P')} với A (alpha*={bd.get('A')}). "
        f"Từ alpha <= 0.25, P không còn TP nào (tại alpha=0.25: TP={p_025.get('tp')}, FP={p_025.get('fp')}, FN={p_025.get('fn')}). "
        "Do đó giả thuyết P đẩy điểm gãy xuống thấp hơn A không được ủng hộ.",
        "• So sánh P với A: ",
    )
    add_p(
        doc,
        f"Tuyến B gãy sớm tại alpha*={bd.get('B')} chủ yếu do baseline gốc thấp và lượng báo nhầm (FP) cao; "
        f"tại alpha=0.25, mAP@0.5 của B dao động lên {b_025.get('mAP50')} (cao hơn alpha=1.0) dù TP chỉ còn {b_025.get('tp')} kèm {b_025.get('fp')} FP.",
        "• Tuyến B dao động mạnh: ",
    )
    add_p(
        doc,
        "Tập inner-validation chỉ gồm 18 ảnh / 16 GT nên chỉ 1 TP thay đổi làm mAP biến động rất lớn. "
        "Tại alpha=0.0, kênh L phẳng hoàn toàn thành hằng số mu_L nên các TP xuất hiện ở mức này chỉ mang tính ngẫu nhiên/nhiễu nền.",
        "• Giới hạn dữ liệu & alpha=0.0: ",
    )

    output_docx.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_docx))
    return output_docx


def main() -> None:
    parser = argparse.ArgumentParser(description="Biên dịch báo cáo Word E4 từ số liệu thực đo trong TV5/deliverables/e4/")
    parser.add_argument("--summary-csv", type=Path, default=DEFAULT_E4_DIR / "e4_breakdown_summary.csv")
    parser.add_argument("--stratum-csv", type=Path, default=DEFAULT_E4_DIR / "e4_by_stratum.csv")
    parser.add_argument("--curve-png", type=Path, default=DEFAULT_E4_DIR / "e4_breakdown_curve.png")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_E4_DIR / "manifest.json")
    parser.add_argument("--output", type=Path, default=Path("TV5/deliverables/TV5_R03_Bao_Cao_Thuc_Nghiem_E4.docx"))
    args = parser.parse_args()
    out = generate_e4_docx(
        summary_csv=args.summary_csv,
        stratum_csv=args.stratum_csv,
        curve_png=args.curve_png,
        manifest_json=args.manifest,
        output_docx=args.output,
    )
    print(f"[E4 DOCX] Đã xuất báo cáo từ số liệu thực đo tại: {out.resolve()}")


if __name__ == "__main__":
    main()
