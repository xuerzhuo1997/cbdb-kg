# -*- coding: utf-8 -*-
"""
从 kg_cbdb 中筛选约 2 万条三元组。

重要性：人物在师从/交往/同僚网络中的度数，师从额外加权。
名额：在有社会关系且能归入朝代的人里，按各朝人数比例分配，朝内按分数取人。
"""

import csv
import json
import os
from collections import Counter, defaultdict

SRC = ""
OUT = ""
TRIPLES = ""
ENTITIES = ""
CORE_SIZE = 1200
TARGET = 20000

PROBE = (
    "孔子", "孟子", "老子", "庄子", "司马迁", "曹操", "诸葛亮", "刘备",
    "王羲之", "陶渊明", "李白", "杜甫", "白居易", "韩愈", "柳宗元",
    "魏征", "李世民", "欧阳修", "王安石", "司马光", "苏轼", "苏辙",
    "黄庭坚", "朱熹", "陆九渊", "岳飞", "辛弃疾", "陆游", "文天祥",
    "王守仁", "王阳明", "张居正", "顾炎武", "黄宗羲", "王夫之",
    "林则徐", "曾国藩", "李鸿章", "忽必烈", "耶律楚材",
)

HIGH_OFFICE = (
    "參知政事", "参知政事", "丞相", "宰相", "平章事",
    "樞密使", "枢密使", "大學士", "大学士", "同中書門下", "同中书门下",
)


def load_entities():
    ent = {}
    with open(ENTITIES, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            ent[r["id"]] = (r["name"], r["type"], r["subtype"])
    return ent


def year_of(text):
    if text is None or text == "":
        return None
    try:
        v = int(text)
    except ValueError:
        return None
    if v == 0 or v == -1:
        return None
    return v


def office_score(name, label):
    score = 0
    if label == "爵":
        score += 5
    if any(k in (name or "") for k in HIGH_OFFICE):
        score += 4
    if "翰林" in (name or ""):
        score += 3
    if label in ("職事官", "职事官", "帖職", "帖职"):
        score += 2
    if label == "差遣":
        score += 1
    return score


def hamilton(counts, seats):
    """各朝名额按人数最大余额法分配，且不超过该朝候选人数。"""
    total = sum(counts.values())
    if total == 0 or seats <= 0:
        return {}
    raw = {d: seats * n / total for d, n in counts.items()}
    quota = {d: min(n, int(raw[d])) for d, n in counts.items()}
    used = sum(quota.values())

    def room(d):
        return counts[d] - quota[d]

    while used < seats and any(room(d) > 0 for d in counts):
        cand = [d for d in counts if room(d) > 0]
        cand.sort(key=lambda d: (raw[d] - int(raw[d]), counts[d]), reverse=True)
        # 已经拿到整数部分的，余额用过一次后改看剩余人数，避免大朝重复独占
        picked = None
        for d in cand:
            if quota[d] == int(raw[d]) or quota[d] < int(raw[d]):
                picked = d
                break
        if picked is None:
            picked = cand[0]
        quota[picked] += 1
        used += 1
        raw[picked] -= 1  # 消耗一次余额优先级
    return {d: q for d, q in quota.items() if q > 0}


def dynasty_id(time_id, belongs, subtype):
    seen = set()
    cur = time_id
    while cur and cur not in seen:
        seen.add(cur)
        if subtype.get(cur) == "朝代":
            return cur
        parents = belongs.get(cur) or []
        if not parents:
            return None
        cur = parents[0]
    return None


def main(src=None, out=None):
    global SRC, OUT, TRIPLES, ENTITIES
    if src:
        SRC = src
    if out:
        OUT = out
    if not SRC or not OUT:
        raise SystemExit("需要 --full 和 --core")
    TRIPLES = os.path.join(SRC, "triples.csv")
    ENTITIES = os.path.join(SRC, "entities.csv")
    os.makedirs(OUT, exist_ok=True)
    ent = load_entities()
    subtype = {i: t[2] for i, t in ent.items()}
    name_of = {i: t[0] for i, t in ent.items()}

    print("第一遍：人物网络、朝代、本体父节点")
    belongs = defaultdict(list)
    neighbors = defaultdict(set)
    teachers = defaultdict(set)
    has_work = set()
    has_event = set()
    active = {}

    with open(TRIPLES, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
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

    person_dy = {}
    no_dy = 0
    for pid in neighbors:
        dy = dynasty_id(active.get(pid), belongs, subtype)
        if dy:
            person_dy[pid] = dy
        else:
            no_dy += 1

    score = {}
    degree = {}
    for pid in person_dy:
        degree[pid] = len(neighbors[pid])
        score[pid] = (
            degree[pid]
            + 3 * len(teachers[pid])
            + (2 if pid in has_work else 0)
            + (2 if pid in has_event else 0)
        )

    by_dy = defaultdict(list)
    for pid, dy in person_dy.items():
        by_dy[dy].append(pid)
    counts = {dy: len(v) for dy, v in by_dy.items()}
    quota = hamilton(counts, min(CORE_SIZE, len(person_dy)))

    core = {}
    for dy, q in quota.items():
        ranked = sorted(by_dy[dy], key=lambda p: (-score[p], -degree[p], p))
        for rank, pid in enumerate(ranked[:q], start=1):
            core[pid] = {
                "dynasty_id": dy,
                "dynasty": name_of.get(dy, dy),
                "rank": rank,
                "quota": q,
                "score": score[pid],
                "degree": degree[pid],
                "teachers": len(teachers[pid]),
                "work": int(pid in has_work),
                "event": int(pid in has_event),
            }

    print(f"候选 {len(person_dy)} 人，无朝代 {no_dy} 人，核心 {len(core)} 人")

    # 科举门的全部子孙术语，第二遍用来优先保留科举入仕
    keju_names = set()

    def ancestor_names(node):
        out = []
        stack = [node]
        seen = set()
        while stack:
            x = stack.pop()
            if x in seen:
                continue
            seen.add(x)
            out.append(name_of.get(x, ""))
            stack.extend(belongs.get(x, ()))
        return out

    print("第二遍：收集核心人物的三元组")
    buckets = defaultdict(list)  # pid -> list of rows
    belong_rows = []
    place_rows = []
    event_happen = []
    with open(TRIPLES, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            rel = r["relation"]
            if rel == "属于":
                belong_rows.append(r)
            elif rel == "隶属于" and r["head_type"] == "地理地点":
                place_rows.append(r)
            elif rel == "发生于":
                event_happen.append(r)
            elif r["head_id"] in core:
                buckets[r["head_id"]].append(r)

    def under_keju(term_id):
        return any(("科舉" in n) or ("科举" in n) for n in ancestor_names(term_id))

    selected = []
    kept_offices = set()  # (person, office_id)

    def add(row):
        # 头尾中文名相同不入库；上下级仍按实体 id 往上走。
        if (row.get("head_name") or "").strip() == (row.get("tail_name") or "").strip():
            return
        selected.append(row)

    for pid, rows in buckets.items():
        groups = defaultdict(list)
        for r in rows:
            groups[r["relation"]].append(r)

        if groups["活跃于"]:
            # 与定朝代时相同的那条
            prefer = [r for r in groups["活跃于"] if r["tail_id"] == active.get(pid)]
            add((prefer or groups["活跃于"])[0])

        if groups["籍贯"]:
            add(groups["籍贯"][0])

        offices = groups["任职"]
        posts = [r for r in offices if r["tail_type"] == "职官"]
        posts.sort(key=lambda r: (-office_score(r["tail_name"], r["label"]), year_of(r["year_start"]) is None, r["year_start"] or "9999"))
        # 职官、著作、入仕的限额用来把总数维持在约 2 万。交往收窄后，这三项相应放宽。
        kept_posts = posts[:5]
        kept_names = {r["tail_name"] for r in kept_posts}
        for r in kept_posts:
            add(r)
            kept_offices.add(r["tail_id"])

        places = [r for r in offices if r["tail_type"] == "地理地点" and r["label"] in kept_names]
        if places:
            places.sort(key=lambda r: (year_of(r["year_start"]) is None, r["year_start"] or "9999"))
            add(places[0])

        entries = [r for r in groups["参与"] if r["tail_type"] == "制度术语"]
        if entries:
            entries.sort(key=lambda r: (0 if under_keju(r["tail_id"]) else 1, r["tail_name"]))
            for r in entries[:2]:
                add(r)
        for r in groups["参与"]:
            if r["tail_type"] == "历史事件":
                add(r)

        works = list(groups["创作"])
        works.sort(key=lambda r: (0 if r["label"] == "撰著" else 1, r["tail_name"]))
        for r in works[:4]:
            add(r)

        for r in groups["隶属于"]:
            if r["tail_type"] == "组织机构":
                add(r)

        for r in groups["师从"] + groups["同僚"] + groups["亲属"]:
            if r["tail_id"] in core:
                add(r)

    # 交往限额：使总数接近 2 万
    jiaowang = []
    for pid, rows in buckets.items():
        for r in rows:
            if r["relation"] == "交往" and r["tail_id"] in core:
                jiaowang.append(r)

    def take_jiaowang(cap):
        per = defaultdict(list)
        for r in jiaowang:
            per[r["head_id"]].append(r)
        kept = []
        for pid, rows in per.items():
            rows.sort(key=lambda r: -score.get(r["tail_id"], 0))
            kept.extend(rows[:cap])
        return kept

    base_n = len(selected)
    # 预留闭合约 1500，先按这个选 cap，闭合一并算完后再微调
    chosen_cap = 8
    best = None
    for cap in range(0, 16):
        extra = take_jiaowang(cap)
        # 临时总数，闭合后会再长一截，cap 循环里用 base+extra 贴近 18500
        total_guess = base_n + len(extra)
        if best is None or abs(total_guess - 18500) < abs(best[0] - 18500):
            best = (total_guess, cap, extra)
        if total_guess >= 18500:
            break
    chosen_cap = best[1]
    for r in best[2]:
        add(r)

    used_times = set()
    used_terms = set()
    used_places = set()
    used_events = set()
    for r in selected:
        for key, bucket, typ in (
            ("tail_id", used_times, "时间"),
            ("time_id", used_times, "时间"),
            ("tail_id", used_terms, "制度术语"),
            ("tail_id", used_places, "地理地点"),
            ("tail_id", used_events, "历史事件"),
        ):
            i = r.get(key) or ""
            if i and ent.get(i, (None, None))[1] == typ:
                bucket.add(i)
        if r["head_type"] == "时间":
            used_times.add(r["head_id"])

    # 属于：时间链、制度术语链、已留职官的类别
    term_or_time = used_times | used_terms
    # 职官属于制度术语
    office_term = []
    belong_keep = []
    seen_bt = set()
    for r in belong_rows:
        h, t = r["head_id"], r["tail_id"]
        key = (h, t, r["label"])
        if key in seen_bt:
            continue
        if h in term_or_time or t in term_or_time:
            # 只沿用到的节点向上，下面统一走祖先
            pass
        if r["head_type"] == "职官" and h in kept_offices:
            office_term.append(r)
            seen_bt.add(key)

    def climb(starts):
        rows = []
        stack = list(starts)
        seen = set()
        index = defaultdict(list)
        for r in belong_rows:
            index[r["head_id"]].append(r)
        while stack:
            x = stack.pop()
            if x in seen:
                continue
            seen.add(x)
            for r in index.get(x, ()):
                rows.append(r)
                stack.append(r["tail_id"])
                if ent.get(r["tail_id"], (None, None))[1] == "时间":
                    used_times.add(r["tail_id"])
                if ent.get(r["tail_id"], (None, None))[1] == "制度术语":
                    used_terms.add(r["tail_id"])
        return rows

    for r in climb(used_times | used_terms):
        add(r)
    for r in office_term:
        add(r)
        if ent.get(r["tail_id"], (None, None))[1] == "制度术语":
            used_terms.add(r["tail_id"])
    for r in climb(used_terms):
        add(r)

    # 政区向上两级
    children = defaultdict(list)
    for r in place_rows:
        children[r["head_id"]].append(r)
    frontier = set(used_places)
    for _depth in range(2):
        nxt = set()
        for pid in frontier:
            for r in children.get(pid, ()):
                add(r)
                nxt.add(r["tail_id"])
                used_places.add(r["tail_id"])
        frontier = nxt

    for r in event_happen:
        if r["head_id"] in used_events:
            add(r)

    # 去重
    uniq = []
    seen = set()
    for r in selected:
        key = (
            r["head_id"], r["relation"], r["tail_id"], r["label"],
            r["time_id"], r["year_start"], r["year_end"], r["tertiary_id"],
        )
        if key in seen:
            continue
        seen.add(key)
        uniq.append(r)
    selected = uniq
    from cbdb_kg.dedupe import dedupe_rows, write_three
    selected = dedupe_rows(selected)

    # 只保留出现过的实体
    used_ids = set()
    for r in selected:
        for k in ("head_id", "tail_id", "time_id", "tertiary_id"):
            if r.get(k):
                used_ids.add(r[k])

    rel_n = Counter(r["relation"] for r in selected)
    pair_n = Counter((r["relation"], r["head_type"], r["tail_type"]) for r in selected)
    ent_n = Counter(ent[i][1] for i in used_ids if i in ent)

    # 核心人物弱连通分量（用最终留下的人物边）
    parent = {pid: pid for pid in core}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for r in selected:
        if r["relation"] in ("师从", "交往", "同僚", "亲属") and r["head_id"] in core and r["tail_id"] in core:
            union(r["head_id"], r["tail_id"])
    comp = Counter(find(pid) for pid in core)
    # 朝内最大分量
    dy_comp = {}
    for dy in quota:
        members = [pid for pid, info in core.items() if info["dynasty_id"] == dy]
        if not members:
            continue
        c = Counter(find(pid) for pid in members)
        dy_comp[name_of.get(dy, dy)] = {
            "people": len(members),
            "components": len(c),
            "largest": c.most_common(1)[0][1],
        }

    fields = list(selected[0].keys()) if selected else []
    with open(os.path.join(OUT, "triples.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(selected)
    write_three(os.path.join(OUT, "\u4e09\u5143\u7ec4.csv"), selected)
    with open(os.path.join(OUT, "entities.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "name", "type", "subtype"])
        rows = []
        for i in used_ids:
            if i in ent:
                rows.append((i, ent[i][0], ent[i][1], ent[i][2]))
        for row in sorted(rows, key=lambda x: (x[2], x[0])):
            w.writerow(row)
    with open(os.path.join(OUT, "core_people.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "name", "dynasty", "degree", "teacher_links", "has_work", "has_event", "score", "dynasty_rank", "dynasty_quota"])
        people_rows = []
        for pid, info in core.items():
            people_rows.append((
                pid, name_of.get(pid, ""), info["dynasty"], info["degree"], info["teachers"],
                info["work"], info["event"], info["score"], info["rank"], info["quota"],
            ))
        people_rows.sort(key=lambda x: (-x[7], x[2], x[0]))
        w.writerows(people_rows)
    with open(os.path.join(OUT, "stats.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["kind", "name", "head_type", "tail_type", "count"])
        for typ, n in ent_n.most_common():
            w.writerow(["entity", typ, "", "", n])
        for rel, n in rel_n.most_common():
            w.writerow(["relation", rel, "", "", n])
        for (rel, ht, tt), n in sorted(pair_n.items(), key=lambda kv: -kv[1]):
            w.writerow(["triple_type", rel, ht, tt, n])

    # 核对名单与各朝前五
    by_name = defaultdict(list)
    for pid in person_dy:
        by_name[name_of.get(pid, "")].append(pid)

    def pack_person(pid):
        dy = person_dy.get(pid)
        info = core.get(pid)
        return {
            "id": pid,
            "name": name_of.get(pid, ""),
            "dynasty": name_of.get(dy, ""),
            "degree": degree.get(pid, 0),
            "score": score.get(pid, 0),
            "in_core": pid in core,
            "dynasty_rank": None if not info else info["rank"],
        }

    try:
        from opencc import OpenCC
        to_s = OpenCC("t2s").convert
        to_t = OpenCC("s2t").convert
    except Exception:
        to_s = lambda s: s
        to_t = lambda s: s

    probe_out = []
    for nm in PROBE:
        ids = by_name.get(nm) or by_name.get(to_s(nm)) or by_name.get(to_t(nm)) or []
        if not ids:
            probe_out.append({"name": nm, "found": False})
            continue
        best = max(ids, key=lambda p: (score.get(p, -1), degree.get(p, 0)))
        item = pack_person(best)
        item["found"] = True
        item["homonyms"] = len(ids)
        probe_out.append(item)

    top_global = [pack_person(pid) for pid, _s in sorted(score.items(), key=lambda kv: -kv[1])[:25]]
    quota_rows = []
    for dy, q in sorted(quota.items(), key=lambda kv: -kv[1]):
        ranked = sorted(by_dy[dy], key=lambda p: -score[p])
        quota_rows.append({
            "dynasty": name_of.get(dy, dy),
            "eligible": counts[dy],
            "quota": q,
            "share": round(counts[dy] / len(person_dy), 4),
            "top": [name_of.get(p, p) for p in ranked[:5]],
        })

    summary = {
        "eligible": len(person_dy),
        "no_dynasty": no_dy,
        "core": len(core),
        "triples": len(selected),
        "jiaowang_cap": chosen_cap,
        "base_before_jiaowang": base_n,
        "entities": len(used_ids),
        "relation_counts": dict(rel_n),
        "entity_counts": dict(ent_n),
        "components": len(comp),
        "largest_component": comp.most_common(1)[0][1] if comp else 0,
        "dynasty_components": dy_comp,
        "quota": quota_rows,
        "top_global": top_global,
        "probe": probe_out,
        "formula": "s(p)=d(p)+3*d_teacher(p)+2*has_work+2*has_event",
    }
    with open(os.path.join(OUT, "selection_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(f"三元组 {len(selected)}  交往上限 {chosen_cap}  实体 {len(used_ids)}")
    print("关系", dict(rel_n))
    print("完成", OUT)


if __name__ == "__main__":
    raise SystemExit("请使用 python -m cbdb_kg")
