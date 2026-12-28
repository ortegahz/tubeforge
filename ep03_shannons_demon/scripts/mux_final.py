#!/usr/bin/env python3
"""mux_final.py - 混音 + 响度归一（-14 LUFS / true peak <= -1.5 dBTP）+ 封装终版。

    python3 scripts/mux_final.py --visuals V.mp4 --voiceover VO.wav --sfx SFX.wav --bed BED.wav --out FINAL.mp4

做法（可复现，无手工参数）：
  1) amix：旁白 1.0 / 音效 0.80 / 音乐床 0.22（音乐床已归一到 -26 dBFS RMS ⇒ 比旁白低约 19 dB）；
  2) ebur128 量一次综合响度 I；
  3) 施加 volume=(target - I) + alimiter(limit=-2.5 dBFS) 限幅；再量一次，偏差 > 0.4 LU 则补一次增益；
  4) 视频流 copy + AAC 192k / 48 kHz / stereo 封装；
  5) 终版回测：分辨率 / 帧率 / 音视频时长差 / 综合响度 / 真峰值，写 --report json；
  6) AAC 编码会让真峰值比 WAV 抬 0.1~0.3 dB（实测 2026-12-28：WAV TP=-1.5 → 成片 TP=-1.4 判 FAIL），
     所以真峰值不达标时自动把限幅上限每次降 0.5 dB 重做 3)~5)，直到成片 TP <= -1.5 dBTP。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys

GAIN_VO, GAIN_SFX, GAIN_BED = 1.0, 0.80, 0.22
LIMIT_DBFS = -2.5
TP_MAX_DBFS = -1.5


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, capture_output=True, text=True, **kw)


def measure(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-map", "0:a:0",
                        "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True)
    tail = r.stderr[r.stderr.rfind("Summary:"):]
    i = re.search(r"I:\s+(-?[\d.]+) LUFS", tail)
    lra = re.search(r"LRA:\s+(-?[\d.]+) LU", tail)
    pk = re.search(r"Peak:\s+(-?[\d.]+) dBFS", tail)
    if not (i and pk):
        sys.exit("[FAIL] ebur128 解析失败:\n" + tail[-800:])
    return {"I": float(i.group(1)), "LRA": float(lra.group(1)) if lra else None,
            "TP": float(pk.group(1))}


def probe(path):
    r = run(["ffprobe", "-v", "error", "-show_entries",
             "stream=codec_type,codec_name,width,height,r_frame_rate,duration,sample_rate,channels",
             "-of", "json", path])
    return json.loads(r.stdout)["streams"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--visuals", required=True)
    ap.add_argument("--voiceover", required=True)
    ap.add_argument("--sfx", default=None)
    ap.add_argument("--bed", default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--target-i", type=float, default=-14.0)
    ap.add_argument("--report", default=None)
    args = ap.parse_args()

    outdir = os.path.dirname(os.path.abspath(args.out))
    os.makedirs(outdir, exist_ok=True)
    mix_wav = os.path.join(outdir, "_mix_raw.wav")
    norm_wav = os.path.join(outdir, "_mix_norm.wav")

    tracks = [(args.voiceover, GAIN_VO)]
    if args.sfx:
        tracks.append((args.sfx, GAIN_SFX))
    if args.bed:
        tracks.append((args.bed, GAIN_BED))
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    for path, _ in tracks:
        cmd += ["-i", path]
    parts, labels = [], []
    for i, (_, g) in enumerate(tracks):
        parts.append(f"[{i}:a]volume={g}[a{i}]")
        labels.append(f"[a{i}]")
    filt = ";".join(parts) + ";" + "".join(labels) + \
        f"amix=inputs={len(tracks)}:duration=longest:normalize=0[m]"
    cmd += ["-filter_complex", filt, "-map", "[m]", "-ar", "48000", "-ac", "2", mix_wav]
    run(cmd)
    m0 = measure(mix_wav)
    print(f"[mix] 原始混音 I={m0['I']:.1f} LUFS  TP={m0['TP']:.1f} dBFS  LRA={m0['LRA']}")

    limit_db = LIMIT_DBFS
    gain = args.target_i - m0["I"]
    for round_ in range(4):
        limit = 10 ** (limit_db / 20.0)
        gain = args.target_i - m0["I"]
        for attempt in range(3):
            af = f"volume={gain:.2f}dB,alimiter=limit={limit:.4f}:attack=5:release=60:level=disabled"
            run(["ffmpeg", "-y", "-loglevel", "error", "-i", mix_wav, "-af", af, "-ar", "48000",
                 "-ac", "2", norm_wav])
            m1 = measure(norm_wav)
            print(f"[norm round {round_} pass {attempt}] limit={limit_db:.1f} dBFS gain={gain:+.2f} dB"
                  f" -> I={m1['I']:.1f} LUFS  TP={m1['TP']:.1f} dBFS")
            if abs(m1["I"] - args.target_i) <= 0.4:
                break
            gain += (args.target_i - m1["I"])

        run(["ffmpeg", "-y", "-loglevel", "error", "-i", args.visuals, "-i", norm_wav,
             "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
             "-ar", "48000", "-ac", "2", "-movflags", "+faststart", args.out])
        final = measure(args.out)
        print(f"[final round {round_}] limit={limit_db:.1f} dBFS -> I={final['I']:.1f} LUFS  TP={final['TP']:.1f} dBFS")
        if final["TP"] <= TP_MAX_DBFS:
            break
        limit_db -= 0.5
    for p in (mix_wav, norm_wav):
        if os.path.exists(p):
            os.remove(p)

    streams = probe(args.out)
    v = next(s for s in streams if s["codec_type"] == "video")
    a = next(s for s in streams if s["codec_type"] == "audio")
    vdur, adur = float(v["duration"]), float(a["duration"])
    rep = {"out": args.out, "bytes": os.path.getsize(args.out),
           "width": int(v["width"]), "height": int(v["height"]), "fps": v["r_frame_rate"],
           "vcodec": v["codec_name"], "acodec": a["codec_name"],
           "video_s": vdur, "audio_s": adur, "av_diff_s": abs(vdur - adur),
           "integrated_lufs": final["I"], "true_peak_dbfs": final["TP"], "lra": final["LRA"],
           "raw_mix_lufs": m0["I"], "applied_gain_db": round(gain, 2),
           "limiter_limit_dbfs": limit_db,
           "gains": {"voiceover": GAIN_VO, "sfx": GAIN_SFX, "bed": GAIN_BED}}
    print(f"[final] {args.out}  {rep['width']}x{rep['height']} @ {rep['fps']}  "
          f"v={vdur:.3f}s a={adur:.3f}s 差 {rep['av_diff_s']:.3f}s  "
          f"I={final['I']:.1f} LUFS  TP={final['TP']:.1f} dBFS")
    ok = (rep["av_diff_s"] < 0.15 and abs(final["I"] - args.target_i) <= 1.0
          and final["TP"] <= TP_MAX_DBFS)
    print("[PASS] 音视频时长差 < 0.15 s / 响度约 -14 LUFS / 真峰值 <= -1.5 dBTP" if ok
          else "[FAIL] 终版指标不达标")
    if args.report:
        with open(args.report, "w", encoding="utf-8") as fh:
            json.dump(rep, fh, ensure_ascii=False, indent=1)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
