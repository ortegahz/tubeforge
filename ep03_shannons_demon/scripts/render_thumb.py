#!/usr/bin/env python3
"""render_thumb.py - 导出 EP03 封面 + 手机小屏自检图，并**机检**右下角 240x120 留空。

    python3 scripts/render_thumb.py

产物（cache/tubeforge/ep03_shannons_demon/output/）：
  thumbnail_ep03.png               1280x720
  thumbnail_ep03_320x180.png       320x180
  thumbnail_ep03_mobile_check.png  168x94（YouTube 移动端网格尺寸）
"""
from __future__ import annotations

import argparse
import functools
import http.server
import os
import socketserver
import struct
import subprocess
import sys
import threading

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DEFAULT_OUTDIR = os.path.abspath(
    os.path.join(ROOT, "..", "..", "cache", "tubeforge", "ep03_shannons_demon", "output"))
CHROME_ARGS = ["--no-sandbox", "--disable-dev-shm-usage", "--hide-scrollbars", "--mute-audio",
               "--force-device-scale-factor=1", "--force-color-profile=srgb",
               "--font-render-hinting=none", "--disable-lcd-text", "--disable-extensions"]
BLANK_X, BLANK_Y, BLANK_W, BLANK_H = 1040, 600, 240, 120


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass


def strip_phys(path):
    with open(path, "rb") as fh:
        data = fh.read()
    out = bytearray(data[:8])
    i = 8
    while i < len(data):
        ln = struct.unpack(">I", data[i:i + 4])[0]
        typ = data[i + 4:i + 8]
        if typ != b"pHYs":
            out += data[i:i + 12 + ln]
        if typ == b"IEND":
            break
        i += 12 + ln
    with open(path, "wb") as fh:
        fh.write(bytes(out))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", default=DEFAULT_OUTDIR)
    args = ap.parse_args()
    outdir = os.path.abspath(args.outdir)
    os.makedirs(outdir, exist_ok=True)

    httpd = socketserver.TCPServer(("127.0.0.1", 0),
                                   functools.partial(QuietHandler, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{httpd.server_address[1]}/web/thumbnail.html"
    from playwright.sync_api import sync_playwright
    errors: list[str] = []
    p1 = os.path.join(outdir, "thumbnail_ep03.png")
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="chrome", args=CHROME_ARGS)
            page = browser.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=1)
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(url, wait_until="load")
            page.wait_for_function("window.__ready === true", timeout=30000)
            page.wait_for_timeout(300)
            page.screenshot(path=p1)
            browser.close()
    finally:
        httpd.shutdown()

    ok = True
    for name, w, h in (("thumbnail_ep03_320x180.png", 320, 180),
                       ("thumbnail_ep03_mobile_check.png", 168, 94)):
        p = os.path.join(outdir, name)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", p1, "-vf",
                        f"scale={w}:{h}:flags=lanczos", p], check=True)
        strip_phys(p)
        dim = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                              "stream=width,height", "-of", "csv=p=0", p],
                             check=True, capture_output=True, text=True).stdout.strip()
        print(f"[thumb] {name}  {dim.replace(',', 'x')}  {os.path.getsize(p) / 1024:.0f} KB")
        if dim != f"{w},{h}":
            ok = False
    dim = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height", "-of", "csv=p=0", p1],
                         check=True, capture_output=True, text=True).stdout.strip()
    print(f"[thumb] thumbnail_ep03.png  {dim.replace(',', 'x')}  {os.path.getsize(p1) / 1024:.0f} KB")
    if dim != "1280,720":
        ok = False

    # 机检：右下角 x>=1040, y>=600 必须留空（不能有文字 / 数字）
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p1, "-vf",
                          f"crop={BLANK_W}:{BLANK_H}:{BLANK_X}:{BLANK_Y}", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], check=True, capture_output=True).stdout
    arr = np.frombuffer(raw, dtype=np.uint8).reshape(BLANK_H, BLANK_W, 3).astype(np.float64)
    lum = 0.2126 * arr[:, :, 0] + 0.7152 * arr[:, :, 1] + 0.0722 * arr[:, :, 2]
    mx, mean, std = float(lum.max()), float(lum.mean()), float(lum.std())
    bright = int((lum > 70).sum())
    print(f"[blank] 右下角 {BLANK_W}x{BLANK_H} 亮度 max={mx:.1f} mean={mean:.1f} std={std:.2f} "
          f"亮像素(>70)={bright}")
    if bright > 0 or mx > 70:
        print("[FAIL] 右下角留空区里有亮像素（会被 YouTube 时长角标压住）")
        ok = False
    else:
        print("[PASS] 右下角 240x120 留空")
    if errors:
        print(f"[FAIL] JS 异常: {errors}")
        ok = False
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
