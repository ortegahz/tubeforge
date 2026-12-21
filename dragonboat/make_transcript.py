#!/usr/bin/env python3
"""龙舟 bilingual short video: synthesize every line with edge-tts, measure the
real duration of each synthesized file with ffprobe, then build the time-coded
transcript (SRT / VTT) and a reference mix that the timecodes describe.

No hand-estimated timings: every number written out comes from ffprobe reading
the file that edge-tts actually produced.

Usage
    python3 make_transcript.py [--script script_bilingual.json]
                               [--outdir <workspace>/cache/dragonboat]
                               [--edge-tts /path/to/edge-tts]

Exit codes: 0 ok, 1 verification mismatch, 2 usage/environment error.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[1]
DEFAULT_OUTDIR = WORKSPACE / "cache" / "dragonboat"
KNOWN_EDGE_TTS = WORKSPACE / "cache" / "dragonboat" / "venv-tts" / "bin" / "edge-tts"
SAMPLE_RATE = 24000


def fail(msg: str, code: int = 2) -> None:
    print(f"ERROR: {msg}", file=sys.stderr)
    raise SystemExit(code)


def run(cmd: list[str]) -> str:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        fail(f"command failed ({proc.returncode}): {' '.join(cmd)}\n{proc.stderr[-800:]}")
    return proc.stdout


def media_duration(path: Path) -> float:
    out = run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path),
    ])
    return float(out.strip())


def find_edge_tts(explicit: str | None) -> str:
    cand = explicit or os.environ.get("EDGE_TTS_BIN")
    if cand:
        if not Path(cand).exists():
            fail(f"edge-tts not found at {cand}")
        return cand
    found = shutil.which("edge-tts")
    if found:
        return found
    if KNOWN_EDGE_TTS.exists():
        return str(KNOWN_EDGE_TTS)
    fail("edge-tts not found; pass --edge-tts or set EDGE_TTS_BIN")
    raise AssertionError  # unreachable


def synth(edge_tts: str, voice: str, text: str, out_mp3: Path) -> None:
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    run([
        edge_tts, "--voice", voice, "--rate=+0%", "--text", text,
        "--write-media", str(out_mp3),
    ])
    if not out_mp3.exists() or out_mp3.stat().st_size == 0:
        fail(f"edge-tts produced no audio for voice={voice}")


def to_wav(src: Path, dst: Path) -> None:
    run([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(src),
        "-ar", str(SAMPLE_RATE), "-ac", "1", "-c:a", "pcm_s16le", str(dst),
    ])


def silence(dst: Path, seconds: float) -> None:
    run([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-f", "lavfi", "-i", f"anullsrc=r={SAMPLE_RATE}:cl=mono",
        "-t", f"{seconds:.6f}", "-c:a", "pcm_s16le", str(dst),
    ])


def concat(wavs: list[Path], out_wav: Path, list_file: Path) -> None:
    list_file.parent.mkdir(parents=True, exist_ok=True)
    list_file.write_text(
        "".join(f"file '{w.resolve().as_posix()}'\n" for w in wavs), encoding="utf-8"
    )
    run([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0",
        "-i", str(list_file), "-c:a", "pcm_s16le", str(out_wav),
    ])


def srt_time(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def vtt_time(seconds: float) -> str:
    return srt_time(seconds).replace(",", ".")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", default=str(HERE / "script_bilingual.json"))
    ap.add_argument("--outdir", default=str(DEFAULT_OUTDIR))
    ap.add_argument("--edge-tts", default=None)
    ap.add_argument("--skip-mix", action="store_true", help="only measure + write subtitles")
    args = ap.parse_args()

    script_path = Path(args.script).resolve()
    outdir = Path(args.outdir).resolve()
    audio_dir = outdir / "audio"
    wav_dir = outdir / "wav"
    for d in (audio_dir, wav_dir):
        d.mkdir(parents=True, exist_ok=True)

    edge_tts = find_edge_tts(args.edge_tts)
    data = json.loads(script_path.read_text(encoding="utf-8"))
    voices = data["voices"]
    gap = float(data.get("gap_seconds", 0.2))

    segments: list[dict] = []
    for beat in data["beats"]:
        for lang in ("zh", "en"):
            text = beat[lang]
            voice = voices[lang]
            name = f"beat{beat['id']:02d}_{lang}.mp3"
            mp3 = audio_dir / name
            synth(edge_tts, voice, text, mp3)
            dur = media_duration(mp3)
            segments.append({
                "beat_id": beat["id"],
                "scene": beat["scene"],
                "lang": lang,
                "voice": voice,
                "text": text,
                "audio": str(mp3.relative_to(outdir)),
                "duration_s": round(dur, 3),
            })
            print(f"[tts] beat{beat['id']:02d} {lang} voice={voice} dur={dur:.3f}s", flush=True)

    # cumulative timeline: segments back to back, one fixed gap between neighbours
    cursor = 0.0
    for seg in segments:
        seg["start_s"] = round(cursor, 3)
        seg["end_s"] = round(cursor + seg["duration_s"], 3)
        cursor = seg["end_s"] + gap
    total_audio = sum(s["duration_s"] for s in segments)
    total_timeline = segments[-1]["end_s"] if segments else 0.0

    # ---- reference mixes (the thing the timecodes describe) ----
    mix_report: dict[str, dict] = {}
    if not args.skip_mix:
        wavs: list[Path] = []
        for seg in segments:
            wav = wav_dir / (Path(seg["audio"]).stem + ".wav")
            to_wav(audio_dir / Path(seg["audio"]).name, wav)
            seg["wav"] = str(wav.relative_to(outdir))
            wavs.append(wav)
        gap_wav = wav_dir / "_gap.wav"
        silence(gap_wav, gap)
        ordered: list[Path] = []
        for i, wav in enumerate(wavs):
            ordered.append(wav)
            if i != len(wavs) - 1:
                ordered.append(gap_wav)
        mix = outdir / "dragonboat_zh-en_mix.wav"
        concat(ordered, mix, outdir / "_concat_all.txt")
        mix_dur = media_duration(mix)
        mix_report["bilingual"] = {"path": str(mix), "duration_s": round(mix_dur, 3)}

        for lang in ("zh", "en"):
            sub = [s for s in segments if s["lang"] == lang]
            wavs_l: list[Path] = []
            for seg in sub:
                wav = wav_dir / (Path(seg["audio"]).stem + ".wav")
                wavs_l.append(wav)
            ordered_l: list[Path] = []
            for i, wav in enumerate(wavs_l):
                ordered_l.append(wav)
                if i != len(wavs_l) - 1:
                    ordered_l.append(gap_wav)
            mix_l = outdir / f"dragonboat_{lang}_mix.wav"
            concat(ordered_l, mix_l, outdir / f"_concat_{lang}.txt")
            mix_report[lang] = {"path": str(mix_l), "duration_s": round(media_duration(mix_l), 3)}

        # verification: the reference mix must match the arithmetic timeline
        if abs(mix_dur - total_timeline) > 0.30:
            print(json.dumps({"status": "mismatch", "mix_s": mix_dur,
                              "timeline_s": total_timeline}, ensure_ascii=False), file=sys.stderr)
            return 1

    # ---- subtitles ----
    def cues(langs: tuple[str, ...]) -> list[str]:
        out: list[str] = []
        idx = 0
        for seg in segments:
            if seg["lang"] not in langs:
                continue
            idx += 1
            out.append(f"{idx}\n{srt_time(seg['start_s'])} --> {srt_time(seg['end_s'])}\n{seg['text']}\n")
        return out

    (HERE / "subtitles.zh-en.srt").write_text("\n".join(cues(("zh", "en"))), encoding="utf-8")
    (HERE / "subtitles.zh.srt").write_text("\n".join(cues(("zh",))), encoding="utf-8")
    (HERE / "subtitles.en.srt").write_text("\n".join(cues(("en",))), encoding="utf-8")

    vtt = ["WEBVTT", ""]
    idx = 0
    for seg in segments:
        idx += 1
        vtt.append(f"{idx}\n{vtt_time(seg['start_s'])} --> {vtt_time(seg['end_s'])}\n{seg['text']}\n")
    (HERE / "subtitles.zh-en.vtt").write_text("\n".join(vtt), encoding="utf-8")

    timing = {
        "script": str(script_path),
        "script_title": data.get("title"),
        "provenance": data.get("provenance"),
        "provenance_note": data.get("provenance_note"),
        "voices": voices,
        "gap_seconds": gap,
        "edge_tts": edge_tts,
        "segments": segments,
        "totals": {
            "beats": len(data["beats"]),
            "segments": len(segments),
            "speech_seconds": round(total_audio, 3),
            "timeline_seconds": round(total_timeline, 3),
            "timeline_mm_ss": f"{int(total_timeline) // 60}:{int(total_timeline) % 60:02d}",
        },
        "reference_mixes": mix_report,
    }
    (HERE / "timing.json").write_text(
        json.dumps(timing, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(timing["totals"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
