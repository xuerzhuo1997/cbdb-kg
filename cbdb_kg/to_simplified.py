# -*- coding: utf-8 -*-
"""把已抽出的图谱文本从繁体转为简体。编号列只含 ASCII，不会被改写。"""
import csv
import json
import os
from opencc import OpenCC

cc = OpenCC("t2s")
cache = {}


def conv(value):
    if not isinstance(value, str) or value == "" or value.isascii():
        return value
    hit = cache.get(value)
    if hit is None:
        hit = cc.convert(value)
        cache[value] = hit
    return hit


def convert_csv(path):
    tmp = path + ".tmp"
    with open(path, encoding="utf-8-sig", newline="") as src, open(
        tmp, "w", encoding="utf-8-sig", newline=""
    ) as dst:
        reader = csv.reader(src)
        writer = csv.writer(dst)
        n = 0
        for row in reader:
            writer.writerow([conv(cell) for cell in row])
            n += 1
            if n % 400000 == 0:
                print(f"  {os.path.basename(path)} {n}", flush=True)
    os.replace(tmp, path)
    print(f"csv {path} rows={n}")


def convert_json(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    def walk(obj):
        if isinstance(obj, str):
            return conv(obj)
        if isinstance(obj, list):
            return [walk(x) for x in obj]
        if isinstance(obj, dict):
            return {walk(k) if isinstance(k, str) else k: walk(v) for k, v in obj.items()}
        return obj

    with open(path, "w", encoding="utf-8") as f:
        json.dump(walk(data), f, ensure_ascii=False, indent=2)
    print(f"json {path}")


def convert_text(path):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    with open(path, "w", encoding="utf-8") as f:
        f.write(conv(text) if not text.isascii() else text)
    print(f"txt {path}")


def main(folders):
    files = []
    for folder in folders:
        if not os.path.isdir(folder):
            continue
        for name in os.listdir(folder):
            files.append(os.path.join(folder, name))
    if not files:
        raise SystemExit("没有找到要转换的文件")
    for path in files:
        low = path.lower()
        print("start", path, flush=True)
        try:
            if low.endswith(".csv"):
                convert_csv(path)
            elif low.endswith(".json"):
                convert_json(path)
            elif low.endswith((".txt", ".md")):
                convert_text(path)
        except PermissionError:
            print("skip locked", path, flush=True)
    print("cache", len(cache))


if __name__ == "__main__":
    raise SystemExit("请使用 python -m cbdb_kg")
