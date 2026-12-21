#!/usr/bin/env python3
"""build_voiceover.py - EP02 旁白：统一语速 + 按旁白长度重排时间轴。

口径（本轮改版）：
  * **语速一致 = 统一 wpm（每分钟词数）**，而不是统一 edge-tts 的 rate 参数。
    旧版按「塞进固定窗口」逐幕自适应 rate（+0% ~ +32%），实测各幕 wpm 129 ~ 183 ⇒ 同一条片子里
    有的幕很拖、有的幕很赶。新版把每幕都归到同一个目标 wpm（默认 150），
    于是「台词多的幕自动长一点、台词少的幕自动紧一点」，听众感知的语速完全一致。
  * **时间轴按旁白长度重排**：每幕窗口 = 该幕旁白实测时长 + 统一间隔 gap（无长段空白、也无挤压），
    11 幕合计精确 550 s。
  * 画面 / 音效 / 旁白共用同一份时间轴：audio/timeline.json（= 唯一真值）。

    python3 scripts/build_voiceover.py --target-wpm 150

产物：
  cache/tubeforge/ep02_coin_paradox/audio/vo/sceneNN.mp3   每幕 TTS
  cache/tubeforge/ep02_coin_paradox/audio/voiceover.wav     550 s 旁白轨
  cache/tubeforge/ep02_coin_paradox/audio/voiceover_report.json
  audio/timeline.json                                     新时间轴（写进仓库，画面/音效共用）
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DEFAULT_OUTDIR = os.path.abspath(
    os.path.join(ROOT, "..", "..", "cache", "tubeforge", "ep02_coin_paradox"))
TIMELINE_JSON = os.path.join(ROOT, "audio", "timeline.json")
SR = 48000
TOTAL = 550.0

# 每一幕「作者设计」的原始窗口（秒）：画面动画按这套节奏写死，改它等于改设计。
AUTHORED = {1: (0.0, 35.0), 2: (35.0, 85.0), 3: (85.0, 135.0), 4: (135.0, 200.0),
            5: (200.0, 260.0), 6: (260.0, 325.0), 7: (325.0, 380.0),
            8: (380.0, 440.0), 9: (440.0, 480.0), 10: (480.0, 525.0),
            11: (525.0, 550.0)}


def parse_script(path):
    with open(path, encoding="utf-8") as fh:
        txt = fh.read()
    pat = re.compile(r"\[SCENE (\d+) \| (\d+):(\d+)[–-](\d+):(\d+)\](.*?)(?=\n\[SCENE |\Z)", re.S)
    out = []
    for sid, _m1, _s1, _m2, _s2, body in pat.findall(txt):
        speech = " ".join(body.split())
        out.append({"id": int(sid), "text": speech, "words": len(speech.split())})
    return out


def synth(edge, text, voice, rate, out_mp3):
    cmd = [edge, "--text", text, "--voice", voice,
           "--rate", f"{rate:+d}%", "--write-media", out_mp3]
    subprocess.run(cmd, check=True, capture_output=True)
    return out_mp3


def duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", path], check=True, capture_output=True, text=True)
    return float(r.stdout.strip())


def decode_mono(path):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "s16le", "-ar", str(SR),
                        "-ac", "1", "-"], check=True, capture_output=True)
    return np.frombuffer(r.stdout, dtype="<i2").astype(np.float32) / 32768.0


def fit_scene(edge, sc, voice, mp3, target_wpm, lo, hi, tries=4):
    """合成到接近 target_wpm；每次按实测时长反推需要的 rate。"""
    rate = 0
    dur = 0.0
    for _ in range(tries):
        synth(edge, sc["text"], voice, rate, mp3)
        dur = duration(mp3)
        wpm = sc["words"] / max(dur, 0.01) * 60.0
        if abs(wpm - target_wpm) <= 1.5:
            break
        # 时长随语速近似按 (1 + rate/100) 反比缩放，反推需要的 rate
        need = rate + (target_wpm / wpm - 1.0) * 100.0
        new_rate = int(round(max(lo, min(hi, need))))
        if new_rate == rate:
            break
        rate = new_rate
    return rate, dur


def main() -> int:
    ap = argparse.ArgumentParser(description="EP02 narration TTS（统一语速 + 重排时间轴）")
    ap.add_argument("--outdir", default=DEFAULT_OUTDIR)
    ap.add_argument("--voice", default="en-US-ChristopherNeural")
    ap.add_argument("--script", default=os.path.join(ROOT, "voiceover", "script.txt"))
    ap.add_argument("--target-wpm", type=float, default=150.0, help="统一语速（词/分钟）")
    ap.add_argument("--gap", type=float, default=1.0, help="幕间最小间隔（秒）")
    ap.add_argument("--min-rate", type=int, default=-20)
    ap.add_argument("--max-rate", type=int, default=35)
    ap.add_argument("--timeline-out", default=TIMELINE_JSON)
    ap.add_argument("--edge-tts", default=os.path.abspath(os.path.join(
        ROOT, "..", "..", "cache", "dragonboat", "venv-tts", "bin", "edge-tts")))
    args = ap.parse_args()

    if not os.path.exists(args.edge_tts):
        sys.exit(f"[FAIL] edge-tts not found: {args.edge_tts}")
    outdir = os.path.abspath(args.outdir)
    vo_dir = os.path.join(outdir, "audio", "vo")
    os.makedirs(vo_dir, exist_ok=True)

    scenes = parse_script(args.script)
    if len(scenes) != 11:
        sys.exit(f"[FAIL] parsed {len(scenes):d} scenes (expect 11)")

    target = args.target_wpm
    gap = args.gap
    for attempt in range(1, 4):
        rows = []
        for sc in scenes:
            mp3 = os.path.join(vo_dir, f"scene{sc['id']:02d}.mp3")
            rate, dur = fit_scene(args.edge_tts, sc, args.voice, mp3, target,
                                  args.min_rate, args.max_rate)
            wpm = sc["words"] / max(dur, 0.01) * 60.0
            rows.append({"id": sc["id"], "words": sc["words"], "rate": rate,
                         "audio_s": dur, "wpm": wpm, "mp3": mp3})
            print(f"  S{sc['id']:<2d} words={sc['words']:3d} rate={rate:+3d}% "
                  f"audio={dur:6.2f}s wpm={wpm:6.1f}", flush=True)
        speech = sum(r["audio_s"] for r in rows)
        print(f"[pass {attempt}] sum_audio={speech:.2f}s  gap={gap:.2f}s  "
              f"total={speech + 11 * gap:.2f}s  target={target:.1f} wpm")
        if speech + 11 * gap <= TOTAL + 0.05:
            break
        # 装不下 ⇒ 整体提速：按超出比例抬高目标 wpm，再合成一轮
        scale = (speech + 11 * gap) / (TOTAL - 11 * gap)
        target *= scale
        print(f"[retry] 装不下 ⇒ 目标语速提到 {target:.1f} wpm")

    # 统一间隔：把剩余时间平分给 11 个幕间空档
    gap = (TOTAL - speech) / len(rows)
    if gap < 0.3:
        sys.exit(f"[FAIL] 旁白总长 {speech:.1f}s 超过 550 s 太多，装不下")

    t = 0.0
    for r in rows:
        a0, a1 = AUTHORED[r["id"]]
        r["start"] = round(t, 3)
        r["end"] = round(t + r["audio_s"] + gap, 3)
        r["authored_start"] = a0
        r["authored_end"] = a1
        r["authored_dur"] = round(a1 - a0, 3)
        t = r["end"]
    # 末幕吸收舍入误差，总长精确 550
    rows[-1]["end"] = round(TOTAL, 3)

    # 落盘旁白：每幕音频放在「窗口起点 + 半个间隔」处，前后留白对称
    track = np.zeros(int(TOTAL * SR), dtype=np.float32)
    for r in rows:
        y = decode_mono(r["mp3"])
        off = int(round(r["start"] + gap / 2.0) * SR)
        end = min(len(track), off + len(y))
        track[off:end] += y[:end - off]

    peak = float(np.max(np.abs(track)))
    if peak > 0.97:
        track *= 0.97 / peak
        peak = float(np.max(np.abs(track)))
    stereo = np.stack([track, track], axis=1)
    wav_path = os.path.join(outdir, "audio", "voiceover.wav")
    pcm = (np.clip(stereo, -1, 1) * 32767.0).astype("<i2")
    with wave.open(wav_path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    speech_s = float(np.count_nonzero(np.abs(track) > 0.002)) / SR
    peak_db = 20 * np.log10(max(peak, 1e-9))
    print(f"[voiceover] {wav_path}  {len(track) / SR:.2f} s  "
          f"peak {peak_db:.2f} dBFS  speech {speech_s:.1f} s")

    wpms = [r["wpm"] for r in rows]
    print(f"[语速] 目标 {target:.1f} wpm · 实测 min {min(wpms):.1f} / max {max(wpms):.1f} "
          f"（极差 {max(wpms) - min(wpms):.1f} wpm）· 幕间间隔 {gap:.2f} s")

    rep_path = os.path.join(outdir, "audio", "voiceover_report.json")
    payload = {"voice": args.voice, "target_wpm": target, "gap": round(gap, 3),
               "total": TOTAL, "speech_s": round(speech_s, 2),
               "scenes": [{k: v for k, v in r.items() if k != "mp3"} for r in rows]}
    with open(rep_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1)

    tl = {"total": TOTAL, "voice": args.voice, "target_wpm": round(target, 2),
          "gap": round(gap, 3), "source": "scripts/build_voiceover.py",
          "scenes": [{"id": r["id"], "start": r["start"], "end": r["end"],
                      "authored_start": r["authored_start"],
                      "authored_end": r["authored_end"],
                      "authored_dur": r["authored_dur"],
                      "words": r["words"], "rate": r["rate"],
                      "audio_s": round(r["audio_s"], 3),
                      "wpm": round(r["wpm"], 1)} for r in rows]}
    os.makedirs(os.path.dirname(os.path.abspath(args.timeline_out)), exist_ok=True)
    with open(args.timeline_out, "w", encoding="utf-8") as fh:
        json.dump(tl, fh, ensure_ascii=False, indent=1)
    print(f"[timeline] {args.timeline_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
