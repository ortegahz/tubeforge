#!/usr/bin/env python3
"""build_voiceover.py - EP03 旁白：edge-tts（word boundary）+ 统一语速 + 时间轴 + cue 同步点。

口径：
  * **语速一致 = 统一 wpm**（铁律十四），不是统一 rate 参数：每幕迭代 rate 直到实测 wpm 落在目标 ±1.5。
  * **时间轴按旁白长度重排**：每幕窗口 = 该幕旁白实测时长 + 统一间隔 gap；末幕再加 tail。
  * **cue 同步点**：script 里的 ``[[cue:name]]`` / ``[[cue:name|sfx=xxx]]`` 在 TTS 前剥掉，
    用 edge-tts 的 **WordBoundary**（真实词级时间戳，不是按比例估算）换算成绝对秒数，
    写进 audio/timeline.json 的 ``cues``；画面与音效都读这一份。

    python3 scripts/build_voiceover.py --target-wpm 155 --gap 1.5 --tail 2.0

产物：
  <outdir>/audio/vo/sceneNN.mp3        每幕 TTS
  <outdir>/audio/voiceover.wav         全片旁白轨（48 kHz / stereo）
  <outdir>/audio/voiceover_report.json 每幕 rate / wpm / 时长 / 窗口
  audio/timeline.json                  时间轴唯一真值（写进仓库）
  audio/words.json                     词级时间戳（字幕 / 竖屏字幕用，写进仓库）
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import subprocess
import sys
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DEFAULT_OUTDIR = os.path.abspath(
    os.path.join(ROOT, "..", "..", "cache", "tubeforge", "ep03_shannons_demon"))
SR = 48000
SCENE_RE = re.compile(r"^\[SCENE (\d+) \| ([^\]]+)\]\s*$", re.M)
CUE_RE = re.compile(r"\[\[cue:([a-zA-Z0-9_]+)(?:\|sfx=([a-zA-Z0-9_]+))?\]\]")


def parse_script(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as fh:
        txt = fh.read()
    marks = list(SCENE_RE.finditer(txt))
    if not marks:
        sys.exit(f"[FAIL] 没找到 [SCENE n | title] 段: {path}")
    scenes = []
    for i, m in enumerate(marks):
        body = txt[m.end(): marks[i + 1].start() if i + 1 < len(marks) else len(txt)]
        body = body.strip()
        # 剥 cue 标记，同时记下每个 cue 在「纯文本」里的字符位置
        plain_parts: list[str] = []
        cues: list[dict] = []
        pos = 0
        for cm in CUE_RE.finditer(body):
            plain_parts.append(body[pos:cm.start()])
            cues.append({"name": cm.group(1), "sfx": cm.group(2), "ci": sum(len(p) for p in plain_parts)})
            pos = cm.end()
        plain_parts.append(body[pos:])
        plain = " ".join("".join(plain_parts).split())
        scenes.append({"id": int(m.group(1)), "title": m.group(2).strip(),
                       "text": plain, "words": len(plain.split()), "cues": cues})
    return scenes


def norm_with_map(s: str) -> tuple[str, list[int]]:
    out, idx = [], []
    for i, ch in enumerate(s):
        if ch.isalnum():
            out.append(ch.lower())
            idx.append(i)
    return "".join(out), idx


async def synth(text: str, voice: str, rate: int, mp3_path: str) -> list[dict]:
    """合成一段并返回 word boundary 列表 [{text, t, d}]（秒）。"""
    import edge_tts
    com = edge_tts.Communicate(text, voice, rate=f"{rate:+d}%", boundary="WordBoundary")
    bounds: list[dict] = []
    with open(mp3_path, "wb") as fh:
        async for chunk in com.stream():
            if chunk["type"] == "audio":
                fh.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                bounds.append({"text": chunk["text"],
                               "t": chunk["offset"] / 1e7,
                               "d": chunk["duration"] / 1e7})
    return bounds


def duration(path: str) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", path], check=True, capture_output=True, text=True)
    return float(r.stdout.strip())


def decode_mono(path: str):
    import numpy as np
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "s16le", "-ar", str(SR),
                        "-ac", "1", "-"], check=True, capture_output=True)
    return np.frombuffer(r.stdout, dtype="<i2").astype("float32") / 32768.0


def align(text: str, bounds: list[dict]) -> list[dict]:
    """把 word boundary 对回原文的字符位置（ci），用于 cue / 字幕时间换算。"""
    ntext, nmap = norm_with_map(text)
    cur = 0
    out = []
    for b in bounds:
        w, _ = norm_with_map(b["text"])
        if not w:
            continue
        pos = ntext.find(w, cur)
        if pos < 0:
            continue                      # 对不上（数字 / 缩写）⇒ 跳过，不影响后续
        out.append({"text": b["text"], "t": round(b["t"], 4), "d": round(b["d"], 4),
                    "ci": nmap[pos]})
        cur = pos + len(w)
    return out


def cue_times(scene: dict, aligned: list[dict], audio_s: float) -> dict:
    """cue 名 -> 该幕音频内的相对秒数（真实词级时间戳；对不上时按字符比例兜底）。"""
    out = {}
    n = max(len(scene["text"]), 1)
    for c in scene["cues"]:
        hit = None
        for b in aligned:
            if b["ci"] >= c["ci"]:
                hit = b["t"]
                break
        if hit is None:
            hit = audio_s * c["ci"] / n
        out[c["name"]] = {"t": round(float(hit), 3), "sfx": c["sfx"]}
    return out


def fit_scene(scene: dict, voice: str, mp3: str, target_wpm: float,
              lo: int, hi: int, tries: int) -> dict:
    best = None
    rate = 0
    for _ in range(tries):
        bounds = asyncio.run(synth(scene["text"], voice, rate, mp3))
        dur = duration(mp3)
        wpm = scene["words"] / max(dur, 0.01) * 60.0
        cand = {"rate": rate, "audio_s": dur, "wpm": wpm, "bounds": bounds,
                "err": abs(wpm - target_wpm)}
        if best is None or cand["err"] < best["err"]:
            best = cand
        if cand["err"] <= 1.5:
            break
        need = rate + (target_wpm / wpm - 1.0) * 100.0
        new_rate = int(round(max(lo, min(hi, need))))
        if new_rate == rate:
            break
        rate = new_rate
    return best


def main() -> int:
    ap = argparse.ArgumentParser(description="EP03 旁白（统一语速 + word boundary + cue 时间轴）")
    ap.add_argument("--script", default=os.path.join(ROOT, "script_ep03.md"))
    ap.add_argument("--outdir", default=DEFAULT_OUTDIR)
    ap.add_argument("--voice", default="en-US-ChristopherNeural")
    ap.add_argument("--target-wpm", type=float, default=155.0)
    ap.add_argument("--gap", type=float, default=1.5, help="幕间统一间隔（秒）")
    ap.add_argument("--tail", type=float, default=2.0, help="末幕尾部留白（秒）")
    ap.add_argument("--min-rate", type=int, default=-20)
    ap.add_argument("--max-rate", type=int, default=35)
    ap.add_argument("--tries", type=int, default=5)
    ap.add_argument("--timeline-out", default=os.path.join(ROOT, "audio", "timeline.json"))
    ap.add_argument("--words-out", default=os.path.join(ROOT, "audio", "words.json"))
    ap.add_argument("--tag", default="", help="产物文件名前缀（竖屏用 short）")
    args = ap.parse_args()

    outdir = os.path.abspath(args.outdir)
    vo_dir = os.path.join(outdir, "audio", "vo")
    os.makedirs(vo_dir, exist_ok=True)
    scenes = parse_script(args.script)
    print(f"[script] {args.script}  {len(scenes)} 幕  {sum(s['words'] for s in scenes)} 词")

    rows = []
    for sc in scenes:
        mp3 = os.path.join(vo_dir, f"{args.tag}scene{sc['id']:02d}.mp3")
        best = fit_scene(sc, args.voice, mp3, args.target_wpm, args.min_rate, args.max_rate, args.tries)
        aligned = align(sc["text"], best["bounds"])
        cues = cue_times(sc, aligned, best["audio_s"])
        print(f"  S{sc['id']:<2d} words={sc['words']:4d} rate={best['rate']:+3d}% "
              f"audio={best['audio_s']:6.2f}s wpm={best['wpm']:6.1f} "
              f"bounds={len(best['bounds'])} aligned={len(aligned)} cues={len(cues)}", flush=True)
        rows.append({"id": sc["id"], "title": sc["title"], "words": sc["words"],
                     "rate": best["rate"], "audio_s": best["audio_s"], "wpm": best["wpm"],
                     "mp3": mp3, "text": sc["text"], "aligned": aligned, "cues": cues})

    gap = args.gap
    t = 0.0
    for i, r in enumerate(rows):
        win = r["audio_s"] + gap + (args.tail if i == len(rows) - 1 else 0.0)
        r["start"] = round(t, 3)
        r["end"] = round(t + win, 3)
        r["authored_dur"] = round(win, 3)
        r["vo_at"] = round(r["start"] + gap / 2.0, 3)   # 旁白在窗口里的起点
        t = r["end"]
    total = round(t, 3)
    speech = sum(r["audio_s"] for r in rows)
    wpms = [r["wpm"] for r in rows]
    print(f"[timeline] total={total:.2f}s  speech={speech:.2f}s  gap={gap:.2f}s  tail={args.tail:.2f}s")
    print(f"[语速] 目标 {args.target_wpm:.1f} wpm · 实测 {min(wpms):.1f} ~ {max(wpms):.1f} "
          f"（极差 {max(wpms) - min(wpms):.1f}）")

    # 旁白轨
    import numpy as np
    track = np.zeros(int(round(total * SR)), dtype=np.float32)
    for r in rows:
        y = decode_mono(r["mp3"])
        off = int(round(r["vo_at"] * SR))
        end = min(len(track), off + len(y))
        track[off:end] += y[: end - off]
    peak = float(np.max(np.abs(track)))
    if peak > 0.97:
        track *= 0.97 / peak
        peak = float(np.max(np.abs(track)))
    stereo = np.stack([track, track], axis=1)
    pcm = (np.clip(stereo, -1, 1) * 32767.0).astype("<i2")
    wav_path = os.path.join(outdir, "audio", f"{args.tag}voiceover.wav")
    with wave.open(wav_path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    speech_s = float(np.count_nonzero(np.abs(track) > 0.002)) / SR
    print(f"[voiceover] {wav_path}  {len(track) / SR:.2f}s  peak {20 * np.log10(max(peak, 1e-9)):.2f} dBFS")

    # 时间轴（写进仓库）
    tl = {"total": total, "voice": args.voice, "target_wpm": args.target_wpm,
          "gap": gap, "tail": args.tail, "source": "scripts/build_voiceover.py",
          "scenes": [{"id": r["id"], "title": r["title"], "start": r["start"], "end": r["end"],
                      "authored_dur": r["authored_dur"], "vo_at": r["vo_at"],
                      "words": r["words"], "rate": r["rate"],
                      "audio_s": round(r["audio_s"], 3), "wpm": round(r["wpm"], 1),
                      "cues": {k: {"t": round(r["vo_at"] + v["t"], 3), "sfx": v["sfx"]}
                               for k, v in r["cues"].items()}} for r in rows]}
    os.makedirs(os.path.dirname(os.path.abspath(args.timeline_out)), exist_ok=True)
    with open(args.timeline_out, "w", encoding="utf-8") as fh:
        json.dump(tl, fh, ensure_ascii=False, indent=1)
    print(f"[timeline] {args.timeline_out}")

    # 词级时间戳（写进仓库；字幕 / 竖屏字幕用）
    words = {"voice": args.voice, "total": total,
             "scenes": [{"id": r["id"], "text": r["text"], "audio_s": round(r["audio_s"], 3),
                         "vo_at": r["vo_at"],
                         "boundaries": r["aligned"]} for r in rows]}
    with open(args.words_out, "w", encoding="utf-8") as fh:
        json.dump(words, fh, ensure_ascii=False, indent=1)
    print(f"[words] {args.words_out}")

    rep = {"voice": args.voice, "target_wpm": args.target_wpm, "gap": gap, "tail": args.tail,
           "total": total, "speech_s": round(speech_s, 2),
           "scenes": [{k: v for k, v in r.items() if k not in ("aligned", "cues", "text", "mp3")}
                      for r in rows]}
    with open(os.path.join(outdir, "audio", f"{args.tag}voiceover_report.json"), "w",
              encoding="utf-8") as fh:
        json.dump(rep, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
