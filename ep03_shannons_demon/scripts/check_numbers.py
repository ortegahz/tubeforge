#!/usr/bin/env python3
"""check_numbers.py - 「零手填数字」闸门。

逐条核验 data/script_numbers.json：
  * 短语必须真的出现在配音稿（script_ep03.md / short_script_ep03.txt）里；
  * metrics.json 里对应字段按 mode 取整后必须等于稿子里说的数；
  * 画面里的字面量（onscreen_literals）必须出现在 web/*.js 源码里，且等于 metrics 的值。

    python3 scripts/check_numbers.py
"""
from __future__ import annotations

import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def resolve(obj, path):
    cur = obj
    for part in path.split("."):
        if isinstance(cur, list):
            cur = cur[int(part)]
        else:
            cur = cur[part]
    return cur


def apply_mode(value, mode, start=10000.0):
    if mode == "exact":
        return value
    if mode == "round":
        return round(value)
    if mode == "round1":
        return round(value, 1)
    if mode == "round2":
        return round(value, 2)
    if mode == "nearest_100":
        return round(value / 100.0) * 100
    if mode == "nearest_1000":
        return round(value / 1000.0) * 1000
    if mode == "nearest_100000":
        return round(value / 100000.0) * 100000
    if mode == "floor":
        return math.floor(value)
    if mode == "floor_int":
        return math.floor(value)
    if mode == "pct_round":
        return round(value * 100.0)
    if mode == "pct_floor":
        return math.floor(value * 100.0)
    if mode == "gain_pct_round":
        return round((value - 1.0) * 100.0)
    if mode == "gain_pct_floor":
        return math.floor((value / start - 1.0) * 100.0)
    if mode == "pair_pct":
        return round((value - 1.0) * 100.0, 1)
    if mode == "ratio_floor":
        return math.floor(value / start)
    raise SystemExit(f"[FAIL] 未知 mode: {mode}")


def main() -> int:
    with open(os.path.join(ROOT, "data", "metrics.json"), encoding="utf-8") as fh:
        m = json.load(fh)
    with open(os.path.join(ROOT, "data", "script_numbers.json"), encoding="utf-8") as fh:
        spec = json.load(fh)
    with open(os.path.join(ROOT, "script_ep03.md"), encoding="utf-8") as fh:
        long_txt = fh.read()
    with open(os.path.join(ROOT, "short_script_ep03.txt"), encoding="utf-8") as fh:
        short_txt = fh.read()
    js = ""
    for name in ("engine.js", "short.js"):
        with open(os.path.join(ROOT, "web", name), encoding="utf-8") as fh:
            js += fh.read()
    start = float(m["main"]["start"])

    fails, checked = [], 0
    for e in spec["entries"]:
        phrase = e["phrase"]
        where = e.get("where", "script")
        haystack = long_txt + ("\n" + short_txt if "short" in where else "")
        norm = re.sub(r"\s+", " ", haystack).lower()
        if phrase.lower() not in norm:
            fails.append(f"短语未出现在稿子里: {phrase!r}")
            continue
        val = resolve(m, e["metric"])
        got = apply_mode(float(val), e["mode"], start)
        checked += 1
        if abs(float(got) - float(e["stated"])) > 1e-9:
            fails.append(f"{phrase!r}: metrics={val} mode={e['mode']} -> {got} != stated {e['stated']}")
        if "also" in e:
            v2 = resolve(m, e["also"]["metric"])
            g2 = apply_mode(float(v2), e["mode"], start)
            checked += 1
            if abs(float(g2) - float(e["also"]["stated"])) > 1e-9:
                fails.append(f"{phrase!r} (also): metrics={v2} -> {g2} != {e['also']['stated']}")

    for e in spec["onscreen_literals"]:
        if e["literal"] not in js:
            fails.append(f"画面字面量未出现在 web/*.js: {e['literal']!r}")
            continue
        val = resolve(m, e["metric"])
        got = apply_mode(float(val), e["mode"], start)
        checked += 1
        if abs(float(got) - float(e["stated"])) > 1e-9:
            fails.append(f"画面 {e['literal']!r}: metrics={val} mode={e['mode']} -> {got} != {e['stated']}")

    print(f"[numbers] 核验 {checked} 项（口播 {len(spec['entries'])} 条 / 画面 {len(spec['onscreen_literals'])} 条）")
    if fails:
        for f in fails:
            print("   FAIL:", f)
        return 1
    print("[numbers] 全部通过：稿子与画面里的每个具体数字都来自 metrics.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
