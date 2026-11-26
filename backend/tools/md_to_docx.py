"""Markdown → 正式 Word(.docx) 转换（支持标题层级、表格、列表、加粗、封面、页脚页码）。
用法：python tools/md_to_docx.py
"""
import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor, Cm

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"

NAVY = RGBColor(0x13, 0x29, 0x4B)
BLUE = RGBColor(0x1D, 0x4E, 0xD8)
GRAY = RGBColor(0x5B, 0x6B, 0x82)
CN = "宋体"
CN_H = "黑体"


def set_font(run, name=CN, size=12, bold=False, color=None, italic=False):
    run.font.name = name
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    if color is not None:
        run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts"); rpr.append(rf)
    rf.set(qn("w:eastAsia"), name)
    rf.set(qn("w:ascii"), name if name == CN else "Times New Roman")
    rf.set(qn("w:hAnsi"), name if name == CN else "Times New Roman")


def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def add_runs(p, text, size=12, color=None):
    """支持 **加粗**、`代码` 与 [文本](链接) 行内标记。"""
    text = re.sub(r"\[(.+?)\]\((.+?)\)", r"\1（\2）", text)
    text = text.replace("`", "")
    for i, seg in enumerate(re.split(r"\*\*", text)):
        if seg == "":
            continue
        r = p.add_run(seg)
        set_font(r, CN, size, bold=(i % 2 == 1), color=color)


def body_para(doc, text, size=12, indent=True, color=None, space=6):
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    p.paragraph_format.space_after = Pt(space)
    if indent:
        p.paragraph_format.first_line_indent = Pt(size * 2)
    add_runs(p, text, size, color)
    return p


def heading(doc, text, level):
    sizes = {1: 17, 2: 14.5, 3: 13}
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14 if level <= 2 else 10)
    p.paragraph_format.space_after = Pt(8 if level <= 2 else 6)
    r = p.add_run(text)
    set_font(r, CN_H, sizes.get(level, 13), bold=True, color=NAVY if level <= 2 else BLUE)
    return p


def add_table(doc, header, rows):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, h in enumerate(header):
        c = t.rows[0].cells[j]
        c.text = ""
        p = c.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_runs(p, h, 10.5, RGBColor(0xFF, 0xFF, 0xFF))
        for r in p.runs:
            set_font(r, CN_H, 10.5, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF))
        shade(c, "13294B")
    for i, row in enumerate(rows):
        cells = t.add_row().cells
        for j, v in enumerate(row):
            cells[j].text = ""
            p = cells[j].paragraphs[0]
            p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
            add_runs(p, str(v), 10.5, RGBColor(0x1E, 0x29, 0x3B) if j == 0 else GRAY)
            if j == 0:
                for r in p.runs:
                    r.font.bold = True
            if i % 2 == 1:
                shade(cells[j], "F4F7FB")
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def parse(md_text):
    lines = md_text.split("\n")
    title = ""
    subtitle = ""
    meta = []
    n = len(lines)
    i = 0
    while i < n and not lines[i].startswith("# "):
        i += 1
    if i < n:
        title = lines[i][2:].strip(); i += 1
    while i < n and lines[i].strip() == "":
        i += 1
    if i < n and lines[i].startswith("# "):
        subtitle = lines[i][2:].strip(); i += 1
    while i < n and lines[i].strip() == "":
        i += 1
    while i < n and lines[i].strip().startswith("**") and ("：" in lines[i] or ":" in lines[i]):
        ln = lines[i].strip()
        parts = re.split(r"\*\*(.+?)\*\*", ln)
        for k in range(1, len(parts), 2):
            label = parts[k].strip()
            rest = parts[k + 1] if k + 1 < len(parts) else ""
            val = re.sub(r"^[：:\s]+", "", rest).strip()
            if label:
                meta.append((label, val))
        i += 1
        while i < n and lines[i].strip() == "":
            i += 1
    if i < n and lines[i].startswith("---"):
        i += 1
    return title, subtitle, meta, lines[i:]


def build(md_path, out_path, cover=True):
    title, subtitle, meta, body = parse(md_path.read_text(encoding="utf-8"))
    doc = Document()
    # 默认样式
    normal = doc.styles["Normal"]
    normal.font.name = CN; normal.font.size = Pt(12)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), CN)
    for s in doc.sections:
        s.top_margin = Cm(2.6); s.bottom_margin = Cm(2.4)
        s.left_margin = Cm(2.8); s.right_margin = Cm(2.8)

    if cover:
        for _ in range(4):
            doc.add_paragraph()
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_font(p.add_run(title), CN_H, 26, bold=True, color=NAVY)
        if subtitle:
            p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            set_font(p.add_run(subtitle), CN_H, 22, bold=True, color=BLUE)
        doc.add_paragraph()
        for label, value in meta:
            p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(6)
            set_font(p.add_run(f"{label}："), CN, 13, bold=True, color=NAVY)
            set_font(p.add_run(value), CN, 13, color=GRAY)
        doc.add_page_break()

    i = 0
    n = len(body)
    while i < n:
        ln = body[i].rstrip()
        s = ln.strip()
        if s == "" or s == "---":
            i += 1
            continue
        if s.startswith("#### "):
            heading(doc, s[5:].strip(), 3); i += 1; continue
        if s.startswith("### "):
            heading(doc, s[4:].strip(), 2); i += 1; continue
        if s.startswith("## "):
            heading(doc, s[3:].strip(), 1); i += 1; continue
        if s.startswith("|"):
            block = []
            while i < n and body[i].strip().startswith("|"):
                block.append(body[i].strip()); i += 1
            cells = [[c.strip() for c in r.strip("|").split("|")] for r in block]
            cells = [r for r in cells if not all(re.fullmatch(r":?-{2,}:?", x or "-") for x in r)]
            if len(cells) >= 2:
                add_table(doc, cells[0], cells[1:])
            continue
        if re.match(r"^[-*]\s+", s):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Pt(18)
            p.paragraph_format.space_after = Pt(4)
            add_runs(p, "• " + re.sub(r"^[-*]\s+", "", s), 12)
            i += 1; continue
        if re.match(r"^\d+\.\s+", s):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Pt(18)
            p.paragraph_format.space_after = Pt(4)
            add_runs(p, re.sub(r"^(\d+)\.\s+", r"\1. ", s), 12)
            i += 1; continue
        if s.startswith("> "):
            body_para(doc, s[2:].strip(), 11.5, indent=False, color=GRAY)
            i += 1; continue
        body_para(doc, s)
        i += 1

    # 页脚页码
    sec = doc.sections[0]
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_font(fp.add_run("智教学 · 大学生技能教学 AI 智能体平台　　第 "), CN, 9, color=GRAY)
    run = fp.add_run()
    for tag, text in (("begin", None), (None, "PAGE"), ("end", None)):
        el = OxmlElement("w:fldChar") if tag else OxmlElement("w:instrText")
        if tag:
            el.set(qn("w:fldCharType"), tag)
        else:
            el.set(qn("xml:space"), "preserve"); el.text = text
        run._r.append(el)
    set_font(fp.add_run(" 页"), CN, 9, color=GRAY)

    doc.save(str(out_path))
    print("生成：", out_path)


if __name__ == "__main__":
    build(DOCS / "项目概要介绍.md", DOCS / "项目概要介绍.docx")
    build(DOCS / "项目详细方案.md", DOCS / "项目详细方案.docx")
