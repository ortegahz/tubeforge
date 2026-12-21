#!/usr/bin/env python3
"""Self-check for the dragon boat bilingual transcript.

Checks (all PASS/FAIL, exit code 0 only when everything passes):
  1. script_bilingual.json and timing.json agree on beat count and sentence count;
  2. every timing.json segment has a non-empty audio file whose ffprobe duration
     matches the recorded duration;
  3. subtitles.zh-en.srt has one cue per segment, in the same order, with the
     same start/end timecodes;
  4. the single-language subtitle tracks carry the same timecodes as the bilingual one;
  5. the reference mix measured with ffprobe equals the last cue end and the
     arithmetic timeline (segments + gaps);
  6. no cue overlaps the next one.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FAILURES: list[str] = []


def check(ok: bool, label: str, detail: str = "") -> None:
    print(f"[{'PASS' if ok else 'FAIL'}] {label}{(' — ' + detail) if detail else ''}")
    if not ok:
        FAILURES.append(label)


def ffprobe_duration(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        capture_output=True, text=True, check=True).stdout.strip()
    return float(out)


def parse_srt(path: Path) -> list[tuple[str, float, float, str]]:
    blocks = re.split(r"\n\s*\n", path.read_text(encoding="utf-8").strip())
    cues = []
    for block in blocks:
        lines = [ln for ln in block.splitlines() if ln.strip()]
        if len(lines) < 3:
            continue
        m = re.match(r"(\d\d):(\d\d):(\d\d),(\d\d\d) --> (\d\d):(\d\d):(\d\d),(\d\d\d)", lines[1])
        assert m, f"bad timecode line: {lines[1]}"
        g = [int(x) for x in m.groups()]
        start = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
        end = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        cues.append((lines[0], start, end, " ".join(lines[2:])))
    return cues


def main() -> int:
    script = json.loads((HERE / "script_bilingual.json").read_text(encoding="utf-8"))
    timing = json.loads((HERE / "timing.json").read_text(encoding="utf-8"))
    segs = timing["segments"]
    beats = script["beats"]

    check(len(beats) == timing["totals"]["beats"], "beat count matches",
          f"json={len(beats)} timing={timing['totals']['beats']}")
    check(len(segs) == 2 * len(beats), "segment count = 2 x beats (zh + en per beat)",
          f"segments={len(segs)}")

    # outdir is where the audio lives: the reference mix path is absolute, its parent is the outdir
    outdir = Path(timing["reference_mixes"]["bilingual"]["path"]).parent
    bad: list[str] = []
    for seg in segs:
        audio = outdir / seg["audio"]
        if not audio.exists():
            bad.append(f"missing {audio}")
            continue
        d = ffprobe_duration(audio)
        if abs(d - seg["duration_s"]) > 0.05:
            bad.append(f"{audio.name}: ffprobe={d:.3f} vs recorded={seg['duration_s']:.3f}")
    check(not bad, "every segment audio exists and matches its recorded duration","; ".join(bad[:3]))

    cue_all = parse_srt(HERE / "subtitles.zh-en.srt")
    check(len(cue_all) == len(segs), "bilingual SRT cue count = segment count",
          f"cues={len(cue_all)} segments={len(segs)}")
    mismatch = []
    for cue, seg in zip(cue_all, segs):
        if abs(cue[1] - seg["start_s"]) > 0.002 or abs(cue[2] - seg["end_s"]) > 0.002:
            mismatch.append(f"{seg['beat_id']}/{seg['lang']}")
        if cue[3] != seg["text"]:
            mismatch.append(f"text {seg['beat_id']}/{seg['lang']}")
    check(not mismatch, "bilingual SRT timecodes and texts match timing.json", "; ".join(mismatch[:3]))

    zh_cues = parse_srt(HERE / "subtitles.zh.srt")
    en_cues = parse_srt(HERE / "subtitles.en.srt")
    zh_expected = [(s["start_s"], s["end_s"]) for s in segs if s["lang"] == "zh"]
    en_expected = [(s["start_s"], s["end_s"]) for s in segs if s["lang"] == "en"]
    check(len(zh_cues) == len(zh_expected) and len(en_cues) == len(en_expected),
          "single-language cue counts", f"zh={len(zh_cues)} en={len(en_cues)}")
    check(all(abs(c[1] - e[0]) < 0.002 and abs(c[2] - e[1]) < 0.002
              for c, e in zip(zh_cues, zh_expected))
          and all(abs(c[1] - e[0]) < 0.002 and abs(c[2] - e[1]) < 0.002
                  for c, e in zip(en_cues, en_expected)),
          "single-language timecodes identical to the bilingual track")

    mono = all(cue_all[i][2] <= cue_all[i + 1][1] + 1e-9 for i in range(len(cue_all) - 1))
    check(mono, "no overlapping cues in the bilingual track")

    gap = float(timing["gap_seconds"])
    arithmetic = sum(s["duration_s"] for s in segs) + gap * (len(segs) - 1)
    check(abs(arithmetic - timing["totals"]["timeline_seconds"]) < 0.01,
          "timeline = sum(segments) + gaps",
          f"{arithmetic:.3f} vs {timing['totals']['timeline_seconds']:.3f}")
    check(abs(cue_all[-1][2] - timing["totals"]["timeline_seconds"]) < 0.01,
          "last SRT cue ends at the timeline end",
          f"{cue_all[-1][2]:.3f} vs {timing['totals']['timeline_seconds']:.3f}")

    mix = Path(timing["reference_mixes"]["bilingual"]["path"])
    if mix.exists():
        mix_dur = ffprobe_duration(mix)
        check(abs(mix_dur - timing["totals"]["timeline_seconds"]) < 0.30,
              "reference mix (ffprobe) equals the timeline",
              f"mix={mix_dur:.3f} timeline={timing['totals']['timeline_seconds']:.3f}")
    else:
        check(False, "reference mix exists", str(mix))

    print()
    if FAILURES:
        print(f"FAILED ({len(FAILURES)}): {FAILURES}")
        return 1
    print("ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
