#!/usr/bin/env python3
"""render_video.py - 用 Playwright/Chromium 抓帧，再用 FFmpeg 编码成片。

确定性：每一帧都由 window.__setTime(t) 驱动（t = 帧号 / fps），
页面里没有任何 requestAnimationFrame / Date.now() / Math.random()，
所以同一台机器上重跑得到逐像素一致的画面。

用法（工程根目录下）：
    python3 scripts/render_video.py --test-stills
    python3 scripts/render_video.py --segment 0 35 --out output/ep02_open.mp4
    python3 scripts/render_video.py --full --workers 3
    python3 scripts/render_video.py --full --voiceover <vo.mp3>
"""
from __future__ import annotations

import argparse
import functools
import http.server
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
    os.path.join(ROOT, "..", "..", "cache", "tubeforge", "ep02_coin_paradox"))

CHROME_ARGS = [
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--hide-scrollbars",
    "--mute-audio",
    "--force-device-scale-factor=1",
    "--force-color-profile=srgb",
    "--font-render-hinting=none",
    "--disable-lcd-text",
    "--disable-extensions",
    "--disable-background-timer-throttling",
    "--disable-renderer-backgrounding",
    "--disable-backgrounding-occluded-windows",
    "--autoplay-policy=no-user-gesture-required",
]

def still_times():
    """每幕取 88% 处作为关键帧（跟随 audio/timeline.json 的实际排期）。"""
    import json
    tl_path = os.path.join(ROOT, "audio", "timeline.json")
    with open(tl_path, encoding="utf-8") as fh:
        tl = json.load(fh)
    out = []
    for x in tl["scenes"]:
        a, b = float(x["start"]), float(x["end"])
        out.append(round(a + 0.88 * (b - a), 2))
    return out


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):  # 静音访问日志
        pass

    def do_GET(self):
        if self.path.startswith('/favicon.ico'):
            self.send_response(204)
            self.end_headers()
            return
        super().do_GET()


def start_server(root: str) -> tuple[str, socketserver.TCPServer]:
    handler = functools.partial(QuietHandler, directory=root)
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    httpd.allow_reuse_address = True
    port = httpd.server_address[1]
    th = threading.Thread(target=httpd.serve_forever, daemon=True)
    th.start()
    return f"http://127.0.0.1:{port:d}", httpd


def ffmpeg_bin() -> str:
    exe = shutil.which("ffmpeg")
    if not exe:
        sys.exit("[FAIL] 未找到 ffmpeg")
    return exe


def open_ffmpeg_pipe(args: list[str]) -> subprocess.Popen:
    return subprocess.Popen([ffmpeg_bin(), "-y", "-loglevel", "error", "-f", "image2pipe",
                             "-framerate", "30", "-i", "-"] + args,
                            stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                            stderr=subprocess.PIPE)


def capture_page(page, t: float) -> bytes:
    page.evaluate(f"window.__setTime({float(t)!r})")
    return page.screenshot(type="png")


def render_full(base_url: str, out_path: str, fps: int, start: float, end: float,
                workers: int, width: int, height: int) -> dict:
    """抓帧 + 编码。workers>1 时按区间切片，各片独立编码后 concat（画面顺序不变）。"""
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    total = int(round((end - start) * fps))
    from playwright.sync_api import sync_playwright

    errors: list[str] = []
    console_msgs: list[str] = []

    def make_page(pw, worker_id: int):
        browser = pw.chromium.launch(channel="chrome", args=CHROME_ARGS)
        ctx = browser.new_context(
            viewport={"width": width, "height": height}, device_scale_factor=1)
        page = ctx.new_page()
        page.on("pageerror", lambda e: errors.append(f"worker{worker_id} pageerror: {e}"))
        page.on("console", lambda m: console_msgs.append(f"worker{worker_id} {m.type}: {m.text}")
                if m.type in ("error", "warning") else None)
        page.goto(base_url + "/web/index.html", wait_until="load")
        page.wait_for_function("window.__ready === true", timeout=30000)
        return browser, page

    if workers <= 1:
        with sync_playwright() as pw:
            browser, page = make_page(pw, 0)
            cmd = ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                   "-r", str(fps), "-movflags", "+faststart", out_path]
            proc = open_ffmpeg_pipe(cmd)
            t0 = time.time()
            for i in range(total):
                t = start + i / fps
                png = capture_page(page, t)
                proc.stdin.write(png)
                if (i + 1) % 250 == 0:
                    el = time.time() - t0
                    print(f"  frame {i + 1}/{total}  ({el:.1f}s, "
                          f"{(i + 1) / el:.1f} fps)", flush=True)
            proc.stdin.close()
            rc = proc.wait()
            browser.close()
            if rc != 0:
                sys.stderr.write(proc.stderr.read().decode("utf-8", "replace"))
                sys.exit(f"[FAIL] ffmpeg 退出码 {rc}")
        return {"frames": total, "seconds": time.time() - t0, "errors": errors,
                "console": console_msgs}

    # ---- 并行分片 ----
    shards = []
    per = (total + workers - 1) // workers
    for w in range(workers):
        s = w * per
        e = min(total, s + per)
        if s >= e:
            continue
        shards.append((s, e))
    shard_paths = []
    lock = threading.Lock()
    done = [0]

    def worker(w: int, s: int, e: int):
        shard_path = out_path.replace(".mp4", f".shard{w:d}.mp4")
        with sync_playwright() as pw:
            browser, page = make_page(pw, w)
            cmd = ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                   "-r", str(fps), "-x264-params", "keyint=60:min-keyint=60:scenecut=0", shard_path]
            proc = open_ffmpeg_pipe(cmd)
            for i in range(s, e):
                t = start + i / fps
                proc.stdin.write(capture_page(page, t))
                with lock:
                    done[0] += 1
                    n_done = done[0]
                if n_done % 500 == 0:
                    el = time.time() - t0
                    fps_now = n_done / max(el, 1e-6)
                    eta = (total - n_done) / max(fps_now, 1e-6) / 60.0
                    print(f"  {n_done:5d}/{total} frames ({fps_now:.1f} fps, "
                          f"eta {eta:.1f} min)", flush=True)
            proc.stdin.close()
            rc = proc.wait()
            browser.close()
            if rc != 0:
                sys.stderr.write(proc.stderr.read().decode("utf-8", "replace"))
            with lock:
                shard_paths.append((s, shard_path, rc))
            print(f"  shard {w:d} done: frames {s:d}..{e - 1:d} (rc={rc:d})", flush=True)

    t0 = time.time()
    threads = [threading.Thread(target=worker, args=(w, s, e)) for w, (s, e) in enumerate(shards)]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    shard_paths.sort()
    list_path = out_path.replace(".mp4", ".concat.txt")
    with open(list_path, "w", encoding="utf-8") as fh:
        for _, p, _ in shard_paths:
            fh.write(f"file '{os.path.abspath(p)}'\n")
    subprocess.run([ffmpeg_bin(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", list_path, "-c", "copy", "-movflags", "+faststart", out_path], check=True)
    for _, p, _ in shard_paths:
        os.remove(p)
    os.remove(list_path)
    return {"frames": total, "seconds": time.time() - t0, "errors": errors, "console": console_msgs}


def render_stills(base_url: str, outdir: str, times: list[float], width: int, height: int) -> dict:
    from playwright.sync_api import sync_playwright
    errors: list[str] = []
    console_msgs: list[str] = []
    outdir = os.path.join(outdir, "stills")
    os.makedirs(outdir, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", args=CHROME_ARGS)
        ctx = browser.new_context(
            viewport={"width": width, "height": height}, device_scale_factor=1)
        page = ctx.new_page()
        page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        page.on("console", lambda m: console_msgs.append(f"{m.type}: {m.text}")
                if (m.type in ("error", "warning") and "favicon" not in m.text) else None)
        page.goto(base_url + "/web/index.html", wait_until="load")
        page.wait_for_function("window.__ready === true", timeout=30000)
        made = []
        for _i, t in enumerate(times):
            png = capture_page(page, t)
            sid = page.evaluate(f"window.__sceneAt({float(t)!r})")
            path = os.path.join(outdir, f"scene{sid:02d}_t{t:06.2f}.png")
            with open(path, "wb") as fh:
                fh.write(png)
            made.append((sid, t, path, len(png)))
            print(f"  still S{sid:02d}  t={t:7.2f}s  {os.path.basename(path)}  "
                  f"({len(png) / 1024.0:.0f} KB)")
        browser.close()
    return {"stills": made, "errors": errors, "console": console_msgs}


# 终版混音增益：旁白 1.0 / 音效 0.85 / 音乐床 0.35
# （与 README §7、scripts/qa_report.py 打印的命令逐字一致 ⇒ 两条路径产出同一条混音）
MIX_GAIN_VOICEOVER = 1.0
MIX_GAIN_SFX = 0.85
MIX_GAIN_BED = 0.35


def mux_final(visuals: str, out_path: str, voiceover: str,
               sfx: str | None, bed: str | None) -> None:
    cmd = [ffmpeg_bin(), "-y", "-loglevel", "error", "-i", visuals]
    tracks = [(voiceover, MIX_GAIN_VOICEOVER)]
    if sfx:
        tracks.append((sfx, MIX_GAIN_SFX))
    if bed:
        tracks.append((bed, MIX_GAIN_BED))
    for path, _gain in tracks:
        cmd += ["-i", path]
    parts = []
    labels = []
    for i, (_path, gain) in enumerate(tracks, start=1):
        parts.append(f"[{i}:a]volume={gain}[a{i}]")
        labels.append(f"[a{i}]")
    mix = (";".join(parts) + ";" + "".join(labels) +
           f"amix=inputs={len(tracks):d}:duration=longest:normalize=0[outa]")
    cmd += ["-filter_complex", mix, "-map", "0:v", "-map", "[outa]",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", out_path]
    subprocess.run(cmd, check=True)
    print(f"[mux] {out_path}")


def main() -> int:
    ap = argparse.ArgumentParser(description="EP02 抓帧渲染")
    ap.add_argument("--outdir", default=DEFAULT_OUTDIR, help="产物根目录（cache 下）")
    ap.add_argument("--out", default=None, help="输出 mp4 路径")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=550.0)
    ap.add_argument("--full", action="store_true", help="渲染整段")
    ap.add_argument("--segment", nargs=2, type=float, metavar=("START", "END"), help="渲染区间")
    ap.add_argument("--test-stills", action="store_true", help="每幕导出一张关键帧")
    ap.add_argument("--stills-at", nargs="*", type=float, default=None, help="自定义关键帧时间")
    ap.add_argument("--workers", type=int, default=1, help="并行分片数")
    ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--height", type=int, default=1080)
    ap.add_argument("--voiceover", default=None, help="配音音频，渲染后与 SFX/音乐床混成终版")
    ap.add_argument("--sfx", default=None)
    ap.add_argument("--bed", default=None)
    ap.add_argument("--final", default=None, help="终版 mp4 路径")
    args = ap.parse_args()

    outdir = os.path.abspath(args.outdir)
    os.makedirs(outdir, exist_ok=True)
    base_url, httpd = start_server(ROOT)
    print(f"[server] {base_url}  (root={ROOT})")
    try:
        if args.test_stills:
            times = args.stills_at if args.stills_at else still_times()
            res = render_stills(base_url, outdir, times, args.width, args.height)
            print(f"[stills] {len(res['stills'])} 张 -> {outdir}/stills")
            if res["errors"]:
                print(f"[FAIL] JS 异常 {len(res['errors'])} 条")
                for e in res["errors"]:
                    print("   " + e)
                return 1
            if res["console"]:
                print(f"[warn] console 消息 {len(res['console'])} 条")
                for c in res["console"][:20]:
                    print("   " + c)
            else:
                print("[PASS] 0 条 JS 异常 / 0 条 console 错误")
            return 0

        if args.segment:
            start, end = args.segment
        else:
            start, end = args.start, args.end
        out_path = args.out or os.path.join(outdir, "ep02_visuals.mp4")
        print(f"[render] {start:.2f}s -> {end:.2f}s  ({(end - start) * args.fps:.2f} frames)  "
              f"workers={args.workers}")
        res = render_full(base_url, out_path, args.fps, start, end,
                          args.workers, args.width, args.height)
        size = os.path.getsize(out_path) / 1024.0 / 1024.0
        fps_done = res["frames"] / max(res["seconds"], 1e-6)
        print(f"[done] {out_path}  {size:.1f} MB  {res['frames']} 帧 / "
              f"{res['seconds']:.1f}s ({fps_done:.1f} fps)")
        if res["errors"]:
            print(f"[FAIL] JS 异常 {len(res['errors'])} 条")
            for e in res["errors"][:20]:
                print("   " + e)
            return 1
        if res["console"]:
            print(f"[warn] console 消息 {len(res['console'])} 条")
            for c in res["console"][:20]:
                print("   " + c)
        if args.voiceover:
            final = args.final or os.path.join(outdir, "ep02_final.mp4")
            mux_final(out_path, final, args.voiceover, args.sfx, args.bed)
        return 0
    finally:
        httpd.shutdown()


if __name__ == "__main__":
    sys.exit(main())
