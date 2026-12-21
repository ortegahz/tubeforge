#!/usr/bin/env python3
"""check_motion.py - 验证每一幕都没有「死静尾段」。

目标文档要求：每个场景必须每 2~4 秒都有可见变化（NO dead static slides）。
做法：对每幕在若干时间点抓帧，用 ffmpeg 的 psnr 滤镜算相邻两帧的 PSNR；
完全相同的两帧 PSNR = inf，只要有一处像素在动，PSNR 就是有限值。

    python3 scripts/check_motion.py            # 每幕采 4 个时间点
    python3 scripts/check_motion.py --step 2   # 每 2 秒采一次（更严格）
    python3 scripts/check_motion.py --mp4 <成片.mp4>   # 直接检查已渲染成片（更强）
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
TIMELINE_PATH = os.path.join(ROOT, "audio", "timeline.json")


def load_timeline():
    """时间轴唯一真值 = audio/timeline.json（旁白/画面/音效共用）。"""
    with open(TIMELINE_PATH, encoding="utf-8") as fh:
        tl = json.load(fh)
    return [(int(x["id"]), float(x["start"]), float(x["end"])) for x in tl["scenes"]]
CHROME_ARGS = ["--no-sandbox", "--disable-dev-shm-usage", "--hide-scrollbars",
               "--force-device-scale-factor=1", "--force-color-profile=srgb",
               "--font-render-hinting=none", "--disable-lcd-text"]


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass


def psnr(a: str, b: str) -> float:
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", a, "-i", b, "-lavfi", "psnr",
                        "-f", "null", "-"], capture_output=True, text=True)
    vals = re.findall(r"average:([\d.]+|inf)", r.stderr)
    if not vals:
        return float("nan")
    if "inf" in vals:
        return float("inf")
    return min(float(v) for v in vals)


def frames_from_mp4(mp4: str, times: list[float], tmp: str) -> list[str]:
    """从已渲染的 mp4 里按时间点抽帧（-ss 精确寻址）。"""
    paths = []
    for i, t in enumerate(times):
        p = os.path.join(tmp, f"v{i:03d}.png")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:f}", "-i", mp4,
                        "-frames:v", "1", p], check=True)
        paths.append(p)
    return paths


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--step", type=float, default=4.0, help="采样间隔（秒）")
    ap.add_argument("--mp4", default=None, help="改为检查已渲染的 mp4（抽帧比 PSNR）")
    args = ap.parse_args()
    httpd = socketserver.TCPServer(("127.0.0.1", 0),
                                   functools.partial(QuietHandler, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{httpd.server_address[1]}/web/index.html"
    from playwright.sync_api import sync_playwright
    tmp = tempfile.mkdtemp(prefix="ep02motion")
    worst = []
    try:
        with sync_playwright() as pw:
            browser = None if args.mp4 else pw.chromium.launch(channel="chrome", args=CHROME_ARGS)
            page = None
            if browser is not None:
                page = browser.new_page(viewport={"width": 1920, "height": 1080},
                                        device_scale_factor=1)
                page.goto(url, wait_until="load")
                page.wait_for_function("window.__ready === true", timeout=30000)
            for sid, a, b in load_timeline():
                times = []
                t = a + 1.0
                while t <= b - 0.5:
                    times.append(round(t, 2))
                    t += args.step
                if args.mp4:
                    paths = frames_from_mp4(args.mp4, times, tmp)
                else:
                    paths = []
                    for i, tt in enumerate(times):
                        page.evaluate(f"window.__setTime({tt!r})")
                        p = os.path.join(tmp, f"s{sid:02d}_{i:03d}.png")
                        with open(p, "wb") as fh:
                            fh.write(page.screenshot(type="png"))
                        paths.append(p)
                vals = [psnr(paths[i], paths[i + 1]) for i in range(len(paths) - 1)]
                mn = min(vals) if vals else float("inf")
                dead = [times[i + 1] for i, v in enumerate(vals) if v == float("inf")]
                worst.append((sid, mn, dead))
                psnr_txt = "inf" if mn == float("inf") else f"{mn:.2f} dB"
                verdict = f"死静段: {dead}" if dead else "OK"
                print(f"  S{sid:<2d} {a:6.1f}-{b:6.1f}s  采样 {len(paths)} 帧 / "
                      f"最小 PSNR {psnr_txt}  {verdict}")
            if browser is not None:
                browser.close()
    finally:
        httpd.shutdown()
        subprocess.run(["rm", "-rf", tmp], check=False)
    bad = [w for w in worst if w[2]]
    if bad:
        print(f"[motion] 存在死静段: {bad}")
    else:
        print("[motion] 全部幕在采样间隔内都有可见变化")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
