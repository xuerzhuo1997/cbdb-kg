# -*- coding: utf-8 -*-
"""Unify candidate-pool / quota口径 in 审校修订稿.docx from select_core + selection_summary."""
from __future__ import annotations

import json
import shutil
from datetime import datetime
from pathlib import Path

from docx import Document

SUMMARY = Path(r"E:\cbdb-kg\data\kg_core\selection_summary.json")
DOC = Path(r"c:\Users\Lenovo\Desktop\中国历代人物传记知识图谱数据集CBDB-KG_审校修订稿.docx")
BACKUP = DOC.with_name(
    DOC.stem + f"_备份_配额口径_{datetime.now().strftime('%Y%m%d_%H%M%S')}" + DOC.suffix
)

d = json.loads(SUMMARY.read_text(encoding="utf-8"))
elig = int(d["eligible"])  # person_dy = Hamilton denominator
nody = int(d["no_dynasty"])
social = elig + nody
assert elig == 30141 and nody == 258 and social == 30399

majors = ["宋", "明", "唐", "清", "元", "中华民国"]
by_dy = {r["dynasty"]: r for r in d["quota"]}
maj_elig = sum(by_dy[m]["eligible"] for m in majors)
maj_quota = sum(by_dy[m]["quota"] for m in majors)
rest_elig = elig - maj_elig  # includes 0-seat dynasties still in denom
rest_quota = 1200 - maj_quota
rest_share_pct = f"{rest_elig / elig * 100:.2f}%"
assert rest_elig == 1031
assert rest_quota == 40
assert rest_share_pct == "3.42%"
assert by_dy["朝鲜"]["eligible"] == 518
assert by_dy["宋"]["quota"] == 351

OLD_P32 = (
    "本次快照中满足社会关系条件的有 30,141 人，其中 258 人无法归朝，不进入候选池。"
)
NEW_P32 = (
    f"本次快照中满足社会关系条件的有 {social:,} 人；"
    f"其中 {nody} 人无法归朝，不进入候选池；"
    f"可归朝候选共 {elig:,} 人，并以该数作为汉密尔顿法配额分母。"
)

# Also tighten P35 if it does not already state denom — optional clause after 最大余额法
OLD_P35_ANCHOR = "1,200 个名额按各朝候选人数以汉密尔顿法（最大余额法）分配¹³"
NEW_P35_ANCHOR = (
    f"1,200 个名额按各朝候选人数以汉密尔顿法（最大余额法）分配¹³"
    f"（分母为可归朝候选 {elig:,} 人）"
)


def replace_in_paragraph(paragraph, old: str, new: str) -> bool:
    if old not in paragraph.text:
        return False
    # Prefer single-run replace when possible
    if len(paragraph.runs) == 1:
        paragraph.runs[0].text = paragraph.runs[0].text.replace(old, new)
        return True
    # Rebuild: put full text into first run, clear the rest
    full = paragraph.text.replace(old, new)
    for i, run in enumerate(paragraph.runs):
        run.text = full if i == 0 else ""
    return True


def main():
    if not DOC.exists():
        raise SystemExit(f"missing doc: {DOC}")
    shutil.copy2(DOC, BACKUP)
    doc = Document(str(DOC))

    changed = []
    for i, para in enumerate(doc.paragraphs):
        if OLD_P32 in para.text:
            ok = replace_in_paragraph(para, OLD_P32, NEW_P32)
            changed.append(("P32", ok, para.text[:120]))
        if OLD_P35_ANCHOR in para.text and "分母为可归朝候选" not in para.text:
            ok = replace_in_paragraph(para, OLD_P35_ANCHOR, NEW_P35_ANCHOR)
            changed.append(("P35", ok, para.text[:120]))

    table_fixed = False
    for ti, table in enumerate(doc.tables):
        headers = [c.text.strip().replace("\n", "") for c in table.rows[0].cells]
        if not headers:
            continue
        if "候选人数" not in "".join(headers) or "配额" not in "".join(headers):
            continue
        # Fix header: percentages are eligible/30141, not quota/1200
        for cell in table.rows[0].cells:
            t = cell.text.strip().replace("\n", "")
            if "配额占" in t or "1,200" in t or "1200" in t:
                # clear runs and set
                for j, run in enumerate(cell.paragraphs[0].runs):
                    run.text = "占候选池比例" if j == 0 else ""
                if not cell.paragraphs[0].runs:
                    cell.paragraphs[0].text = "占候选池比例"
                changed.append(("table_header", True, cell.text))
        for row in table.rows[1:]:
            label = row.cells[0].text.strip().replace("\n", "")
            if "其余" in label or label in {"其他", "其他朝代合计", "其余各朝合计"}:
                # eligible
                c1 = row.cells[1]
                old_elig = c1.text.strip()
                for j, run in enumerate(c1.paragraphs[0].runs):
                    run.text = "1,031" if j == 0 else ""
                if not c1.paragraphs[0].runs:
                    c1.paragraphs[0].text = "1,031"
                # quota should stay 40
                q = row.cells[2].text.strip().replace(",", "")
                assert q in {"40", "40人", ""}, q
                # share
                c3 = row.cells[3]
                for j, run in enumerate(c3.paragraphs[0].runs):
                    run.text = rest_share_pct if j == 0 else ""
                if not c3.paragraphs[0].runs:
                    c3.paragraphs[0].text = rest_share_pct
                changed.append(("其余行", True, f"{old_elig} -> 1,031; quota={q}; share={rest_share_pct}"))
                table_fixed = True
        # verify major rows still match JSON
        for row in table.rows[1:]:
            label = row.cells[0].text.strip().replace("\n", "")
            if label in by_dy:
                e = int(row.cells[1].text.replace(",", "").strip())
                q = int(row.cells[2].text.replace(",", "").strip())
                assert e == by_dy[label]["eligible"], (label, e, by_dy[label]["eligible"])
                assert q == by_dy[label]["quota"], (label, q, by_dy[label]["quota"])

    if not table_fixed:
        raise SystemExit("failed to locate 其余 row in table 3")
    if not any(x[0] == "P32" for x in changed):
        raise SystemExit("failed to patch P32; wording may have changed")

    doc.save(str(DOC))
    print("backup:", BACKUP)
    print("eligible", elig, "no_dynasty", nody, "social", social)
    print("rest_elig", rest_elig, "rest_quota", rest_quota, "rest_share", rest_share_pct)
    print("changes:")
    for c in changed:
        print(" ", c)


if __name__ == "__main__":
    main()
