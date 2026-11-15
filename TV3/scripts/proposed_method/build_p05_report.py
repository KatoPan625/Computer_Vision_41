"""Xuất phần báo cáo P05 từ Markdown; không import hay chạy pipeline P.

Requires python-docx. Use the managed artifact Python recorded in P05 README.
Equations are native OMML, images are embedded existing publication figures.
"""

import argparse
from copy import deepcopy
from pathlib import Path
import re

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor


REPO = Path(__file__).resolve().parents[3]
SOURCE = REPO / 'TV3/reports/proposed_method/method_section.md'
OUTPUT = REPO / 'TV3/deliverables/p05/TV3_P05_method.docx'


def math_text(text):
    run = OxmlElement('m:r')
    txt = OxmlElement('m:t')
    txt.set(qn('xml:space'), 'preserve')
    txt.text = text
    run.append(txt)
    return run


def expression(parts):
    node = OxmlElement('m:e')
    for part in parts if isinstance(parts, list) else [parts]:
        node.append(math_text(part) if isinstance(part, str) else deepcopy(part))
    return node


def scripted(text, sub=None, sup=None):
    kind = 'm:sSubSup' if sub is not None and sup is not None else ('m:sSub' if sub is not None else 'm:sSup')
    node = OxmlElement(kind)
    node.append(expression(text))
    for tag, value in [('m:sub', sub), ('m:sup', sup)]:
        if value is not None:
            child = OxmlElement(tag)
            for part in value if isinstance(value, list) else [value]:
                child.append(math_text(part) if isinstance(part, str) else deepcopy(part))
            node.append(child)
    return node


def fraction(top, bottom):
    node = OxmlElement('m:f')
    for tag, content in [('m:num', top), ('m:den', bottom)]:
        child = OxmlElement(tag)
        for part in content if isinstance(content, list) else [content]:
            child.append(math_text(part) if isinstance(part, str) else deepcopy(part))
        node.append(child)
    return node


def equation(doc, parts):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.keep_together = True
    para = OxmlElement('m:oMathPara')
    math = OxmlElement('m:oMath')
    for part in parts:
        math.append(math_text(part) if isinstance(part, str) else deepcopy(part))
    para.append(math)
    p._p.append(para)


def equations(doc, index):
    nt, nbar, ntilde = scripted('n', 't'), scripted('n̄', 't'), scripted('ñ', 't')
    tau, nn = scripted('τ', 't'), scripted('N', 't')
    if index == 0:
        equation(doc, [tau, '=max(1,⌊', fraction(['λ', nn], '256'), '⌋),   ', nbar, '(k)=min(', nt, '(k),', tau, ')'])
        equation(doc, [scripted('E', 't'), '=', scripted('∑', 'k=0', '255'), '[', nt, '(k)−', nbar, '(k)]'])
    elif index == 1:
        equation(doc, [scripted('T', 't'), '(k)=uint8[clip(rint(', fraction('255', nn), scripted('∑', 'j=0', 'k'), ntilde, '(j)),0,255)]'])
        equation(doc, ['L′(p)=rint[', scripted('∑', 't∈𝒩(p)'), scripted('w', 't'), '(p)', scripted('T', 't'), '(L(p))]'])
    elif index == 2:
        equation(doc, [scripted('z', 'c', 'h'), '(i)=', fraction('1', scripted('W', 'f')), scripted('∑', 'j=0', [scripted('W', 'f'), '−1']), scripted('X', 'c'), '(i,j)'])
        equation(doc, [scripted('z', 'c', 'w'), '(j)=', fraction('1', scripted('H', 'f')), scripted('∑', 'i=0', [scripted('H', 'f'), '−1']), scripted('X', 'c'), '(i,j)'])
    elif index == 3:
        equation(doc, [scripted('Y', 'c'), '(i,j)=', scripted('X', 'c'), '(i,j)', scripted('a', 'c', 'h'), '(i)', scripted('a', 'c', 'w'), '(j),   m=max(8,⌊C/r⌋)'])
    else:
        raise ValueError('Unexpected equation block in source')


def hyperlink(paragraph, label, target):
    if not target.startswith('https://'):
        # Relative paths remain visibly meaningful in Word without depending on
        # the recipient's location or the author's machine-specific checkout.
        paragraph.add_run(label)
        return
    rel = paragraph.part.relate_to(target, 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink', is_external=True)
    link = OxmlElement('w:hyperlink')
    link.set(qn('r:id'), rel)
    run = OxmlElement('w:r')
    props = OxmlElement('w:rPr')
    color = OxmlElement('w:color')
    color.set(qn('w:val'), '20577C')
    props.append(color)
    run.append(props)
    text = OxmlElement('w:t')
    text.text = label
    run.append(text)
    link.append(run)
    paragraph._p.append(link)


def inline(paragraph, text):
    pattern = r'(`[^`]+`|\[[^\]]+\]\([^)]+\)|\*\*[^*]+\*\*)'
    for token in re.split(pattern, text):
        if not token:
            continue
        if token.startswith('`'):
            run = paragraph.add_run(token[1:-1])
            run.font.name = 'Noto Sans Mono'
            run.font.size = Pt(9)
        elif re.fullmatch(r'\[[^\]]+\]\([^)]+\)', token):
            label, target = re.match(r'\[([^\]]+)\]\(([^)]+)\)', token).groups()
            hyperlink(paragraph, label, target)
        elif token.startswith('**'):
            paragraph.add_run(token[2:-2]).bold = True
        else:
            paragraph.add_run(token)


def table(doc, lines):
    rows = [[s.strip() for s in ln.strip('|').split('|')] for ln in lines]
    rows = [rows[0], *rows[2:]]
    out = doc.add_table(rows=0, cols=len(rows[0]))
    out.autofit = False
    widths = {3: [3.0, 6.0, 8.0], 4: [3.6, 4.2, 4.2, 5.0], 6: [3.0, 2.8, 2.6, 2.6, 2.6, 3.4]}[len(rows[0])]
    for col, width in zip(out.columns, widths):
        col.width = Cm(width)
    for row_index, values in enumerate(rows):
        row = out.add_row()
        for col_index, (cell, value) in enumerate(zip(row.cells, values)):
            cell.width = Cm(widths[col_index])
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            tcpr = cell._tc.get_or_add_tcPr()
            margins = OxmlElement('w:tcMar')
            for side in ['top', 'left', 'bottom', 'right']:
                edge = OxmlElement(f'w:{side}')
                edge.set(qn('w:w'), '90')
                edge.set(qn('w:type'), 'dxa')
                margins.append(edge)
            tcpr.append(margins)
            borders = OxmlElement('w:tcBorders')
            for side in ['top', 'left', 'bottom', 'right']:
                edge = OxmlElement(f'w:{side}')
                for key, val in [('val', 'single'), ('sz', '4'), ('color', 'D9D9D9')]:
                    edge.set(qn(f'w:{key}'), val)
                borders.append(edge)
            tcpr.append(borders)
            shade = OxmlElement('w:shd')
            shade.set(qn('w:fill'), 'E7EDF2' if row_index == 0 else ('F5F8FA' if row_index % 2 == 0 else 'FFFFFF'))
            tcpr.append(shade)
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.05
            if len(rows[0]) >= 4 and col_index > 0:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            inline(p, value)
            for run in p.runs:
                run.font.size = Pt(9.5)
                run.bold = row_index == 0
        no_split = OxmlElement('w:cantSplit')
        row._tr.get_or_add_trPr().append(no_split)
        if row_index == 0:
            row._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def build(source, output):
    doc = Document()
    section = doc.sections[0]
    section.page_height, section.page_width = Cm(29.7), Cm(21)
    section.top_margin, section.bottom_margin = Cm(1.9), Cm(1.9)
    section.left_margin, section.right_margin = Cm(2), Cm(2)
    section.footer_distance = Cm(.7)
    for name in ['Normal', 'Title', 'Heading 1', 'Heading 2', 'Caption']:
        s = doc.styles[name]
        s.font.name = 'Noto Serif' if name == 'Normal' else 'Noto Sans'
        s.font.color.rgb = RGBColor(0, 0, 0)
        s.paragraph_format.widow_control = True
        for border in list(s.element.findall('.//' + qn('w:pBdr'))):
            border.getparent().remove(border)
    normal = doc.styles['Normal']
    normal.font.size = Pt(10.5)
    normal.paragraph_format.line_spacing = 1.12
    normal.paragraph_format.space_after = Pt(6)
    doc.styles['Title'].font.size = Pt(23)
    doc.styles['Title'].paragraph_format.space_after = Pt(9)
    doc.styles['Heading 1'].font.size = Pt(13)
    doc.styles['Heading 1'].font.bold = True
    doc.styles['Heading 1'].paragraph_format.space_before = Pt(12)
    doc.styles['Heading 1'].paragraph_format.space_after = Pt(6)
    doc.styles['Caption'].font.size = Pt(9)
    doc.styles['Caption'].font.italic = True
    doc.styles['Caption'].font.bold = False
    doc.styles['Caption'].paragraph_format.space_after = Pt(8)
    settings = doc.settings.element
    mathpr = OxmlElement('m:mathPr')
    font = OxmlElement('m:mathFont')
    font.set(qn('m:val'), 'STIX Two Math')
    mathpr.append(font)
    settings.append(mathpr)
    doc.core_properties.title = 'Phương pháp phát hiện vết nứt tương phản thấp'
    doc.core_properties.author = 'Khôi - TV3'
    doc.core_properties.subject = 'P05 CLAHE NumPy và Coordinate Attention tại P3 của YOLOv8-s'
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    footer.add_run('Trang ').font.size = Pt(8)
    field = OxmlElement('w:fldSimple')
    field.set(qn('w:instr'), 'PAGE')
    footer._p.append(field)

    lines = source.read_text().splitlines()
    i, eq_index = 0, 0
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            i += 1
            continue
        if line == r'\[':
            while i < len(lines) and lines[i].strip() != r'\]':
                i += 1
            equations(doc, eq_index)
            eq_index += 1
        elif line.startswith('# '):
            doc.add_paragraph(line[2:], 'Title')
        elif line.startswith('## '):
            doc.add_paragraph(line[3:], 'Heading 1')
        elif line.startswith('|'):
            entries = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                entries.append(lines[i].strip())
                i += 1
            table(doc, entries)
            continue
        elif line.startswith('!['):
            entries = []
            while i < len(lines) and lines[i].strip().startswith('!['):
                entries.append(re.match(r'!\[([^]]*)\]\(([^)]+)\)', lines[i].strip()).groups())
                i += 1
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.keep_with_next = True
            p.paragraph_format.keep_together = True
            for k, (alt, target) in enumerate(entries):
                if k:
                    p.add_run('   ')
                path = (source.parent / target).resolve(strict=True)
                picture = p.add_run().add_picture(str(path), width=Inches(2.6 if len(entries) == 2 else 6.65))
                picture._inline.docPr.set('descr', alt)
            if len(entries) == 2:
                labels = doc.add_paragraph('\t' + '\t'.join(e[0] for e in entries))
                labels.alignment = WD_ALIGN_PARAGRAPH.LEFT
                labels.paragraph_format.tab_stops.add_tab_stop(Inches(1.98), WD_TAB_ALIGNMENT.CENTER)
                labels.paragraph_format.tab_stops.add_tab_stop(Inches(4.72), WD_TAB_ALIGNMENT.CENTER)
                labels.paragraph_format.keep_with_next = True
                for r in labels.runs:
                    r.font.size = Pt(9)
            continue
        elif line.startswith('*Hình'):
            p = doc.add_paragraph(style='Caption')
            inline(p, line.strip('*'))
        else:
            p = doc.add_paragraph()
            inline(p, line)
        i += 1
    if eq_index != 4:
        raise ValueError(f'Expected 4 math source blocks, got {eq_index}')
    output.parent.mkdir(parents=True, exist_ok=True)
    doc.save(output)
    print(f'Wrote {output.relative_to(REPO)}; {len(doc.paragraphs)} paragraphs, {len(doc.tables)} tables, native OMML equations')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=SOURCE)
    parser.add_argument('--output', type=Path, default=OUTPUT)
    parser.add_argument('--overwrite', action='store_true')
    args = parser.parse_args()
    if args.output.exists() and not args.overwrite:
        parser.error('Output exists; choose a new output or pass --overwrite for P05 regeneration')
    build(args.source.resolve(strict=True), args.output.resolve())
