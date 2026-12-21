#!/usr/bin/env python3
"""check_determinism.py - 同一帧在两次独立加载下是否逐像素一致。

    python3 scripts/check_determinism.py --times 100 275 425

    每次都新建浏览器与页面（等于一次新的抓帧会话），比较同一 t 的 PNG 字节。
"""
from __future__ import annotations

import argparse
import functools
import hashlib
import http.server
import os
import socketserver
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

CHROME_ARGS = [
    "--no-sandbox", "--disable-dev-shm-usage", "--hide-scrollbars", "--mute-audio",
    "--force-device-scale-factor=1", "--force-color-profile=srgb", "--font-render-hinting=none",
    "--disable-lcd-text", "--disable-extensions",
]


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass


def start_server(root):
    handler = functools.partial(QuietHandler, directory=root)
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{httpd.server_address[1]:d}", httpd


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--times", nargs="*", type=float, default=[118.0, 271.0, 446.0])
    args = ap.parse_args()
    base_url, httpd = start_server(ROOT)
    from playwright.sync_api import sync_playwright
    digests = []
    try:
        for t in args.times:
            hashes = []
            for _ in range(2):
                with sync_playwright() as pw:
                    browser = pw.chromium.launch(channel="chrome", args=CHROME_ARGS)
                    page = browser.new_page(viewport={"width": 1920, "height": 1080},
                                            device_scale_factor=1)
                    page.goto(base_url + "/web/index.html", wait_until="load")
                    page.wait_for_function("window.__ready === true", timeout=30000)
                    page.evaluate(f"window.__setTime({float(t)!r})")
                    png = page.screenshot(type="png")
                    hashes.append(hashlib.sha256(png).hexdigest())
                    browser.close()
            same = hashes[0] == hashes[1]
            digests.append(same)
            print(f"  t={t:7.2f}s  {hashes[0][:16]}  {hashes[1][:16]}",
                  "IDENTICAL" if same else "DIFFERENT")
    finally:
        httpd.shutdown()
    ok = all(digests)
    print(f"[determinism] {'PASS - 逐像素一致' if ok else 'FAIL - 存在漂移'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
