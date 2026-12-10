# -*- coding: utf-8 -*-
"""Insert query-system text and KGE baseline results into the CBDB-KG paper draft."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

DOC = Path(r"E:\cbdb-kg\notes\中国历代人物传记知识图谱数据集CBDB-KG_改写稿.docx")
BACKUP = Path(r"E:\cbdb-kg\notes\中国历代人物传记知识图谱数据集CBDB-KG_改写稿.bak.docx")
OUT = Path(r"E:\cbdb-kg\notes\中国历代人物传记知识图谱数据集CBDB-KG_改写稿_已增补.docx")


def clone_paragraph_style(source: Paragraph, text: str) -> Paragraph:
    new_p = deepcopy(source._p)
    # clear runs
    for child in list(new_p):
        if child.tag == qn("w:r"):
            new_p.remove(child)
    source._p.addnext(new_p)
    para = Paragraph(new_p, source._parent)
    run = para.add_run(text)
    # copy first run font if available
    if source.runs:
        fr = source.runs[0]
        run.bold = fr.bold
        run.italic = fr.italic
        if fr.font.size:
            run.font.size = fr.font.size
        if fr.font.name:
            run.font.name = fr.font.name
            r = run._element
            rPr = r.get_or_add_rPr()
            rFonts = rPr.get_or_add_rFonts()
            rFonts.set(qn("w:eastAsia"), fr.font.name)
    return para


def set_run_text_with_bold_lead(para: Paragraph, lead: str, body: str) -> None:
    # clear
    for child in list(para._p):
        if child.tag == qn("w:r"):
            para._p.remove(child)
    r1 = para.add_run(lead)
    r1.bold = True
    r2 = para.add_run(body)
    if para.runs and len(para.runs) >= 1:
        # keep east asia font if template had one via style
        pass


def insert_after(paragraph: Paragraph, text: str, bold_lead: str | None = None) -> Paragraph:
    new_p = deepcopy(paragraph._p)
    for child in list(new_p):
        if child.tag == qn("w:r"):
            new_p.remove(child)
    paragraph._p.addnext(new_p)
    para = Paragraph(new_p, paragraph._parent)
    if bold_lead:
        r1 = para.add_run(bold_lead)
        r1.bold = True
        para.add_run(text)
    else:
        para.add_run(text)
    return para


def find_para(doc: Document, exact: str) -> Paragraph:
    for p in doc.paragraphs:
        if p.text.strip() == exact:
            return p
    raise KeyError(exact)


def find_para_startswith(doc: Document, prefix: str) -> Paragraph:
    for p in doc.paragraphs:
        if p.text.strip().startswith(prefix):
            return p
    raise KeyError(prefix)


def add_table_after(paragraph: Paragraph, headers, rows):
    # create table at end then move XML after paragraph
    doc = paragraph.part.document
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    # reuse an existing table style if present; otherwise leave default
    from docx.enum.style import WD_STYLE_TYPE
    table_styles = [s.name for s in doc.styles if s.type == WD_STYLE_TYPE.TABLE]
    for name in ("Table Grid", "表格网格", "Normal Table", "普通表格"):
        if name in table_styles:
            table.style = name
            break
    for j, h in enumerate(headers):
        table.rows[0].cells[j].text = h
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            table.rows[i + 1].cells[j].text = str(val)
    tbl = table._tbl
    paragraph._p.addnext(tbl)
    return table


def main():
    # Use backup when available to avoid partially patched / locked main file
    src = BACKUP if BACKUP.exists() else DOC
    doc = Document(str(src))
    print("source", src)

    # ----- Section 4: insert KGE baseline before 局限性 -----
    lim = find_para_startswith(doc, "局限性。")
    # Work backwards: insert in reverse order before 局限性 so final order is correct
    # We'll insert after content accuracy paragraph instead
    sampling = find_para_startswith(doc, "内容准确性抽样核验。")

    p = insert_after(
        sampling,
        (
            "为检验核心子集能否直接支撑知识图谱嵌入与链接预测，我们将 "
            "kg_core/triples.csv 按实体编号导出为标准三元组划分："
            "实体以 CBDB 编号为键（同名不合并），关系取十二类关系名；"
            "在各类关系内部按约 10% / 10% 划分验证集与测试集，并保证验证/测试中出现的实体与关系均在训练集中出现（传导设定）。"
            "固定随机种子 20261107 后，得到 6,683 个实体、12 类关系，以及训练 16,001、验证 1,832、测试 1,818 条三元组。"
            "随后在公开实现中训练 TransE、DistMult、ComplEx 与 RotatE，最大训练步数均为 50,000，并在过滤设定下报告测试集 "
            "MRR 与 Hits@1/3/10（表 7）。"
        ),
        bold_lead="链接预测基准实验。 ",
    )
    p = insert_after(
        p,
        (
            "四类模型均可收敛并显著高于随机排序基线，说明核心子集具备可训练的关系结构。"
            "其中 RotatE 最优：测试 MRR 为 0.292，Hits@10 为 0.446；"
            "TransE、ComplEx 与 DistMult 的 Hits@10 介于 0.358—0.399。"
            "Hits@1 整体偏低，与核心图中交往、任职等高度多对多关系、以及大量低频实体有关；"
            "后续可按关系类型分别报告指标，或引入文本增强的链接预测模型。"
            "本实验用于证明数据可用性与可复现训练流程，而非追求最新链接预测精度。"
        ),
    )
    # table caption paragraph then table
    cap = insert_after(p, "表 7｜核心子集链接预测基准结果（测试集，过滤设定）")
    add_table_after(
        cap,
        ["模型", "MRR", "Hits@1", "Hits@3", "Hits@10"],
        [
            ["TransE", "0.200", "0.095", "0.230", "0.399"],
            ["DistMult", "0.232", "0.167", "0.240", "0.358"],
            ["ComplEx", "0.203", "0.122", "0.224", "0.367"],
            ["RotatE", "0.292", "0.212", "0.315", "0.446"],
        ],
    )

    # ----- Section 5: query system after opening paragraph -----
    usage_open = find_para_startswith(doc, "研究与教学可直接使用")
    # slightly tune opening to point to system + baseline
    for child in list(usage_open._p):
        if child.tag == qn("w:r"):
            usage_open._p.remove(child)
    usage_open.add_run(
        "研究与教学可直接使用 kg_core/triples.csv 或三列简表三元组.csv 开展关系分类、链接预测、子图问答与可视化；"
        "核心子集约两万条的规模适合作为知识图谱嵌入与链接预测算法¹⁴的中文基准子集（见表 7），也适合课堂演示。"
        "需要完整仕宦或亲属网络的研究应使用 kg_full。"
    )

    q = insert_after(
        usage_open,
        (
            "为便于浏览核心子集，我们提供基于 Web 的本地查询系统。"
            "服务端使用 Python 标准库 ThreadingHTTPServer，启动时将核心三元组载入浏览器端；"
            "前端以 HTML/CSS 与 Canvas 绘制一度邻域图，默认访问地址为 http://127.0.0.1:8765/。"
            "系统强调“先选定实体、再展开邻域”，避免一次性渲染全部三元组形成不可读发团图。"
        ),
        bold_lead="查询与可视化系统。 ",
    )
    q = insert_after(
        q,
        (
            "未选定实体前，界面呈现检索落地页：居中提供人物或实体名称搜索，"
            "并展示十二条关系的条数概况与连接度较高的示例人名；"
            "用户可通过关键字下拉建议、点击示例人名或“随机人物”进入结果视图。"
            "选定后切换为三栏布局：左侧为数据规模、关系勾选筛选与高连接人物列表；"
            "中间以焦点实体为中心绘制一度邻域，边颜色区分关系类型，支持平移、缩放与点击换焦点；"
            "右侧列出出入边明细及度数统计。图上每类关系最多绘制固定数量邻接节点，其余保留在列表中。"
            "系统另提供“返回搜索”与“适应画布”。"
            "需说明：浏览所用公开核心表以实体名称为键，不携带 c_personid，同名会落在同一节点，页面脚注对此作了明示；"
            "编号级区分仍以 triples.csv 为准。"
        ),
    )
    q = insert_after(
        q,
        "图 3｜查询系统检索落地页。中部为搜索框与随机入口，下方为十二条关系概况及可点击的高连接人物。",
    )
    insert_after(
        q,
        "图 4｜选定“朱熹”后的一度邻域浏览界面。左侧为关系筛选与人物列表，中部为邻域图，右侧为三元组明细。",
    )

    doc.save(str(OUT))
    print("saved", OUT)
    try:
        DOC.write_bytes(OUT.read_bytes())
        print("also updated", DOC)
    except Exception as exc:
        print("main doc locked, left only:", OUT, "err", exc)


if __name__ == "__main__":
    main()
