# -*- coding: utf-8 -*-
"""Bake kg_core/三元组.csv into viz/data.js for the local viewer."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "kg_core" / "\u4e09\u5143\u7ec4.csv"
OUT = Path(__file__).resolve().parent / "data.js"


def main() -> None:
    triples = []
    with SRC.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        if len(header) < 3:
            raise SystemExit(f"unexpected header: {header}")
        for row in reader:
            if len(row) < 3:
                continue
            head, rel, tail = row[0].strip(), row[1].strip(), row[2].strip()
            if head and rel and tail:
                triples.append([head, rel, tail])
    payload = json.dumps({"triples": triples}, ensure_ascii=False, separators=(",", ":"))
    payload = payload.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    OUT.write_text("window.KG=" + payload + ";\n", encoding="utf-8")
    print(f"wrote {OUT} triples={len(triples)} bytes={OUT.stat().st_size}")


if __name__ == "__main__":
    main()
