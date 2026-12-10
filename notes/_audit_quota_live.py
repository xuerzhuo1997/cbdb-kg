# -*- coding: utf-8 -*-
"""Live recompute of select_core candidate pool + Hamilton quotas from kg_full.

Does NOT overwrite kg_core. Writes a verification report for paper checks.
"""
from __future__ import annotations

import csv
import json
import os
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(r"E:\cbdb-kg")
sys.path.insert(0, str(ROOT))

from cbdb_kg.select_core import (  # noqa: E402
    CORE_SIZE,
    dynasty_id,
    hamilton,
    load_entities,
)

FULL = ROOT / "data" / "kg_full"
CORE = ROOT / "data" / "kg_core"
SUMMARY = CORE / "selection_summary.json"
OUT = ROOT / "notes" / "_audit_quota_live_report.json"

# Patch select_core globals used by load_entities
import cbdb_kg.select_core as sc

sc.SRC = str(FULL)
sc.OUT = str(CORE)
sc.TRIPLES = str(FULL / "triples.csv")
sc.ENTITIES = str(FULL / "entities.csv")


def main():
    t0 = time.time()
    print("load entities...")
    ent = load_entities()
    subtype = {i: t[2] for i, t in ent.items()}
    name_of = {i: t[0] for i, t in ent.items()}

    print("scan triples (pass1: neighbors / active / belongs)...")
    belongs = defaultdict(list)
    neighbors = defaultdict(set)
    teachers = defaultdict(set)
    has_work = set()
    has_event = set()
    active = {}
    n_rows = 0

    with open(sc.TRIPLES, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            n_rows += 1
            h, t, rel = r["head_id"], r["tail_id"], r["relation"]
            if rel == "属于":
                belongs[h].append(t)
            elif rel == "活跃于" and r["head_type"] == "人物":
                active[h] = t
            elif rel == "创作" and r["head_type"] == "人物":
                has_work.add(h)
            elif rel == "参与" and r["tail_type"] == "历史事件":
                has_event.add(h)
            elif rel in ("师从", "交往", "同僚") and r["head_type"] == "人物" and r["tail_type"] == "人物":
                neighbors[h].add(t)
                neighbors[t].add(h)
                if rel == "师从":
                    teachers[h].add(t)
                    teachers[t].add(h)
            if n_rows % 500000 == 0:
                print(f"  ... {n_rows:,} rows")

    person_dy = {}
    no_dy = 0
    for pid in neighbors:
        dy = dynasty_id(active.get(pid), belongs, subtype)
        if dy:
            person_dy[pid] = dy
        else:
            no_dy += 1

    by_dy = defaultdict(list)
    for pid, dy in person_dy.items():
        by_dy[dy].append(pid)
    counts_id = {dy: len(v) for dy, v in by_dy.items()}
    counts_name = {name_of.get(dy, dy): n for dy, n in counts_id.items()}

    quota_id = hamilton(counts_id, min(CORE_SIZE, len(person_dy)))
    quota_name = {name_of.get(dy, dy): q for dy, q in quota_id.items()}

    # collapse same Chinese name if any duplicate ids map to same name
    # (hamilton was on ids; summary uses names — compare by name aggregates)
    from collections import Counter

    elig_by_name = Counter()
    for dy, n in counts_id.items():
        elig_by_name[name_of.get(dy, dy)] += n
    quota_by_name = Counter()
    for dy, q in quota_id.items():
        quota_by_name[name_of.get(dy, dy)] += q

    saved = json.loads(SUMMARY.read_text(encoding="utf-8"))
    saved_q = {r["dynasty"]: r for r in saved["quota"]}

    majors = ["宋", "明", "唐", "清", "元", "中华民国"]
    maj_elig = sum(elig_by_name[m] for m in majors)
    rest_elig = len(person_dy) - maj_elig
    maj_quota = sum(quota_by_name[m] for m in majors)
    rest_quota = CORE_SIZE - maj_quota

    mismatches = []

    def check(label, a, b):
        ok = a == b
        if not ok:
            mismatches.append({"label": label, "live": a, "saved": b})
        print(("OK" if ok else "DIFF"), label, "live=", a, "saved=", b)
        return ok

    print("\n=== TOPLINE ===")
    check("eligible/person_dy", len(person_dy), saved["eligible"])
    check("no_dynasty", no_dy, saved["no_dynasty"])
    check("social_neighbors", len(neighbors), saved["eligible"] + saved["no_dynasty"])
    check("sum_quota", sum(quota_by_name.values()), 1200)
    check("song_quota", quota_by_name.get("宋"), saved_q["宋"]["quota"])
    check("song_eligible", elig_by_name.get("宋"), saved_q["宋"]["eligible"])
    check("rest_elig_vs_table", rest_elig, 1031)
    check("rest_quota", rest_quota, 40)

    print("\n=== PER-DYNASTY (table majors + 其余) ===")
    for m in majors:
        check(f"{m}.eligible", elig_by_name[m], saved_q[m]["eligible"])
        check(f"{m}.quota", quota_by_name[m], saved_q[m]["quota"])

    # every saved quota row
    print("\n=== ALL SAVED ROWS vs LIVE ===")
    for dy, row in sorted(saved_q.items(), key=lambda kv: -kv[1]["eligible"]):
        check(f"{dy}.eligible", elig_by_name.get(dy, 0), row["eligible"])
        check(f"{dy}.quota", quota_by_name.get(dy, 0), row["quota"])

    # live dynasties missing from saved (0-seat)
    zero_seat = sorted(
        [(dy, n) for dy, n in elig_by_name.items() if quota_by_name.get(dy, 0) == 0],
        key=lambda x: -x[1],
    )
    zero_people = sum(n for _, n in zero_seat)
    print("\n=== ZERO-SEAT DYNASTIES (in denom, omitted from quota JSON rows) ===")
    print("count_dynasties", len(zero_seat), "people", zero_people)
    for dy, n in zero_seat[:30]:
        print(f"  {dy}: {n}")
    if len(zero_seat) > 30:
        print(f"  ... +{len(zero_seat)-30} more")

    # share check song
    song_share = elig_by_name["宋"] / len(person_dy)
    print("\n=== SHARE / RAW ===")
    print("song_share", round(song_share, 4), "saved", saved_q["宋"]["share"])
    print("song_raw_seats", 1200 * elig_by_name["宋"] / len(person_dy))
    print("rest_share", round(rest_elig / len(person_dy), 4), "=>", f"{rest_elig/len(person_dy)*100:.2f}%")

    report = {
        "triples_rows_scanned": n_rows,
        "seconds": round(time.time() - t0, 1),
        "live": {
            "eligible": len(person_dy),
            "no_dynasty": no_dy,
            "social_neighbors": len(neighbors),
            "dynasty_name_count": len(elig_by_name),
            "majors_eligible": maj_elig,
            "rest_eligible": rest_elig,
            "rest_quota": rest_quota,
            "song_eligible": elig_by_name.get("宋"),
            "song_quota": quota_by_name.get("宋"),
            "zero_seat_dynasties": len(zero_seat),
            "zero_seat_people": zero_people,
        },
        "saved": {
            "eligible": saved["eligible"],
            "no_dynasty": saved["no_dynasty"],
            "quota_rows": len(saved_q),
            "sum_quota_eligible_rows": sum(r["eligible"] for r in saved_q.values()),
        },
        "mismatches": mismatches,
        "zero_seat_top": zero_seat[:40],
        "paper_table3": {
            "majors": {m: {"eligible": elig_by_name[m], "quota": quota_by_name[m]} for m in majors},
            "rest": {"eligible": rest_elig, "quota": rest_quota},
            "sum_eligible_with_rest_1031": maj_elig + rest_elig,
        },
        "verdict": "PASS" if not mismatches else "FAIL",
    }
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nVERDICT:", report["verdict"])
    print("report:", OUT)
    print("elapsed_s", report["seconds"])
    if mismatches:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
