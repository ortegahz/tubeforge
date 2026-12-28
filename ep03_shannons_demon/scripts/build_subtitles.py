#!/usr/bin/env python3
"""build_subtitles.py - 由 audio/words.json（edge-tts 真实 word boundary）生成英文字幕。

与 EP02 的差别：EP02 是「按字符数比例」估算时间；EP03 用 **真实词级时间戳**（edge-tts WordBoundary），
所以字幕时间与配音逐词对齐（仍建议人耳抽查 2~3 处数字）。

    python3 scripts/build_subtitles.py                       # 长视频 -> cache/.../subtitles.srt
    python3 scripts/build_subtitles.py --words audio/short_words.json --out cache/.../short/subtitles.srt
"""
from __future__ import annotations

import argparse
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DEFAULT_OUT = os.path.abspath(os.path.join(
    ROOT, "..", "..", "cache", "tubeforge", "ep03_shannons_demon", "subtitles.srt"))
MAX_CHARS = 84
MAX_WORDS = 12


def time_at(bounds, ci, fallback):
    for b in bounds:
        if b["ci"] >= ci:
            return b["t"]
    return fallback


def srt_time(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def chunks_for(scene, max_words, max_chars):
    text = scene["text"]
    words = [(m.group(0), m.start()) for m in re.finditer(r"\S+", text)]
    out, cur = [], []
    for w, ci in words:
        trial = cur + [(w, ci)]
        joined = " ".join(x[0] for x in trial)
        if cur and (len(trial) > max_words or len(joined) > max_chars):
            out.append(cur)
            cur = [(w, ci)]
        else:
            cur = trial
        # 句末优先断句（至少 6 个词才断，避免过碎的字幕）
        if cur and cur[-1][0][-1] in ".?!:" and len(cur) >= 6:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--words", default=os.path.join(ROOT, "audio", "words.json"))
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--max-words", type=int, default=MAX_WORDS)
    ap.add_argument("--max-chars", type=int, default=MAX_CHARS)
    args = ap.parse_args()

    with open(args.words, encoding="utf-8") as fh:
        words = json.load(fh)
    lines, idx, last_end = [], 0, 0.0
    for sc in words["scenes"]:
        vo_at = float(sc["vo_at"])
        audio_s = float(sc["audio_s"])
        chunks = chunks_for(sc, args.max_words, args.max_chars)
        for i, ch in enumerate(chunks):
            t0 = vo_at + time_at(sc["boundaries"], ch[0][1], 0.0)
            if i + 1 < len(chunks):
                t1 = vo_at + time_at(sc["boundaries"], chunks[i + 1][0][1], audio_s)
            else:
                t1 = vo_at + audio_s
            t0 = max(t0, last_end)
            t1 = max(t1, t0 + 0.2)
            idx += 1
            lines.append(str(idx))
            lines.append(f"{srt_time(t0)} --> {srt_time(t1)}")
            lines.append(" ".join(x[0] for x in ch))
            lines.append("")
            last_end = t1
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print(f"[subtitles] {args.out}  {idx} cues  末条结束 {last_end:.2f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
