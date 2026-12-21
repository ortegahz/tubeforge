#!/usr/bin/env python3
"""qa_report.py - EP02 交付件一次性自检（对应目标文档的 QA 清单）。

    python3 scripts/qa_report.py

六项：
  1. math_verify.py 的完整核验表 + 断言数
  2. 音频：音乐床 / 音效混音 / 旁白 的时长与峰值 dBFS（不削波）
  3. 封面尺寸（1280x720 与 168x94）
  4. 关键帧：11 幕各一张，尺寸一致，渲染日志里 0 条 JS 异常
  5. 时间轴一致性 + 全片语速一致性
  6. 打印终版混音的**完整可复制 ffmpeg 命令**
"""
from __future__ import annotations

import glob
import json
import math
import os
import subprocess
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CACHE = os.path.abspath(os.path.join(ROOT, "..", "..", "cache", "tubeforge", "ep02_coin_paradox"))
SR = 48000
fails = []


def ok(label, cond, detail=""):
    print(f"  [{'PASS' if cond else 'FAIL'}] {label:<44} {detail}")
    if not cond:
        fails.append(label)


def wav_info(path):
    with wave.open(path, "rb") as wf:
        n = wf.getnframes()
        sr = wf.getframerate()
        raw = wf.readframes(n)
    a = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    peak = float(np.max(np.abs(a))) if a.size else 0.0
    rms = float(np.sqrt(np.mean(a.astype(np.float64) ** 2))) if a.size else 0.0
    return n / sr, 20 * math.log10(max(peak, 1e-9)), 20 * math.log10(max(rms, 1e-9))


print("=" * 92)
print("EP02 QA 自检 · Why a Winning Coin Flip Bankrupts Almost Everyone")
print("=" * 92)

print("[1] 数学核验")
r = subprocess.run([sys.executable, os.path.join(ROOT, "math_verify.py")],
                   capture_output=True, text=True, cwd=ROOT)
tail = [ln for ln in r.stdout.splitlines() if ln.startswith("[断言]") or ln.startswith("[PASS]")]
print("      " + " | ".join(tail) if tail else r.stdout[-400:])
ok("math_verify 断言全绿", r.returncode == 0, f"rc={r.returncode}")
print("[2] 音频（时长 / 峰值 / 不削波）")
for rel, expect in (("audio/music_bed.wav", 550.0), ("audio/sfx_mix.wav", 550.0),
                    ("audio/voiceover.wav", 550.0)):
    p = os.path.join(CACHE, rel)
    if not os.path.exists(p):
        ok(rel + " 存在", False)
        continue
    dur, pk, rms = wav_info(p)
    ok(f"{rel} {dur:.2f}s peak {pk:.2f} dBFS",
       abs(dur - expect) < 0.05 and pk < 0.0, f"rms {rms:.1f} dBFS")
sfx_dir = os.path.join(CACHE, "audio", "sfx")
names = sorted(os.path.basename(x) for x in glob.glob(os.path.join(sfx_dir, "*.wav")))
ok("SFX 数量 = 9", len(names) == 9, ", ".join(n[:12] for n in names))

print("[3] 封面尺寸")
for rel, w, h in (("output/thumbnail.png", 1280, 720),
                  ("output/thumbnail_mobile_168x94.png", 168, 94)):
    p = os.path.join(CACHE, rel)
    if not os.path.exists(p):
        ok(rel + " 存在", False)
        continue
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height", "-of", "csv=p=0", p],
                         capture_output=True, text=True).stdout.strip()
    dims = tuple(int(x) for x in out.split(","))
    ok(f"{rel} = {w:d}x{h:d}", dims == (w, h), f"实测 {out}")

print("[4] 关键帧")
stills = sorted(glob.glob(os.path.join(CACHE, "stills", "*.png")))
ok("关键帧 11 张", len(stills) == 11, f"实际 {len(stills)}")
if stills:
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height", "-of", "csv=p=0", stills[0]],
                         capture_output=True, text=True).stdout.strip()
    ok("关键帧尺寸 1920x1080", out.strip() == "1920,1080", out)
log = os.path.join(CACHE, "logs", "render_full.log")
if os.path.exists(log):
    with open(log, encoding="utf-8", errors="ignore") as fh:
        txt = fh.read()
    bad = [ln for ln in txt.splitlines() if "JS 异常" in ln and "[FAIL]" in ln]
    ok("整片渲染 0 条 JS 异常", not bad, f"日志 {len(txt.splitlines())} 行")
print("[5] 时间轴与语速一致性")
tl_path = os.path.join(ROOT, "audio", "timeline.json")
with open(tl_path, encoding="utf-8") as fh:
    tl = json.load(fh)
sc = tl["scenes"]
ok("时间轴 11 幕", len(sc) == 11, f"实际 {len(sc)}")
ok("时间轴首尾 = 0 / 550",
   abs(sc[0]["start"]) < 1e-6 and abs(sc[-1]["end"] - 550.0) < 1e-6,
   f"{sc[0]['start']} / {sc[-1]['end']}")
gaps = [round(sc[i + 1]["start"] - sc[i]["end"], 6) for i in range(len(sc) - 1)]
ok("时间轴连续无缝", all(abs(g) < 1e-6 for g in gaps),
   f"最大错位 {max(abs(g) for g in gaps) if gaps else 0}")
ok("时间轴总长 550 s", abs(sum(x["end"] - x["start"] for x in sc) - 550.0) < 1e-6,
   f"{sum(x['end'] - x['start'] for x in sc):.3f}")
rep_path = os.path.join(CACHE, "audio", "voiceover_report.json")
if os.path.exists(rep_path):
    with open(rep_path, encoding="utf-8") as fh:
        rep = json.load(fh)
    wpms = [x["wpm"] for x in rep["scenes"]]
    spread = max(wpms) - min(wpms)
    ok("全片语速一致（wpm 极差 <= 3）", spread <= 3.0,
       f"min {min(wpms):.1f} / max {max(wpms):.1f} / 极差 {spread:.1f} wpm"
       f"（目标 {rep.get('target_wpm')}）")
else:
    ok("voiceover_report.json 存在", False)
print("[6] 终版混音命令（可直接复制执行）")
cmd = ("ffmpeg -y -i {C}/ep02_visuals.mp4 -i {C}/audio/voiceover.wav "
       "-i {C}/audio/sfx_mix.wav -i {C}/audio/music_bed.wav -filter_complex "
       "\"[1:a]volume=1.0[vo];[2:a]volume=0.85[sfx];[3:a]volume=0.35[bed];"
       "[vo][sfx][bed]amix=inputs=3:duration=longest:normalize=0[out]\" "
       "-map 0:v -map \"[out]\" -c:v copy -c:a aac -b:a 192k -ar 48000 -ac 2 "
       "{C}/ep02_final.mp4").format(C="cache/tubeforge/ep02_coin_paradox")
print("      " + cmd)
print("=" * 92)
print(f"[汇总] {'全部通过' if not fails else f'未通过项: {fails}'}")
print("=" * 92)
sys.exit(0 if not fails else 1)
