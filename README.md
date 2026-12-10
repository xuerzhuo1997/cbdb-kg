# CBDB 人物知识图谱

从 [中国历代人物传记资料库（CBDB）](https://projects.iq.harvard.edu/cbdb) 的 SQLite 快照里，按固定表映射抽出人物知识图谱，再筛一个约两万条、人名不重复的核心子图，最后把显示文字转成简体。

人物只认 `BIOG_MAIN.c_personid`。同名不合并。简体只用于显示和检索，编号保持不变。源数据库保持繁体，程序不改它。三元组都来自库表，不用命名实体识别，也不用大模型写入事实。

## 流程

```text
CBDB sqlite（不修改）
        │
        ▼
1. 抽取全量图谱          python -m cbdb_kg build --db 你的路径\cbdb.sqlite3
        │               data/kg_full/
        ▼
2. 筛选 1200 人及边      python -m cbdb_kg select
        │               data/kg_core/
        ▼
3. 繁体转简体            python -m cbdb_kg simplify
        │
        ▼
4. 按规则补入到约 2 万   python -m cbdb_kg supplement
```

一条命令按这个顺序跑完：

```text
python -m cbdb_kg all --db 你的路径\cbdb.sqlite3
```

`all` 会重写核心表，包括补入边。只改补入、保留已有 1200 人边时，单独跑 `supplement`。

## 环境

需要 Python 3.9 及以上。

```text
pip install -r requirements.txt
python -m cbdb_kg all --db data\cbdb_20261107.sqlite3 --data data
```

SQLite 文件不随本仓库发布。在 `cbdb_20261107` 这份快照上，全量约数十万实体、上百万条边；核心约 1200 人筛选边加补入后约 2 万条人名唯一三元组。换一份库，数目会变。

## 模式

八类实体：人物、地理地点、职官、组织机构、历史事件、著作、时间、制度术语。十二条关系，细说法留在 `label`。

| 关系 | 方向 | 主要来源 |
| --- | --- | --- |
| 籍贯 | 人物 → 地理地点 | `BIOG_ADDR_DATA` 本贯、基本籍贯、前住地、另一籍贯；有出处优先，并取更具体的地点 |
| 任职 | 人物 → 职官，或人物 → 任所 | `POSTED_TO_OFFICE_DATA`、`POSTED_TO_ADDR_DATA`；「知某府」有唯一任所时填成「知江陵府」；宋朝等朝代地点不收 |
| 师从 | 学生 → 老师 | `ASSOC_DATA` 中能判断方向的师生描述 |
| 同僚 | 人物 → 人物 | `ASSOC_DATA` |
| 交往 | 人物 → 人物 | `ASSOC_DATA` 中其余社会关系；方向不明的师生也放这里 |
| 参与 | 人物 → 制度术语或历史事件 | `ENTRY_DATA`、`EVENTS_DATA` |
| 创作 | 人物 → 著作 | `BIOG_TEXT_DATA` |
| 隶属于 | 地点 → 上级地点，或人物 → 组织机构 | 地址层级、`BIOG_INST_DATA` |
| 发生于 | 历史事件 → 时间 | `EVENTS_DATA` |
| 属于 | 时间 → 上级时间，职官或术语 → 制度术语 | 时间树、职官与入仕术语的上位 |
| 活跃于 | 人物 → 时间 | 生卒落在同一分期则连分期，跨分期则连朝代 |
| 亲属 | 人物 → 人物 | `KIN_DATA`，称谓在 `label`；父母子女生卒颠倒的不收 |

抽取时师生方向按繁体句式判断，所以转简体必须在抽取之后。年份：库里的 `0` 和 `-1` 表示缺失，写成空。去重：全量按编号加标签加年份；核心对外再按 `(头名, 关系, 尾名)` 去重。头尾**编号**相同不写入。边年落在本人生卒之外、两人完全不可能并世（私淑除外）、朝代级地点当任职地或隶属，均不写入。

## 核心子图

先定人，再按人收边，最后用剩余名额补入，总数约 2 万。

一个人进入 1200 人名单，需要同时满足：至少一条师从、交往或同僚；并且能从「活跃于」沿「属于」走到一个朝代。分数：`s(p)=d(p)+3*d_teacher(p)+2*has_work+2*has_event`。1200 个名额按各朝候选人数用汉密尔顿法分配。这一步度量的是社会关系编码密度，不是历史名声。

对每个入选的人收边：一条活跃于、一条籍贯、最多五个职官、一条任职地、最多两条制度术语、全部历史事件、最多四部著作、全部组织；师从、同僚、亲属只在对方也在核心里时保留；交往两端都在核心里并设每人上限，使底边接近 2 万后再补时间、地点、职官术语的闭合边。

补入与 1200 人筛选不是同一套分数。人选满足下面两条至少一条：庙号（别名类型码 14）或身份说明含皇帝；二十四史专篇（维基文库目录里本纪、世家、列传或传，类传不收，合传只收能唯一对上 CBDB 编号的人）。目录冻结在 `sources/二十四史目录.json`，原文在 `sources/wikisource_toc/`。不在 1200 人里的命中者按皇帝/庙号、本纪、世家、列传、与 1200 人的社会边排序，复制全量表中的边，人名去重后总数不超过 20000。说明写在 `notes/重要实体补入.txt`。

## 代码

| 路径 | 作用 |
| --- | --- |
| `cbdb_kg/build_kg.py` | 从 SQLite 抽全量 |
| `cbdb_kg/select_core.py` | 筛 1200 人及边 |
| `cbdb_kg/to_simplified.py` | OpenCC `t2s` |
| `cbdb_kg/coverage.py` | 皇帝/庙号与二十四史专篇 |
| `cbdb_kg/add_important.py` | 按规则补入到约 2 万 |
| `cbdb_kg/dedupe.py` | 人名三元组去重 |
| `cbdb_kg/pipeline.py` | 把上面串起来 |

## 引用

数据库请引用 CBDB 项目：Harvard University, Academia Sinica, and Peking University, China Biographical Database (CBDB)。本仓库使用的本地快照文件名是 `cbdb_20261107.sqlite3`。
