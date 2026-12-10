# -*- coding: utf-8 -*-
"""Export the existing KGE split into SimKGC train/valid/test JSON.

The triple split is reused as-is from data/kge/cbdb.
SimKGC also needs surface names, short descriptions, and *.txt.json files.
"""
from __future__ import annotations

import argparse
import json
import shutil
from collections import defaultdict
from pathlib import Path

MAX_FACTS = 8


def load_labels(path: Path):
    labels = {}
    with path.open(encoding="utf-8") as handle:
        next(handle)
        for line in handle:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 4:
                continue
            _index, entity_id, name, kind = parts[0], parts[1], parts[2], parts[3]
            labels[entity_id] = (name.replace("\t", " ").strip(), kind.strip())
    return labels


def load_triples(path: Path):
    rows = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            head, rel, tail = line.rstrip("\n").split("\t")
            rows.append((head, rel, tail))
    return rows


def build_descriptions(train_rows, labels):
    facts = defaultdict(list)
    for head, rel, tail in train_rows:
        head_name = labels.get(head, (head, ""))[0]
        tail_name = labels.get(tail, (tail, ""))[0]
        facts[head].append("%s%s" % (rel, tail_name))
        facts[tail].append("%s%s" % (rel, head_name))

    descriptions = {}
    for entity_id, (name, kind) in labels.items():
        pieces = []
        if kind:
            pieces.append(kind)
        seen = set()
        for fact in facts.get(entity_id, []):
            if fact in seen:
                continue
            seen.add(fact)
            pieces.append(fact)
            if len(pieces) >= MAX_FACTS + (1 if kind else 0):
                break
        descriptions[entity_id] = "\uff1b".join(pieces) if pieces else kind or name
    return descriptions


def to_examples(rows, labels):
    examples = []
    for head, rel, tail in rows:
        examples.append({
            "head_id": head,
            "head": labels[head][0],
            "relation": rel,
            "tail_id": tail,
            "tail": labels[tail][0],
        })
    return examples


def write_json(path: Path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=4), encoding="utf-8")


def export_one(src: Path, destination: Path):
    labels = load_labels(src / "entity_labels.tsv")
    train_rows = load_triples(src / "train.txt")
    valid_rows = load_triples(src / "valid.txt")
    test_rows = load_triples(src / "test.txt")
    for head, _rel, tail in train_rows + valid_rows + test_rows:
        if head not in labels or tail not in labels:
            raise RuntimeError("missing entity label for %s or %s" % (head, tail))

    descriptions = build_descriptions(train_rows, labels)
    destination.mkdir(parents=True, exist_ok=True)

    for name in ("train.txt", "valid.txt", "test.txt", "entities.dict", "relations.dict", "entity_labels.tsv", "README.txt"):
        source = src / name
        if source.exists():
            shutil.copy2(source, destination / name)

    buckets = {
        "train": to_examples(train_rows, labels),
        "valid": to_examples(valid_rows, labels),
        "test": to_examples(test_rows, labels),
    }
    for name, examples in buckets.items():
        write_json(destination / ("%s.txt.json" % name), examples)

    used_ids = set()
    for rows in (train_rows, valid_rows, test_rows):
        for head, _rel, tail in rows:
            used_ids.add(head)
            used_ids.add(tail)

    entities = []
    for entity_id in sorted(used_ids):
        name, kind = labels[entity_id]
        entities.append({
            "entity_id": entity_id,
            "entity": name,
            "entity_desc": descriptions[entity_id],
        })
    write_json(destination / "entities.json", entities)

    relations = {rel: rel for _h, rel, _t in train_rows}
    for _h, rel, _t in valid_rows + test_rows:
        relations.setdefault(rel, rel)
    write_json(destination / "relations.json", relations)

    readme = "\n".join([
        "CBDB core graph for SimKGC.",
        "Triple split reused from data/kge/cbdb (same train/valid/test).",
        "Entity token remains the CBDB id; entity/entity_desc provide Chinese text for BERT.",
        "entity_desc = entity type plus up to %d train neighborhood facts." % MAX_FACTS,
        "",
        "train %d" % len(train_rows),
        "valid %d" % len(valid_rows),
        "test %d" % len(test_rows),
        "entities %d" % len(entities),
        "relations %d" % len(relations),
        "",
        "Ready files for SimKGC:",
        "  train.txt.json valid.txt.json test.txt.json entities.json relations.json",
        "",
        "Train example:",
        "OUTPUT_DIR=./checkpoint/cbdb bash scripts/train_cbdb.sh",
        "",
    ])
    (destination / "SIMKGC_README.txt").write_text(readme, encoding="utf-8")
    return {
        "train": len(train_rows),
        "valid": len(valid_rows),
        "test": len(test_rows),
        "entities": len(entities),
        "relations": len(relations),
    }


def main():
    here = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Export CBDB KGE split for SimKGC.")
    parser.add_argument("--src", type=Path, default=here / "data" / "kge" / "cbdb")
    parser.add_argument("--out", type=Path, default=here / "data" / "simkgc" / "CBDB")
    parser.add_argument("--simkgc", type=Path, default=Path(r"E:\SimKGC-main\data\CBDB"))
    args = parser.parse_args()
    destinations = [args.out]
    if args.simkgc:
        destinations.append(args.simkgc)
    for destination in destinations:
        stats = export_one(args.src, destination)
        print("wrote", destination)
        for key in ("train", "valid", "test", "entities", "relations"):
            print(key, stats[key])


if __name__ == "__main__":
    main()
