#!/usr/bin/env python3
"""check_motion.py - 画面闸门（铁律十三）：每一幕都不许出现「死静尾段」。

判据：按固定间隔抽帧，用 ffmpeg psnr 比较相邻两帧；PSNR = inf（逐像素相同）即死静。
为避免「底部进度条一直在动」把闸门变成摆设，**比较前先裁掉底部 20 px**。

    python3 scripts/check_motion.py --step 4                       # 实时页面
    python3 scripts/check_motion.py --mp4 <成片.mp4> --step 4       # 成片（更强）
    python3 scripts/check_motion.py --page web/short.html --timeline audio/short_timeline.json \
        --width 1080 --height 1920 --mp4 <short.mp4>
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
import re
import socketserver
import subprocess
import sys
import tempfile
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CHROME_ARGS = ["--no-sandbox", "--disable-dev-shm-usage", "--hide-scrollbars",
               "--force-device-scale-factor=1", "--force-color-profile=srgb",
               "--font-render-hinting=none", "--disable-lcd-text"]
CROP_BOTTOM = 20


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass


def psnr(a: str, b: str) -> float:
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", a, "-i", b, "-lavfi", "psnr", "-f", "null", "-"],
                       capture_output=True, text=True)
    vals = re.findall(r"average:([\d.]+|inf)", r.stderr)
    if not vals:
        return float("nan")
    if "inf" in vals:
        return float("inf")
    return min(float(v) for v in vals)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--step", type=float, default=4.0)
    ap.add_argument("--mp4", default=None)
    ap.add_argument("--page", default="web/index.html")
    ap.add_argument("--timeline", default=os.path.join(ROOT, "audio", "timeline.json"))
    ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--height", type=int, default=1080)
    ap.add_argument("--report", default=None, help="把逐幕结果写成 JSON")
    args = ap.parse_args()

    with open(args.timeline, encoding="utf-8") as fh:
        tl = json.load(fh)
    scenes = [(int(x["id"]), float(x["start"]), float(x["end"])) for x in tl["scenes"]]
    httpd = socketserver.TCPServer(("127.0.0.1", 0),
                                   functools.partial(QuietHandler, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{httpd.server_address[1]}/{args.page}"
    from playwright.sync_api import sync_playwright
    tmp = tempfile.mkdtemp(prefix="ep03motion")
    worst = []
    try:
        with sync_playwright() as pw:
            browser = None if args.mp4 else pw.chromium.launch(channel="chrome", args=CHROME_ARGS)
            page = None
            if browser is not None:
                page = browser.new_page(viewport={"width": args.width, "height": args.height},
                                        device_scale_factor=1)
                page.goto(url, wait_until="load")
                page.wait_for_function("window.__ready === true", timeout=30000)
            for sid, a, b in scenes:
                # 每幕至少 3 个采样点（短幕自动加密），间隔不超过 --step
                span = max(0.5, (b - 0.5) - (a + 1.0))
                n = max(3, int(span / args.step) + 1)
                times = [round(a + 1.0 + span * i / (n - 1), 2) for i in range(n)]
                paths = []
                for i, tt in enumerate(times):
                    p = os.path.join(tmp, f"s{sid:02d}_{i:03d}.png")
                    if args.mp4:
                        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{tt:f}", "-i", args.mp4,
                                        "-frames:v", "1", "-vf",
                                        f"crop={args.width}:{args.height - CROP_BOTTOM}:0:0", p], check=True)
                    else:
                        page.evaluate(f"window.__setTime({tt!r})")
                        with open(p, "wb") as fh:
                            fh.write(page.screenshot(type="png", clip={"x": 0, "y": 0,
                                                                       "width": args.width,
                                                                       "height": args.height - CROP_BOTTOM}))
                    paths.append(p)
                vals = [psnr(paths[i], paths[i + 1]) for i in range(len(paths) - 1)]
                mn = min(vals) if vals else float("inf")
                dead = [times[i + 1] for i, v in enumerate(vals) if v == float("inf")]
                worst.append((sid, mn, dead))
                txt = "inf" if mn == float("inf") else f"{mn:.2f} dB"
                print(f"  S{sid:<2d} {a:6.1f}-{b:6.1f}s  采样 {len(paths)} 帧 / 最小 PSNR {txt}  "
                      f"{'死静段: ' + str(dead) if dead else 'OK'}")
            if browser is not None:
                browser.close()
    finally:
        httpd.shutdown()
        subprocess.run(["rm", "-rf", tmp], check=False)
    bad = [w for w in worst if w[2]]
    if args.report:
        with open(args.report, "w", encoding="utf-8") as fh:
            json.dump({"step": args.step, "mp4": args.mp4,
                       "scenes": [{"id": s, "min_psnr_db": (None if mn == float("inf") else mn),
                                   "dead_times": d} for s, mn, d in worst],
                       "dead_scenes": [s for s, _, d in worst if d]}, fh, ensure_ascii=False, indent=1)
    if bad:
        print(f"[motion] 存在死静段: {bad}")
        return 1
    print(f"[motion] 全部幕在 {args.step:g}s 采样间隔内都有可见变化（已裁掉底部 {CROP_BOTTOM}px 进度条）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
