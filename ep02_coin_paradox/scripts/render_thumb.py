#!/usr/bin/env python3
"""render_thumb.py - 用 Playwright 把 web/thumbnail.html 导出成 PNG。

    python3 scripts/render_thumb.py
产物：
    output/thumbnail.png                1280x720
    output/thumbnail_mobile_168x94.png  168x94（YouTube 移动端小图）
"""
from __future__ import annotations

import functools
import http.server
import os
import socketserver
import subprocess
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DEFAULT_OUTDIR = os.path.abspath(
    os.path.join(ROOT, "..", "..", "cache", "tubeforge", "ep02_coin_paradox"))

CHROME_ARGS = [
    "--no-sandbox", "--disable-dev-shm-usage", "--hide-scrollbars", "--mute-audio",
    "--force-device-scale-factor=1", "--force-color-profile=srgb", "--font-render-hinting=none",
    "--disable-lcd-text", "--disable-extensions",
]


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass


def start_server(root: str):
    handler = functools.partial(QuietHandler, directory=root)
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{port:d}", httpd


def strip_phys(path):
    """去掉 PNG 的 pHYs 块：某些看图工具会按它的密度解释比例，把 168x94 显示成怪比例。"""
    import struct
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
    base = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUTDIR
    outdir = os.path.join(base, "output")
    os.makedirs(outdir, exist_ok=True)
    base_url, httpd = start_server(ROOT)
    from playwright.sync_api import sync_playwright
    errors: list[str] = []
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="chrome", args=CHROME_ARGS)
            page = browser.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=1)
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(base_url + "/web/thumbnail.html", wait_until="load")
            page.wait_for_timeout(400)
            p1 = os.path.join(outdir, "thumbnail.png")
            page.screenshot(path=p1)
            # 移动端小图：直接由 1280x720 缩放（YouTube 网格里就是这么显示的，避免浏览器视口差异）
            p2 = os.path.join(outdir, "thumbnail_mobile_168x94.png")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", p1,
                           "-vf", "scale=168:94:flags=lanczos", p2], check=True)
            strip_phys(p2)
            browser.close()
    finally:
        httpd.shutdown()
    ok = True
    thumbs = (os.path.join(outdir, "thumbnail.png"),
              os.path.join(outdir, "thumbnail_mobile_168x94.png"))
    for p in thumbs:
        if not os.path.exists(p):
            print(f"[FAIL] 缺文件 {p}")
            ok = False
            continue
        dim = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                              "-show_entries", "stream=width,height", "-of", "csv=p=0", p],
                             check=True, capture_output=True, text=True).stdout.strip()
        print("[thumb] {}  {}  {:.0f} KB".format(os.path.basename(p), dim.replace(",", "x"),
                                           os.path.getsize(p) / 1024.0))
    if errors:
        print(f"[FAIL] JS 异常: {errors}")
        return 1
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
