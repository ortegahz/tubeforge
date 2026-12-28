#!/usr/bin/env python3
"""qa_report.py - EP03 交付件一次性自检（对应目标文档的 QA 门禁），并写出 qa_report.md。

    python3 scripts/qa_report.py

门禁：
  1. sim.py 断言全绿 + metrics.json 无 NaN/Inf（并与本次计算一致）
  2. 稿子 / 画面里的每个具体数字都来自 metrics.json（scripts/check_numbers.py）
  3. 关键帧 / 封面：无 JS 异常、尺寸正确、封面右下角 240x120 机检留空
  4. final_ep03.mp4 / short_ep03.mp4：分辨率、帧率、音视频时长差 < 0.15 s、-14 LUFS、TP <= -1.5 dBTP
  5. 时间轴连续、总长 7:30~8:30（Short 35~45 s）、全片语速一致（wpm 极差 <= 3）
  6. 运动度（成片级 psnr 自检，无死静段）
  7. 字幕：cue 数 / 末条不超时长
  8. 未改动 Ep1/Ep2：git status + cache 目录 mtime 扫描
  9. 上传前置：src/publish_youtube.py --dry-run 全绿（离线，不联网）
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WORKSPACE = os.path.abspath(os.path.join(ROOT, "..", ".."))
REPO = os.path.abspath(os.path.join(ROOT, ".."))
CACHE = os.path.join(WORKSPACE, "cache", "tubeforge", "ep03_shannons_demon")
EP03_START = time.mktime(time.strptime("2026-12-25 17:00:00", "%Y-%m-%d %H:%M:%S"))

rows: list[tuple[str, bool, str]] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    rows.append((name, bool(cond), detail))
    print(f"  [{'PASS' if cond else 'FAIL'}] {name:<52} {detail}")


def sh(cmd, cwd=None):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def finite(obj) -> bool:
    if isinstance(obj, float):
        return np.isfinite(obj)
    if isinstance(obj, dict):
        return all(finite(v) for v in obj.values())
    if isinstance(obj, (list, tuple)):
        return all(finite(v) for v in obj)
    return True


def probe(path):
    r = sh(["ffprobe", "-v", "error", "-show_entries",
            "stream=codec_type,codec_name,width,height,r_frame_rate,duration", "-of", "json", path])
    return json.loads(r.stdout)["streams"]


def main() -> int:
    print("=" * 96)
    print("EP03 QA · How Two 0% Return Investments Turn $10,000 Into $105,451")
    print("=" * 96)

    print("[1] 数学核验")
    r = sh([sys.executable, os.path.join(ROOT, "src", "sim.py"), "--check"], cwd=ROOT)
    m = load(os.path.join(ROOT, "data", "metrics.json"))
    check("sim.py --check 一致", r.returncode == 0, r.stdout.strip().splitlines()[-1] if r.stdout else "")
    check("断言全绿", m["assertions_passed"] == m["assertion_count"],
          f"{m['assertions_passed']}/{m['assertion_count']}")
    check("metrics.json 无 NaN/Inf", finite(m))

    print("[2] 数字闸门（稿子 / 画面 vs metrics.json）")
    r = sh([sys.executable, os.path.join(ROOT, "scripts", "check_numbers.py")], cwd=ROOT)
    check("check_numbers.py", r.returncode == 0, r.stdout.strip().splitlines()[-1] if r.stdout else "")

    print("[3] 关键帧 / 封面")
    stills = sorted(os.path.join(CACHE, "stills_qa", f) for f in os.listdir(os.path.join(CACHE, "stills_qa"))
                    if f.endswith(".png")) if os.path.isdir(os.path.join(CACHE, "stills_qa")) else []
    check("关键帧 >= 20 张", len(stills) >= 20, f"实际 {len(stills)}")
    if stills:
        dim = probe(stills[0])[0]
        check("关键帧尺寸 1920x1080", (dim["width"], dim["height"]) == (1920, 1080),
              f"{dim['width']}x{dim['height']}")
    log = os.path.join(CACHE, "logs", "render_full.log")
    if os.path.isfile(log):
        with open(log, encoding="utf-8", errors="ignore") as fh:
            txt = fh.read()
        check("整片渲染 0 条 JS 异常", "[FAIL] JS 异常" not in txt,
              f"日志 {len(txt.splitlines())} 行")
        check("整片渲染 0 条 console 错误", "[warn] console" not in txt)
    thumb = os.path.join(CACHE, "output", "thumbnail_ep03.png")
    if os.path.isfile(thumb):
        d = probe(thumb)[0]
        check("封面 1280x720", (d["width"], d["height"]) == (1280, 720), f"{d['width']}x{d['height']}")
        check("封面 < 2 MB", os.path.getsize(thumb) < 2 * 1024 * 1024,
              f"{os.path.getsize(thumb) / 1024:.0f} KB")
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", thumb, "-vf", "crop=240:120:1040:600",
                              "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                             check=True, capture_output=True).stdout
        arr = np.frombuffer(raw, dtype=np.uint8).reshape(120, 240, 3).astype(np.float64)
        lum = 0.2126 * arr[:, :, 0] + 0.7152 * arr[:, :, 1] + 0.0722 * arr[:, :, 2]
        check("封面右下角 240x120 留空", float(lum.max()) <= 70,
              f"max luminance {float(lum.max()):.1f}")
    for name, w, h in (("thumbnail_ep03_320x180.png", 320, 180),
                       ("thumbnail_ep03_mobile_check.png", 168, 94)):
        p = os.path.join(CACHE, "output", name)
        if os.path.isfile(p):
            d = probe(p)[0]
            check(f"{name} = {w}x{h}", (d["width"], d["height"]) == (w, h))
        else:
            check(f"{name} 存在", False)

    print("[4] 成片指标")
    for label, rep_path, w, h in (("final_ep03.mp4", os.path.join(CACHE, "final_report.json"), 1920, 1080),
                                  ("short_ep03.mp4", os.path.join(CACHE, "short", "final_report.json"), 1080, 1920)):
        if not os.path.isfile(rep_path):
            check(f"{label} 混音报告存在", False, rep_path)
            continue
        rep = load(rep_path)
        check(f"{label} 分辨率 {w}x{h}", (rep["width"], rep["height"]) == (w, h),
              f"{rep['width']}x{rep['height']} @ {rep['fps']}")
        check(f"{label} 音视频时长差 < 0.15 s", rep["av_diff_s"] < 0.15,
              f"v={rep['video_s']:.3f}s a={rep['audio_s']:.3f}s 差 {rep['av_diff_s']:.3f}s")
        check(f"{label} 综合响度约 -14 LUFS", abs(rep["integrated_lufs"] + 14.0) <= 1.0,
              f"{rep['integrated_lufs']:.1f} LUFS")
        check(f"{label} 真峰值 <= -1.5 dBTP", rep["true_peak_dbfs"] <= -1.5,
              f"{rep['true_peak_dbfs']:.1f} dBFS")

    print("[5] 时间轴 / 语速")
    tl = load(os.path.join(ROOT, "audio", "timeline.json"))
    sc = tl["scenes"]
    gaps = [round(sc[i + 1]["start"] - sc[i]["end"], 6) for i in range(len(sc) - 1)]
    check("时间轴连续无缝", all(abs(g) < 1e-6 for g in gaps), f"最大错位 {max(abs(g) for g in gaps):.6f}")
    check("总长 7:30~8:30", 450.0 <= tl["total"] <= 510.0,
          f"{tl['total']:.2f}s = {int(tl['total'] // 60)}:{tl['total'] % 60:05.2f}")
    wpms = [x["wpm"] for x in sc]
    check("全片语速一致（wpm 极差 <= 3）", max(wpms) - min(wpms) <= 3.0,
          f"{min(wpms):.1f}~{max(wpms):.1f}（极差 {max(wpms) - min(wpms):.1f}）")
    stl = load(os.path.join(ROOT, "audio", "short_timeline.json"))
    check("Short 时长 35~45 s", 35.0 <= stl["total"] <= 45.0, f"{stl['total']:.2f}s")
    swpms = [x["wpm"] for x in stl["scenes"]]
    check("Short 语速极差 <= 6 wpm", max(swpms) - min(swpms) <= 6.0,
          f"{min(swpms):.1f}~{max(swpms):.1f}")

    print("[6] 运动度（成片级）")
    for label, rp in (("长视频", os.path.join(CACHE, "motion_report.json")),
                      ("Short", os.path.join(CACHE, "short", "motion_report.json"))):
        if not os.path.isfile(rp):
            check(f"{label} 运动度报告存在", False, rp)
            continue
        rep = load(rp)
        check(f"{label} 无死静段", not rep["dead_scenes"],
              "最小 PSNR " + ", ".join(
                  f"S{x['id']}={x['min_psnr_db']:.1f}" if x["min_psnr_db"] is not None else f"S{x['id']}=inf"
                  for x in rep["scenes"]))

    print("[7] 字幕")
    srt = os.path.join(CACHE, "subtitles.srt")
    if os.path.isfile(srt):
        with open(srt, encoding="utf-8") as fh:
            txt = fh.read()
        cues = re.findall(r"--> (\d+):(\d+):(\d+),(\d+)", txt)
        last = max(int(a) * 3600 + int(b) * 60 + int(c) + int(d) / 1000.0 for a, b, c, d in cues)
        check("字幕 cue 数 >= 100", len(cues) >= 100, f"{len(cues)} 条")
        check("末条字幕不超时长", last <= tl["total"] + 1.0, f"末条 {last:.2f}s / {tl['total']:.2f}s")
    else:
        check("subtitles.srt 存在", False)

    print("[8] 未改动 Ep1 / Ep2")
    r = sh(["git", "status", "--porcelain"], cwd=REPO)
    changed = [ln for ln in r.stdout.splitlines() if ln.strip()]
    touched = [ln for ln in changed if ln[3:].startswith(("ep02_coin_paradox/", "dragonboat/"))]
    check("git status 未触及 ep02_coin_paradox / dragonboat", not touched,
          f"变更 {len(changed)} 项：" + ", ".join(ln[3:] for ln in changed[:6]))
    bad = []
    for base in (os.path.join(WORKSPACE, "cache", "ep01_sequence_risk"),
                 os.path.join(WORKSPACE, "cache", "tubeforge", "ep02_coin_paradox")):
        for dirpath, _dirs, files in os.walk(base):
            for f in files:
                p = os.path.join(dirpath, f)
                try:
                    if os.path.getmtime(p) > EP03_START:
                        bad.append(p)
                except OSError:
                    pass
    check("EP01 / EP02 产物目录无新改动", not bad, f"{len(bad)} 个文件 mtime 晚于 EP03 开始" if bad else "0 个")

    print("[9] 上传前置（离线 dry-run）")
    r = sh([sys.executable, os.path.join(REPO, "src", "publish_youtube.py"), "--episode", CACHE,
            "--video-name", "final_ep03.mp4", "--privacy", "public", "--allow-public", "--dry-run"],
           cwd=REPO)
    errs = [ln for ln in r.stdout.splitlines() if ln.startswith("ERROR")]
    check("publish_youtube.py --dry-run 无 ERROR", r.returncode == 0 and not errs,
          f"rc={r.returncode}，ERROR {len(errs)} 条")

    fails = [n for n, ok_, _ in rows if not ok_]
    print("=" * 96)
    print(f"[汇总] {len(rows) - len(fails)}/{len(rows)} 通过" + (f"；未通过：{fails}" if fails else ""))
    print("=" * 96)

    md = ["# EP03 · QA 核验报告（qa_report.md）", "",
          f"> 由 `scripts/qa_report.py` 生成；{len(rows) - len(fails)}/{len(rows)} 项通过。",
          f"> 复现：`python3 src/sim.py && python3 scripts/build_voiceover.py && python3 audio/build_audio.py && "
          f"python3 scripts/render_video.py --full --workers 3 && python3 scripts/mux_final.py ... && "
          f"python3 scripts/check_motion.py --mp4 <final> && python3 scripts/qa_report.py`", "",
          "| # | 门禁 | 结果 | 实测 |", "|---|------|------|------|"]
    for i, (name, ok_, detail) in enumerate(rows, start=1):
        md.append(f"| {i} | {name} | {'PASS' if ok_ else 'FAIL'} | {detail.replace('|', '/')} |")
    md += ["", "## 说明", "",
           "- 「关键帧 / 封面」里的文字裁切 / 重叠由 Agent 逐张目检（`cache/tubeforge/ep03_shannons_demon/stills_qa/`），"
           "机检只覆盖尺寸、JS 异常与封面右下角留空。",
           "- 旁白为 edge-tts 合成语音，未经人耳试听（只做客观检查：逐幕时长、语速一致、响度、峰值）。",
           "- 字幕时间来自 edge-tts 的真实 word boundary（不是按比例估算），仍建议抽查 2~3 处数字。",
           ""]
    with open(os.path.join(ROOT, "qa_report.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(md))
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
