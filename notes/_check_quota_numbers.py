# -*- coding: utf-8 -*-
"""Reconcile eligible / table3 / Song quota denominators."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cbdb_kg.select_core import hamilton

d = json.load(open(r"E:\cbdb-kg\data\kg_core\selection_summary.json", encoding="utf-8"))
qs = d["quota"]
elig = d["eligible"]
nody = d["no_dynasty"]
print("eligible(person_dy)=", elig)
print("no_dynasty=", nody)
print("social_neighbors=", elig + nody)
print("hamilton denom should be", elig)

s = sum(r["eligible"] for r in qs)
sq = sum(r["quota"] for r in qs)
print("sum quota.eligible (only q>0 dynasties)=", s, "sum quota=", sq)
print("elig - sum_quota_eligible (0-seat dynasties leftover)=", elig - s)
assert sq == 1200

# Paper table 3 majors typically listed separately; "其他" often wrongly = Korea only
paper_majors = ["宋", "明", "清", "唐", "元", "金", "辽", "五代", "南北朝", "汉", "魏晋", "隋", "周", "秦", "中华民国"]
# Try common table sets
for label, majors in [
    ("paper_guess_no_minguo", ["宋", "明", "清", "唐", "元", "金", "辽", "五代", "南北朝", "汉", "魏晋", "隋", "周", "秦", "朝鲜"]),
    ("with_minguo_no_korea", ["宋", "明", "清", "唐", "元", "金", "辽", "五代", "南北朝", "汉", "魏晋", "隋", "周", "秦", "中华民国"]),
    ("code_major_6", ["宋", "明", "唐", "清", "元", "中华民国"]),
]:
    present = [r for r in qs if r["dynasty"] in majors]
    rest = [r for r in qs if r["dynasty"] not in majors]
    print(f"\n=== {label} ===")
    print("major eligible", sum(r["eligible"] for r in present), "quota", sum(r["quota"] for r in present))
    print("rest eligible", sum(r["eligible"] for r in rest), "quota", sum(r["quota"] for r in rest))
    korea = next((r for r in qs if r["dynasty"] == "朝鲜"), None)
    print("朝鲜", korea)
    print("if 其他=朝鲜 only, table_sum = majors_without_korea + 518 =",
          sum(r["eligible"] for r in present if r["dynasty"] != "朝鲜") + (korea["eligible"] if korea else 0))

print("\nALL quota rows:")
for r in sorted(qs, key=lambda x: -x["eligible"]):
    print(f"  {r['dynasty']}: eligible={r['eligible']} quota={r['quota']} share={r['share']}")

song = next(r for r in qs if r["dynasty"] == "宋")
print("\nSong eligible", song["eligible"], "quota", song["quota"], "share", song["share"])
for den, name in [
    (elig, "person_dy=30141"),
    (s, "sum_q>0=29995"),
    (elig - nody, "30141-258=29883"),
    (29628, "table3_sum=29628"),
    (29883, "29883"),
]:
    exact = 1200 * song["eligible"] / den
    print(f"  song seats if denom {name}: {exact:.4f} -> round? floor={int(exact)}")

counts = {r["dynasty"]: r["eligible"] for r in qs}
# Missing 146: need full counts from person_dy if we re-run; approximate with note
q2 = hamilton(counts, 1200)
print("recomputed from quota-rows only: song", q2.get("宋"), "vs recorded", song["quota"])
print("NOTE: hamilton in code uses FULL person_dy counts; quota JSON omits 0-seat dynasties.")
