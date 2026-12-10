# -*- coding: utf-8 -*-
"""Drop repeated core triples.

A triple is (head name, relation, tail name). The first row is kept.
Later rows with the same three names are removed, even when the label,
years, or entity ids differ.
"""
import csv
import os
import sys
from collections import Counter


def triple_key(row):
    return (row.get("head_name") or "", row.get("relation") or "", row.get("tail_name") or "")


def same_name(row):
    head = (row.get("head_name") or "").strip()
    tail = (row.get("tail_name") or "").strip()
    return bool(head) and head == tail


def dedupe_rows(rows):
    seen = set()
    kept = []
    for row in rows:
        if same_name(row):
            continue
        key = triple_key(row)
        if key in seen:
            continue
        seen.add(key)
        kept.append(row)
    return kept


def write_three(path, rows):
    def dump(target):
        with open(target, "w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(["\u5934\u5b9e\u4f53", "\u5173\u7cfb", "\u5c3e\u5b9e\u4f53"])
            for row in rows:
                writer.writerow([row["head_name"], row["relation"], row["tail_name"]])

    try:
        dump(path)
    except PermissionError:
        alt = os.path.join(os.path.dirname(path) or ".", "triples_three.csv")
        dump(alt)


def apply(core_dir):
    triples_path = os.path.join(core_dir, "triples.csv")
    with open(triples_path, encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        fields = list(reader.fieldnames)
        rows = list(reader)
    kept = dedupe_rows(rows)
    tmp = triples_path + ".tmp"
    with open(tmp, "w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(kept)
    os.replace(tmp, triples_path)
    write_three(os.path.join(core_dir, "\u4e09\u5143\u7ec4.csv"), kept)

    ent_path = os.path.join(core_dir, "entities.csv")
    entities = {}
    with open(ent_path, encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            entities[row["id"]] = (row["name"], row["type"], row["subtype"])
    used = set()
    for row in kept:
        for field in ("head_id", "tail_id", "time_id", "tertiary_id"):
            if row.get(field):
                used.add(row[field])
    tmp = ent_path + ".tmp"
    with open(tmp, "w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["id", "name", "type", "subtype"])
        items = [(i, entities[i]) for i in entities if i in used]
        items.sort(key=lambda kv: (kv[1][1], kv[0]))
        for ident, (name, typ, sub) in items:
            writer.writerow([ident, name, typ, sub])
    os.replace(tmp, ent_path)

    rel_n = Counter(row["relation"] for row in kept)
    origin_n = Counter(row.get("origin") or "" for row in kept)
    ent_n = Counter(entities[i][1] for i in used if i in entities)
    pair_n = Counter((row["relation"], row["head_type"], row["tail_type"]) for row in kept)
    with open(os.path.join(core_dir, "stats.csv"), "w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["kind", "name", "head_type", "tail_type", "count"])
        for typ, count in ent_n.most_common():
            writer.writerow(["entity", typ, "", "", count])
        for rel, count in rel_n.most_common():
            writer.writerow(["relation", rel, "", "", count])
        for (rel, head_type, tail_type), count in sorted(pair_n.items(), key=lambda kv: -kv[1]):
            writer.writerow(["triple_type", rel, head_type, tail_type, count])
        for origin, count in origin_n.most_common():
            if origin:
                writer.writerow(["origin", origin, "", "", count])
    print("before", len(rows), "after", len(kept), "removed", len(rows) - len(kept))


if __name__ == "__main__":
    apply(sys.argv[1])
