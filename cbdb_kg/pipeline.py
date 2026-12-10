# -*- coding: utf-8 -*-
"""按固定顺序跑完整流程：抽取 → 核心子图 → 简体 → 补入。"""
import argparse
from pathlib import Path

from cbdb_kg.add_important import main as supplement_main
from cbdb_kg.build_kg import main as build_main
from cbdb_kg.select_core import main as select_main
from cbdb_kg.to_simplified import main as simplify_main


def main():
    parser = argparse.ArgumentParser(
        description="CBDB 知识图谱：抽取全量、筛选核心、转简体、按规则补入到约两万条。"
    )
    parser.add_argument(
        "step",
        choices=("all", "build", "select", "simplify", "supplement"),
        help="all 依次执行 build、select、simplify、supplement。",
    )
    parser.add_argument("--db", help="CBDB 的 sqlite 文件。build 和 all 必填。")
    parser.add_argument(
        "--data",
        default="data",
        help="输出目录，下面会生成 kg_full 和 kg_core。默认 ./data",
    )
    args = parser.parse_args()

    data = Path(args.data)
    full = str(data / "kg_full")
    core = str(data / "kg_core")

    if args.step in ("all", "build"):
        if not args.db:
            raise SystemExit("build 需要 --db，指向 CBDB 的 sqlite 文件")
        build_main(args.db, full)
    if args.step in ("all", "select"):
        select_main(full, core)
    if args.step in ("all", "simplify"):
        simplify_main([full, core])
    if args.step in ("all", "supplement"):
        supplement_main(full, core)


if __name__ == "__main__":
    main()
