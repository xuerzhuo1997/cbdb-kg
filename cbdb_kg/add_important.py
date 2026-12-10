# -*- coding: utf-8 -*-
"""把制度上或正史专篇上重要、但没进1200人的人，从全量图谱补进核心。

人选见 coverage.py。不新写事实。三元组都来自已经抽出的全量表。
"""
import csv
import os
from collections import Counter, defaultdict
from pathlib import Path

from cbdb_kg.coverage import eligible
from cbdb_kg.select_core import TARGET, dynasty_id, office_score, year_of

ROOT = Path(__file__).resolve().parents[1]
SOCIAL = ("师从", "同僚", "亲属", "交往")
JIAO_CAP = 8

def reason_of(pid, reasons):
    return "、".join(sorted(reasons.get(pid) or ()))


def key_of(row):
    return (
        row["head_id"], row["relation"], row["tail_id"], row.get("label") or "",
        row.get("time_id") or "", row.get("year_start") or "", row.get("year_end") or "",
        row.get("tertiary_id") or "",
    )


def ancestor_names(node, belongs, name_of):
    out = []
    stack = [node]
    seen = set()
    while stack:
        cur = stack.pop()
        if cur in seen:
            continue
        seen.add(cur)
        out.append(name_of.get(cur, ""))
        stack.extend(belongs.get(cur, ()))
    return out


def under_keju(term_id, belongs, name_of):
    return any(("科舉" in n) or ("科举" in n) for n in ancestor_names(term_id, belongs, name_of))


def select_outgoing(pid, rows, active_tail, allowed, belongs, name_of):
    groups = defaultdict(list)
    for row in rows:
        if row["head_id"] == pid:
            groups[row["relation"]].append(row)
    chosen = []
    kept_offices = set()

    def add(row):
        chosen.append(row)

    if groups["活跃于"]:
        prefer = [r for r in groups["活跃于"] if r["tail_id"] == active_tail]
        add((prefer or groups["活跃于"])[0])

    if groups["籍贯"]:
        add(groups["籍贯"][0])

    posts = [r for r in groups["任职"] if r["tail_type"] == "职官"]
    posts.sort(key=lambda r: (
        -office_score(r["tail_name"], r["label"]),
        year_of(r["year_start"]) is None,
        r["year_start"] or "9999",
    ))
    kept_posts = posts[:5]
    kept_names = {r["tail_name"] for r in kept_posts}
    for row in kept_posts:
        add(row)
        kept_offices.add(row["tail_id"])

    places = [r for r in groups["任职"] if r["tail_type"] == "地理地点" and r["label"] in kept_names]
    if places:
        places.sort(key=lambda r: (year_of(r["year_start"]) is None, r["year_start"] or "9999"))
        add(places[0])

    entries = [r for r in groups["参与"] if r["tail_type"] == "制度术语"]
    if entries:
        entries.sort(key=lambda r: (0 if under_keju(r["tail_id"], belongs, name_of) else 1, r["tail_name"]))
        for row in entries[:2]:
            add(row)
    for row in groups["参与"]:
        if row["tail_type"] == "历史事件":
            add(row)

    works = list(groups["创作"])
    works.sort(key=lambda r: (0 if r["label"] == "撰著" else 1, r["tail_name"]))
    for row in works[:4]:
        add(row)

    for row in groups["隶属于"]:
        if row["tail_type"] == "组织机构":
            add(row)

    for relation in ("师从", "同僚", "亲属"):
        for row in groups[relation]:
            if row["tail_id"] in allowed:
                add(row)

    talk = [r for r in groups["交往"] if r["tail_id"] in allowed]
    talk.sort(key=lambda r: r["tail_id"])
    for row in talk[:JIAO_CAP]:
        add(row)
    return chosen, kept_offices


def main(full, core):
    full = Path(full)
    core = Path(core)
    people_path = core / "core_people.csv"
    core_ids = set()
    score = {}
    with people_path.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            core_ids.add(row["id"])
            score[row["id"]] = int(row["score"] or 0)

    print("补入规则：庙号或皇帝，或二十四史专篇。不用名单。", flush=True)
    reasons, _chapters = eligible()
    print("规则命中 %d 人" % len(reasons), flush=True)
    targets = [pid for pid in reasons if pid not in core_ids]
    allowed = set(core_ids) | set(targets)

    entities = {}
    with (full / "entities.csv").open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            entities[row["id"]] = (row["name"], row["type"], row["subtype"])
    missing_ids = [pid for pid in targets if pid not in entities]
    targets = [pid for pid in targets if pid in entities]
    allowed = set(core_ids) | set(targets)
    target_set = set(targets)
    name_of = {i: t[0] for i, t in entities.items()}
    subtype = {i: t[2] for i, t in entities.items()}

    print("读取全量三元组，只留下补入人选和闭合要用的边", flush=True)
    buckets = defaultdict(list)
    incoming = defaultdict(list)
    belongs = defaultdict(list)
    belong_rows = []
    place_rows = []
    event_rows = []
    active = {}
    with (full / "triples.csv").open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            relation = row["relation"]
            head, tail = row["head_id"], row["tail_id"]
            if relation == "属于":
                belongs[head].append(tail)
                belong_rows.append(row)
            elif relation == "隶属于" and row["head_type"] == "地理地点":
                place_rows.append(row)
            elif relation == "发生于":
                event_rows.append(row)
            if head in target_set:
                buckets[head].append(row)
                if relation == "活跃于":
                    active[head] = tail
            elif relation in SOCIAL and tail in target_set and head in allowed:
                incoming[tail].append(row)

    for pid, tail in list(active.items()):
        if dynasty_id(tail, belongs, subtype) is None:
            for row in buckets[pid]:
                if row["relation"] == "活跃于" and dynasty_id(row["tail_id"], belongs, subtype):
                    active[pid] = row["tail_id"]
                    break

    existing = []
    seen = set()
    fields = None
    with (core / "triples.csv").open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        fields = list(reader.fieldnames)
        for row in reader:
            row["origin"] = row.get("origin") or "筛选"
            if row["origin"] == "补入":
                continue
            if (row.get("head_name") or "").strip() == (row.get("tail_name") or "").strip():
                continue
            existing.append(row)
            seen.add(key_of(row))
    if "origin" not in fields:
        fields.append("origin")

    def rank_key(pid):
        flags = reasons.get(pid) or ()
        emp = any(x.startswith("庙号") or x.startswith("身份") for x in flags)
        text = " ".join(flags)
        if "本纪" in text or "帝纪" in text:
            chapter = 3
        elif "世家" in text:
            chapter = 2
        elif any(x.startswith("二十四史") for x in flags):
            chapter = 1
        else:
            chapter = 0
        social = 0
        for row in buckets[pid]:
            if row["relation"] in SOCIAL and row["tail_id"] in core_ids:
                social += 1
        for row in incoming[pid]:
            if row["head_id"] in core_ids:
                social += 1
        return (-int(emp), -chapter, -social, pid)

    n_pool = len(targets)
    targets.sort(key=rank_key)
    allowed = set(core_ids) | set(targets)
    print("1200人边 %d，补入名额约到 %d" % (len(existing), TARGET), flush=True)

    added = []
    kept_offices = set()
    per_person = Counter()

    def push(row):
        if (row.get("head_name") or "").strip() == (row.get("tail_name") or "").strip():
            return False
        token = key_of(row)
        if token in seen:
            return False
        seen.add(token)
        row = dict(row)
        row["origin"] = "补入"
        added.append(row)
        return True

    room_before_close = max(0, TARGET - 400)
    for pid in targets:
        if len(existing) + len(added) >= room_before_close:
            break
        chosen, offices = select_outgoing(
            pid, buckets[pid], active.get(pid), allowed, belongs, name_of
        )
        kept_offices |= offices
        for row in chosen:
            if push(row):
                per_person[pid] += 1
        incoming_rows = [r for r in incoming[pid] if r["relation"] in ("师从", "同僚", "亲属")]
        talks = [r for r in incoming[pid] if r["relation"] == "交往"]
        talks.sort(key=lambda r: (-score.get(r["head_id"], 0), r["head_id"]))
        for row in incoming_rows + talks[:JIAO_CAP]:
            if push(row):
                per_person[pid] += 1

    used_times, used_terms, used_places, used_events = set(), set(), set(), set()
    for row in added:
        for field, bucket, typ in (
            ("tail_id", used_times, "时间"),
            ("time_id", used_times, "时间"),
            ("tail_id", used_terms, "制度术语"),
            ("tail_id", used_places, "地理地点"),
            ("tail_id", used_events, "历史事件"),
        ):
            ident = row.get(field) or ""
            if ident and entities.get(ident, (None, None))[1] == typ:
                bucket.add(ident)

    def climb(starts):
        found = []
        stack = list(starts)
        walked = set()
        index = defaultdict(list)
        for row in belong_rows:
            index[row["head_id"]].append(row)
        while stack:
            cur = stack.pop()
            if cur in walked:
                continue
            walked.add(cur)
            for row in index.get(cur, ()):
                found.append(row)
                stack.append(row["tail_id"])
                if entities.get(row["tail_id"], (None, None))[1] == "时间":
                    used_times.add(row["tail_id"])
                if entities.get(row["tail_id"], (None, None))[1] == "制度术语":
                    used_terms.add(row["tail_id"])
        return found

    for row in climb(used_times | used_terms):
        push(row)
    for row in belong_rows:
        if row["head_type"] == "职官" and row["head_id"] in kept_offices:
            if push(row) and entities.get(row["tail_id"], (None, None))[1] == "制度术语":
                used_terms.add(row["tail_id"])
    for row in climb(used_terms):
        push(row)

    children = defaultdict(list)
    for row in place_rows:
        children[row["head_id"]].append(row)
    frontier = set(used_places)
    for _depth in range(2):
        nxt = set()
        for pid in frontier:
            for row in children.get(pid, ()):
                push(row)
                nxt.add(row["tail_id"])
                used_places.add(row["tail_id"])
        frontier = nxt
    for row in event_rows:
        if row["head_id"] in used_events:
            push(row)

    from cbdb_kg.dedupe import dedupe_rows, write_three
    final = dedupe_rows(existing + added)
    if len(final) > TARGET:
        base = [row for row in final if row.get("origin") != "补入"]
        extra = [row for row in final if row.get("origin") == "补入"]
        final = base + extra[: max(0, TARGET - len(base))]
    per_person = Counter()
    kept_targets = []
    seen_pid = set()
    for row in final:
        if row.get("origin") != "补入":
            continue
        for pid in (row.get("head_id"), row.get("tail_id")):
            if pid in target_set and pid not in seen_pid:
                seen_pid.add(pid)
                kept_targets.append(pid)
            if pid in target_set:
                per_person[pid] += 1
    targets = kept_targets
    tmp = core / "triples.csv.tmp"
    with tmp.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(final)
    os.replace(tmp, core / "triples.csv")
    three_path = core / "\u4e09\u5143\u7ec4.csv"
    try:
        write_three(three_path, final)
    except PermissionError:
        write_three(core / "triples_three.csv", final)

    core_ent = {}
    with (core / "entities.csv").open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            core_ent[row["id"]] = (row["name"], row["type"], row["subtype"])
    used_ids = set()
    for row in final:
        for field in ("head_id", "tail_id", "time_id", "tertiary_id"):
            if row.get(field):
                used_ids.add(row[field])
    for ident in used_ids:
        if ident not in core_ent and ident in entities:
            core_ent[ident] = entities[ident]
    tmp = core / "entities.csv.tmp"
    with tmp.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["id", "name", "type", "subtype"])
        for ident, (name, typ, sub) in sorted(core_ent.items(), key=lambda kv: (kv[1][1], kv[0])):
            if ident in used_ids:
                writer.writerow([ident, name, typ, sub])
    os.replace(tmp, core / "entities.csv")

    rel_n = Counter(row["relation"] for row in final)
    origin_n = Counter(row["origin"] for row in final)
    ent_n = Counter(core_ent[i][1] for i in used_ids if i in core_ent)
    pair_n = Counter((row["relation"], row["head_type"], row["tail_type"]) for row in final)
    with (core / "stats.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["kind", "name", "head_type", "tail_type", "count"])
        for typ, count in ent_n.most_common():
            writer.writerow(["entity", typ, "", "", count])
        for rel, count in rel_n.most_common():
            writer.writerow(["relation", rel, "", "", count])
        for (rel, head_type, tail_type), count in sorted(pair_n.items(), key=lambda kv: -kv[1]):
            writer.writerow(["triple_type", rel, head_type, tail_type, count])
        for origin, count in origin_n.most_common():
            writer.writerow(["origin", origin, "", "", count])

    lines = [
        "覆盖重要性与核心筛选不是同一个分数。",
        "补入人选满足下面两条至少一条。庙号：别名类型码14。皇帝：身份说明含皇帝。二十四史专篇：维基文库二十四史目录里，篇名是人名加本纪、世家、列传或传；类传不收；合传按能唯一对上的人名切开。人名对原库本名、别名和中文维基百科条目标题，对不上唯一编号的不收。目录冻结在 sources/二十四史目录.json。",
        "核心规模按算法取约 %d 条：先保留1200人筛选边，剩余名额给两条规则命中且不在1200人里的人。这些人按是否庙号或皇帝、专篇体裁（本纪、世家先于列传）、与1200人的社会边排序，依次复制边，人名三元组去重后不超过 %d。" % (TARGET, TARGET),
        "人必须不在原来的1200人里。三元组全部来自全量表，每人沿用核心的限额：一条活跃于、一条籍贯、最多五个职官、一条任职地、两条制度术语、全部历史事件、最多四部著作、全部组织。",
        "师从、同僚、亲属只保留另一端已经在核心或本批补入名单里的边。从该人指出的交往最多8条，别人指向该人的交往再最多8条。方向仍是原表的方向。",
        "库里没有唯一编号的不补。大模型写出来的句子也不写入这张表。",
        "",
        "规则命中 %d" % len(reasons),
        "其中不在1200人内、全量有实体 %d" % n_pool,
        "本批实际写入 %d 人、%d 条补入边" % (len(targets), origin_n.get("补入", 0)),
        "新增三元组 %d" % len(added),
        "核心三元组合计 %d" % len(final),
        "实体合计 %d" % sum(ent_n.values()),
        "",
    ]
    for pid in sorted(targets, key=lambda i: (-per_person[i], i)):
        lines.append("%s\t%s\t%s\t新增%d" % (
            pid, name_of.get(pid, ""), reason_of(pid, reasons), per_person[pid]
        ))
    if missing_ids:
        lines.append("")
        lines.append("编号不在全量实体中，未补：")
        lines.extend(missing_ids)
    report = ROOT / "notes" / "重要实体补入.txt"
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("新增", len(added), "合计", len(final), "说明", report)


if __name__ == "__main__":
    main(ROOT / "data" / "kg_full", ROOT / "data" / "kg_core")
