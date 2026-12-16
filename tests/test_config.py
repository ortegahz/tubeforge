"""配置加载：随仓库发行的 configs 必须能加载；缺文件 / 非法值必须报错。"""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

import support
from tubeforge.config import ConfigError, load_config


class ShippedConfigTest(unittest.TestCase):
    def test_shipped_configs_load(self):
        cfg = support.shipped_config()
        self.assertGreater(cfg.script.chars_per_second, 0)
        self.assertEqual(cfg.youtube.default_privacy, "private")
        self.assertEqual(cfg.youtube.disclosure_default_when_unknown, "disclose")
        self.assertEqual(cfg.budget.per_video_cap, 0.0)
        self.assertEqual(cfg.budget.prices, {})
        self.assertFalse(cfg.channel.confirmed)

    def test_channel_is_placeholder_not_invented(self):
        cfg = support.shipped_config()
        self.assertIn("未确定", cfg.channel.name)
        self.assertIn("未确定", cfg.channel.niche)
        self.assertEqual(cfg.channel.monetization_paths, ())


class BrokenConfigTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        for name in ("channel.toml", "pipeline.toml", "youtube.toml"):
            shutil.copy(support.ROOT / "configs" / name, self.tmp / name)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_missing_file_raises(self):
        (self.tmp / "pipeline.toml").unlink()
        with self.assertRaises(ConfigError):
            load_config(self.tmp)

    def test_invalid_privacy_raises(self):
        text = (self.tmp / "youtube.toml").read_text(encoding="utf-8")
        (self.tmp / "youtube.toml").write_text(
            text.replace('default_privacy = "private"', 'default_privacy = "公开"'),
            encoding="utf-8",
        )
        with self.assertRaises(ConfigError):
            load_config(self.tmp)

    def test_missing_field_raises(self):
        text = (self.tmp / "pipeline.toml").read_text(encoding="utf-8")
        (self.tmp / "pipeline.toml").write_text(
            text.replace("max_shot_chars = 60", ""), encoding="utf-8"
        )
        with self.assertRaises(ConfigError):
            load_config(self.tmp)


if __name__ == "__main__":
    unittest.main()
