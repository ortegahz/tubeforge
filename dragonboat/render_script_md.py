#!/usr/bin/env python3
"""Render script_bilingual.md from script_bilingual.json + timing.json.

Every duration / timecode in the markdown comes from timing.json, i.e. from the
ffprobe measurement of the file edge-tts actually produced. Nothing is estimated.
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def ts(seconds: float) -> str:
    total = int(round(seconds))
    return f"{total // 60:02d}:{total % 60:02d}.{int(round((seconds % 1) * 100)):02d}"


def main() -> None:
    script = json.loads((HERE / "script_bilingual.json").read_text(encoding="utf-8"))
    timing = json.loads((HERE / "timing.json").read_text(encoding="utf-8"))
    segs = timing["segments"]
    by_beat: dict[int, dict[str, dict]] = {}
    for seg in segs:
        by_beat.setdefault(seg["beat_id"], {})[seg["lang"]] = seg

    out: list[str] = []
    out.append(f"# {script['title']} —— 中英双语口播稿（逐句对照）")
    out.append("")
    out.append(f"> 目标时长 {script['duration_target_seconds']} 秒（4 分钟）｜"
               f"**实测时间线 {timing['totals']['timeline_seconds']:.3f} s "
               f"= {timing['totals']['timeline_mm_ss']}**｜"
               f"语音净时长 {timing['totals']['speech_seconds']:.3f} s｜"
               f"{timing['totals']['beats']} 段 × 中英 2 句 = {timing['totals']['segments']} 句")
    out.append("")
    out.append("## 0. 来源与口径（先读这段）")
    out.append("")
    out.append(f"- **稿件来源**：`provenance = {script['provenance']}`。")
    out.append(f"- {script['provenance_note']}")
    out.append("- **时间码口径**：每一句先由 edge-tts 单独合成成一个音频文件，再用 `ffprobe` 读该文件的真实时长；"
               "时间线 = 按「中文句 → 英文句」的顺序首尾相接，句间插入固定 "
               f"{timing['gap_seconds']} s 静音。**没有手算时长、没有估算。**")
    out.append(f"- **配音**：`{timing['voices']['zh']}`（中文）/ `{timing['voices']['en']}`（英文），"
               "语速 `--rate=+0%`（默认）。")
    out.append("- **本文件不是 ASR 机器转写**：它是**按 TTS 实测时长对齐**的转写；"
               "逐句原文与 TTS 送入文本 100% 一致（见 `timing.json` 的 `segments[].text`）。")
    out.append("")
    out.append("## 1. 逐句对照表（含实测时长与时间码）")
    out.append("")
    out.append("| # | 场景 | 中文原文 | English | 中文时长 | 英文时长 | 中文时间码 | 英文时间码 |")
    out.append("|:--|:--|:--|:--|--:|--:|:--|:--|")
    for beat in script["beats"]:
        zh = by_beat[beat["id"]]["zh"]
        en = by_beat[beat["id"]]["en"]
        out.append(
            f"| {beat['id']} | {beat['scene']} | {zh['text']} | {en['text']} | "
            f"{zh['duration_s']:.3f}s | {en['duration_s']:.3f}s | "
            f"{ts(zh['start_s'])}–{ts(zh['end_s'])} | {ts(en['start_s'])}–{ts(en['end_s'])} |"
        )
    out.append("")
    out.append("## 2. 中文全文（可直接送 TTS / 配音）")
    out.append("")
    for beat in script["beats"]:
        out.append(f"**[{beat['id']}] {beat['scene']}**　{beat['zh']}")
    out.append("")
    out.append("## 3. English full script (ready for TTS / voice-over)")
    out.append("")
    for beat in script["beats"]:
        out.append(f"**[{beat['id']}] {beat['scene']}**　{beat['en']}")
    out.append("")
    out.append("## 4. 交付文件")
    out.append("")
    out.append("| 文件 | 内容 |")
    out.append("|:--|:--|")
    out.append("| `script_bilingual.json` | 逐句中英文源稿（机器可读，唯一编辑源） |")
    out.append("| `script_bilingual.md` | 本文件：逐句对照表 + 全文 |")
    out.append("| `timing.json` | 每句的实测时长、起止时间码、音频文件路径（机器可读） |")
    out.append("| `subtitles.zh-en.srt` | 双语时间轴转写（中文句与英文句按播放顺序） |")
    out.append("| `subtitles.zh.srt` / `subtitles.en.srt` | 单语轨（时间码与双语轨一致） |")
    out.append("| `subtitles.zh-en.vtt` | 同上，VTT 格式 |")
    out.append("| `TTS_TIMING.md` | 计时方法、环境、复现命令、逐句实测表 |")
    out.append("| `make_transcript.py` | 合成 + 计时 + 生成转写（一条命令重跑） |")
    out.append("| `verify_transcript.py` | 自检：句数 / 时间码单调 / 与混音实测一致 |")
    out.append("")
    (HERE / "script_bilingual.md").write_text("\n".join(out), encoding="utf-8")
    print(f"wrote {HERE / 'script_bilingual.md'}")


if __name__ == "__main__":
    main()
