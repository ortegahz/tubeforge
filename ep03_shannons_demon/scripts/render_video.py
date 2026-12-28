#!/usr/bin/env python3
"""render_video.py - Playwright 抓帧 + FFmpeg 编码（确定性：唯一时钟 window.__setTime）。

    python3 scripts/render_video.py --test-stills
    python3 scripts/render_video.py --full --workers 3
    python3 scripts/render_video.py --segment 0 30 --out .../open.mp4
    python3 scripts/render_video.py --page web/short.html --width 1080 --height 1920 --full
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
import shutil
import socketserver
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DEFAULT_OUTDIR = os.path.abspath(
    os.path.join(ROOT, "..", "..", "cache", "tubeforge", "ep03_shannons_demon"))

CHROME_ARGS = [
    "--no-sandbox", "--disable-dev-shm-usage", "--hide-scrollbars", "--mute-audio",
    "--force-device-scale-factor=1", "--force-color-profile=srgb", "--font-render-hinting=none",
    "--disable-lcd-text", "--disable-extensions", "--disable-background-timer-throttling",
    "--disable-renderer-backgrounding", "--disable-backgrounding-occluded-windows",
]


def load_timeline(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def still_times(tl, frac=0.88):
    return [round(float(x["start"]) + frac * (float(x["end"]) - float(x["start"])), 2)
            for x in tl["scenes"]]


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def do_GET(self):
        if self.path.startswith("/favicon.ico"):
            self.send_response(204)
            self.end_headers()
            return
        super().do_GET()


def start_server(root: str):
    handler = functools.partial(QuietHandler, directory=root)
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    httpd.allow_reuse_address = True
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{httpd.server_address[1]:d}", httpd


def ffmpeg_bin() -> str:
    exe = shutil.which("ffmpeg")
    if not exe:
        sys.exit("[FAIL] 未找到 ffmpeg")
    return exe


def open_pipe(args):
    return subprocess.Popen([ffmpeg_bin(), "-y", "-loglevel", "error", "-f", "image2pipe",
                             "-framerate", "30", "-i", "-"] + args,
                            stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def make_page(pw, page_url, width, height, errors, console, wid):
    browser = pw.chromium.launch(channel="chrome", args=CHROME_ARGS)
    ctx = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=1)
    page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append(f"worker{wid} pageerror: {e}"))
    page.on("console", lambda m: console.append(f"worker{wid} {m.type}: {m.text}")
            if m.type in ("error", "warning") and "favicon" not in m.text else None)
    page.goto(page_url, wait_until="load")
    page.wait_for_function("window.__ready === true", timeout=30000)
    err = page.evaluate("window.__dataError || ''")
    if err:
        errors.append(f"dataError: {err}")
    return browser, page


def capture(page, t):
    page.evaluate(f"window.__setTime({float(t)!r})")
    return page.screenshot(type="png")


def render_full(page_url, out_path, fps, start, end, workers, width, height):
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    total = int(round((end - start) * fps))
    from playwright.sync_api import sync_playwright
    errors: list[str] = []
    console: list[str] = []
    t0 = time.time()

    if workers <= 1:
        with sync_playwright() as pw:
            browser, page = make_page(pw, page_url, width, height, errors, console, 0)
            proc = open_pipe(["-c:v", "libx264", "-preset", "medium", "-crf", "18",
                              "-pix_fmt", "yuv420p", "-r", str(fps), "-movflags", "+faststart", out_path])
            for i in range(total):
                proc.stdin.write(capture(page, start + i / fps))
                if (i + 1) % 250 == 0:
                    el = time.time() - t0
                    print(f"  frame {i + 1}/{total}  ({el:.1f}s, {(i + 1) / el:.1f} fps)", flush=True)
            proc.stdin.close()
            rc = proc.wait()
            browser.close()
            if rc != 0:
                sys.stderr.write(proc.stderr.read().decode("utf-8", "replace"))
                sys.exit(f"[FAIL] ffmpeg 退出码 {rc}")
        return {"frames": total, "seconds": time.time() - t0, "errors": errors, "console": console}

    per = (total + workers - 1) // workers
    shards = [(w, w * per, min(total, (w + 1) * per)) for w in range(workers) if w * per < total]
    shard_paths = []
    lock = threading.Lock()
    done = [0]

    def worker(w, s, e):
        shard = out_path.replace(".mp4", f".shard{w}.mp4")
        with sync_playwright() as pw:
            browser, page = make_page(pw, page_url, width, height, errors, console, w)
            proc = open_pipe(["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                              "-r", str(fps), "-x264-params", "keyint=60:min-keyint=60:scenecut=0", shard])
            for i in range(s, e):
                proc.stdin.write(capture(page, start + i / fps))
                with lock:
                    done[0] += 1
                    n = done[0]
                if n % 500 == 0:
                    el = time.time() - t0
                    print(f"  {n:5d}/{total} frames ({n / max(el, 1e-6):.1f} fps, "
                          f"eta {(total - n) / max(n / max(el, 1e-6), 1e-6) / 60:.1f} min)", flush=True)
            proc.stdin.close()
            rc = proc.wait()
            browser.close()
            if rc != 0:
                sys.stderr.write(proc.stderr.read().decode("utf-8", "replace"))
            with lock:
                shard_paths.append((s, shard, rc))
            print(f"  shard {w} done: frames {s}..{e - 1} (rc={rc})", flush=True)

    threads = [threading.Thread(target=worker, args=(w, s, e)) for w, s, e in shards]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    shard_paths.sort()
    lst = out_path.replace(".mp4", ".concat.txt")
    with open(lst, "w", encoding="utf-8") as fh:
        for _, p, _ in shard_paths:
            fh.write(f"file '{os.path.abspath(p)}'\n")
    subprocess.run([ffmpeg_bin(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", lst, "-c", "copy", "-movflags", "+faststart", out_path], check=True)
    for _, p, _ in shard_paths:
        os.remove(p)
    os.remove(lst)
    return {"frames": total, "seconds": time.time() - t0, "errors": errors, "console": console}


def render_stills(page_url, outdir, times, width, height, prefix="scene"):
    from playwright.sync_api import sync_playwright
    errors: list[str] = []
    console: list[str] = []
    os.makedirs(outdir, exist_ok=True)
    made = []
    with sync_playwright() as pw:
        browser, page = make_page(pw, page_url, width, height, errors, console, 0)
        for t in times:
            png = capture(page, t)
            sid = page.evaluate(f"window.__sceneAt({float(t)!r})")
            path = os.path.join(outdir, f"{prefix}{sid:02d}_t{t:06.2f}.png")
            with open(path, "wb") as fh:
                fh.write(png)
            made.append((sid, t, path, len(png)))
            print(f"  still S{sid:02d}  t={t:7.2f}s  {os.path.basename(path)}  ({len(png) / 1024:.0f} KB)")
        browser.close()
    return {"stills": made, "errors": errors, "console": console}


def main() -> int:
    ap = argparse.ArgumentParser(description="EP03 抓帧渲染")
    ap.add_argument("--outdir", default=DEFAULT_OUTDIR)
    ap.add_argument("--page", default="web/index.html")
    ap.add_argument("--timeline", default=os.path.join(ROOT, "audio", "timeline.json"))
    ap.add_argument("--out", default=None)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=None)
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--segment", nargs=2, type=float, metavar=("START", "END"))
    ap.add_argument("--test-stills", action="store_true")
    ap.add_argument("--stills-at", nargs="*", type=float, default=None)
    ap.add_argument("--stills-dir", default=None)
    ap.add_argument("--prefix", default="scene")
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--height", type=int, default=1080)
    args = ap.parse_args()

    outdir = os.path.abspath(args.outdir)
    os.makedirs(outdir, exist_ok=True)
    tl = load_timeline(args.timeline)
    total = float(tl["total"])
    base_url, httpd = start_server(ROOT)
    page_url = f"{base_url}/{args.page}"
    print(f"[server] {base_url}  (root={ROOT})  page={args.page}")
    try:
        if args.test_stills:
            times = args.stills_at if args.stills_at else still_times(tl)
            sd = args.stills_dir or os.path.join(outdir, "stills")
            res = render_stills(page_url, sd, times, args.width, args.height, args.prefix)
            print(f"[stills] {len(res['stills'])} 张 -> {sd}")
            if res["errors"]:
                print(f"[FAIL] JS 异常 {len(res['errors'])} 条")
                for e in res["errors"]:
                    print("   " + e)
                return 1
            if res["console"]:
                print(f"[warn] console {len(res['console'])} 条")
                for c in res["console"][:20]:
                    print("   " + c)
            else:
                print("[PASS] 0 条 JS 异常 / 0 条 console 错误")
            return 0

        if args.segment:
            start, end = args.segment
        else:
            start, end = args.start, (args.end if args.end is not None else total)
        out_path = args.out or os.path.join(outdir, "ep03_visuals.mp4")
        print(f"[render] {start:.2f}s -> {end:.2f}s  ({(end - start) * args.fps:.0f} frames)  "
              f"workers={args.workers}  {args.width}x{args.height}")
        res = render_full(page_url, out_path, args.fps, start, end, args.workers, args.width, args.height)
        size = os.path.getsize(out_path) / 1024 / 1024
        print(f"[done] {out_path}  {size:.1f} MB  {res['frames']} 帧 / {res['seconds']:.1f}s "
              f"({res['frames'] / max(res['seconds'], 1e-6):.1f} fps)")
        if res["errors"]:
            print(f"[FAIL] JS 异常 {len(res['errors'])} 条")
            for e in res["errors"][:20]:
                print("   " + e)
            return 1
        if res["console"]:
            print(f"[warn] console {len(res['console'])} 条")
            for c in res["console"][:20]:
                print("   " + c)
        return 0
    finally:
        httpd.shutdown()


if __name__ == "__main__":
    sys.exit(main())
