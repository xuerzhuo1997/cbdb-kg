# -*- coding: utf-8 -*-
import json, re, sqlite3
from collections import defaultdict
from pathlib import Path
from opencc import OpenCC

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "cbdb_20261107.sqlite3"
TOC = ROOT / "sources" / "\u4e8c\u5341\u56db\u53f2\u76ee\u5f55.json"
NUM = "\u96f6\u3007\u4e00\u4e8c\u4e09\u56db\u4e94\u516d\u4e03\u516b\u4e5d\u5341\u767e\u53430-9"

HISTORIES = (
    "\u53f2\u8a18", "\u6f22\u66f8", "\u5f8c\u6f22\u66f8", "\u4e09\u570b\u5fd7", "\u6649\u66f8",
    "\u5b8b\u66f8", "\u5357\u9f4a\u66f8", "\u6881\u66f8", "\u9673\u66f8", "\u9b4f\u66f8",
    "\u5317\u9f4a\u66f8", "\u5468\u66f8", "\u968b\u66f8", "\u5357\u53f2", "\u5317\u53f2",
    "\u820a\u5510\u66f8", "\u65b0\u5510\u66f8", "\u820a\u4e94\u4ee3\u53f2", "\u65b0\u4e94\u4ee3\u53f2",
    "\u5b8b\u53f2", "\u907c\u53f2", "\u91d1\u53f2", "\u5143\u53f2", "\u660e\u53f2",
)
CLASS_BIO = frozenset(x.strip() for x in """
\u4e94\u5e1d \u590f \u6bb7 \u5468 \u79e6 \u5916\u621a \u5faa\u540f \u9177\u540f \u5112\u6797 \u6587\u82d1 \u6587\u5b66
\u6e38\u4fa0 \u4f7a\u5e78 \u6ed1\u7a3d \u65e5\u8005 \u9f9c\u7b56 \u8ca8\u6b96 \u5308\u5974 \u5357\u8d8a \u6771\u8d8a
\u671d\u9bae \u897f\u5357\u5937 \u5927\u5b9b \u897f\u57df \u5357\u883b \u6771\u5937 \u897f\u7f8c \u5317\u72c4
\u5410\u756a \u5916\u570b \u5217\u5973 \u5ba6\u8005 \u5ba6\u5b98 \u96b1\u9038 \u9038\u6c11 \u7368\u884c \u65b9\u8853
\u85dd\u8853 \u65b9\u6280 \u5fe0\u7fa9 \u5b5d\u7fa9 \u5b5d\u53cb \u53db\u81e3 \u9006\u81e3 \u599e\u81e3 \u8cb3\u81e3
\u592a\u53f2\u516c\u81ea\u5e8f \u5f8c\u5983 \u5b97\u5ba4 \u8af8\u738b \u8af8\u5b50 \u5f0f\u81e3 \u6069\u5e78
\u7687\u540e \u5e8a\u8005 \u8655\u58eb \u6b62\u8db3 \u826f\u540f \u9ad8\u9038 \u5b5d\u884c \u5b5d\u7fa9 \u513a\u81e3
\u95d5\u5b98 \u65b9\u4f0e \u8853\u85dd \u56db\u5937 \u8af8\u5937 \u9ee8\u92fa \u4ef2\u5c3c\u5f1f\u5b50 \u523a\u5ba2
\u4e94\u5b97 \u4e09\u738b \u5b5d\u611f \u7bc0\u7fa9 \u9038\u58eb \u4e8c\u51f6 \u7d22\u76e7 \u5937\u883b \u6c0f\u80e4
\u80fd\u540f \u5353\u884c \u65b9\u6280 \u4f36\u5b98 \u599e\u81e3 \u9006\u81e3 \u8aa0\u7bc0 \u6b7b\u7bc0 \u6b7b\u4e8b
\u4e00\u884c \u7fa9\u5152 \u5bb6\u4eba \u96dc\u50b3 \u513a\u507d \u4e16\u8972 \u5e8f\u50b3 \u5e8f\u8a00
\u6587\u5b78\u4e0a \u6587\u5b78\u4e0b \u5112\u6797\u4e0a \u5112\u6797\u4e0b \u5f8c\u5983\u4e0a \u5f8c\u5983\u4e0b
\u85dd\u8853\u4e0a \u85dd\u8853\u4e0b \u5357\u883b\u897f\u5357\u5937 \u70cf\u6853\u9bae\u5351 \u7687\u540e\u7d00
\u5149\u6b66\u5341\u738b \u6b66\u4e94\u5b50 \u9ad8\u4e94\u738b \u6587\u4e09\u738b \u666f\u5341\u4e09\u738b
\u5ba3\u5143\u516d\u738b \u6587\u56db\u5b50 \u9b4f\u8af8\u5b97\u5ba4 \u9f4a\u5b97\u5ba4\u8af8\u738b
\u5468\u5b97\u5ba4 \u968b\u5b97\u5ba4\u8af8\u738b \u5916\u621a\u4e0a \u5916\u621a\u4e0b
""".split())

def t2s(text, cc=None):
    cc = cc or OpenCC("t2s")
    return cc.convert(text or "")

def clean_wiki(text):
    text = re.sub(r"-\{([^}|]+)(?:\|[^}]+)?\}-", r"\1", text or "")
    text = re.sub(r"'{2,}", "", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\{\{[^}]*\}\}", "", text)
    return text

def _normalize_toc_line(line):
    line = line.strip()
    if line.startswith("#"):
        line = line[1:].strip()
    elif line.startswith("*"):
        line = line[1:].strip()
    else:
        return ""
    line = re.sub(r"\[\[(?:[^\]|]+\|)?([^\]]+)\]\]", r"\1", line)
    line = clean_wiki(line)
    line = re.sub(r"^[\*\#]+\s*", "", line)
    line = re.sub(r"\s+", " ", line).strip()
    if re.search(r"(\u8f09\u8a18|\u8f7d\u8bb0)", line):
        return ""
    if re.search(r"(\u5fd7\u7b2c|\u8868\u7b2c|[\u66f8\u4e66]\u7b2c|\u5730\u7406\u5fd7|\u767e\u5b98\u5fd7)", line) and not re.search(r"(\u672c[\u7d00\u7eaa]|\u5e1d[\u7d00\u7eaa]|\u4e16\u5bb6|\u5217[\u50b3\u4f20])", line):
        return ""
    return line

def titles_from_wikitext_sections(text):
    titles = []
    keep = False
    for raw in (text or "").splitlines():
        heading = re.match(r"^(=+)\s*(.+?)\s*\1\s*$", raw.strip())
        if heading:
            name = re.sub(r"\s+", "", clean_wiki(heading.group(2)))
            skip_heads = (
                "\u5fd7", "\u8868", "\u66f8", "\u4e66", "\u8f09\u8a18", "\u8f7d\u8bb0",
                "\u56db\u5eab\u5168\u66f8", "\u5168\u89bd", "\u9644\u9304", "\u9644\u5f55",
                "\u8003", "\u76f8\u95dc\u6587\u737b", "\u76f8\u5173\u6587\u732e",
            )
            if name in skip_heads or name.startswith("\u5fd7") or "\u8f09\u8a18" in name or "\u8f7d\u8bb0" in name:
                keep = False
            elif re.search(r"(\u672c[\u7d00\u7eaa]|\u5e1d[\u7d00\u7eaa]|\u4e16\u5bb6|\u5217[\u50b3\u4f20]|[\u50b3\u4f20]|[\u7d00\u7eaa]|[\u66f8\u4e66])", name):
                keep = True
            else:
                keep = False
            continue
        if not keep:
            continue
        line = _normalize_toc_line(raw)
        if line:
            titles.append(line)
    if titles:
        return titles
    for raw in (text or "").splitlines():
        line = _normalize_toc_line(raw)
        if line and re.search(r"(\u672c[\u7d00\u7eaa]|\u5e1d[\u7d00\u7eaa]|\u4e16\u5bb6|\u5217[\u50b3\u4f20]|[\u50b3\u4f20]|[\u7d00\u7eaa])", line):
            titles.append(line)
    return titles

def load_toc():
    if not TOC.exists():
        return {}
    data = json.loads(TOC.read_text(encoding="utf-8"))
    if any((v.get("titles") or []) for v in data.values()):
        return data
    return {}

def chapter_subject(title):
    line = clean_wiki(title)
    line = re.sub(r"[\u9b4f\u8700\u5433]\u66f8[%s]+" % NUM, "", line)
    line = re.sub(r"[\u6881\u5510\u6649\u6f22\u5468]\u66f8[%s]+" % NUM, "", line)
    line = re.sub(r"\u5377[%s]+[\u4e0a\u4e2d\u4e0b]?" % NUM, "", line)
    line = line.replace("\u00b7", " ").replace("\u2022", " ").replace("\uff0e", " ")
    line = re.sub(r"\s+", " ", line).strip()
    if line in ("\u5e8f\u7d00", "\u5e8f\u7eaa", "\u81ea\u5e8f", "\u592a\u53f2\u516c\u81ea\u5e8f", "\u654d\u50b3", "\u53d9\u4f20", "\u570b\u8a9e\u89e3"):
        return ""
    compact = re.sub(r"\s+", "", line)
    m = re.search(r"(?:\u672c[\u7d00\u7eaa]|\u5e1d[\u7d00\u7eaa]|\u5217[\u50b3\u4f20]|\u4e16\u5bb6)\u7b2c[%s]+[:\uff1a\s]*(.*)$" % NUM, line)
    if m and m.group(1).strip():
        rest = re.sub(r"[\u4e0a\u4e2d\u4e0b]$", "", m.group(1).strip())
        return rest.strip()
    m = re.search(r"(?:\u672c[\u7d00\u7eaa]|\u5e1d[\u7d00\u7eaa]|\u5217[\u50b3\u4f20]|\u4e16\u5bb6)\u7b2c[%s]+[:\uff1a]?(.*)$" % NUM, compact)
    if m and m.group(1).strip():
        rest = re.sub(r"[\u4e0a\u4e2d\u4e0b]$", "", m.group(1))
        return rest.strip()
    compact = re.sub(r"\u7b2c[%s]+$" % NUM, "", compact)
    compact = re.sub(r"[\u4e0a\u4e2d\u4e0b]$", "", compact)
    if compact in ("\u672c\u7eaa", "\u672c\u7d00", "\u4e16\u5bb6", "\u5217\u4f20", "\u5217\u50b3", "\u5e1d\u7eaa", "\u5e1d\u7d00", "\u4f20", "\u50b3", "\u7eaa", "\u7d00"):
        return ""
    for suffix in ("\u672c\u7eaa", "\u672c\u7d00", "\u4e16\u5bb6", "\u5217\u4f20", "\u5217\u50b3", "\u5e1d\u7eaa", "\u5e1d\u7d00"):
        if compact.endswith(suffix) and len(compact) > len(suffix):
            return compact[:-len(suffix)].strip()
    if compact.endswith("\u4f20") and len(compact) > 1:
        return compact[:-1].strip()
    if compact.endswith("\u50b3") and len(compact) > 1:
        return compact[:-1].strip()
    if compact.endswith("\u7eaa") and len(compact) > 1:
        return compact[:-1].strip()
    if compact.endswith("\u7d00") and len(compact) > 1:
        return compact[:-1].strip()
    return ""

def load_name_index(cur, cc):
    persons = {}
    for pid, name in cur.execute("SELECT c_personid, c_name_chn FROM BIOG_MAIN"):
        if name:
            persons[pid] = name
    merge_to = {}
    for keep, src in cur.execute("SELECT c_personid, c_merged_from_personid FROM MERGED_PERSON_DATA"):
        if src and keep and src != keep and keep in persons:
            merge_to[src] = keep
    def resolve(pid):
        seen = set()
        while pid in merge_to and pid not in seen:
            seen.add(pid)
            pid = merge_to[pid]
        return pid if pid in persons else None
    index = defaultdict(set)
    def add(name, pid, convert=False):
        kept = resolve(pid)
        if kept and name:
            ident = "P%s" % kept
            index[name].add(ident)
            if convert:
                simple = t2s(name, cc)
                if simple != name:
                    index[simple].add(ident)
    for pid, name in persons.items():
        add(name, pid)
    for pid, alt in cur.execute(
        "SELECT c_personid, c_alt_name_chn FROM ALTNAME_DATA WHERE length(c_alt_name_chn) BETWEEN 2 AND 8"
    ):
        add(alt, pid)
    wiki_ids = [row[0] for row in cur.execute(
        "SELECT c_textid FROM TEXT_CODES WHERE c_title_chn LIKE '%\u4e2d\u6587\u7dad\u57fa\u767e\u79d1%'"
    )]
    if wiki_ids:
        q = "SELECT c_personid, c_pages FROM BIOG_SOURCE_DATA WHERE c_textid IN (%s)" % ",".join("?" * len(wiki_ids))
        for pid, pages in cur.execute(q, wiki_ids):
            if pages:
                add(pages.split("/")[-1].strip(), pid, convert=True)
    return index

def lookup(index, name):
    ids = index.get(name)
    if ids and len(ids) == 1:
        return next(iter(ids))
    return None

def greedy_split(name, index, skip):
    found = []
    rest = name
    while rest:
        if rest in skip:
            return []
        hit = None
        for length in range(len(rest), 1, -1):
            chunk = rest[:length]
            if chunk in skip:
                continue
            pid = lookup(index, chunk)
            if pid:
                hit = (length, pid)
                break
        if not hit:
            return []
        found.append(hit[1])
        rest = rest[hit[0]:]
    return found

def split_people(subject, index, cc=None, skip=None):
    if not subject:
        return []
    cc = cc or OpenCC("t2s")
    skip = skip if skip is not None else {t2s(x, cc) for x in CLASS_BIO}
    parts = [t2s(p, cc) for p in re.split(r"[\s\u3001\u3002\uff0c,;?/]+", subject) if p.strip()]
    if len(parts) > 1:
        found = []
        for part in parts:
            part = re.sub(r"^(?:\u5b50|\u5f1f|\u5f1f\u5b50|\u5f9e\u7236\u5f1f|\u5f9e\u5f1f|\u5144\u5b50|\u9644).*$", "", part)
            if not part or part in skip:
                continue
            one = lookup(index, part)
            if one:
                found.append(one)
                continue
            found.extend(greedy_split(part, index, skip))
        return found
    name = t2s(subject, cc)
    if name in skip:
        return []
    one = lookup(index, name)
    if one:
        return [one]
    return greedy_split(name, index, skip)

def emperors(cur, cc):
    persons = {pid for pid, in cur.execute("SELECT c_personid FROM BIOG_MAIN")}
    merge_to = {}
    for keep, src in cur.execute("SELECT c_personid, c_merged_from_personid FROM MERGED_PERSON_DATA"):
        if src and keep and src != keep and keep in persons:
            merge_to[src] = keep
    def resolve(pid):
        seen = set()
        while pid in merge_to and pid not in seen:
            seen.add(pid)
            pid = merge_to[pid]
        return pid if pid in persons else None
    marks = defaultdict(set)
    for pid, title in cur.execute("SELECT c_personid, c_alt_name_chn FROM ALTNAME_DATA WHERE c_alt_name_type_code=14"):
        kept = resolve(pid)
        if kept and title:
            marks[kept].add("\u5e99\u53f7:" + t2s(title, cc))
    for (pid,) in cur.execute("""
        SELECT d.c_personid FROM STATUS_DATA d
        JOIN STATUS_CODES c ON c.c_status_code=d.c_status_code
        WHERE c.c_status_desc_chn LIKE '%\u7687\u5e1d%'
    """):
        kept = resolve(pid)
        if kept:
            marks[kept].add("\u8eab\u4efd:\u7687\u5e1d")
    return {"P%s" % pid: sorted(flags) for pid, flags in marks.items()}

def eligible(db=None):
    cc = OpenCC("t2s")
    conn = sqlite3.connect(str(db or DB))
    cur = conn.cursor()
    reasons = defaultdict(set)
    for pid, flags in emperors(cur, cc).items():
        reasons[pid].update(flags)
    print("皇帝或庙号 %d" % len(reasons), flush=True)
    index = load_name_index(cur, cc)
    print("人名索引 %d" % len(index), flush=True)
    toc = load_toc()
    print("目录 %d 部 %d 篇" % (len(toc), sum(len((v or {}).get("titles") or []) for v in toc.values())), flush=True)
    skip = {t2s(x, cc) for x in CLASS_BIO}
    chapters = []
    for book, payload in toc.items():
        book_s = t2s(book, cc)
        for title in payload.get("titles") or []:
            subject = chapter_subject(title)
            if not subject:
                continue
            title_s = t2s(title, cc)
            for pid in split_people(subject, index, cc, skip):
                reasons[pid].add("\u4e8c\u5341\u56db\u53f2\u4e13\u7bc7:%s/%s" % (book_s, title_s))
                chapters.append((book, title, pid))
    conn.close()
    print("专篇命中边 %d 合计人 %d" % (len(chapters), len(reasons)), flush=True)
    return reasons, chapters

def rebuild_frozen_toc():
    raw = ROOT / "sources" / "wikisource_toc"
    pages = {}
    log = []
    for book in HISTORIES:
        path = raw / ("%s.wikitext" % book)
        text = path.read_text(encoding="utf-8") if path.exists() else ""
        titles = titles_from_wikitext_sections(text)
        pages[book] = {
            "url": "https://zh.wikisource.org/wiki/" + book,
            "titles": titles,
            "source": "wikisource-parse",
            "error": "" if titles else "empty",
        }
        log.append("%s\t%d" % (book, len(titles)))
    if any(not pages[b]["titles"] for b in HISTORIES):
        raise SystemExit("empty TOC for: " + ", ".join(b for b in HISTORIES if not pages[b]["titles"]))
    TOC.parent.mkdir(parents=True, exist_ok=True)
    TOC.write_text(json.dumps({b: pages[b] for b in HISTORIES}, ensure_ascii=False, indent=2), encoding="utf-8")
    (ROOT / "sources" / "toc_counts.txt").write_text(
        "books %d\n" % len(HISTORIES) + "\n".join(log) + "\n", encoding="utf-8"
    )
    return log

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "rebuild":
        print("\n".join(rebuild_frozen_toc()))
        raise SystemExit(0)
    reasons, chapters = eligible()
    n_emp = sum(1 for f in reasons.values() if any(x.startswith("\u5e99\u53f7") or x.startswith("\u8eab\u4efd") for x in f))
    n_bio = sum(1 for f in reasons.values() if any(x.startswith("\u4e8c\u5341\u56db\u53f2") for x in f))
    print("people", len(reasons), "emperor", n_emp, "zhengshi", n_bio, "chapters", len(chapters))
