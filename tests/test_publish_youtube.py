"""src/publish_youtube.py 的 manifest 校验 + 防误传 / 防重复（幂等）测试。

纯标准库（unittest 写法，pytest 也能直接收集）；不联网、不碰真实 EP 目录。
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import struct
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
ROOT = TESTS_DIR.parent
for _p in (str(ROOT), str(TESTS_DIR), str(ROOT / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import publish_youtube as py  # noqa: E402

FAKE_PROBE = {
    "format": {"duration": "300.0", "size": "4096", "format_name": "mov,mp4,m4a"},
    "streams": [
        {
            "codec_type": "video",
            "codec_name": "h264",
            "width": 1920,
            "height": 1080,
            "r_frame_rate": "30/1",
            "pix_fmt": "yuv420p",
            "nb_frames": "9000",
            "duration": "300.0",
        },
        {
            "codec_type": "audio",
            "codec_name": "aac",
            "sample_rate": "48000",
            "channels": 2,
            "duration": "300.0",
        },
    ],
}

KIT_TEXT = """# EP test publish kit

## Title
**Why Two Investors With the Exact Same 7.5% Return End Up $2.5M vs $0**

A/B alternatives:
1. Alternative One Title
2. Alternative Two Title

## Description
Two retirees start with the same $1,000,000, withdraw the same $65,000 a year, and earn the
same 7.5% a year for 20 years. One ends with $2,531,267. The other runs out of money in year
13. This video rebuilds the math step by step: pure compounding, fixed withdrawals, why
selling at the bottom permanently erodes shares, and a withdrawal stress test.

Chapters:
00:00 The Paradox
01:00 Control Test
02:00 Experiment 2

Sources for the historical segment: S&P 500 annual total returns incl. dividends (Aswath
Damodaran, NYU Stern) and CPI-U annual averages (Federal Reserve Bank of Minneapolis),
inflation-adjusted, verified 2026-12-16. All other figures come from the simulation shown on
screen.

This video is for education only and is not financial advice.

## AI disclosure
Narration is synthetic (text-to-speech). All visuals are rendered by code.

## Music
- Track: Ambient music test, Yamaha CK61

## Metadata
- Category: 28 (Science & Technology)
- Made for kids: No
- Visibility at upload: Private
- Tags: sequence of returns risk, retirement planning, 4% rule
- Language: English; subtitles: English
- Thumbnail: thumbnail.png (1920x1080)
"""

SCRIPT_TEXT = """| Scene | Title | Words | Audio (s) | Scene video (s) | Starts at |
|---|---|---|---|---|---|
| 01 | The Paradox | 138 | 65.12 | 65.73 | 00:00 |
| 02 | Control Test | 143 | 67.19 | 67.80 | 01:00 |
| 03 | Experiment 2 | 145 | 66.01 | 66.60 | 02:00 |
"""

SRT_TEXT = """1
00:00:00,500 --> 00:00:03,500
Imagine two retirees,

2
00:00:03,520 --> 00:00:06,500
stepping into retirement

3
00:00:06,520 --> 00:00:09,250
with the exact same one million dollars.
"""

BGM_JSON = {
    "title": "Ambient music test, Yamaha CK61",
    "artist": "Wilfredo Rodríguez (Wilfredor)",
    "license": "CC0 1.0 Universal Public Domain Dedication",
    "license_url": "https://creativecommons.org/publicdomain/zero/1.0/deed.en",
    "track_page_url": "https://commons.wikimedia.org/wiki/File:Ambient_music_test,_Yamaha_CK61.flac",
    "attribution_required": False,
    "sha256": "deadbeef",
    "license_evidence": ["assets/bgm/license.html"],
}


def _png_chunk(tag: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(tag + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)


def write_png_header(path: Path, width: int, height: int, pad_bytes: int = 0) -> None:
    """只写 PNG 头（image_size 只读头）；pad_bytes 用来把文件撑过 2 MB。"""
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    data = b"\x89PNG\r\n\x1a\n" + _png_chunk(b"IHDR", ihdr)
    if pad_bytes:
        data += b"\x00" * pad_bytes
    path.write_bytes(data)


def write_real_png(path: Path, width: int, height: int) -> None:
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        for x in range(width):
            raw += bytes(((x * 7 + y * 13) % 256, (x * 3 + y * 5) % 256, (x + y) % 256))
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", zlib.compress(bytes(raw), 6))
        + _png_chunk(b"IEND", b"")
    )


def write_min_jpeg(path: Path, width: int, height: int) -> None:
    path.write_bytes(
        b"\xff\xd8\xff\xc0"
        + struct.pack(">H", 11)
        + b"\x08"
        + struct.pack(">HH", height, width)
        + b"\x03\x01\x11\x00"
        + b"\xff\xd9"
    )


def make_episode(tmp: Path, *, video_name: str = "ep01_sequence_risk_final.mp4") -> Path:
    ep = tmp / "ep01_sequence_risk"
    (ep / "assets" / "bgm").mkdir(parents=True)
    (ep / "qa").mkdir()
    (ep / video_name).write_bytes(b"\x00" * 4096)
    (ep / "publish_kit.md").write_text(KIT_TEXT, encoding="utf-8")
    (ep / "script.md").write_text(SCRIPT_TEXT, encoding="utf-8")
    (ep / "subtitles.srt").write_text(SRT_TEXT, encoding="utf-8")
    (ep / "PRODUCTION_LOG.md").write_text(
        "# log\n- final.mp4 with 1 soft subtitle track\n", encoding="utf-8"
    )
    (ep / "assets" / "bgm" / "bgm.json").write_text(
        json.dumps(BGM_JSON, ensure_ascii=False), encoding="utf-8"
    )
    (ep / "qa" / "damodaran_histretSP.html").write_text("<html></html>", encoding="utf-8")
    write_png_header(ep / "thumbnail.png", 1920, 1080)
    return ep


class VideoNameGuardTest(unittest.TestCase):
    def test_final_name_passes(self):
        self.assertEqual(py.check_video_name("ep01_sequence_risk_final.mp4"), [])

    def test_blacklisted_names_are_rejected(self):
        for bad in (
            "ep01_sequence_risk_final_nobgm.mp4",
            "ep01_sequence_risk_final_v1.mp4",
            "ep01_draft.mp4",
            "ep01_tmp.mp4",
            "EP01_SEQUENCE_RISK_FINAL_NOBGM.mp4",
        ):
            with self.subTest(name=bad):
                errors = py.check_video_name(bad)
                self.assertTrue(errors)
                self.assertTrue(any("黑名单" in e for e in errors))

    def test_non_mp4_rejected(self):
        self.assertTrue(py.check_video_name("ep01_final.mov"))


class ProbeValidationTest(unittest.TestCase):
    def test_expected_probe_passes(self):
        summary = py.probe_summary(FAKE_PROBE)
        self.assertEqual(py.validate_video_probe(summary, py.DEFAULT_EXPECT), [])

    def test_wrong_resolution_and_codec_fail(self):
        probe = json.loads(json.dumps(FAKE_PROBE))
        probe["streams"][0]["width"] = 1280
        probe["streams"][0]["codec_name"] = "vp9"
        errors = py.validate_video_probe(py.probe_summary(probe), py.DEFAULT_EXPECT)
        self.assertEqual(len(errors), 2)

    def test_missing_audio_fails(self):
        probe = json.loads(json.dumps(FAKE_PROBE))
        probe["streams"] = [probe["streams"][0]]
        errors = py.validate_video_probe(py.probe_summary(probe), py.DEFAULT_EXPECT)
        self.assertIn("没有音频轨", errors)


class TagTest(unittest.TestCase):
    def test_normalize_strips_hash_and_dedupes(self):
        tags = py.normalize_tags(["#finance", "Finance", " retirement planning ", "", "#"])
        self.assertEqual(tags, ["finance", "retirement planning"])

    def test_estimate_counts_quotes_and_commas(self):
        self.assertEqual(py.tag_string_estimate(["a b", "c"]), len('"a b",c'))

    def test_over_limit_rejected(self):
        tags = [f"tag{i:03d}" for i in range(80)]  # 80 * 6 = 480 字符 + 79 逗号
        errors = py.validate_tags(tags)
        self.assertTrue(any("估算长度" in e or "字符总和" in e for e in errors))

    def test_comma_inside_tag_rejected(self):
        self.assertTrue(py.validate_tags(["a,b"]))


class ChapterTest(unittest.TestCase):
    def setUp(self):
        self.chapters = [
            {"start_s": 0, "label": "A"},
            {"start_s": 65, "label": "B"},
            {"start_s": 133, "label": "C"},
        ]

    def test_valid(self):
        self.assertEqual(py.validate_chapters(self.chapters, 527.8), [])

    def test_first_must_be_zero(self):
        bad = [dict(c) for c in self.chapters]
        bad[0]["start_s"] = 5
        self.assertTrue(any("00:00" in e for e in py.validate_chapters(bad, 527.8)))

    def test_gap_below_ten_seconds(self):
        bad = [dict(c) for c in self.chapters]
        bad[1]["start_s"] = 5
        self.assertTrue(any("间隔" in e for e in py.validate_chapters(bad, 527.8)))

    def test_last_chapter_after_duration(self):
        self.assertTrue(any("末章" in e for e in py.validate_chapters(self.chapters, 100.0)))

    def test_too_few_chapters(self):
        self.assertTrue(py.validate_chapters(self.chapters[:2], 527.8))

    def test_descending_rejected(self):
        bad = [
            {"start_s": 0, "label": "A"},
            {"start_s": 200, "label": "B"},
            {"start_s": 100, "label": "C"},
        ]
        self.assertTrue(any("未升序" in e for e in py.validate_chapters(bad, 527.8)))

    def test_mm_ss_and_h_mm_ss_parsing(self):
        m = py.CHAPTER_RE.match("01:05 Control Test")
        self.assertEqual(py._chapter_seconds(m), 65)
        m = py.CHAPTER_RE.match("1:02:03 Long")
        self.assertEqual(py._chapter_seconds(m), 3723)

    def test_format_round_trip(self):
        self.assertEqual(py.format_chapter(65, "X"), "01:05 X")
        self.assertEqual(py.format_chapter(3723, "X"), "1:02:03 X")
        reparsed = py.CHAPTER_RE.match(py.format_chapter(3723, "X"))
        self.assertEqual(py._chapter_seconds(reparsed), 3723)


class DescriptionTest(unittest.TestCase):
    def setUp(self):
        self.kit = py.parse_publish_kit_text(KIT_TEXT)

    def test_composed_description_passes_all_checks(self):
        desc = py.compose_description(self.kit, BGM_JSON)
        self.assertEqual(py.validate_description(desc, 300.0, bgm=BGM_JSON), [])
        self.assertLessEqual(len(desc.encode("utf-8")), py.MAX_DESCRIPTION_BYTES)

    def test_hook_is_first_two_lines(self):
        desc = py.compose_description(self.kit, BGM_JSON).splitlines()
        self.assertGreaterEqual(len(desc[0]), 40)
        self.assertGreaterEqual(len(desc[1]), 40)
        self.assertEqual(desc[2], "")
        self.assertEqual(desc[3], "Chapters:")

    def test_missing_bgm_license_fails(self):
        desc = py.compose_description(self.kit, BGM_JSON).replace(BGM_JSON["license"], "")
        errors = py.validate_description(desc, 300.0, bgm=BGM_JSON)
        self.assertTrue(any("BGM 许可" in e for e in errors))

    def test_missing_bgm_title_fails(self):
        bgm = dict(BGM_JSON)
        bgm["title"] = ""
        desc = py.compose_description(self.kit, bgm)
        errors = py.validate_description(desc, 300.0, bgm=BGM_JSON)
        self.assertTrue(any("BGM 曲名" in e for e in errors))

    def test_missing_sp500_only_note_fails(self):
        desc = py.compose_description(self.kit, BGM_JSON)
        stripped = desc.replace(
            "Chart note: the History segment plots the S&P 500 annual total return including "
            "dividends only (no bond series is plotted), while the narration refers to a "
            "stock-and-bond portfolio.",
            "",
        )
        errors = py.validate_description(stripped, 300.0)
        self.assertTrue(any("只画了 S&P 500" in e for e in errors))

    def test_over_5000_bytes_fails(self):
        desc = py.compose_description(self.kit, BGM_JSON) + ("x" * 6000)
        self.assertTrue(any("字节数" in e for e in py.validate_description(desc, 300.0)))

    def test_chapter_line_as_hook_fails(self):
        desc = py.compose_description(self.kit, BGM_JSON)
        lines = desc.splitlines()
        lines[0] = "00:00 The Paradox"
        errors = py.validate_description("\n".join(lines), 300.0)
        self.assertTrue(any("钩子" in e for e in errors))


class SrtTest(unittest.TestCase):
    def test_valid_srt(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "subtitles.srt"
            path.write_text(SRT_TEXT, encoding="utf-8")
            cues = py.parse_srt(path)
            self.assertEqual(len(cues), 3)
            self.assertEqual(py.validate_srt_cues(cues, 300.0), [])

    def test_reversed_empty_and_overlap_detected(self):
        cues = [
            {"index": 1, "start": 5.0, "end": 4.0, "text": "a"},
            {"index": 2, "start": 4.0, "end": 4.0, "text": "b"},
            {"index": 3, "start": 3.0, "end": 9.0, "text": "c"},
        ]
        errors = py.validate_srt_cues(cues, 300.0)
        joined = " ".join(errors)
        self.assertIn("倒序", joined)
        self.assertIn("空时间轴", joined)
        self.assertIn("重叠", joined)

    def test_non_utf8_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "bad.srt"
            path.write_bytes(b"1\n00:00:00,000 --> 00:00:01,000\n\xff\xfe\n")
            with self.assertRaises(UnicodeDecodeError):
                py.parse_srt(path)


class ThumbnailTest(unittest.TestCase):
    def test_16x9_small_png_ok(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "thumbnail.png"
            write_png_header(path, 1920, 1080)
            info = py.check_thumbnail(path)
            self.assertEqual(info["errors"], [])
            self.assertFalse(info["needs_compress"])

    def test_wrong_aspect_detected(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "thumbnail.png"
            write_png_header(path, 1000, 1000)
            self.assertTrue(any("16:9" in e for e in py.check_thumbnail(path)["errors"]))

    def test_over_2mb_needs_compress(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "thumbnail.png"
            write_png_header(path, 1920, 1080, pad_bytes=py.MAX_THUMBNAIL_BYTES + 10)
            info = py.check_thumbnail(path)
            self.assertTrue(info["needs_compress"])

    def test_jpeg_header_parsed(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "thumbnail.jpg"
            write_min_jpeg(path, 1920, 1080)
            self.assertEqual(py.image_size(path), (1920, 1080))

    def test_compress_when_pillow_available(self):
        try:
            import PIL  # noqa: F401
        except ImportError:  # pragma: no cover
            self.skipTest("Pillow 未安装，跳过压缩路径")
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "thumbnail.png"
            out = Path(td) / "thumbnail_upload.jpg"
            write_real_png(src, 1920, 1080)
            py.ensure_thumbnail_upload(src, out)
            self.assertLess(out.stat().st_size, py.MAX_THUMBNAIL_BYTES)
            self.assertEqual(py.image_size(out)[0] / py.image_size(out)[1], 16 / 9)


class IdempotencyTest(unittest.TestCase):
    def setUp(self):
        self.state = py.new_state("ep01_sequence_risk", "ep01_sequence_risk_final.mp4", "abc", 1, "private")
        self.state["video_id"] = "VID123"

    def test_no_state_creates_video(self):
        plan = py.plan_actions(None, "abc")
        self.assertTrue(plan["create_video"])
        self.assertEqual(plan["steps"], ["thumbnail", "playlist"])

    def test_same_md5_refuses_new_video_but_resumes_steps(self):
        plan = py.plan_actions(self.state, "abc")
        self.assertFalse(plan["create_video"])
        self.assertIn("VID123", plan["refuse_new_video"])
        self.assertEqual(plan["steps"], ["thumbnail", "playlist"])

    def test_same_md5_resumes_only_unfinished_steps(self):
        state = json.loads(json.dumps(self.state))
        state["steps"]["thumbnail"]["done"] = True
        plan = py.plan_actions(state, "abc")
        self.assertEqual(plan["steps"], ["playlist"])

    def test_force_new_video(self):
        plan = py.plan_actions(self.state, "abc", force_new=True)
        self.assertTrue(plan["create_video"])
        self.assertIsNone(plan["refuse_new_video"])

    def test_update_metadata_only(self):
        plan = py.plan_actions(self.state, "abc", update_metadata_only=True)
        self.assertFalse(plan["create_video"])
        self.assertTrue(plan["update_metadata"])
        self.assertEqual(plan["steps"], ["thumbnail"])

    def test_different_md5_creates_new(self):
        plan = py.plan_actions(self.state, "different")
        self.assertTrue(plan["create_video"])
        self.assertTrue(any("另一个 MD5" in n for n in plan["notes"]))

    def test_update_metadata_without_video_id_refuses(self):
        plan = py.plan_actions(None, "abc", update_metadata_only=True)
        self.assertFalse(plan["create_video"])
        self.assertFalse(plan["update_metadata"])
        self.assertIn("video_id", plan["refuse_new_video"])

    def test_captions_only_with_flag(self):
        self.assertNotIn("captions", py.plan_actions(None, "abc")["steps"])
        self.assertIn("captions", py.plan_actions(None, "abc", upload_captions=True)["steps"])
        self.assertIn(
            "captions", py.plan_actions(self.state, "abc", upload_captions=True)["steps"]
        )

    def test_state_round_trip(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "upload_state.json"
            py.save_state(path, self.state)
            loaded = py.load_state(path)
            self.assertEqual(loaded["video_id"], "VID123")
            self.assertEqual(loaded["video"]["md5"], "abc")


class ManifestTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ep = make_episode(Path(self.tmp.name))

    def _build(self, **kwargs):
        kwargs.setdefault("probe", FAKE_PROBE)
        return py.build_manifest(self.ep, **kwargs)

    def test_clean_episode_has_no_errors(self):
        manifest, report = self._build()
        self.assertEqual(report.errors, [])
        self.assertEqual(py.assert_upload_fields_clean(manifest), [])
        self.assertEqual(manifest["upload"]["status"]["privacyStatus"], "private")
        self.assertEqual(manifest["upload"]["snippet"]["categoryId"], "28")
        self.assertEqual(manifest["upload"]["snippet"]["defaultLanguage"], "en")
        self.assertIs(manifest["upload"]["status"]["selfDeclaredMadeForKids"], False)
        self.assertEqual(len(manifest["chapters"]), 3)
        self.assertEqual(manifest["video"]["md5"], py.md5_file(self.ep / "ep01_sequence_risk_final.mp4"))

    def test_title_alternatives_stay_out_of_upload(self):
        manifest, _ = self._build()
        self.assertEqual(len(manifest["title_alternatives"]), 2)
        self.assertNotIn("title_alternatives", manifest["upload"])
        self.assertNotIn("title_alternatives", manifest["upload"]["snippet"])

    def test_public_privacy_rejected(self):
        _, report = self._build(privacy="public")
        self.assertTrue(any("privacyStatus" in e for e in report.errors))

    def test_blacklisted_video_rejected(self):
        (self.ep / "ep01_sequence_risk_final_nobgm.mp4").write_bytes(b"\x00" * 16)
        _, report = self._build(video_name="ep01_sequence_risk_final_nobgm.mp4")
        self.assertTrue(any("黑名单" in e for e in report.errors))

    def test_bgm_json_missing_license_fails(self):
        bgm = dict(BGM_JSON)
        bgm["license"] = ""
        (self.ep / "assets" / "bgm" / "bgm.json").write_text(
            json.dumps(bgm, ensure_ascii=False), encoding="utf-8"
        )
        _, report = self._build()
        self.assertTrue(any("bgm.json" in e and "license" in e for e in report.errors))

    def test_missing_video_file_aborts(self):
        (self.ep / "ep01_sequence_risk_final.mp4").unlink()
        with self.assertRaises(py._ManifestAbort):
            self._build()

    def test_description_contains_bgm_attribution(self):
        manifest, _ = self._build()
        desc = manifest["upload"]["snippet"]["description"]
        self.assertIn(BGM_JSON["title"], desc)
        self.assertIn("Wilfredo Rodríguez", desc)
        self.assertIn("CC0 1.0", desc)

    def test_synthetic_field_not_written_when_unknown(self):
        manifest, _ = self._build()
        manifest["disclosure"]["contains_synthetic_media_field"] = {
            "supported": None,
            "source": None,
            "action": "manual_studio",
        }
        body = py.build_upload_body(manifest, "private")
        self.assertNotIn("containsSyntheticMedia", body["status"])

    def test_synthetic_field_written_when_schema_supports(self):
        manifest, _ = self._build()
        manifest["disclosure"]["contains_synthetic_media_field"] = {
            "supported": True,
            "source": "local",
            "action": "write",
        }
        body = py.build_upload_body(manifest, "unlisted")
        self.assertIs(body["status"]["containsSyntheticMedia"], True)
        self.assertEqual(body["status"]["privacyStatus"], "unlisted")

    def test_update_body_omits_status_keeps_snippet(self):
        """只更新元数据时不得带 status ⇒ 线上可见性（public）不被改回 private。"""
        manifest, _ = self._build()
        body = py.build_upload_body(manifest, "private", include_status=False)
        self.assertNotIn("status", body)
        self.assertEqual(
            body["snippet"]["title"], manifest["upload"]["snippet"]["title"]
        )
        self.assertEqual(body["snippet"]["tags"], manifest["upload"]["snippet"]["tags"])

    def test_default_body_still_carries_status(self):
        manifest, _ = self._build()
        body = py.build_upload_body(manifest, "private")
        self.assertEqual(body["status"]["privacyStatus"], "private")
        self.assertIs(body["status"]["selfDeclaredMadeForKids"], False)

    def test_read_live_privacy_returns_status(self):
        class _Items:
            part = None
            vid = None

            def list(self, part=None, id=None):
                self.part = part
                self.vid = id
                return self

            def execute(self):
                return {"items": [{"status": {"privacyStatus": "public"}}]}

        class _Service:
            def __init__(self):
                self.videos_resource = _Items()

            def videos(self):
                return self.videos_resource

        svc = _Service()
        self.assertEqual(py.read_live_privacy(svc, "VID123"), "public")
        self.assertEqual(svc.videos_resource.part, "status")
        self.assertEqual(svc.videos_resource.vid, "VID123")

    def test_read_live_privacy_failure_returns_empty(self):
        class _Boom:
            def list(self, **kwargs):
                raise RuntimeError("boom")

        class _Service:
            def __init__(self):
                self.videos_resource = _Boom()

            def videos(self):
                return self.videos_resource

        self.assertEqual(py.read_live_privacy(_Service(), "VID123"), "")

    def test_quota_estimate(self):
        plan = py.plan_actions(None, "abc")
        total = sum(units for _, units, _ in py.estimate_quota(plan))
        self.assertEqual(total, 1600 + 1 + 50 + 1 + 50 + 50)
        plan_caps = py.plan_actions(None, "abc", upload_captions=True)
        self.assertEqual(sum(u for _, u, _ in py.estimate_quota(plan_caps)), total + 400)

    def test_scrub_redacts_secret_like_keys(self):
        scrubbed = py.scrub({"token": "abc", "nested": {"client_secret": "s", "ok": 1}})
        self.assertEqual(scrubbed["token"], "<redacted>")
        self.assertEqual(scrubbed["nested"]["client_secret"], "<redacted>")
        self.assertEqual(scrubbed["nested"]["ok"], 1)

    def test_credential_paths_env_override(self):
        old = dict(os.environ)
        try:
            os.environ["TUBEFORGE_YOUTUBE_CLIENT_SECRET"] = "/tmp/secret.json"
            os.environ["TUBEFORGE_YOUTUBE_TOKEN"] = "/tmp/token.json"
            secret, token = py.credential_paths()
            self.assertEqual(str(secret), "/tmp/secret.json")
            self.assertEqual(str(token), "/tmp/token.json")
        finally:
            os.environ.clear()
            os.environ.update(old)


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ep = make_episode(Path(self.tmp.name))
        self.probe_json = Path(self.tmp.name) / "probe.json"
        self.probe_json.write_text(json.dumps(FAKE_PROBE), encoding="utf-8")

    def _run(self, argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = py.main(argv)
        return rc, buf.getvalue()

    def test_build_manifest_and_dry_run_never_touch_state(self):
        state_file = self.ep / "upload_state.json"
        out = Path(self.tmp.name) / "manifest.json"
        original_save = py.save_state
        py.save_state = lambda *a, **k: (_ for _ in ()).throw(AssertionError("save_state 被调用"))
        try:
            rc, text = self._run(
                [
                    "--episode",
                    str(self.ep),
                    "--build-manifest",
                    "--dry-run",
                    "--manifest-out",
                    str(out),
                    "--probe-json",
                    str(self.probe_json),
                ]
            )
        finally:
            py.save_state = original_save
        self.assertEqual(rc, 0)
        self.assertFalse(state_file.exists())
        self.assertTrue(out.is_file())
        self.assertIn("videos.insert", text)
        self.assertIn("quota 预估", text)
        self.assertIn("未创建 / 修改 upload_state.json", text)

    def test_dry_run_reports_refusal_when_state_has_same_md5(self):
        md5 = py.md5_file(self.ep / "ep01_sequence_risk_final.mp4")
        state = py.new_state("ep01_sequence_risk", "ep01_sequence_risk_final.mp4", md5, 4096, "private")
        state["video_id"] = "VID999"
        py.save_state(self.ep / "upload_state.json", state)
        rc, text = self._run(
            ["--episode", str(self.ep), "--dry-run", "--probe-json", str(self.probe_json)]
        )
        self.assertEqual(rc, 0)
        self.assertIn("拒绝新建视频", text)
        self.assertIn("VID999", text)

    def test_privacy_public_is_rejected_by_argparse(self):
        with self.assertRaises(SystemExit) as ctx:
            with contextlib.redirect_stderr(io.StringIO()):
                py.main(["--episode", str(self.ep), "--dry-run", "--privacy", "public"])
        self.assertEqual(ctx.exception.code, 2)

    def test_action_required(self):
        with self.assertRaises(SystemExit) as ctx:
            with contextlib.redirect_stderr(io.StringIO()):
                py.main(["--episode", str(self.ep)])
        self.assertEqual(ctx.exception.code, 2)

    def test_missing_episode_dir_returns_2(self):
        rc, _ = self._run(["--episode", str(Path(self.tmp.name) / "nope"), "--dry-run"])
        self.assertEqual(rc, 2)


if __name__ == "__main__":
    unittest.main()
