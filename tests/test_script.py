"""脚本层：草稿标记 / 时长估算 / 分镜切镜头 / 文件加载。"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import support
from tubeforge.models import DRAFT_MARK, Script, Section
from tubeforge.script import (
    ScriptInputError,
    build_storyboard,
    count_chars,
    draft_script,
    load_script,
    split_shots,
)


class DraftTest(unittest.TestCase):
    def test_draft_script_is_marked_and_not_invented(self):
        script = draft_script(support.make_topic(key_points=["甲", "乙"]))
        self.assertTrue(script.is_draft)
        self.assertEqual(script.source, "draft")
        self.assertTrue(all(DRAFT_MARK in s.text for s in script.sections))
        self.assertEqual(len(script.sections), 5)  # 钩子 + 背景 + 2 要点 + 结尾

    def test_draft_mark_not_counted_as_narration(self):
        self.assertEqual(count_chars(DRAFT_MARK + "四个汉字"), 4)
        self.assertEqual(count_chars("  两个 汉字 \n"), 4)


class StoryboardTest(unittest.TestCase):
    def setUp(self):
        self.cfg = support.shipped_config().script

    def test_duration_follows_chars_per_second(self):
        text = "字" * 45  # 45 / 4.5 = 10 s
        script = Script(title="t", sections=[Section(id="s01", heading="h", text=text)])
        sb = build_storyboard(script, self.cfg, 10)
        self.assertAlmostEqual(sb.total_seconds, 10.0, places=3)
        self.assertEqual(sb.warnings, [])

    def test_min_scene_seconds_pads(self):
        script = Script(title="t", sections=[Section(id="s01", heading="h", text="短")])
        sb = build_storyboard(script, self.cfg, 0)
        self.assertAlmostEqual(sb.total_seconds, self.cfg.min_scene_seconds, places=3)

    def test_target_deviation_warns(self):
        script = Script(title="t", sections=[Section(id="s01", heading="h", text="字" * 45)])
        sb = build_storyboard(script, self.cfg, 480)
        self.assertTrue(any("偏差" in w for w in sb.warnings))

    def test_draft_storyboard_warns(self):
        sb = build_storyboard(draft_script(support.make_topic()), self.cfg, 120)
        self.assertTrue(any("草稿" in w for w in sb.warnings))

    def test_shots_are_contiguous_and_split(self):
        long_text = "这是一句很长的话。" * 20
        shots = split_shots(long_text, 30)
        self.assertGreater(len(shots), 1)
        self.assertTrue(all(count_chars(s) <= 30 for s in shots))
        self.assertEqual("".join(shots), long_text)

    def test_empty_section_warns(self):
        script = Script(title="t", sections=[Section(id="s01", heading="空段", text="")])
        sb = build_storyboard(script, self.cfg, 0)
        self.assertTrue(any("正文为空" in w for w in sb.warnings))


class LoadScriptTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def test_markdown(self):
        p = self.tmp / "s.md"
        p.write_text("# 标题\n\n## 第一段\n正文一\n\n## 第二段\n正文二\n", encoding="utf-8")
        script = load_script(p)
        self.assertEqual(script.title, "标题")
        self.assertEqual([s.heading for s in script.sections], ["第一段", "第二段"])
        self.assertFalse(script.is_draft)
        self.assertEqual(script.source, "file")

    def test_markdown_with_draft_mark_stays_draft(self):
        p = self.tmp / "s.md"
        p.write_text(f"## 段\n{DRAFT_MARK}待扩写\n", encoding="utf-8")
        self.assertTrue(load_script(p).is_draft)

    def test_json(self):
        p = self.tmp / "s.json"
        p.write_text(
            json.dumps({"title": "t", "sections": [{"heading": "h", "text": "正文"}]},
                       ensure_ascii=False),
            encoding="utf-8",
        )
        script = load_script(p)
        self.assertEqual(script.sections[0].id, "s01")
        self.assertFalse(script.is_draft)

    def test_missing_file_raises(self):
        with self.assertRaises(ScriptInputError):
            load_script(self.tmp / "nope.md")

    def test_bad_json_raises(self):
        p = self.tmp / "s.json"
        p.write_text("{", encoding="utf-8")
        with self.assertRaises(ScriptInputError):
            load_script(p)


if __name__ == "__main__":
    unittest.main()
