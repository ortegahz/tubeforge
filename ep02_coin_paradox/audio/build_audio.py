#!/usr/bin/env python3
"""build_audio.py - EP02 程序化音频（numpy + wave，48 kHz / 16-bit / stereo）。

产出（默认写到 cache/tubeforge/ep02_coin_paradox/audio/）：
  sfx/coin_flip.wav  coin_win.wav  coin_lose.wav  tick_fast.wav  bust_alarm.wav
  sfx/jackpot_chime.wav  whoosh_cut.wav  bass_drop.wav  alarm_amber.wav
  music_bed.wav   550 s 暗色合成脉冲床（98 BPM）
  sfx_mix.wav     550 s 按 cue_sheet.json 排布的音效混合（峰值 <= -3 dBFS）

    python3 audio/build_audio.py                # 生成全部
    python3 audio/build_audio.py --verify       # 只校验时长/峰值
"""
from __future__ import annotations

import argparse
import json
import math
import os
import wave

import numpy as np

SR = 48000
DURATION = 550.0
BPM = 98.0
BEAT = 60.0 / BPM
HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUTDIR = os.path.abspath(
    os.path.join(HERE, "..", "..", "..", "cache", "tubeforge", "ep02_coin_paradox"))


def write_wav(path, data):
    """data: float32 (n,) 或 (n, 2)，幅度 [-1, 1]。"""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    if data.ndim == 1:
        data = np.stack([data, data], axis=1)
    clipped = np.clip(data, -1.0, 1.0)
    pcm = (clipped * 32767.0).astype("<i2")
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    return path


def dbfs(x):
    peak = float(np.max(np.abs(x))) if np.size(x) else 0.0
    if peak <= 0:
        return -120.0
    return 20.0 * math.log10(peak)


def env_exp(n, decay_s):
    # 指数衰减包络，decay_s 单位为秒
    t = np.arange(n) / SR
    return np.exp(-t / max(decay_s, 1e-6))


def sine(freq, n, phase=0.0):
    return np.sin(2 * np.pi * freq * np.arange(n) / SR + phase)


# ------------------------------------------------------------------ SFX
def normalize(y, target_db=-6.0):
    peak = float(np.max(np.abs(y)))
    if peak <= 0:
        return y
    return y * (10.0 ** (target_db / 20.0) / peak)


def sfx_coin_flip():
    n = int(0.22 * SR)
    y = (0.5 * sine(2600, n) * env_exp(n, 0.012)
         + 0.35 * sine(3900, n) * env_exp(n, 0.008)
         + 0.2 * sine(1750, n) * env_exp(n, 0.03))
    rng = np.random.default_rng(7)
    y += 0.12 * rng.standard_normal(n) * env_exp(n, 0.0025)
    return y * 0.7


def sfx_coin_win():
    n = int(0.55 * SR)
    y = np.zeros(n)
    for i, f in enumerate((880.0, 1320.0)):
        off = int(i * 0.07 * SR)
        m = n - off
        y[off:] += 0.45 * sine(f, m) * env_exp(m, 0.09)
    return y * 0.8


def sfx_coin_lose():
    n = int(0.6 * SR)
    y = np.zeros(n)
    for i, f in enumerate((520.0, 330.0)):
        off = int(i * 0.1 * SR)
        m = n - off
        y[off:] += 0.45 * sine(f, m) * env_exp(m, 0.12)
        y[off:] += 0.1 * sine(f * 0.5, m) * env_exp(m, 0.16)
    return y * 0.75


def sfx_tick_fast():
    n = int(0.035 * SR)
    rng = np.random.default_rng(11)
    y = 0.6 * rng.standard_normal(n) * env_exp(n, 0.0022)
    y += 0.3 * sine(3200, n) * env_exp(n, 0.002)
    return y * 0.5


def sfx_bust_alarm():
    n = int(1.5 * SR)
    t = np.arange(n) / SR
    gate = (np.sin(2 * np.pi * 6.0 * t) > 0).astype(np.float64)
    y = 0.5 * gate * (sine(440.0, n) + 0.7 * sine(622.0, n))
    y *= env_exp(n, 1.6)
    return y * 0.75


def sfx_jackpot_chime():
    n = int(1.8 * SR)
    y = np.zeros(n)
    for f, g in ((523.25, 0.4), (659.25, 0.32), (783.99, 0.26), (1046.5, 0.16)):
        y += g * sine(f, n) * env_exp(n, 0.35)
        y += 0.3 * g * sine(f * 2.0, n) * env_exp(n, 0.18)
    return y * 0.8


def sfx_whoosh_cut():
    n = int(0.5 * SR)
    t = np.arange(n) / SR
    rng = np.random.default_rng(23)
    noise = rng.standard_normal(n)
    # 一阶低通扫频：频率随时间下降
    out = np.zeros(n)
    a = 0.06
    z = 0.0
    for i in range(n):
        cut = 0.55 * (1.0 - t[i] / (n / SR)) + 0.03
        a = min(0.95, cut)
        z += a * (noise[i] - z)
        out[i] = z
    return out * 2.2


def sfx_bass_drop():
    n = int(1.3 * SR)
    t = np.arange(n) / SR
    freq = 130.0 * np.exp(-3.2 * t) + 38.0
    phase = 2 * np.pi * np.cumsum(freq) / SR
    y = np.sin(phase) * env_exp(n, 0.55)
    y += 0.25 * np.sin(2 * phase) * env_exp(n, 0.3)
    return y * 0.85


def sfx_alarm_amber():
    n = int(0.9 * SR)
    y = np.zeros(n)
    for i, f in enumerate((620.0, 470.0)):
        off = int(i * 0.18 * SR)
        m = n - off
        y[off:] += 0.4 * sine(f, m) * env_exp(m, 0.11)
    return y * 0.7


SFX = {
    "coin_flip": sfx_coin_flip,
    "coin_win": sfx_coin_win,
    "coin_lose": sfx_coin_lose,
    "tick_fast": sfx_tick_fast,
    "bust_alarm": sfx_bust_alarm,
    "jackpot_chime": sfx_jackpot_chime,
    "whoosh_cut": sfx_whoosh_cut,
    "bass_drop": sfx_bass_drop,
    "alarm_amber": sfx_alarm_amber,
}


# ------------------------------------------------------------------ 音乐床
def build_bed(outdir_audio, total=DURATION):
    """98 BPM 暗色合成脉冲床：低频心跳 + 缓慢和弦 + 稀疏玻璃琶音。

    分块生成（默认 10 s 一块），内存峰值 < 60 MB。
    """
    chunk = int(10.0 * SR)
    n_total = int(total * SR)
    # Am - F - C - G（根音 Hz）
    roots = (55.0, 43.65, 32.70 * 2, 49.0)
    rng = np.random.default_rng(42)
    tmp_path = os.path.join(outdir_audio, "_bed_tmp.wav")
    with wave.open(tmp_path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        for start in range(0, n_total, chunk):
            m = min(chunk, n_total - start)
            t = (start + np.arange(m)) / SR
            block = np.zeros(m)
            # 低频脉冲（每拍）
            beat_idx = np.arange(start, start + m) / int(SR * BEAT)
            phase = (beat_idx % 1.0)
            pulse = np.exp(-phase * 9.0) * (np.sin(2 * np.pi * 52.0 * t) * 0.5)
            block += pulse * 0.5
            # 缓慢和弦（每 8 拍换一个根音，向量化）
            chord_pos = (t // (BEAT * 8)).astype(np.int64) % len(roots)
            root_arr = np.asarray(roots, dtype=np.float64)[chord_pos]
            block += 0.16 * np.sin(2 * np.pi * root_arr * t)
            block += 0.07 * np.sin(2 * np.pi * root_arr * 1.5 * t)
            # 稀疏玻璃琶音（每 2 拍一次，高频、低音量）
            arp_idx = np.floor(t / (BEAT * 2)).astype(np.int64)
            arp_note = np.where(arp_idx % 3 == 0, 880.0, 1320.0)
            local_phase = (t % (BEAT * 2)) / (BEAT * 2)
            glass = np.sin(2 * np.pi * arp_note * t) * np.exp(-local_phase * 7.0)
            block += glass * 0.06
            # 极轻的底噪
            block += rng.standard_normal(m) * 0.004
            # 淡入淡出
            g = 1.0
            if start < SR * 2:
                g *= start / (SR * 2.0)
            if start + m > n_total - SR * 3:
                g *= max(0.0, (n_total - (start + m)) / (SR * 3.0))
            block *= g * 0.42
            stereo = np.stack([block, block * 0.97], axis=1)
            pcm = (np.clip(stereo, -1, 1) * 32767.0).astype("<i2")
            wf.writeframes(pcm.tobytes())
    return tmp_path


def main() -> int:
    ap = argparse.ArgumentParser(description="EP02 程序化音频")
    ap.add_argument("--outdir", default=DEFAULT_OUTDIR)
    ap.add_argument("--verify", action="store_true")
    args = ap.parse_args()
    outdir = os.path.abspath(args.outdir)
    sfx_dir = os.path.join(outdir, "audio", "sfx")
    os.makedirs(sfx_dir, exist_ok=True)

    if not args.verify:
        print("[1/3] 合成 SFX")
        for name, fn in SFX.items():
            path = os.path.join(sfx_dir, name + ".wav")
            y = normalize(fn(), -6.0)
            write_wav(path, y)
            print(f"      {name + '.wav':<16} {len(y) / SR:5.2f} s  peak {dbfs(y):6.2f} dBFS")
        print("[2/3] 合成音乐床 550 s（98 BPM）")
        tmp = build_bed(os.path.join(outdir, "audio"))
        bed = os.path.join(outdir, "audio", "music_bed.wav")
        os.replace(tmp, bed)
        with wave.open(bed, "rb") as wf:
            dur = wf.getnframes() / float(wf.getframerate())
            raw = wf.readframes(wf.getnframes())
        arr = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
        rms = float(np.sqrt(np.mean(arr.astype(np.float64) ** 2)))
        rms_db = 20 * math.log10(max(rms, 1e-9))
        peak_db = dbfs(arr)
        print(f"      music_bed.wav  {dur:.2f} s  peak {peak_db:.2f} dBFS  rms {rms_db:.2f} dBFS")

        print("[3/3] 按 cue_sheet.json 排布音效混合")
        cue_path = os.path.join(HERE, "cue_sheet.json")
        with open(cue_path, encoding="utf-8") as fh:
            sheet = json.load(fh)
        cues = sheet["cues"] if isinstance(sheet, dict) else sheet
        # 时间轴唯一真值：局部时刻 -> 绝对时刻（按每幕实际窗口等比拉伸）
        tl_path = os.path.join(HERE, "timeline.json")
        with open(tl_path, encoding="utf-8") as fh:
            tl = json.load(fh)
        TL = {int(x["id"]): x for x in tl["scenes"]}
        n_total = int(DURATION * SR)
        mix = np.zeros(n_total, dtype=np.float32)
        for cue in cues:
            name = cue["file"]
            src = os.path.join(sfx_dir, name + ".wav")
            if not os.path.exists(src):
                print(f"      [skip] 缺少 {src}")
                continue
            with wave.open(src, "rb") as wf:
                raw = wf.readframes(wf.getnframes())
                y = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
            gain = float(cue.get("gain", 1.0))
            meta = TL[int(cue["scene"])]
            win = float(meta["end"]) - float(meta["start"])
            scale = win / float(meta["authored_dur"])
            abs_t = float(meta["start"]) + float(cue["t"]) * scale
            off = int(round(abs_t * SR))
            end = min(n_total, off + len(y))
            if end > off:
                mix[off:end] += y[:end - off] * gain
        peak = dbfs(mix)
        if peak > -3.0:
            # dB -> 线性幅度必须是 10 ** (dB差 / 20)；
            # 旧写法 (-3.0 - peak) / -peak 把 dB 当线性比值，
            # 因子会变成负数 => 整个音效混合被反相且反而更响。
            mix *= 10.0 ** ((-3.0 - peak) / 20.0)
            peak = dbfs(mix)
        write_wav(os.path.join(outdir, "audio", "sfx_mix.wav"), mix)
        print(f"      sfx_mix.wav  {len(mix) / SR:.2f} s  peak {peak:.2f} dBFS  ({len(cues)} cues)")

    print("[verify]")
    ok = True
    for rel, expect in (("audio/music_bed.wav", 550.0), ("audio/sfx_mix.wav", 550.0)):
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
            print(f"      [OK ] sfx/{name + '.wav':<22} {dur:5.2f} s")
        else:
            print(f"      [MISS] sfx/{name + '.wav'}")
            ok = False
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
