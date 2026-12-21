#!/usr/bin/env python3
"""build_subtitles.py - 由逐字旁白稿 + 时间轴生成英文字幕（subtitles.srt）。

口径：字幕文本 = 旁白原稿逐字（未经 ASR 改写）；时间轴 = 该幕旁白实测音频在成片里的实际位置，
按字符数比例分配到每条 cue。**这是按比例的自动对齐，不是 ASR 逐词对齐**（本轮无 ASR 授权），
交付前建议人耳抽查 2~3 处数字。

    python3 scripts/build_subtitles.py --out <episode_dir>/subtitles.srt
"""
from __future__ import annotations

import argparse
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DEFAULT_OUT = os.path.abspath(os.path.join(
    ROOT, "..", "..", "cache", "tubeforge", "ep02_coin_paradox", "subtitles.srt"))
MAX_CHARS = 84
MAX_WORDS = 14


def parse_script(path):
    with open(path, encoding="utf-8") as fh:
        txt = fh.read()
    pat = re.compile(r"\[SCENE (\d+) \| [^\]]+\](.*?)(?=\n\[SCENE |\Z)", re.S)
    out = []
    for sid, body in pat.findall(txt):
        out.append({"id": int(sid), "text": " ".join(body.split())})
    return out


def chunk_words(words):
    chunks = []
    cur = []
    for w in words:
        trial = cur + [w]
        if cur and (len(" ".join(trial)) > MAX_CHARS or len(trial) > MAX_WORDS):
            chunks.append(cur)
            cur = [w]
        else:
            cur = trial
    if cur:
        chunks.append(cur)
    return chunks


def srt_time(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--script", default=os.path.join(ROOT, "voiceover", "script.txt"))
    ap.add_argument("--timeline", default=os.path.join(ROOT, "audio", "timeline.json"))
    args = ap.parse_args()

    with open(args.timeline, encoding="utf-8") as fh:
        tl = json.load(fh)
    scenes = {x["id"]: x for x in tl["scenes"]}
    gap = float(tl["gap"])
    lines = []
    idx = 0
    for sc in parse_script(args.script):
        meta = scenes[sc["id"]]
        t0 = float(meta["start"]) + gap / 2.0
        span = float(meta["audio_s"])
        chunks = chunk_words(sc["text"].split())
        total = sum(len(c) for c in chunks) or 1
        t = t0
        for chunk in chunks:
            dur = span * len(chunk) / total
            idx += 1
            lines.append(str(idx))
            lines.append(f"{srt_time(t)} --> {srt_time(t + dur)}")
            lines.append(" ".join(chunk))
            lines.append("")
            t += dur
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print(f"[subtitles] {args.out}  {idx} cues  末条结束 {t:.2f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
