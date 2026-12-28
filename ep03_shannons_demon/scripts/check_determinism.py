#!/usr/bin/env python3
"""check_determinism.py - 两次独立浏览器会话抓同一时刻的帧，sha256 逐字节比对。

    python3 scripts/check_determinism.py --times 100 275 425
"""
from __future__ import annotations

import argparse
import functools
import hashlib
import http.server
import os
import socketserver
import subprocess
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CHROME_ARGS = ["--no-sandbox", "--disable-dev-shm-usage", "--hide-scrollbars", "--mute-audio",
               "--force-device-scale-factor=1", "--force-color-profile=srgb",
               "--font-render-hinting=none", "--disable-lcd-text", "--disable-extensions"]


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass


def grab(url, times, width, height):
    from playwright.sync_api import sync_playwright
    out = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", args=CHROME_ARGS)
        page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
        page.goto(url, wait_until="load")
        page.wait_for_function("window.__ready === true", timeout=30000)
        for t in times:
            page.evaluate(f"window.__setTime({float(t)!r})")
            out.append(hashlib.sha256(page.screenshot(type="png")).hexdigest())
        browser.close()
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--times", nargs="*", type=float, default=[2.0, 120.0, 300.0, 440.0])
    ap.add_argument("--page", default="web/index.html")
    ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--height", type=int, default=1080)
    args = ap.parse_args()
    httpd = socketserver.TCPServer(("127.0.0.1", 0),
                                   functools.partial(QuietHandler, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{httpd.server_address[1]}/{args.page}"
    try:
        a = grab(url, args.times, args.width, args.height)
        b = grab(url, args.times, args.width, args.height)
    finally:
        httpd.shutdown()
    bad = 0
    for t, x, y in zip(args.times, a, b):
        same = x == y
        bad += 0 if same else 1
        print(f"  t={t:7.2f}s  {x[:16]}  {'IDENTICAL' if same else 'DIFFERENT'}")
    print(f"[determinism] {len(args.times)} 帧 × 2 次独立会话 -> "
          f"{'全部 IDENTICAL' if bad == 0 else f'{bad} 帧 DIFFERENT'}")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
