# -*- coding: utf-8 -*-
"""Export the core graph into a RotatE/TransE train, valid, and test split.

Entity tokens are CBDB ids. Display names are not identifiers.
"""
from __future__ import annotations

import argparse
import csv
import random
from collections import defaultdict
from pathlib import Path

SEED = 20261107
REL_ORDER = [
    "\u7c4d\u8d2f",
    "\u4efb\u804c",
    "\u5e08\u4ece",
    "\u540c\u50da",
    "\u4ea4\u5f80",
    "\u53c2\u4e0e",
    "\u521b\u4f5c",
    "\u96b6\u5c5e\u4e8e",
    "\u53d1\u751f\u4e8e",
    "\u5c5e\u4e8e",
    "\u6d3b\u8dc3\u4e8e",
    "\u4eb2\u5c5e",
]


def load_triples(path: Path):
    triples = []
    seen = set()
    labels = {}
    raw = 0
    dup = 0
    loops = 0
    with path.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            raw += 1
            head, rel, tail = row["head_id"], row["relation"], row["tail_id"]
            if not head or not rel or not tail or head == tail:
                loops += 1
                continue
            key = (head, rel, tail)
            if key in seen:
                dup += 1
                continue
            seen.add(key)
            triples.append(key)
            labels.setdefault(head, (row["head_name"].replace("\t", " ").replace("\n", " "), row["head_type"]))
            labels.setdefault(tail, (row["tail_name"].replace("\t", " ").replace("\n", " "), row["tail_type"]))
    return triples, labels, {"raw": raw, "duplicate": dup, "skipped": loops}


def split_triples(triples, seed: int):
    rng = random.Random(seed)
    by_rel = defaultdict(list)
    for index, triple in enumerate(triples):
        by_rel[triple[1]].append(index)
    for indexes in by_rel.values():
        rng.shuffle(indexes)

    assigned = [None] * len(triples)
    incident = defaultdict(list)
    degree = defaultdict(int)
    for index, (head, _rel, tail) in enumerate(triples):
        incident[head].append(index)
        incident[tail].append(index)
        degree[head] += 1
        degree[tail] += 1
    for indexes in incident.values():
        rng.shuffle(indexes)

    for entity in sorted(degree, key=lambda item: (degree[item], item)):
        if any(assigned[index] == "train" for index in incident[entity]):
            continue
        for index in incident[entity]:
            if assigned[index] is None:
                assigned[index] = "train"
                break

    for indexes in by_rel.values():
        if any(assigned[index] == "train" for index in indexes):
            continue
        for index in indexes:
            if assigned[index] is None:
                assigned[index] = "train"
                break

    for indexes in by_rel.values():
        count = len(indexes)
        if count < 3:
            targets = (0, 0)
        elif count < 10:
            targets = (1, 1)
        else:
            valid_n = max(1, int(round(count * 0.1)))
            test_n = max(1, int(round(count * 0.1)))
            while valid_n + test_n > count - 1:
                if test_n >= valid_n and test_n > 0:
                    test_n -= 1
                elif valid_n > 0:
                    valid_n -= 1
                else:
                    break
            targets = (valid_n, test_n)
        rest = [index for index in indexes if assigned[index] is None]
        valid_n, test_n = targets
        valid_n = min(valid_n, len(rest))
        test_n = min(test_n, max(0, len(rest) - valid_n))
        for index in rest[:valid_n]:
            assigned[index] = "valid"
        for index in rest[valid_n:valid_n + test_n]:
            assigned[index] = "test"
        for index in rest[valid_n + test_n:]:
            assigned[index] = "train"

    changed = True
    while changed:
        changed = False
        train_entities = set()
        train_relations = set()
        for index, (head, rel, tail) in enumerate(triples):
            if assigned[index] == "train":
                train_entities.add(head)
                train_entities.add(tail)
                train_relations.add(rel)
        for index, (head, rel, tail) in enumerate(triples):
            if assigned[index] in ("valid", "test") and (
                head not in train_entities or tail not in train_entities or rel not in train_relations
            ):
                assigned[index] = "train"
                changed = True

    if any(label is None for label in assigned):
        raise RuntimeError("a triple was left unassigned")
    return assigned


def relation_order(used):
    ordered = [name for name in REL_ORDER if name in used]
    ordered.extend(sorted(name for name in used if name not in ordered))
    return ordered


def write_split(directory: Path, triples, labels, assigned, entities, relations):
    directory.mkdir(parents=True, exist_ok=True)
    entity_id = {entity: index for index, entity in enumerate(entities)}
    relation_id = {relation: index for index, relation in enumerate(relations)}
    with (directory / "entities.dict").open("w", encoding="utf-8", newline="\n") as handle:
        for entity in entities:
            handle.write("%d\t%s\n" % (entity_id[entity], entity))
    with (directory / "relations.dict").open("w", encoding="utf-8", newline="\n") as handle:
        for relation in relations:
            handle.write("%d\t%s\n" % (relation_id[relation], relation))
    buckets = {"train": [], "valid": [], "test": []}
    for triple, label in zip(triples, assigned):
        buckets[label].append(triple)
    for name, rows in buckets.items():
        rows.sort()
        with (directory / ("%s.txt" % name)).open("w", encoding="utf-8", newline="\n") as handle:
            for head, rel, tail in rows:
                handle.write("%s\t%s\t%s\n" % (head, rel, tail))
    with (directory / "entity_labels.tsv").open("w", encoding="utf-8", newline="\n") as handle:
        handle.write("index\tid\tname\ttype\n")
        for entity in entities:
            name, kind = labels.get(entity, ("", ""))
            handle.write("%d\t%s\t%s\t%s\n" % (entity_id[entity], entity, name, kind))
    return buckets


def check_split(triples, assigned, buckets):
    train = set(buckets["train"])
    valid = set(buckets["valid"])
    test = set(buckets["test"])
    if train & valid or train & test or valid & test:
        raise RuntimeError("train, valid, and test overlap")
    if train | valid | test != set(triples):
        raise RuntimeError("split does not cover the unique triples")
    train_entities = {item for head, _rel, tail in train for item in (head, tail)}
    train_relations = {rel for _head, rel, _tail in train}
    for split_name in ("valid", "test"):
        for head, rel, tail in buckets[split_name]:
            if head not in train_entities or tail not in train_entities:
                raise RuntimeError("%s triple has an entity missing from train" % split_name)
            if rel not in train_relations:
                raise RuntimeError("%s triple has a relation missing from train" % split_name)
    del assigned


def read_back(directory: Path):
    """Read the files the way codes/run.py does after the utf-8 change."""
    entity2id = {}
    with (directory / "entities.dict").open(encoding="utf-8") as handle:
        for line in handle:
            index, entity = line.strip().split("\t")
            entity2id[entity] = int(index)
    relation2id = {}
    with (directory / "relations.dict").open(encoding="utf-8") as handle:
        for line in handle:
            index, relation = line.strip().split("\t")
            relation2id[relation] = int(index)
    if set(entity2id.values()) != set(range(len(entity2id))):
        raise RuntimeError("entity ids are not contiguous from 0")
    if set(relation2id.values()) != set(range(len(relation2id))):
        raise RuntimeError("relation ids are not contiguous from 0")
    counts = {}
    for name in ("train", "valid", "test"):
        count = 0
        with (directory / ("%s.txt" % name)).open(encoding="utf-8") as handle:
            for line in handle:
                head, rel, tail = line.strip().split("\t")
                if head not in entity2id or tail not in entity2id or rel not in relation2id:
                    raise RuntimeError("missing dictionary entry in %s" % name)
                count += 1
        counts[name] = count
    return len(entity2id), len(relation2id), counts


def write_readme(directory: Path, meta, buckets, relations):
    per_rel = []
    for relation in relations:
        counts = {name: sum(1 for row in buckets[name] if row[1] == relation) for name in ("train", "valid", "test")}
        per_rel.append((relation, counts))
    lines = [
        "CBDB core graph for KnowledgeGraphEmbedding (TransE, RotatE, ComplEx, DistMult, pRotatE).",
        "",
        "Source: data/kg_core/triples.csv",
        "Entity token: CBDB id. The same display name is not merged.",
        "Relation token: the 12 relation names. label and year are not part of the triple.",
        "Duplicate (head, relation, tail) rows are collapsed. head == tail is dropped.",
        "Raw rows: %d. Unique triples: %d. Collapsed duplicates: %d. Skipped head==tail or blank: %d."
        % (meta["raw"], sum(len(buckets[name]) for name in buckets), meta["duplicate"], meta["skipped"]),
        "",
        "Split seed: %d." % SEED,
        "About 10 percent valid and 10 percent test inside each relation.",
        "A triple stays in train when that is the only way for its entity or relation to be seen in train.",
        "Valid and test are therefore transductive: every entity and relation in them also occurs in train.",
        "",
        "train %d" % len(buckets["train"]),
        "valid %d" % len(buckets["valid"]),
        "test %d" % len(buckets["test"]),
        "",
        "relation\ttrain\tvalid\ttest",
    ]
    for relation, counts in per_rel:
        lines.append("%s\t%d\t%d\t%d" % (relation, counts["train"], counts["valid"], counts["test"]))
    lines.extend([
        "",
        "Files read by codes/run.py:",
        "  entities.dict     index, TAB, entity id",
        "  relations.dict    index, TAB, relation",
        "  train.txt valid.txt test.txt    head, TAB, relation, TAB, tail",
        "entity_labels.tsv is a name lookup. The trainer does not read it.",
        "",
        "From E:\\KnowledgeGraphEmbedding-master :",
        "",
        "python -u codes\\run.py --do_train --do_valid --do_test --data_path data\\cbdb --model TransE -n 128 -b 512 -d 200 -g 12.0 -adv -lr 0.0001 --max_steps 30000 --valid_steps 5000 -save models\\TransE_cbdb --test_batch_size 16",
        "",
        "python -u codes\\run.py --do_train --do_valid --do_test --data_path data\\cbdb --model RotatE -de -n 128 -b 512 -d 200 -g 12.0 -a 1.0 -adv -lr 0.0001 --max_steps 30000 --valid_steps 5000 -save models\\RotatE_cbdb --test_batch_size 16",
        "",
    ])
    (directory / "README.txt").write_text("\n".join(lines), encoding="utf-8")


def export(core: Path, destinations):
    triples, labels, meta = load_triples(core)
    assigned = split_triples(triples, SEED)
    used = {rel for _head, rel, _tail in triples}
    relations = relation_order(used)
    entities = sorted({item for head, _rel, tail in triples for item in (head, tail)})
    written = None
    for destination in destinations:
        buckets = write_split(destination, triples, labels, assigned, entities, relations)
        check_split(triples, assigned, buckets)
        read_back(destination)
        write_readme(destination, meta, buckets, relations)
        written = buckets
    return meta, written, len(entities), len(relations)


def main():
    here = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Export the core CBDB graph for KnowledgeGraphEmbedding.")
    parser.add_argument("--core", type=Path, default=here / "data" / "kg_core" / "triples.csv")
    parser.add_argument("--out", type=Path, default=here / "data" / "kge" / "cbdb")
    parser.add_argument("--kge", type=Path, default=Path(r"E:\KnowledgeGraphEmbedding-master\data\cbdb"))
    args = parser.parse_args()
    destinations = [args.out]
    if args.kge:
        destinations.append(args.kge)
    meta, buckets, nentity, nrelation = export(args.core, destinations)
    print("entities", nentity)
    print("relations", nrelation)
    print("raw", meta["raw"])
    print("duplicate", meta["duplicate"])
    print("skipped", meta["skipped"])
    for name in ("train", "valid", "test"):
        print(name, len(buckets[name]))
    for destination in destinations:
        print("wrote", destination)


if __name__ == "__main__":
    main()
