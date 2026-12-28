#!/usr/bin/env python3
"""build_audio.py - EP03 程序化 SFX + CC0 音乐床 + 音效混合（numpy + wave，48 kHz / 16-bit / stereo）。

    python3 audio/build_audio.py              # 生成全部
    python3 audio/build_audio.py --verify     # 只校验时长 / 峰值

音乐床：沿用 EP01 已核验的 CC0 曲目（Wilfredor「Ambient music test, Yamaha CK61」，
CC0 1.0，见 cache/ep01_sequence_risk/assets/bgm/bgm.json）；按 usable_loop_region 循环 +
2 s 等功率交叉淡化，裁到成片长度，首尾淡入淡出。
音效时间：全部来自 audio/timeline.json 的 cue（真实 word boundary），映射表在 audio/cue_sheet.json。
"""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import wave

import numpy as np

SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WORKSPACE = os.path.abspath(os.path.join(ROOT, "..", ".."))
DEFAULT_OUTDIR = os.path.join(WORKSPACE, "cache", "tubeforge", "ep03_shannons_demon")
BGM_SRC = os.path.join(WORKSPACE, "cache", "ep01_sequence_risk", "assets", "bgm",
                       "wilfredor_ambient_yamaha_ck61.flac")
BGM_USABLE_S = 194.6          # bgm.json 的 usable_loop_region_s
CROSSFADE_S = 2.0


def write_wav(path, data):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    if data.ndim == 1:
        data = np.stack([data, data], axis=1)
    pcm = (np.clip(data, -1.0, 1.0) * 32767.0).astype("<i2")
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    return path


def dbfs(x):
    peak = float(np.max(np.abs(x))) if np.size(x) else 0.0
    return -120.0 if peak <= 0 else 20.0 * math.log10(peak)


def env_exp(n, decay_s):
    t = np.arange(n) / SR
    return np.exp(-t / max(decay_s, 1e-6))


def sine(freq, n, phase=0.0):
    return np.sin(2 * np.pi * freq * np.arange(n) / SR + phase)


def normalize(y, target_db=-6.0):
    peak = float(np.max(np.abs(y)))
    return y if peak <= 0 else y * (10.0 ** (target_db / 20.0) / peak)


# ------------------------------------------------------------------ SFX
def sfx_tick():
    n = int(0.05 * SR)
    rng = np.random.default_rng(11)
    y = 0.6 * rng.standard_normal(n) * env_exp(n, 0.003)
    y += 0.35 * sine(3200, n) * env_exp(n, 0.003)
    return y * 0.5


def sfx_pop():
    n = int(0.18 * SR)
    freq = 420.0 * np.exp(-9.0 * np.arange(n) / SR) + 180.0
    phase = 2 * np.pi * np.cumsum(freq) / SR
    return np.sin(phase) * env_exp(n, 0.05) * 0.7


def sfx_blip():
    n = int(0.22 * SR)
    y = np.zeros(n)
    for i, f in enumerate((880.0, 1174.7)):
        off = int(i * 0.06 * SR)
        m = n - off
        y[off:] += 0.45 * sine(f, m) * env_exp(m, 0.06)
    return y * 0.7


def sfx_chime():
    n = int(1.6 * SR)
    y = np.zeros(n)
    for f, g in ((523.25, 0.4), (659.25, 0.32), (783.99, 0.26), (1046.5, 0.16)):
        y += g * sine(f, n) * env_exp(n, 0.32)
        y += 0.3 * g * sine(f * 2.0, n) * env_exp(n, 0.16)
    return y * 0.8


def sfx_thud():
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    freq = 120.0 * np.exp(-6.0 * t) + 42.0
    phase = 2 * np.pi * np.cumsum(freq) / SR
    return np.sin(phase) * env_exp(n, 0.35) * 0.85


def sfx_whoosh():
    n = int(0.5 * SR)
    t = np.arange(n) / SR
    rng = np.random.default_rng(23)
    noise = rng.standard_normal(n)
    out = np.zeros(n)
    z = 0.0
    for i in range(n):
        cut = 0.55 * (1.0 - t[i] / (n / SR)) + 0.03
        a = min(0.95, cut)
        z += a * (noise[i] - z)
        out[i] = z
    return out * 2.2


def sfx_rise():
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    freq = 220.0 * np.exp(1.6 * t)
    phase = 2 * np.pi * np.cumsum(freq) / SR
    y = np.sin(phase) * np.minimum(1.0, t / 0.05) * env_exp(n, 0.6)
    return y * 0.6


SFX = {"tick": sfx_tick, "pop": sfx_pop, "blip": sfx_blip, "chime": sfx_chime,
       "thud": sfx_thud, "whoosh": sfx_whoosh, "rise": sfx_rise}


# ------------------------------------------------------------------ 音乐床
def load_bgm():
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", BGM_SRC, "-f", "s16le", "-ar", str(SR),
                        "-ac", "2", "-"], check=True, capture_output=True)
    return np.frombuffer(r.stdout, dtype="<i2").astype(np.float32).reshape(-1, 2) / 32768.0


def build_bed(total_s):
    src = load_bgm()
    usable = src[: int(BGM_USABLE_S * SR)]
    xf = int(CROSSFADE_S * SR)
    ramp = np.linspace(0.0, 1.0, xf, dtype=np.float32)[:, None]
    out = usable.copy()
    while len(out) < int(total_s * SR):
        tail = out[-xf:] * np.sqrt(1.0 - ramp)
        head = usable[:xf] * np.sqrt(ramp)
        out = np.concatenate([out[:-xf], tail + head, usable[xf:]])
    out = out[: int(total_s * SR)]
    fi, fo = int(1.5 * SR), int(3.0 * SR)
    out[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)[:, None]
    out[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)[:, None]
    # 归一化到固定 RMS，混音增益才可预测
    rms = float(np.sqrt(np.mean(out.astype(np.float64) ** 2)))
    target = 10.0 ** (-26.0 / 20.0)
    out *= target / max(rms, 1e-9)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="EP03 程序化音频")
    ap.add_argument("--outdir", default=DEFAULT_OUTDIR)
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--timeline", default=os.path.join(HERE, "timeline.json"),
                    help="时间轴（竖屏用 audio/short_timeline.json）")
    args = ap.parse_args()
    outdir = os.path.abspath(args.outdir)
    sfx_dir = os.path.join(outdir, "audio", "sfx")
    os.makedirs(sfx_dir, exist_ok=True)

    with open(args.timeline, encoding="utf-8") as fh:
        tl = json.load(fh)
    total = float(tl["total"])
    n_total = int(round(total * SR))

    if not args.verify:
        print("[1/3] 合成 SFX")
        for name, fn in SFX.items():
            y = normalize(fn(), -6.0)
            write_wav(os.path.join(sfx_dir, name + ".wav"), y)
            print(f"      {name + '.wav':<12} {len(y) / SR:5.2f} s  peak {dbfs(y):6.2f} dBFS")

        print(f"[2/3] 音乐床 {total:.2f} s（CC0 循环 + {CROSSFADE_S:.0f} s 交叉淡化）")
        bed = build_bed(total)
        write_wav(os.path.join(outdir, "audio", "music_bed.wav"), bed)
        print(f"      music_bed.wav  {len(bed) / SR:.2f} s  peak {dbfs(bed):.2f} dBFS  "
              f"rms {20 * math.log10(max(float(np.sqrt(np.mean(bed.astype(np.float64) ** 2))), 1e-9)):.2f} dBFS")

        print("[3/3] 按 timeline cue 排布音效")
        with open(os.path.join(HERE, "cue_sheet.json"), encoding="utf-8") as fh:
            sheet = json.load(fh)
        cache: dict[str, np.ndarray] = {}

        def load(name):
            if name not in cache:
                with wave.open(os.path.join(sfx_dir, name + ".wav"), "rb") as wf:
                    raw = wf.readframes(wf.getnframes())
                cache[name] = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
            return cache[name]

        mix = np.zeros(n_total, dtype=np.float32)
        placed = 0

        def place(name, t, gain):
            nonlocal placed
            y = load(name)
            off = int(round(t * SR))
            if off < 0 or off >= n_total:
                return
            end = min(n_total, off + len(y))
            mix[off:end] += y[: end - off] * gain
            placed += 1

        for sc in tl["scenes"]:
            st = sheet.get("scene_start")
            if st:
                place(st["file"], float(sc["start"]) + 0.05, float(st["gain"]))
            for cname, meta in (sc.get("cues") or {}).items():
                spec = sheet["cues"].get(cname)
                if spec:
                    place(spec["file"], float(meta["t"]), float(spec["gain"]))
        cue_abs = {}
        for sc in tl["scenes"]:
            for cname, meta in (sc.get("cues") or {}).items():
                cue_abs[cname] = float(meta["t"])
        for run in sheet.get("runs", []):
            a, b = cue_abs.get(run["from"]), cue_abs.get(run["to"])
            if a is None or b is None:
                continue
            t = a
            while t < b:
                place(run["file"], t, float(run["gain"]))
                t += float(run["every"])
        peak = dbfs(mix)
        if peak > -3.0:
            mix *= 10.0 ** ((-3.0 - peak) / 20.0)
            peak = dbfs(mix)
        write_wav(os.path.join(outdir, "audio", "sfx_mix.wav"), mix)
        print(f"      sfx_mix.wav  {len(mix) / SR:.2f} s  peak {peak:.2f} dBFS  ({placed} cues)")

    print("[verify]")
    ok = True
    for rel, expect in (("audio/music_bed.wav", total), ("audio/sfx_mix.wav", total)):
        path = os.path.join(outdir, rel)
        if not os.path.exists(path):
            print(f"      [MISS] {path}")
            ok = False
            continue
        with wave.open(path, "rb") as wf:
            dur = wf.getnframes() / float(wf.getframerate())
            raw = wf.readframes(wf.getnframes())
        arr = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
        pk = dbfs(arr)
        flag = "OK " if abs(dur - expect) < 0.05 and pk <= -3.0 + 1e-6 else "WARN"
        if flag != "OK ":
            ok = False
        print(f"      [{flag}] {rel:<22} {dur:7.2f} s  peak {pk:6.2f} dBFS")
    for name in SFX:
        path = os.path.join(sfx_dir, name + ".wav")
        if os.path.exists(path):
            with wave.open(path, "rb") as wf:
                dur = wf.getnframes() / float(wf.getframerate())
            print(f"      [OK ] sfx/{name + '.wav':<18} {dur:5.2f} s")
        else:
            print(f"      [MISS] sfx/{name + '.wav'}")
            ok = False
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
