# -*- coding: utf-8 -*-
from pathlib import Path
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

# Paper body is unicode-escaped so this file stays ASCII-safe on disk.


def T(s):
    return s.encode("ascii").decode("unicode_escape")


def set_font(run, size=12, bold=False, cn=None):
    if cn is None:
        cn = T("\\u5b8b\\u4f53")
    run.bold = bold
    run.font.size = Pt(size)
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), cn)


def P(doc, text, size=12, bold=False, indent=True, center=False, after=8, cn=None):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_after = Pt(after)
    pf.space_before = Pt(0)
    pf.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    pf.first_line_indent = Cm(0.74 if indent and not center else 0)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.JUSTIFY
    run = p.add_run(text)
    set_font(run, size=size, bold=bold, cn=cn)
    return p


def H(doc, text, size=16):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    p.paragraph_format.first_line_indent = Cm(0)
    run = p.add_run(text)
    set_font(run, size=size, bold=True, cn=T("\\u9ed1\\u4f53"))


def shade(cell):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = tcPr.makeelement(qn("w:shd"), {qn("w:fill"): "D9E2F3", qn("w:val"): "clear"})
    tcPr.append(shd)


def table(doc, rows):
    tab = doc.add_table(rows=len(rows), cols=len(rows[0]))
    tab.style = "Table Grid"
    hei = T("\\u9ed1\\u4f53")
    song = T("\\u5b8b\\u4f53")
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = tab.rows[i].cells[j]
            cell.text = ""
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.first_line_indent = Cm(0)
            run = p.add_run(val)
            set_font(run, size=10.5, bold=(i == 0), cn=hei if i == 0 else song)
            if i == 0:
                shade(cell)
    doc.add_paragraph()


def cap(doc, text):
    P(doc, text, size=10.5, bold=True, indent=False, center=True, after=6)


def main():
    song = T("\\u5b8b\\u4f53")
    hei = T("\\u9ed1\\u4f53")
    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = Cm(2.54)
    sec.bottom_margin = Cm(2.54)
    sec.left_margin = Cm(3.17)
    sec.right_margin = Cm(3.17)

    title = T("\\u4e2d\\u56fd\\u5386\\u4ee3\\u4eba\\u7269\\u4f20\\u8bb0\\u77e5\\u8bc6\\u56fe\\u8c31\\u6570\\u636e\\u96c6\\uff08CBDB-KG\\uff09")
    P(doc, title, size=22, bold=True, indent=False, center=True, after=12, cn=hei)
    P(doc, T("\\u4f5c\\u8005\\u5f85\\u586b"), indent=False, center=True, after=4)
    P(doc, T("\\uff08\\u5355\\u4f4d\\u3001\\u901a\\u8baf\\u4f5c\\u8005\\u7b49\\u4fe1\\u606f\\u5f85\\u586b\\uff09"), size=10.5, indent=False, center=True, after=14)

    H(doc, T("\\u6458\\u8981"), 16)
    P(doc, T(
        "\\u9762\\u5411\\u6570\\u5b57\\u4eba\\u6587\\u4e0e\\u5386\\u53f2\\u4eba\\u7269\\u7814\\u7a76\\uff0c\\u7ed3\\u6784\\u5316\\u3001\\u53ef\\u590d\\u73b0\\u7684\\u4eba\\u7269\\u5173\\u7cfb\\u6570\\u636e\\u662f\\u5f00\\u5c55\\u68c0\\u7d22\\u3001\\u7edf\\u8ba1\\u4e0e\\u56fe\\u8ba1\\u7b97\\u7684\\u524d\\u63d0\\u3002"
        "\\u4e2d\\u56fd\\u5386\\u4ee3\\u4eba\\u7269\\u4f20\\u8bb0\\u8d44\\u6599\\u5e93\\uff08CBDB\\uff09\\u5df2\\u7ecf\\u628a\\u4f20\\u8bb0\\u6750\\u6599\\u6574\\u7406\\u4e3a\\u5173\\u7cfb\\u578b\\u8868\\uff0c\\u4f46\\u8868\\u7ed3\\u6784\\u5e76\\u4e0d\\u76f4\\u63a5\\u5bf9\\u5e94\\u77e5\\u8bc6\\u56fe\\u8c31\\u4e2d\\u7684\\u5b9e\\u4f53\\u5173\\u7cfb\\u4e09\\u5143\\u7ec4\\uff0c"
        "\\u4e14\\u5168\\u91cf\\u8fb9\\u89c4\\u6a21\\u8fc7\\u5927\\uff0c\\u96be\\u4ee5\\u4f5c\\u4e3a\\u53ef\\u53d1\\u5e03\\u7684\\u6838\\u5fc3\\u8bc4\\u6d4b\\u6216\\u6559\\u5b66\\u5b50\\u96c6\\u3002"
        "\\u672c\\u6587\\u7ed9\\u51fa\\u4e00\\u4e2a\\u7531\\u56fa\\u5b9a\\u7a0b\\u5e8f\\u4ece CBDB SQLite \\u5feb\\u7167\\u6620\\u5c04\\u5f97\\u5230\\u7684\\u4eba\\u7269\\u77e5\\u8bc6\\u56fe\\u8c31\\u6570\\u636e\\u96c6 CBDB-KG\\u3002"
        "\\u56fe\\u8c31\\u4e0d\\u4fee\\u6539\\u6e90\\u5e93\\uff0c\\u4e0d\\u4ee5\\u59d3\\u540d\\u5408\\u5e76\\u4eba\\u7269\\uff0c\\u4e5f\\u4e0d\\u4f7f\\u7528\\u547d\\u540d\\u5b9e\\u4f53\\u8bc6\\u522b\\u6216\\u5927\\u6a21\\u578b\\u5199\\u5165\\u4e8b\\u5b9e\\u3002"
        "\\u5b9e\\u4f53\\u5171 8 \\u7c7b\\uff1a\\u4eba\\u7269\\u3001\\u5730\\u7406\\u5730\\u70b9\\u3001\\u804c\\u5b98\\u3001\\u7ec4\\u7ec7\\u673a\\u6784\\u3001\\u5386\\u53f2\\u4e8b\\u4ef6\\u3001\\u8457\\u4f5c\\u3001\\u65f6\\u95f4\\u3001\\u5236\\u5ea6\\u672f\\u8bed\\uff1b"
        "\\u5173\\u7cfb\\u5171 12 \\u7c7b\\uff1a\\u7c4d\\u8d2f\\u3001\\u4efb\\u804c\\u3001\\u5e08\\u4ece\\u3001\\u540c\\u50da\\u3001\\u53c2\\u4e0e\\u3001\\u521b\\u4f5c\\u3001\\u96b6\\u5c5e\\u4e8e\\u3001\\u53d1\\u751f\\u4e8e\\u3001\\u5c5e\\u4e8e\\u3001\\u4ea4\\u5f80\\u3001\\u6d3b\\u8dc3\\u4e8e\\u3001\\u4eb2\\u5c5e\\u3002"
        "\\u5728 cbdb_20261107 \\u5feb\\u7167\\u4e0a\\uff0c\\u5168\\u91cf\\u56fe\\u8c31\\u542b 732,749 \\u4e2a\\u5b9e\\u4f53\\u30012,992,433 \\u6761\\u4e09\\u5143\\u7ec4\\u3002"
        "\\u6838\\u5fc3\\u5b50\\u96c6\\u5148\\u6309\\u793e\\u4f1a\\u5173\\u7cfb\\u7f16\\u7801\\u5bc6\\u5ea6\\u4e0e\\u671d\\u4ee3\\u914d\\u989d\\u9009\\u51fa 1,200 \\u4eba\\u5e76\\u6536\\u8fb9\\uff0c"
        "\\u518d\\u6309\\u7687\\u5e1d\\u6216\\u5e99\\u53f7\\u89c4\\u5219\\u4e0e\\u51bb\\u7ed3\\u7684\\u4e8c\\u5341\\u56db\\u53f2\\u4e13\\u7bc7\\u76ee\\u5f55\\u4f5c\\u5e76\\u96c6\\u8865\\u5165\\uff0c"
        "\\u4eba\\u540d\\u4e09\\u5143\\u7ec4\\u53bb\\u91cd\\u4e14\\u53bb\\u6389\\u5934\\u5c3e\\u4e2d\\u6587\\u540d\\u76f8\\u540c\\u7684\\u8fb9\\u4e4b\\u540e\\uff0c\\u5f97\\u5230 19,651 \\u6761\\u4e09\\u5143\\u7ec4\\uff08\\u7b5b\\u9009 19,118\\uff0c\\u8865\\u5165 533\\uff09\\uff0c\\u6d89\\u53ca 6,686 \\u4e2a\\u5b9e\\u4f53\\u3002"
        "\\u540c\\u4e00\\u4efd\\u5feb\\u7167\\u3001\\u540c\\u4e00\\u4efd\\u51bb\\u7ed3\\u76ee\\u5f55\\u4e0e\\u540c\\u4e00\\u5957\\u4ee3\\u7801\\u91cd\\u590d\\u8fd0\\u884c\\uff0c\\u5e94\\u5f97\\u5230\\u76f8\\u540c\\u7ed3\\u679c\\u3002"
    ))
    P(doc, T("\\u5173\\u952e\\u8bcd\\uff1a\\u77e5\\u8bc6\\u56fe\\u8c31\\uff1b\\u4e2d\\u56fd\\u5386\\u4ee3\\u4eba\\u7269\\uff1bCBDB\\uff1b\\u4e09\\u5143\\u7ec4\\u62bd\\u53d6\\uff1b\\u6838\\u5fc3\\u5b50\\u56fe\\uff1b\\u6570\\u636e\\u63cf\\u8ff0"), indent=False)

    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from cbdb_kg_paper_body import fill_rest
    fill_rest(doc, P, H, table, cap, T)

    out1 = Path(r"E:\cbdb-kg\notes") / (T("CBDB\\u4eba\\u7269\\u77e5\\u8bc6\\u56fe\\u8c31\\u6570\\u636e\\u96c6\\u8bba\\u6587_\\u4e2d\\u6587") + ".docx")
    out2 = Path("E:/") / T("\\u7535\\u5f71") / (T("CBDB\\u4eba\\u7269\\u77e5\\u8bc6\\u56fe\\u8c31\\u6570\\u636e\\u96c6\\u8bba\\u6587_\\u4e2d\\u6587") + ".docx")
    doc.save(str(out1))
    print("wrote", out1)
    try:
        doc.save(str(out2))
        print("wrote", out2)
    except Exception as e:
        print("skip movie dir", e)


if __name__ == "__main__":
    main()
