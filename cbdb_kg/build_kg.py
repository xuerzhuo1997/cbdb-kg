# -*- coding: utf-8 -*-
"""
按固定模式从 CBDB 抽取知识图谱。

实体 8 类：人物、地理地点、职官、组织机构、历史事件、著作、时间、制度术语
关系 12 类：籍贯、任职、师从、同僚、参与、创作、隶属于、发生于、属于、交往、活跃于、亲属

细关系保留在 label，不另开关系类型。亲属从 KIN_DATA 导出，具体说法留在 label。
"""

import csv
import os
import sqlite3
from collections import Counter, defaultdict

DB = ""
OUT = ""

JUNK_WORDS = ("未詳", "缺少", "缺乏", "missing", "非可用", "待刪除", "待删除",
              "暫時保留", "暂时保留", "併入", "并入", "[missing")

# 下面这些词是原表里的繁体原文，用来判断方向。不能改成简体，否则对不上库。
# forward：c_personid 师从 c_assoc_id；reverse 相反。
REVERSE_PATTERNS = (
    "門人為Y", "學生為Y", "弟子為Y", "從遊者為Y", "考官為Y",
    "教授Y", "指教Y", "受Y之弟子禮", "為Y之考官", "為Y所師法",
)
FORWARD_PATTERNS = (
    "為Y之門人", "為Y之學生", "為Y之弟子", "從Y學", "向Y問學",
    "從Y遊", "對Y執弟子禮", "受經於Y", "私淑Y之學", "傳Y之學",
    "宗Y之學", "師法Y",
)

# 这些是给对方的书、墓、祠、像写的文字，或学风效法，不是两人往来。
# 必须用繁体原文，抽取时才能对上 ASSOC_CODES。
NOT_CONTACT = frozenset({
    "為Y所著書作序", "書序由Y所作", "為Y所作詩文作序", "詩文序由Y所作",
    "為Y之家譜作序", "家譜由Y作序", "為Y家譜作後序", "家譜由Y作後序",
    "為Y之家傳作序", "家傳序由Y所作", "為Y之義莊規矩作序", "義莊規矩序由Y所作",
    "為Y舉辦的鄉禮作序", "舉辦的鄉禮得到Y所作之序",
    "為Y墓誌銘作序", "墓誌銘序由Y所作", "為Y神道碑作序", "神道碑序由Y所作",
    "為Y墓表作序", "墓表序由Y所作",
    "為y之挽詩 ,壽詩/文作序", "挽詩 ,壽詩/文序被Y所作",
    "書跋由Y所作", "為Y所著書作跋", "為Y之書、畫作跋", "書、畫由Y作跋",
    "為Y之詩文作跋", "詩文跋由Y所作", "為Y之墓誌銘作跋", "墓誌銘由Y作跋",
    "為Y之行狀作跋", "行狀跋由Y所作", "為Y之家傳作跋", "家傳跋由Y所作",
    "為Y神道碑作跋", "神道碑跋由Y所作", "為Y墓表作跋", "墓表跋由Y所作",
    "為Y祭文作跋", "祭文跋由Y所作", "為Y之收藏作跋", "收藏品由Y作跋",
    "為Y之書題詞", "書之題詞由Y所作", "題Y的書帖", "其書帖由Y作題",
    "題Y之畫作", "題畫詩文的作者為Y", "題Y之墓", "墓由Y題",
    "傳記作者為Y", "為Y作傳", "家傳為Y所作", "為Y作家傳",
    "年譜由Y所作", "為Y作年譜",
    "祭文由Y所作", "為Y作祭文", "哀辭由Y所作", "為Y作哀辭",
    "挽詩、詞由Y所作", "為Y作挽詩、詞", "祝詞由Y所作", "為Y作祝詞",
    "墓誌銘由Y所作", "為Y作墓誌銘", "墓表由Y所作", "為Y作墓表",
    "神道碑由Y所作", "為Y作神道碑", "行狀由Y所作", "為Y作行狀",
    "諡議由Y所作", "為Y作諡議", "碑陰為Y所作", "為Y作碑陰",
    "壙記由Y所作", "為Y作壙記", "神道碑的書法由Y所作", "為Y之神道碑作書",
    "神道碑額篆由Y所作", "為Y之神道碑作額篆",
    "墓誌銘額篆由Y所作", "為Y的墓誌銘作額篆",
    "墓誌蓋由Y所書", "為Y書墓誌蓋",
    "為Y書諱/填諱", "書諱/填諱由Y所作",
    "為Y的神道碑/墓誌/壙誌刊/刻石", "神道碑/墓誌/壙誌由Y刊/刻石",
    "祠記由Y所作", "為Y作祠記", "學記（書院記）由Y所作", "為Y作學記（書院記）",
    "佛寺記由Y所作", "為Y作佛寺記", "道觀記由Y所作", "為Y作道觀記",
    "廟碑記由Y所作", "為Y作廟碑記", "世系碑記由Y所作", "為Y作世系碑記",
    "義莊記由Y所作", "為Y作義莊記", "德政碑/頌由Y所作", "為Y作德政碑/頌",
    "去思碑/記由Y所作", "為Y作去思碑/記", "遺愛碑/記由Y所作", "為Y作遺愛碑/記",
    "為Y作記", "記由Y所作", "其生祠由Y作記", "為Y之生祠作記",
    "為Y建立祠廟", "Y為之建立祠廟", "為Y請祀", "Y為之請祀", "為Y求謚號", "Y為之求謚號",
    "畫贊(畫像記)由Y所作", "為Y作畫贊(畫像記)",
    "為Y之建築物題詠、記、命名", "建築物得到Y的題詠、記、命名",
    "齋、堂銘由Y所作", "為Y作齋、堂銘", "硯銘由Y所作", "為Y作硯銘",
    "匾額、器銘由Y所篆", "為Y篆匾額、器銘",
    "字說、名述由Y所作", "為Y作字說、名述", "名說由Y所作", "為Y作名說",
    "評論Y之著作", "著作被Y評論", "編輯Y之詩/文", "詩/文由Y編輯",
    "編輯Y的學術作品", "其學術作品由Y編輯", "刊刻Y之著述", "著述由Y刊刻",
    "研讀Y的著作", "其著作為Y所研讀", "校訂Y之著述", "著述由Y校訂",
    "奏錄Y之文", "其文為Y所奏錄", "著述為Y所採", "採Y之著述",
    "求他人（第三方）為Y作墓誌銘", "墓誌銘係由Y向他人（第三方）求得",
    "求他人（第三方）為Y作神道碑", "神道碑係由Y向他人（第三方）求得",
    "文風效法Y", "文風為Y所效法", "書風為Y所模仿", "模仿Y的書風",
    "其學由Y所傳", "其學為Y所宗", "其學為Y所私淑", "其學由Y傳授學生",
    "讚揚Y之學", "其學得到Y之讚揚", "排Y之學", "其學為Y所排", "傳經於Y",
    "其志業由Y傳承", "以Y之志業自任", "為Y撰寫學術源宗", "學術源宗由Y撰寫",
    "其後代出於Y之門", "為Y學派的成員", "該學派的成員為Y", "研修理學",
    "職業被Y繼承", "繼承Y的職業",
    "為Y所葬", "葬", "喪事由Y經紀", "經紀Y之喪",
    "Y 為 X 建靈塔/舍利塔", "X 之靈塔/舍利塔為 Y 所建",
    "為 Y 墓/碑立石", "墓/碑石由 Y 所立",
})


def eras_meet(birth_a, death_a, birth_b, death_b):
    """一方去世早于另一方出生，则两人没有往来。缺年份时保留。"""
    if death_a is not None and birth_b is not None and death_a < birth_b:
        return False
    if death_b is not None and birth_a is not None and death_b < birth_a:
        return False
    return True


def year(v):
    if v is None or v == "":
        return None
    try:
        v = int(v)
    except (TypeError, ValueError):
        return None
    # 0 和 -1 在 CBDB 里是缺少年份，不是公元年。更小的负数是公元前。
    if v == 0 or v == -1:
        return None
    return v


def cn_num(n):
    d = "零一二三四五六七八九"
    if n < 0:
        return str(n)
    if n == 1:
        return "元"
    if n < 10:
        return d[n]
    if n == 10:
        return "十"
    if n < 20:
        return "十" + (d[n % 10] if n % 10 else "")
    if n < 100:
        tens, ones = divmod(n, 10)
        return d[tens] + "十" + (d[ones] if ones else "")
    return str(n)


def junk(text):
    if not text:
        return True
    t = text.strip()
    if not t or t in ("0", "Temp", "[未詳]", "[Unknown]"):
        return True
    return any(w in t for w in JUNK_WORDS)


GEO_OFFICE_TOKENS = (
    "某府軍府事", "某州軍州事",
    "某府", "某州", "某縣", "某路", "某道", "某郡", "某京",
)


def fill_office_name(oname, place):
    """把「知某府軍府事」填成「知江陵府軍府事」。地名对不上府州县路则不填。"""
    if not oname or not place or "某" not in oname:
        return None
    filled = oname
    used = False
    for token in GEO_OFFICE_TOKENS:
        if token not in filled:
            continue
        unit = None
        for cand in ("府", "州", "縣", "路", "道", "郡", "京"):
            if token[1:].startswith(cand):
                unit = cand
                break
        if not unit or not place.endswith(unit):
            return None
        rest = token[1:]
        repl = place if rest == unit else place[: -len(unit)] + rest
        filled = filled.replace(token, repl)
        used = True
    if not used or "某" in filled or filled == oname:
        return None
    return filled


def teacher_dir(desc):
    if not desc:
        return None
    for p in REVERSE_PATTERNS:
        if p in desc:
            return "reverse"
    for p in FORWARD_PATTERNS:
        if p in desc:
            return "forward"
    return None


def main(db=None, out=None):
    global DB, OUT
    if db:
        DB = db
    if out:
        OUT = out
    if not DB or not OUT:
        raise SystemExit("需要 --db 和 --full")
    os.makedirs(OUT, exist_ok=True)
    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    log = []

    def note(msg):
        log.append(msg)
        print(msg)

    # ---------- 人物与合并 ----------
    persons = {}
    for pid, name, female, dy, idx, birth, death in cur.execute(
        "SELECT c_personid, c_name_chn, c_female, c_dy, c_index_year, c_birthyear, c_deathyear FROM BIOG_MAIN"
    ):
        if name:
            persons[pid] = (name, female, dy, year(idx), year(birth), year(death))

    merge_to = {}
    for keep, src in cur.execute(
        "SELECT c_personid, c_merged_from_personid FROM MERGED_PERSON_DATA"
    ):
        if src and keep and src != keep and keep in persons:
            merge_to[src] = keep

    def resolve(pid):
        if pid is None:
            return None
        seen = set()
        while pid in merge_to and pid not in seen:
            seen.add(pid)
            pid = merge_to[pid]
        return pid if pid in persons else None

    # ---------- 字典 ----------
    dynasty = {}
    for dy, chn in cur.execute("SELECT c_dy, c_dynasty_chn FROM DYNASTIES"):
        if dy and chn and not junk(chn):
            dynasty[dy] = chn

    nianhao = {}  # id -> (dy, era_chn, nh_chn, y1, y2)
    for nh, dy, era, nhchn, y1, y2 in cur.execute(
        "SELECT c_nianhao_id, c_dy, c_dynasty_chn, c_nianhao_chn, c_firstyear, c_lastyear FROM NIAN_HAO"
    ):
        nianhao[nh] = (dy, era, nhchn, year(y1), year(y2) if year(y2) else year(y1))

    addr = {}
    dynasty_addr = set()
    for aid, name, en in cur.execute("SELECT c_addr_id, c_name_chn, c_name FROM ADDR_CODES"):
        if aid and name and not junk(name):
            addr[aid] = name
        if en and "Dynasty" in en:
            dynasty_addr.add(aid)
        if name and name.endswith("朝") and len(name) <= 3:
            dynasty_addr.add(aid)

    office = {}  # id -> (name, dy)
    for oid, name, dy in cur.execute(
        "SELECT c_office_id, c_office_chn, c_dy FROM OFFICE_CODES"
    ):
        if oid and name and not junk(name):
            office[oid] = (name, dy)

    off_cat = {}
    for cid, name in cur.execute(
        "SELECT c_office_category_id, c_category_desc_chn FROM OFFICE_CATEGORIES"
    ):
        if cid and name and not junk(name):
            off_cat[cid] = name

    addr_type = {}
    for t, name in cur.execute("SELECT c_addr_type, c_addr_desc_chn FROM BIOG_ADDR_CODES"):
        addr_type[t] = name

    entry_type = {}  # code -> (name, parent, level)
    for code, name, parent, level in cur.execute(
        "SELECT c_entry_type, c_entry_type_desc_chn, c_entry_type_parent_id, c_entry_type_level FROM ENTRY_TYPES"
    ):
        if code in ("00", "99") or junk(name):
            continue
        entry_type[str(code)] = (name, str(parent) if parent else "0", level)

    entry_code = {}
    entry_code_types = defaultdict(set)
    for code, name in cur.execute("SELECT c_entry_code, c_entry_desc_chn FROM ENTRY_CODES"):
        if code and name and not junk(name):
            entry_code[code] = name
    for code, typ in cur.execute("SELECT c_entry_code, c_entry_type FROM ENTRY_CODE_TYPE_REL"):
        if code in entry_code and str(typ) in entry_type:
            entry_code_types[code].add(str(typ))

    text_title = {}
    text_type_id = {}
    for tid, title, typ in cur.execute(
        "SELECT c_textid, c_title_chn, c_text_type_id FROM TEXT_CODES"
    ):
        if tid and title and not junk(title):
            text_title[tid] = title
            text_type_id[tid] = typ

    text_types = {}
    for code, name, parent, level in cur.execute(
        "SELECT c_text_type_code, c_text_type_desc_chn, c_text_type_parent_id, c_text_type_level FROM TEXT_TYPE"
    ):
        text_types[str(code)] = (name, str(parent) if parent else "0", level)

    def text_branch(typ):
        seen = set()
        cur_t = str(typ) if typ is not None else ""
        best = ""
        while cur_t in text_types and cur_t not in seen:
            seen.add(cur_t)
            name, parent, level = text_types[cur_t]
            if level == 1 and name:
                best = name
            if parent in ("0", "None", ""):
                break
            cur_t = parent
        return best

    inst_name = {}
    for code, name in cur.execute(
        "SELECT c_inst_name_code, c_inst_name_hz FROM SOCIAL_INSTITUTION_NAME_CODES"
    ):
        if name and not junk(name):
            inst_name[code] = name

    inst_type = {}
    for code, name in cur.execute(
        "SELECT c_inst_type_code, c_inst_type_hz FROM SOCIAL_INSTITUTION_TYPES"
    ):
        if name and not junk(name):
            inst_type[code] = name

    inst_rows = cur.execute(
        "SELECT c_inst_code, c_inst_name_code, c_inst_type_code FROM SOCIAL_INSTITUTION_CODES"
    ).fetchall()
    names_per_inst = defaultdict(set)
    for ic, nc, _tc in inst_rows:
        if ic and nc in inst_name:
            names_per_inst[ic].add(nc)

    def inst_id(ic, nc):
        if not ic or nc not in inst_name:
            return None
        if len(names_per_inst[ic]) > 1:
            return f"I{ic}_{nc}"
        return f"I{ic}"

    inst_entity = {}  # eid -> (name, subtype)
    for ic, nc, tc in inst_rows:
        eid = inst_id(ic, nc)
        if eid and eid not in inst_entity:
            inst_entity[eid] = (inst_name[nc], inst_type.get(tc, ""))

    bi_role = {}
    try:
        cols = [r[1] for r in cur.execute("PRAGMA table_info('BIOG_INST_CODES')")]
        chn = next((c for c in cols if c.endswith("chn")), None)
        code = next((c for c in cols if "code" in c and c != chn), cols[0])
        if chn:
            for c, name in cur.execute(f"SELECT {code}, {chn} FROM BIOG_INST_CODES"):
                if name and not junk(name):
                    bi_role[c] = name
    except sqlite3.Error as e:
        note(f"机构角色码表跳过: {e}")

    assoc_desc = {}
    assoc_types = defaultdict(set)
    for code, desc in cur.execute("SELECT c_assoc_code, c_assoc_desc_chn FROM ASSOC_CODES"):
        assoc_desc[code] = desc or ""
    for code, typ in cur.execute("SELECT c_assoc_code, c_assoc_type_code FROM ASSOC_CODE_TYPE_REL"):
        assoc_types[code].add(str(typ))

    events = {}
    event_meta = {}
    for row in cur.execute(
        """SELECT c_event_code, c_event_name_chn, c_dy, c_addr_id,
                  c_fy_nh_code, c_fy_nh_yr, c_fy_yr, c_ly_yr FROM EVENT_CODES"""
    ):
        code, name, dy, aid, nh, nhy, y1, y2 = row
        if not code or junk(name):
            continue
        events[code] = name
        event_meta[code] = (dy, aid, nh, nhy, year(y1), year(y2))

    # ---------- 写出 ----------
    ent = {}  # id -> (name, type, subtype)
    rel_n = Counter()
    pair_n = Counter()
    seen = set()
    examples = []
    ex_n = Counter()

    watch = {pid for pid, (name, *_) in persons.items() if name in ("蘇軾", "王安石")}

    tp = open(os.path.join(OUT, "triples.csv"), "w", encoding="utf-8-sig", newline="")
    tw = csv.writer(tp)
    tw.writerow([
        "head_id", "head_name", "head_type", "relation",
        "tail_id", "tail_name", "tail_type", "label",
        "time_id", "time_name", "year_start", "year_end",
        "tertiary_id", "tertiary_name",
    ])

    def add_ent(eid, name, typ, subtype=""):
        if eid and name and eid not in ent:
            ent[eid] = (name, typ, subtype or "")

    def add_tri(h, hn, ht, rel, t, tn, tt, label="", time_id="", time_name="",
                y1=None, y2=None, tertiary="", tertiary_name=""):
        if not h or not t or h == t:
            return False
        key = (h, rel, t, label or "", time_id or "", y1 or "", y2 or "", tertiary or "")
        if key in seen:
            return False
        seen.add(key)
        tw.writerow([
            h, hn, ht, rel, t, tn, tt, label or "",
            time_id or "", time_name or "",
            "" if y1 is None else y1,
            "" if y2 is None else y2,
            tertiary or "", tertiary_name or "",
        ])
        rel_n[rel] += 1
        pair_n[(rel, ht, tt)] += 1
        # 例子：苏轼、王安石，每种关系最多 12 条
        hid = h[1:] if h.startswith("P") and h[1:].isdigit() else ""
        if hid.isdigit() and int(hid) in watch:
            k = (int(hid), rel)
            if ex_n[k] < 12:
                ex_n[k] += 1
                examples.append((hn, rel, tn, tt, label, time_name, y1, y2))
        return True

    # ---------- 时间本体 ----------
    intervals = defaultdict(list)  # dy -> (start, end, period_id)
    period_of = {}  # (dy, era_chn) -> id

    for dy, name in dynasty.items():
        add_ent(f"D{dy}", name, "时间", "朝代")

    for nh, (dy, era, nhchn, y1, y2) in nianhao.items():
        if not nhchn or junk(nhchn):
            continue
        parent = f"D{dy}" if dy in dynasty else ""
        parent_name = dynasty.get(dy, "")
        if era and not junk(era) and era != parent_name and dy in dynasty:
            pk = (dy, era)
            if pk not in period_of:
                pid = f"S{dy}_{len(period_of)}"
                period_of[pk] = pid
                add_ent(pid, era, "时间", "分期")
                add_tri(pid, era, "时间", "属于", parent, parent_name, "时间", label="分期")
            pid = period_of[pk]
            if y1 and y2 and y2 >= y1:
                intervals[dy].append((y1, y2, pid))
            belong_id, belong_name = pid, era
        else:
            belong_id, belong_name = parent, parent_name
        hid = f"H{nh}"
        add_ent(hid, nhchn, "时间", "年号")
        if belong_id:
            add_tri(hid, nhchn, "时间", "属于", belong_id, belong_name, "时间", label="年号")

    def narrow_period(dy, y):
        if dy not in dynasty:
            return None
        if y:
            hits = [iv for iv in intervals[dy] if iv[0] <= y <= iv[1]]
            if hits:
                hits.sort(key=lambda iv: iv[1] - iv[0])
                pid = hits[0][2]
                name = ent[pid][0]
                return pid, name
        return f"D{dy}", dynasty[dy]

    def pick_active(dy, birth, death, idx):
        """生卒跨过北宋、南宋等分期时连到朝代，不按出生年单独钉死分期。"""
        if dy not in dynasty:
            return None
        start = birth or idx
        end = death or start
        if start and end and start > end:
            end = start
        ivs = intervals.get(dy) or []
        if start and end and ivs:
            overlap = [iv for iv in ivs if iv[0] <= end and iv[1] >= start]
            contained = [iv for iv in overlap if iv[0] <= start and end <= iv[1]]
            if len(contained) == 1:
                pid = contained[0][2]
                return pid, ent[pid][0]
            if len(overlap) == 1:
                pid = overlap[0][2]
                return pid, ent[pid][0]
            if len(overlap) > 1:
                return f"D{dy}", dynasty[dy]
        return narrow_period(dy, start or end)

    def ensure_jinian(nh_code, nh_year):
        """返回 (time_id, time_name)。有纪年用纪年，否则用年号。"""
        if nh_code not in nianhao:
            return "", ""
        dy, _era, nhchn, _y1, _y2 = nianhao[nh_code]
        if junk(nhchn):
            return "", ""
        hid = f"H{nh_code}"
        ny = year(nh_year)
        if ny is None or ny <= 0:
            return hid, nhchn
        cid = f"C{nh_code}_{ny}"
        cname = f"{nhchn}{cn_num(ny)}年"
        add_ent(cid, cname, "时间", "纪年")
        add_tri(cid, cname, "时间", "属于", hid, nhchn, "时间", label="纪年")
        return cid, cname

    # ---------- 制度术语 ----------
    for code, (name, parent, _level) in entry_type.items():
        add_ent(f"ET{code}", name, "制度术语", "入仕大类")
    for code, (name, parent, _level) in entry_type.items():
        if parent in entry_type:
            pn = entry_type[parent][0]
            add_tri(f"ET{code}", name, "制度术语", "属于", f"ET{parent}", pn, "制度术语", label="上下位")
    for code, name in entry_code.items():
        add_ent(f"EC{code}", name, "制度术语", "入仕细目")
        for typ in entry_code_types.get(code, ()):
            pn = entry_type[typ][0]
            add_tri(f"EC{code}", name, "制度术语", "属于", f"ET{typ}", pn, "制度术语", label="细目")
    for cid, name in off_cat.items():
        add_ent(f"CAT{cid}", name, "制度术语", "官制")

    # ---------- 历史事件 ----------
    for code, name in events.items():
        add_ent(f"V{code}", name, "历史事件", "")
        dy, aid, nh, nhy, y1, y2 = event_meta[code]
        tid, tname = ensure_jinian(nh, nhy)
        if dy in dynasty and not tid:
            tid, tname = f"D{dy}", dynasty[dy]
        if tid:
            add_tri(f"V{code}", name, "历史事件", "发生于", tid, tname, "时间", y1=y1, y2=y2)
        if aid in addr and aid not in dynasty_addr:
            add_tri(f"V{code}", name, "历史事件", "发生于", f"A{aid}", addr[aid], "地理地点",
                    y1=y1, y2=y2)

    for code, aid in cur.execute(
        "SELECT DISTINCT c_event_code, c_addr_id FROM EVENTS_ADDR WHERE c_event_code > 0"
    ):
        if code in events and aid in addr and aid not in dynasty_addr:
            add_tri(f"V{code}", events[code], "历史事件", "发生于", f"A{aid}", addr[aid], "地理地点")

    # ---------- 人物：活跃于 ----------
    note("抽取活跃于…")
    for pid, (name, female, dy, idx, birth, death) in persons.items():
        if resolve(pid) != pid:
            continue  # 被合并的重复记录不再单独活跃
        hit = pick_active(dy, birth, death, idx)
        if not hit:
            continue
        tid, tname = hit
        g = {0: "男", 1: "女"}.get(female, "未详")
        add_ent(f"P{pid}", name, "人物", g)
        add_tri(f"P{pid}", name, "人物", "活跃于", tid, tname, "时间",
                y1=birth or idx, y2=death)

    def outside_life(pid, y1, y2):
        if pid not in persons:
            return True
        birth, death = persons[pid][4], persons[pid][5]
        for y in (year(y1), year(y2)):
            if y is None:
                continue
            if death is not None and y > death + 1:
                return True
            if birth is not None and y < birth - 1:
                return True
        return False

    addr_parent = defaultdict(list)
    for child, parent in cur.execute(
        "SELECT c_addr_id, c_belongs_to FROM ADDR_BELONGS_DATA"
    ):
        if child and parent and child != parent:
            addr_parent[child].append(parent)

    def addr_is_under(node, anc):
        seen = set()
        stack = [node]
        while stack:
            cur = stack.pop()
            if cur == anc:
                return True
            if cur in seen:
                continue
            seen.add(cur)
            stack.extend(addr_parent.get(cur, ()))
        return False

    # ---------- 籍贯 ----------
    note("抽取籍贯…")
    jiguan_type_rank = {7: 4, 1: 3, 3: 2, 14: 1}
    jiguan_rows = defaultdict(list)
    for pid, aid, atype, y1, y2, src in cur.execute(
        """SELECT c_personid, c_addr_id, c_addr_type, c_firstyear, c_lastyear, c_source
           FROM BIOG_ADDR_DATA WHERE c_addr_type IN (1, 3, 7, 14)"""
    ):
        pid = resolve(pid)
        if not pid or aid not in addr:
            continue
        jiguan_rows[pid].append((atype, aid, year(y1), year(y2), src))

    def jiguan_sourced(row, rows):
        atype, aid, y1, y2, src = row
        if src not in (None, 0, "0"):
            return True
        for other in rows:
            o_src, o_aid = other[4], other[1]
            if o_src not in (None, 0, "0") and addr_is_under(aid, o_aid):
                return True
        return False

    for pid, rows in jiguan_rows.items():
        ranked = []
        for row in rows:
            specific = sum(1 for other in rows if other[1] != row[1] and addr_is_under(other[1], row[1]))
            ranked.append((
                0 if jiguan_sourced(row, rows) else 1,
                -jiguan_type_rank.get(row[0], 0),
                specific,
                row[1],
                row,
            ))
        ranked.sort()
        atype, aid, y1, y2, _src = ranked[0][4]
        name = persons[pid][0]
        label = addr_type.get(atype, "籍贯")
        add_ent(f"P{pid}", name, "人物", {0: "男", 1: "女"}.get(persons[pid][1], "未详"))
        add_ent(f"A{aid}", addr[aid], "地理地点", "")
        add_tri(f"P{pid}", name, "人物", "籍贯", f"A{aid}", addr[aid], "地理地点",
                label=label, y1=y1, y2=y2)

    # ---------- 任职（职官 + 任职地） ----------
    note("抽取任职…")

    def usable_place(aid):
        return aid in addr and aid not in dynasty_addr

    post_places = defaultdict(list)
    for _pid, aid, oid, posting in cur.execute(
        "SELECT c_personid, c_addr_id, c_office_id, c_posting_id FROM POSTED_TO_ADDR_DATA"
    ):
        if usable_place(aid):
            post_places[(posting, oid)].append(aid)

    office_cat_seen = set()
    for pid, oid, cat, y1, y2, nh, nhy, posting in cur.execute(
        """SELECT c_personid, c_office_id, c_office_category_id,
                  c_firstyear, c_lastyear, c_fy_nh_code, c_fy_nh_year, c_posting_id
           FROM POSTED_TO_OFFICE_DATA"""
    ):
        pid = resolve(pid)
        if not pid or oid not in office or outside_life(pid, y1, y2):
            continue
        name = persons[pid][0]
        oname, ody = office[oid]
        places = []
        for aid in post_places.get((posting, oid), ()):
            if aid not in places:
                places.append(aid)
        filled = fill_office_name(oname, addr[places[0]]) if len(places) == 1 else None
        if filled:
            office_id, office_name = f"O{oid}_{places[0]}", filled
        else:
            office_id, office_name = f"O{oid}", oname
        add_ent(f"P{pid}", name, "人物", {0: "男", 1: "女"}.get(persons[pid][1], "未详"))
        subtype = dynasty.get(ody, "")
        add_ent(office_id, office_name, "职官", subtype)
        label = off_cat.get(cat, "")
        tid, tname = ensure_jinian(nh, nhy)
        add_tri(f"P{pid}", name, "人物", "任职", office_id, office_name, "职官",
                label=label, time_id=tid, time_name=tname, y1=year(y1), y2=year(y2))
        if cat in off_cat and (office_id, cat) not in office_cat_seen:
            office_cat_seen.add((office_id, cat))
            add_tri(office_id, office_name, "职官", "属于", f"CAT{cat}", off_cat[cat], "制度术语",
                    label="官制类别")

    for pid, aid, oid, y1, y2, nh, nhy in cur.execute(
        """SELECT a.c_personid, a.c_addr_id, a.c_office_id,
                  o.c_firstyear, o.c_lastyear, o.c_fy_nh_code, o.c_fy_nh_year
           FROM POSTED_TO_ADDR_DATA a
           LEFT JOIN POSTED_TO_OFFICE_DATA o
             ON a.c_posting_id = o.c_posting_id AND a.c_office_id = o.c_office_id"""
    ):
        pid = resolve(pid)
        if not pid or not usable_place(aid) or outside_life(pid, y1, y2):
            continue
        name = persons[pid][0]
        oname = office[oid][0] if oid in office else ""
        label = fill_office_name(oname, addr[aid]) or oname or "任职地"
        tid, tname = ensure_jinian(nh, nhy)
        add_ent(f"P{pid}", name, "人物", {0: "男", 1: "女"}.get(persons[pid][1], "未详"))
        add_ent(f"A{aid}", addr[aid], "地理地点", "")
        add_tri(f"P{pid}", name, "人物", "任职", f"A{aid}", addr[aid], "地理地点",
                label=label, time_id=tid, time_name=tname, y1=year(y1), y2=year(y2))

    # ---------- 参与：事件与科举/入仕 ----------
    note("抽取参与…")
    n_event_person = 0
    n_event_free = 0
    for pid, ecode, role, y, nh, nhy in cur.execute(
        """SELECT c_personid, c_event_code, c_role, c_year, c_nh_code, c_nh_year
           FROM EVENTS_DATA"""
    ):
        if not ecode:
            n_event_free += 1
            continue
        pid = resolve(pid)
        if not pid or ecode not in events:
            if not ecode:
                n_event_free += 1
            continue
        if outside_life(pid, y, y):
            continue
        name = persons[pid][0]
        label = (role or "").replace("\n", " ").strip()
        if len(label) > 120:
            label = label[:120]
        tid, tname = ensure_jinian(nh, nhy)
        yy = year(y)
        if not tid and yy:
            hit = narrow_period(persons[pid][2], yy)
            if hit:
                tid, tname = hit
        add_ent(f"P{pid}", name, "人物", {0: "男", 1: "女"}.get(persons[pid][1], "未详"))
        add_tri(f"P{pid}", name, "人物", "参与", f"V{ecode}", events[ecode], "历史事件",
                label=label, time_id=tid, time_name=tname, y1=yy, y2=yy)
        if tid:
            add_tri(f"V{ecode}", events[ecode], "历史事件", "发生于", tid, tname, "时间", y1=yy, y2=yy)
        n_event_person += 1

    for pid, ecode, y, nh, nhy in cur.execute(
        """SELECT c_personid, c_entry_code, c_year, c_entry_nh_id, c_entry_nh_year
           FROM ENTRY_DATA"""
    ):
        pid = resolve(pid)
        if not pid or ecode not in entry_code:
            continue
        if outside_life(pid, y, y):
            continue
        name = persons[pid][0]
        ename = entry_code[ecode]
        tid, tname = ensure_jinian(nh, nhy)
        add_ent(f"P{pid}", name, "人物", {0: "男", 1: "女"}.get(persons[pid][1], "未详"))
        add_tri(f"P{pid}", name, "人物", "参与", f"EC{ecode}", ename, "制度术语",
                label="入仕", time_id=tid, time_name=tname, y1=year(y), y2=year(y))

    # ---------- 创作 ----------
    note("抽取创作…")
    role_name = {1: "撰著", 3: "编纂"}
    for tid, pid, role, y, nh, nhy in cur.execute(
        """SELECT c_textid, c_personid, c_role_id, c_year, c_nh_code, c_nh_year
           FROM BIOG_TEXT_DATA WHERE c_role_id IN (1, 3)"""
    ):
        pid = resolve(pid)
        if not pid or tid not in text_title:
            continue
        if outside_life(pid, y, y):
            continue
        name = persons[pid][0]
        title = text_title[tid]
        branch = text_branch(text_type_id.get(tid))
        add_ent(f"P{pid}", name, "人物", {0: "男", 1: "女"}.get(persons[pid][1], "未详"))
        add_ent(f"W{tid}", title, "著作", branch)
        tmid, tmname = ensure_jinian(nh, nhy)
        add_tri(f"P{pid}", name, "人物", "创作", f"W{tid}", title, "著作",
                label=role_name.get(role, ""), time_id=tmid, time_name=tmname, y1=year(y))

    # ---------- 师从 / 同僚 / 交往 ----------
    note("抽取人物关系…")
    n_teacher_unknown = Counter()
    for pid, aid, code, tertiary, y1, y2, nh, nhy in cur.execute(
        """SELECT c_personid, c_assoc_id, c_assoc_code, c_tertiary_personid,
                  c_assoc_first_year, c_assoc_last_year, c_assoc_fy_nh_code, c_assoc_fy_nh_year
           FROM ASSOC_DATA"""
    ):
        desc = assoc_desc.get(code, "")
        if junk(desc):
            continue
        pid = resolve(pid)
        aid = resolve(aid)
        if not pid or not aid or pid == aid:
            continue
        direction = teacher_dir(desc)
        types = assoc_types.get(code, set())
        if direction is None and "0202" in types:
            if "為Y之" in desc:
                direction = "forward"
            elif desc.endswith("為Y"):
                direction = "reverse"
            else:
                n_teacher_unknown[desc] += 1
                direction = None
        if direction == "forward":
            rel, h, t = "师从", pid, aid
        elif direction == "reverse":
            rel, h, t = "师从", aid, pid
        elif "同僚" in desc:
            rel, h, t = "同僚", pid, aid
        elif desc in NOT_CONTACT:
            continue
        else:
            rel, h, t = "交往", pid, aid
        overlap = eras_meet(
            persons[pid][4], persons[pid][5], persons[aid][4], persons[aid][5]
        )
        if rel == "师从" and "私淑" in desc:
            overlap = True
        if not overlap:
            continue
        if rel in ("交往", "同僚") and (
            outside_life(h, y1, y2) or outside_life(t, y1, y2)
        ):
            continue
        hn, tn = persons[h][0], persons[t][0]
        g = {0: "男", 1: "女"}
        add_ent(f"P{h}", hn, "人物", g.get(persons[h][1], "未详"))
        add_ent(f"P{t}", tn, "人物", g.get(persons[t][1], "未详"))
        ter = resolve(tertiary)
        ter_id = f"P{ter}" if ter else ""
        ter_name = persons[ter][0] if ter else ""
        if ter:
            add_ent(ter_id, ter_name, "人物", g.get(persons[ter][1], "未详"))
        tid, tname = ensure_jinian(nh, nhy)
        add_tri(f"P{h}", hn, "人物", rel, f"P{t}", tn, "人物",
                label=desc, time_id=tid, time_name=tname,
                y1=year(y1), y2=year(y2), tertiary=ter_id, tertiary_name=ter_name)

    # ---------- 亲属 ----------
    note("抽取亲属…")
    kin_label = {}
    for code, name in cur.execute("SELECT c_kincode, c_kinrel_chn FROM KINSHIP_CODES"):
        kin_label[code] = name or ""
    for pid, kid, code in cur.execute("SELECT c_personid, c_kin_id, c_kin_code FROM KIN_DATA"):
        label = kin_label.get(code, "")
        if junk(label):
            continue
        pid = resolve(pid)
        kid = resolve(kid)
        if not pid or not kid or pid == kid:
            continue

        def older(a, b):
            ab, ad = persons[a][4], persons[a][5]
            bb = persons[b][4]
            if ab is not None and bb is not None and ab >= bb:
                return False
            if ad is not None and bb is not None and ad + 2 < bb:
                return False
            return True

        lab = label
        if any(x in lab for x in ("曾祖", "祖父", "祖母", "外祖", "父", "母")) and "子" not in lab:
            if not older(kid, pid):
                continue
        elif lab in (
            "子", "女", "嗣子", "養子", "养子", "過繼的嗣子", "从子", "姪子", "侄子",
            "孫", "孙", "孫女", "孙女",
        ) or ((lab.startswith("子") or lab.startswith("女") or lab.startswith("孫") or lab.startswith("孙")) and "父" not in lab):
            if not older(pid, kid):
                continue
        g = {0: "男", 1: "女"}
        hn, tn = persons[pid][0], persons[kid][0]
        add_ent(f"P{pid}", hn, "人物", g.get(persons[pid][1], "未详"))
        add_ent(f"P{kid}", tn, "人物", g.get(persons[kid][1], "未详"))
        add_tri(f"P{pid}", hn, "人物", "亲属", f"P{kid}", tn, "人物", label=label)

    # ---------- 隶属于：地点上级、人物—机构 ----------
    note("抽取隶属于…")
    for child, parent, y1, y2 in cur.execute(
        "SELECT c_addr_id, c_belongs_to, c_firstyear, c_lastyear FROM ADDR_BELONGS_DATA"
    ):
        if child not in addr or parent not in addr or child == parent:
            continue
        if child in dynasty_addr or parent in dynasty_addr:
            continue
        add_ent(f"A{child}", addr[child], "地理地点", "")
        add_ent(f"A{parent}", addr[parent], "地理地点", "")
        add_tri(f"A{child}", addr[child], "地理地点", "隶属于", f"A{parent}", addr[parent], "地理地点",
                y1=year(y1), y2=year(y2))

    for pid, nc, ic, role, y1, y2 in cur.execute(
        """SELECT c_personid, c_inst_name_code, c_inst_code, c_bi_role_code,
                  c_bi_begin_year, c_bi_end_year FROM BIOG_INST_DATA"""
    ):
        pid = resolve(pid)
        eid = inst_id(ic, nc)
        if not pid or eid not in inst_entity:
            continue
        if outside_life(pid, y1, y2):
            continue
        name = persons[pid][0]
        iname, isub = inst_entity[eid]
        add_ent(f"P{pid}", name, "人物", {0: "男", 1: "女"}.get(persons[pid][1], "未详"))
        add_ent(eid, iname, "组织机构", isub)
        add_tri(f"P{pid}", name, "人物", "隶属于", eid, iname, "组织机构",
                label=bi_role.get(role, ""), y1=year(y1), y2=year(y2))

    # 任官记录上的机构（书院等），与职官那条任职并存
    for pid, nc, ic in cur.execute(
        """SELECT DISTINCT c_personid, c_inst_name_code, c_inst_code
           FROM POSTED_TO_OFFICE_DATA
           WHERE c_inst_code IS NOT NULL AND c_inst_code != 0"""
    ):
        pid = resolve(pid)
        eid = inst_id(ic, nc)
        if not pid or eid not in inst_entity:
            continue
        name = persons[pid][0]
        iname, isub = inst_entity[eid]
        add_ent(f"P{pid}", name, "人物", {0: "男", 1: "女"}.get(persons[pid][1], "未详"))
        add_ent(eid, iname, "组织机构", isub)
        add_tri(f"P{pid}", name, "人物", "隶属于", eid, iname, "组织机构", label="任官机构")

    tp.close()
    conn.close()

    # ---------- 实体与统计 ----------
    with open(os.path.join(OUT, "entities.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "name", "type", "subtype"])
        for eid, (name, typ, sub) in sorted(ent.items(), key=lambda kv: (kv[1][1], kv[0])):
            w.writerow([eid, name, typ, sub])

    ent_n = Counter(v[1] for v in ent.values())
    with open(os.path.join(OUT, "stats.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["kind", "name", "head_type", "tail_type", "count"])
        for typ, n in ent_n.most_common():
            w.writerow(["entity", typ, "", "", n])
        for rel, n in rel_n.most_common():
            w.writerow(["relation", rel, "", "", n])
        for (rel, ht, tt), n in sorted(pair_n.items(), key=lambda kv: -kv[1]):
            w.writerow(["triple_type", rel, ht, tt, n])

    with open(os.path.join(OUT, "schema.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["kind", "name", "head_type", "tail_type", "cbdb_source", "note"])
        rows = [
            ("entity", "人物", "", "", "BIOG_MAIN", "核心实体，ID 为 P+c_personid"),
            ("entity", "地理地点", "", "", "ADDR_CODES", "籍贯地、任职地、事件发生地、上下级政区"),
            ("entity", "职官", "", "", "OFFICE_CODES", "翰林学士、知州、中书省都在官职表，不另拆机构"),
            ("entity", "组织机构", "", "", "SOCIAL_INSTITUTION_*", "书院、佛寺、道观、诗社、祠、太庙"),
            ("entity", "历史事件", "", "", "EVENT_CODES", "如王安石变法；无人物参与的条目也保留"),
            ("entity", "著作", "", "", "TEXT_CODES", "有撰著或编纂关系的书"),
            ("entity", "时间", "", "", "DYNASTIES / NIAN_HAO", "subtype=朝代、分期、年号、纪年"),
            ("entity", "制度术语", "", "", "ENTRY_* / OFFICE_CATEGORIES", "科举门、恩荫门、差遣、爵、勋等"),
            ("relation", "籍贯", "人物", "地理地点", "BIOG_ADDR_DATA 类型7、1、3、14", "每人一条：有出处优先，本贯优先于基本籍贯、前住地、另一籍贯；前住地若从属于有出处的州府则取更具体的地点"),
            ("relation", "任职", "人物", "职官", "POSTED_TO_OFFICE_DATA", "知某府军府事等模板，有唯一任职地时填成知江陵府军府事；晚于卒年的不收"),
            ("relation", "任职", "人物", "地理地点", "POSTED_TO_ADDR_DATA", "朝代级地点（宋朝等）和未详不收；label 为填好地名后的官名"),
            ("relation", "师从", "人物", "人物", "ASSOC 师生类", "方向按「为Y之学生 / 学生为Y」校正；生卒不接的不收，私淑除外"),
            ("relation", "同僚", "人物", "人物", "ASSOC 描述含同僚", ""),
            ("relation", "交往", "人物", "人物", "ASSOC 中的往来", "只留书信、赠诗、交游、荐举、弹劾等；序跋传碑、生卒不接、边年在双方生卒外的不收"),
            ("relation", "参与", "人物", "历史事件", "EVENTS_DATA", "只采用事件码，不用自由文本"),
            ("relation", "参与", "人物", "制度术语", "ENTRY_DATA", "科举、荫补等入仕途径"),
            ("relation", "创作", "人物", "著作", "BIOG_TEXT_DATA 角色1、3", "撰著、编纂"),
            ("relation", "隶属于", "地理地点", "地理地点", "ADDR_BELONGS_DATA", "政区隶属；宋朝等朝代级地点不收"),
            ("relation", "隶属于", "人物", "组织机构", "BIOG_INST_DATA 及任官机构", "书院等"),
            ("relation", "发生于", "历史事件", "时间", "EVENT_CODES", ""),
            ("relation", "发生于", "历史事件", "地理地点", "EVENT_CODES / EVENTS_ADDR", "朝代级地点不收"),
            ("relation", "属于", "时间", "时间", "NIAN_HAO", "纪年属于年号，年号属于分期或朝代"),
            ("relation", "属于", "制度术语", "制度术语", "ENTRY_TYPES", "细目属于大类"),
            ("relation", "属于", "职官", "制度术语", "POSTED_TO_OFFICE 类别", "某官在任官记录中被标为差遣、爵等"),
            ("relation", "活跃于", "人物", "时间", "BIOG_MAIN.c_dy", "生卒落在同一分期则连分期，跨北宋南宋等则连朝代"),
            ("relation", "亲属", "人物", "人物", "KIN_DATA", "label 为父、子、妻等；父死于子出生两年以前或出生年颠倒的不收"),
        ]
        w.writerows(rows)

    with open(os.path.join(OUT, "check_examples.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["person", "relation", "tail", "tail_type", "label", "time", "year_start", "year_end"])
        for row in examples:
            w.writerow(row)

    note(f"三元组 {sum(rel_n.values())}  实体 {len(ent)}")
    note("实体 " + ", ".join(f"{k}{v}" for k, v in ent_n.most_common()))
    note("关系 " + ", ".join(f"{k}{v}" for k, v in rel_n.most_common()))
    note(f"事件参与（有事件码）{n_event_person} 条；EVENTS_DATA 里事件码为空的记录未采用")
    if n_teacher_unknown:
        note("师生类但没能判断方向、已改入交往的描述：")
        for d, n in n_teacher_unknown.most_common(15):
            note(f"  {n} {d}")
    note("库中没有单独的「靖康之变」「东坡七集」「东林党」条目。")
    note("中书省在 OFFICE_CODES，本图谱归入职官。东林书院在组织机构。")
    note("亲属已从 KIN_DATA 导出，具体说法在 label。")

    with open(os.path.join(OUT, "build_log.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(log))
    print("完成", OUT)


if __name__ == "__main__":
    raise SystemExit("请使用 python -m cbdb_kg")
