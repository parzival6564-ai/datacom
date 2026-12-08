"""
Markdown (rapor/*.md) -> Word (.docx) donusturucu.
Kullanim (proje kokunden):   python rapor/build_docx.py
Gereksinim: pip install python-docx

Desteklenen ozel satirlar:
  @@pagebreak                 sayfa sonu
  @@code <dosya.py> <fonk>    kaynak koddan fonksiyonu ayni haliyle ekler
  ![aciklama](yol/resim.png)  resim + altyazi
"""
import ast
import re
import struct
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
INLINE = re.compile(r"(`[^`]+`|\*\*.+?\*\*|\*[^*\s][^*]*?\*)")


def set_font(run, name, size=None):
    run.font.name = name
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(a), name)
    if size:
        run.font.size = Pt(size)


def shade(element_pr, fill):
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    element_pr.append(shd)


def add_runs(par, text, size=None, bold=False):
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith("`") and part.endswith("`"):
            r = par.add_run(part[1:-1])
            set_font(r, "Consolas", (size or 11) - 1)
            r.font.color.rgb = RGBColor(0x9C, 0x1C, 0x1C)
        elif part.startswith("**") and part.endswith("**"):
            r = par.add_run(part[2:-2])
            r.bold = True
            if size:
                r.font.size = Pt(size)
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            r = par.add_run(part[1:-1])
            r.italic = True
            if size:
                r.font.size = Pt(size)
        else:
            r = par.add_run(part)
            r.bold = bold or None
            if size:
                r.font.size = Pt(size)


def code_line(doc, text):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = pf.space_after = Pt(0)
    pf.left_indent = Cm(0.3)
    shade(p._p.get_or_add_pPr(), "F2F2F2")
    r = p.add_run(text if text else " ")
    set_font(r, "Consolas", 8)
    return p


def add_code(doc, src):
    for ln in src.rstrip("\n").split("\n"):
        code_line(doc, ln.replace("\t", "    "))
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(2)


def function_source(filename, func):
    path = ROOT / filename
    text = path.read_text(encoding="utf-8")
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.FunctionDef) and node.name == func:
            return "\n".join(text.split("\n")[node.lineno - 1: node.end_lineno])
    raise SystemExit(f"{filename}: {func} bulunamadi")


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    return struct.unpack(">II", head[16:24])


def add_picture(doc, alt, rel):
    path = ROOT / rel
    if not path.exists():
        raise SystemExit(f"Resim yok: {rel}")
    w_px, h_px = png_size(path)
    width = min(6.0, w_px / 120)
    if width * h_px / w_px > 4.2:          # cok uzun resimler sayfayi bosa harcamasin
        width = 4.2 * w_px / h_px
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_before = Pt(6)
    p.add_run().add_picture(str(path), width=Inches(width))
    c = doc.add_paragraph()
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    c.paragraph_format.space_after = Pt(10)
    r = c.add_run(alt)
    r.italic = True
    r.font.size = Pt(9)


def add_table(doc, rows, center=False):
    ncols = len(rows[0])
    t = doc.add_table(rows=0, cols=ncols)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER if center else WD_TABLE_ALIGNMENT.LEFT
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        for ci in range(ncols):
            cell = cells[ci]
            par = cell.paragraphs[0]
            par.paragraph_format.space_after = Pt(1)
            add_runs(par, row[ci] if ci < len(row) else "", size=9, bold=(ri == 0))
            if ri == 0:
                shade(cell._tc.get_or_add_tcPr(), "D9E2F3")
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def add_page_number(doc):
    p = doc.sections[0].footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    for kind, txt in (("begin", None), (None, "PAGE"), ("end", None)):
        if kind:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), kind)
        else:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = txt
        run._r.append(el)
    run.font.size = Pt(9)


def build(md_path, out_path):
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.2)
    sec.top_margin = sec.bottom_margin = Cm(2.2)

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    normal.paragraph_format.space_after = Pt(6)
    for name, size in (("Heading 1", 16), ("Heading 2", 13), ("Heading 3", 11.5)):
        st = doc.styles[name]
        st.font.name = "Calibri"
        st.font.size = Pt(size)
        st.font.bold = True
        st.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)
        st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
        st.paragraph_format.space_before = Pt(14 if name == "Heading 1" else 10)
        st.paragraph_format.keep_with_next = True

    add_page_number(doc)
    lines = md_path.read_text(encoding="utf-8").split("\n")
    cover = True
    i = 0

    def special(l):
        return (l.startswith(("|", "![", "#", "```", "@@", "- ")) or re.match(r"\d+\. ", l)
                or l.strip() in ("", "---"))

    while i < len(lines):
        ln = lines[i]
        if ln.startswith("```"):
            i += 1
            block = []
            while i < len(lines) and not lines[i].startswith("```"):
                block.append(lines[i])
                i += 1
            add_code(doc, "\n".join(block))
        elif ln.startswith("@@pagebreak"):
            doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
            cover = False
        elif ln.startswith("@@code"):
            _, fn, func = ln.split()
            add_code(doc, function_source(fn, func))
        elif ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r"-+", c) for c in cells):
                    rows.append(cells)
                i += 1
            add_table(doc, rows, center=cover)
            continue
        elif ln.startswith("!["):
            m = re.fullmatch(r"!\[(.*)\]\((.*)\)", ln.strip())
            add_picture(doc, m.group(1), m.group(2))
        elif ln.startswith("# "):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(90)
            p.paragraph_format.space_after = Pt(14)
            r = p.add_run(ln[2:])
            r.bold = True
            r.font.size = Pt(22)
            r.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)
        elif ln.startswith("## "):
            doc.add_heading(ln[3:], level=1)
        elif ln.startswith("### "):
            doc.add_heading(ln[4:], level=2)
        elif ln.startswith("#### "):
            doc.add_heading(ln[5:], level=3)
        elif ln.startswith("- "):
            p = doc.add_paragraph(style="List Bullet")
            p.paragraph_format.space_after = Pt(2)
            add_runs(p, ln[2:])
        elif re.match(r"\d+\. ", ln):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.9)
            p.paragraph_format.first_line_indent = Cm(-0.6)
            p.paragraph_format.space_after = Pt(2)
            add_runs(p, ln)
        elif ln.strip() in ("", "---"):
            pass
        else:
            buf = [ln.strip()]
            while i + 1 < len(lines) and not special(lines[i + 1]):
                i += 1
                buf.append(lines[i].strip())
            p = doc.add_paragraph()
            if cover:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            else:
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            add_runs(p, " ".join(buf))
        i += 1

    doc.save(out_path)
    print("Yazildi:", out_path.relative_to(ROOT))


if __name__ == "__main__":
    build(ROOT / "rapor" / "RAPOR_TR.md", ROOT / "rapor" / "RAPOR_TR.docx")
    build(ROOT / "rapor" / "REPORT_EN.md", ROOT / "rapor" / "REPORT_EN.docx")
