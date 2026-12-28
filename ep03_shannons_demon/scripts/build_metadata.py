#!/usr/bin/env python3
"""build_metadata.py - 由 timeline.json + metrics.json 生成发布文案（章节时间戳自动算，不手写）。

    python3 scripts/build_metadata.py

产物：
  ep03_shannons_demon/metadata_ep03.md            交付件（人读：标题 / 简介 / 置顶评论 / Short 文案）
  <cache>/ep03_shannons_demon/publish_kit.md      上传脚本 src/publish_youtube.py 的输入
  <cache>/ep03_shannons_demon/script.md           分幕表（与章节时间戳交叉校验）
  <cache>/ep03_shannons_demon/assets/bgm/bgm.json  CC0 曲目归属（从 EP01 已核验副本复制）
  <cache>/ep03_shannons_demon/thumbnail_ep03.png  封面（从 output/ 复制到 EP 根，供上传脚本读取）
"""
from __future__ import annotations

import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WORKSPACE = os.path.abspath(os.path.join(ROOT, "..", ".."))
CACHE = os.path.join(WORKSPACE, "cache", "tubeforge", "ep03_shannons_demon")

TITLE = "How Two 0% Return Investments Turn $10,000 Into $105,451"
TITLE_ALTS = [
    "Why 50/50 Rebalancing Turns Two 0% Assets Into $105,451",
    "Two 0% Investments Combined Somehow Return 10x",
]
HOOK = ("Two investments that both return 0% can still turn $10,000 into $105,451 - if you split them "
        "50/50 and rebalance after every move. No predictions, no leverage, no stock picking: the same "
        "coin, the same odds, pure arithmetic.")
SOURCES = ("Sources: every number in this video is produced by a deterministic simulation computed and "
           "asserted in this project's own code ({n} assertions). Asset A pays x2.0 or x0.5 per round with "
           "50/50 odds and cash pays 0%; the 50/50 rebalanced portfolio ends at $10,000 x 1.125^20 = "
           "${rebal:,.2f} after 40 rounds (20 doubles, 20 halves). The Monte Carlo section uses {paths:,} "
           "seeded random paths (seed {seed}). The reality-check section uses stated hypothetical assets "
           "(+20% / -16.67% per round with zero geometric growth, and +25% / -10% for the trending case), a "
           "stated one-side fee model and a stated 15% tax on realized gains - none of it is historical "
           "market data, and no third-party market data is used anywhere in this video.")
CHART_NOTE = ("Chart note: the 40-round paths in the main experiment use an alternating double/halve order; "
              "the Monte Carlo section re-runs the same model on {paths:,} seeded random orders (seed {seed}), "
              "and the reality-check charts use stated hypothetical assets rather than historical market data.")
AI_DISCLOSURE = (
    "Narration is synthetic: Microsoft Edge text-to-speech (voice en-US-ChristopherNeural) - a generated "
    "voice, no human recordings. Every visual is rendered by code (HTML/CSS/Canvas 2D, one deterministic "
    "clock, {frames:,} frames at 1920x1080); there are no AI-generated images, no stock footage and no "
    "third-party media. Disclosure line used in the description: \"Narration: AI-generated voice. "
    "Visuals: code-rendered. Music: CC0.")
VISUALS = "Visuals: code-rendered (HTML/CSS/Canvas 2D); no AI-generated images or video."
TAGS = [
    "rebalancing", "portfolio rebalancing", "volatility harvesting", "shannon's demon",
    "asset allocation", "compound returns", "volatility drag", "position sizing",
    "risk management", "portfolio theory", "quant finance", "index investing",
    "50/50 portfolio", "investment strategy", "diversification", "math of money",
]
PINNED_COMMENT = (
    "Quick poll for the comments: do you rebalance on a calendar (same date every quarter) or on a "
    "threshold (only when a sleeve drifts too far)? I'm genuinely curious which one more people use - "
    "and which one you'd trust with your own money. The full math, plus the fee and tax stress test, "
    "is in the video.")
SHORT_TITLE = "Two 0% Investments -> $105,451"
SHORT_DESC = (
    "Two investments that both return 0%... split them 50/50, rebalance after every move, and "
    "$10,000 becomes $105,451. The full breakdown - fees, taxes, and when it stops working - is in "
    "the related video. Educational simulation, not financial advice. Narration: AI-generated voice.")


def mmss(sec: float) -> str:
    s = int(sec)
    return f"{s // 60:02d}:{s % 60:02d}"


def main() -> int:
    with open(os.path.join(ROOT, "audio", "timeline.json"), encoding="utf-8") as fh:
        tl = json.load(fh)
    with open(os.path.join(ROOT, "data", "metrics.json"), encoding="utf-8") as fh:
        m = json.load(fh)
    os.makedirs(os.path.join(CACHE, "assets", "bgm"), exist_ok=True)

    chapters = [(int(sc["start"]), sc["title"]) for sc in tl["scenes"]]
    total = float(tl["total"])
    frames = int(round(total * 30))
    fmt = {"n": m["assertion_count"], "rebal": m["main"]["rebal_end"], "paths": m["mc"]["paths"],
           "seed": m["mc"]["seed"], "frames": frames}
    sources = SOURCES.format(**fmt)
    chart_note = CHART_NOTE.format(**fmt)
    ai = AI_DISCLOSURE.format(**fmt)

    # ---- publish_kit.md（上传脚本输入）
    kit = ["# EP03 publish kit", "", "## Title", f"**{TITLE}**", "", "A/B alternatives:"]
    kit += [f"{i + 1}. {t}" for i, t in enumerate(TITLE_ALTS)]
    kit += ["", "## Description", HOOK, "", "Chapters:"]
    kit += [f"{mmss(s)} {label}" for s, label in chapters]
    kit += ["", sources, "", "## Chart note", chart_note, "", "## AI disclosure", ai, "",
            "## Visuals", VISUALS, "", "## Music",
            "- Track: \"Ambient music test, Yamaha CK61\" - Wilfredo Rodriguez (Wilfredor)",
            "- Licence: CC0 1.0 Universal Public Domain Dedication",
            "- License URL: https://creativecommons.org/publicdomain/zero/1.0/deed.en",
            "- Track page: https://commons.wikimedia.org/wiki/File:Ambient_music_test,_Yamaha_CK61.flac",
            "- Level: bed sits about 19 dB under the narration (bed gain 0.22 on a -26 dBFS RMS bed)",
            "", "## Metadata",
            "- Category: 28 (Science & Technology)",
            "- Made for kids: No",
            "- Visibility at upload: Public (user authorized 2026-12-25: automatic upload and publish)",
            f"- Tags: {', '.join(TAGS)}",
            "- Language: English; subtitles: English (subtitles.srt, word-level timings from edge-tts)",
            "- Thumbnail: thumbnail_ep03.png (1280x720)",
            "", "## Human checklist before publishing (agent ran the automated gates instead)",
            "1. Listen to the whole video once: voice quality, uniform pacing, pronunciation of the numbers.",
            "2. Spot-check the captions (subtitles.srt) - timings come from edge-tts word boundaries.",
            "3. Confirm the title / description wording and the AI disclosure comply with the channel's policy.",
            "4. After upload, open YouTube Studio -> Checks and confirm this track raises no Content ID claim.",
            ""]
    with open(os.path.join(CACHE, "publish_kit.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(kit))

    # ---- script.md（分幕表）
    rows = ["# EP03 scene table (script.md)", "",
            "| ID | Title | Words | Audio_s | WPM | Start |", "|----|-------|-------|---------|-----|-------|"]
    for sc in tl["scenes"]:
        rows.append(f"| {sc['id']:02d} | {sc['title']} | {sc['words']} | {sc['audio_s']:.2f} | "
                    f"{sc['wpm']:.1f} | {mmss(sc['start'])} |")
    rows.append("")
    rows.append("Scene windows (seconds): " + " · ".join(
        f"S{sc['id']} {sc['start']:.2f}-{sc['end']:.2f}" for sc in tl["scenes"]))
    with open(os.path.join(CACHE, "script.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(rows) + "\n")

    # ---- bgm.json / 封面复制
    src_bgm = os.path.join(WORKSPACE, "cache", "ep01_sequence_risk", "assets", "bgm", "bgm.json")
    if not os.path.isfile(src_bgm):
        sys.exit(f"[FAIL] 缺 CC0 曲目归属文件：{src_bgm}")
    shutil.copyfile(src_bgm, os.path.join(CACHE, "assets", "bgm", "bgm.json"))
    thumb_src = os.path.join(CACHE, "output", "thumbnail_ep03.png")
    if os.path.isfile(thumb_src):
        shutil.copyfile(thumb_src, os.path.join(CACHE, "thumbnail_ep03.png"))
    else:
        print(f"[warn] 封面还没渲染：{thumb_src}")

    # ---- metadata_ep03.md（交付件）
    md = ["# EP03 · 发布文案（metadata_ep03.md）", "",
          f"> 由 `scripts/build_metadata.py` 生成；章节时间戳来自 `audio/timeline.json`（**实测旁白时长**，不是手写）。",
          f"> 总长 {total:.2f} s（{mmss(total)}）· {len(chapters)} 幕 · {sum(sc['words'] for sc in tl['scenes'])} 词",
          "", "## 标题", "", f"**主标题**：{TITLE}（{len(TITLE)} 字符）", "", "A/B 备选（≤65 字符，无生僻术语）："]
    md += [f"{i + 1}. {t}（{len(t)} 字符）" for i, t in enumerate(TITLE_ALTS)]
    md += ["", "## 简介（前两行 = 钩子；章节自动生成）", "", HOOK, "", "Chapters:"]
    md += [f"{mmss(s)} {label}" for s, label in chapters]
    md += ["", sources, "", chart_note, "",
           "Music: \"Ambient music test, Yamaha CK61\" by Wilfredo Rodriguez (Wilfredor) - CC0 1.0 "
           "Universal Public Domain Dedication (https://creativecommons.org/publicdomain/zero/1.0/deed.en). "
           "Source: https://commons.wikimedia.org/wiki/File:Ambient_music_test,_Yamaha_CK61.flac", "",
           "This video is an educational mathematical simulation only - not financial advice. Past "
           "performance does not predict future results. Narration: AI-generated voice (synthetic speech). "
           + VISUALS, "",
           "## 置顶评论草稿（发布后立刻发 + 置顶）", "", PINNED_COMMENT, "",
           "## Short 文案（上传后在 Studio 把 Related video 指向本期长视频）", "",
           f"- Short 标题：{SHORT_TITLE}", f"- Short 简介：{SHORT_DESC}",
           "- 关联视频：YouTube Studio → Shorts → 本条 → Related video → 选 EP03 长视频", "",
           "## 标签", "", ", ".join(TAGS), "",
           f"（{len(TAGS)} 个，字符总和 {sum(len(t) for t in TAGS)} ≤ 500）", ""]
    with open(os.path.join(ROOT, "metadata_ep03.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(md))

    print(f"[kit] {os.path.join(CACHE, 'publish_kit.md')}")
    print(f"[script] {os.path.join(CACHE, 'script.md')}")
    print(f"[metadata] {os.path.join(ROOT, 'metadata_ep03.md')}")
    print(f"[chapters] {len(chapters)} 章：" + " | ".join(f"{mmss(s)} {l}" for s, l in chapters))
    return 0


if __name__ == "__main__":
    sys.exit(main())
