"""元数据：AI 披露判定 / 限额实测 / 不静默截断。"""

from __future__ import annotations

import unittest

import support
from tubeforge.metadata import (
    DISCLOSURE_SIGNALS,
    MetadataInputError,
    build_metadata,
    decide_disclosure,
    parse_signal,
)
from tubeforge.script import build_storyboard, draft_script

ALL_NO = dict.fromkeys(DISCLOSURE_SIGNALS, False)
ALL_UNKNOWN = dict.fromkeys(DISCLOSURE_SIGNALS, None)


class DisclosureTest(unittest.TestCase):
    def test_any_trigger_discloses(self):
        signals = dict(ALL_NO, realistic_scene=True)
        d = decide_disclosure(signals, "disclose")
        self.assertTrue(d.disclose)
        self.assertIn("看似真实", d.reason)

    def test_unknown_defaults_to_conservative_disclose(self):
        d = decide_disclosure(ALL_UNKNOWN, "disclose")
        self.assertTrue(d.disclose)
        self.assertEqual(len(d.unassessed), 4)

    def test_unknown_with_ask_does_not_disclose_but_records(self):
        d = decide_disclosure(ALL_UNKNOWN, "ask")
        self.assertFalse(d.disclose)
        self.assertEqual(len(d.unassessed), 4)

    def test_all_no_no_disclosure(self):
        d = decide_disclosure(ALL_NO, "disclose")
        self.assertFalse(d.disclose)
        self.assertEqual(d.unassessed, [])

    def test_parse_signal(self):
        self.assertIs(parse_signal("realistic_person", "yes"), True)
        self.assertIs(parse_signal("realistic_person", "no"), False)
        self.assertIsNone(parse_signal("realistic_person", "unknown"))
        with self.assertRaises(MetadataInputError):
            parse_signal("nonexistent", "yes")
        with self.assertRaises(MetadataInputError):
            parse_signal("realistic_person", "maybe")


class MetadataTest(unittest.TestCase):
    def setUp(self):
        self.cfg = support.shipped_config()

    def _build(self, topic=None, signals=None, **kw):
        topic = topic or support.make_topic()
        sb = build_storyboard(draft_script(topic), self.cfg.script, topic.target_seconds)
        return build_metadata(topic, sb, self.cfg, signals or {}, **kw)

    def test_chapters_start_at_zero(self):
        md = self._build()
        self.assertEqual(md.limits["first_chapter_start"], 0.0)
        self.assertGreaterEqual(md.limits["chapter_count"], 3)

    def test_overlong_title_is_kept_not_truncated(self):
        topic = support.make_topic(title="长" * 200)
        md = self._build(topic=topic)
        self.assertEqual(len(md.title), 200)
        self.assertGreater(md.limits["title_chars"], self.cfg.metadata.max_title_chars)

    def test_tags_default_empty(self):
        md = self._build()
        self.assertEqual(md.tags, [])
        self.assertTrue(any("不替用户编标签" in n for n in md.notes))

    def test_tags_dedup(self):
        md = self._build(extra_tags=["a", "a", " b "])
        self.assertEqual(md.tags, ["a", "b"])

    def test_disclosure_line_in_description(self):
        md = self._build(signals=dict(ALL_NO, ai_music_focus=True))
        self.assertIn("AI 披露", md.description)
        self.assertTrue(md.disclosure.disclose)

    def test_empty_title_raises(self):
        with self.assertRaises(MetadataInputError):
            self._build(topic=support.make_topic(title="   "))


if __name__ == "__main__":
    unittest.main()
