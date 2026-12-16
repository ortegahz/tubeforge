"""合规闸门：blocker / warning 的判定与保守默认。"""

from __future__ import annotations

import unittest

import support
from tubeforge.compliance import run_checks, skeleton_signature, similarity
from tubeforge.models import Asset


class CleanBaselineTest(unittest.TestCase):
    def setUp(self):
        self.cfg = support.shipped_config()

    def test_clean_context_has_no_blocker(self):
        findings = run_checks(support.clean_context(self.cfg), self.cfg)
        blockers = [f for f in findings if f.severity == "blocker"]
        self.assertEqual(blockers, [], msg=f"意外 blocker：{support.codes(blockers)}")

    def test_channel_unset_is_warning_not_blocker(self):
        findings = run_checks(support.clean_context(self.cfg), self.cfg)
        self.assertIn("channel_profile_unset", support.codes(findings))


class BlockerTest(unittest.TestCase):
    def setUp(self):
        self.cfg = support.shipped_config()

    def test_draft_script_blocks(self):
        ctx = support.clean_context(self.cfg, script=support.draft_script(support.make_topic()))
        self.assertIn("script_is_draft", support.codes(run_checks(ctx, self.cfg)))

    def test_missing_originality_statement_blocks(self):
        flags = dict(support.CLEAN_FLAGS, originality_statement="")
        ctx = support.clean_context(self.cfg, flags=flags)
        self.assertIn("missing_originality_statement", support.codes(run_checks(ctx, self.cfg)))

    def test_unconfirmed_youtube_flags_block(self):
        for key in ("made_for_kids", "paid_placement"):
            flags = dict(support.CLEAN_FLAGS)
            flags[key] = None
            ctx = support.clean_context(self.cfg, flags=flags)
            codes = support.codes(run_checks(ctx, self.cfg))
            self.assertIn(f"{key}_unconfirmed", codes)

    def test_unconfirmed_disclosure_blocks(self):
        flags = dict(support.CLEAN_FLAGS, ai_disclosure_confirmed=False)
        ctx = support.clean_context(self.cfg, flags=flags)
        self.assertIn("ai_disclosure_unconfirmed", support.codes(run_checks(ctx, self.cfg)))

    def test_asset_without_license_blocks(self):
        ctx = support.clean_context(self.cfg, assets=[Asset(kind="music", name="来路不明")])
        self.assertIn("asset_license_missing", support.codes(run_checks(ctx, self.cfg)))

    def test_real_person_without_consent_blocks(self):
        assets = [Asset(kind="footage", name="路人甲", license="自有", source="自己拍的",
                        real_person=True, consent_evidence="")]
        ctx = support.clean_context(self.cfg, assets=assets)
        self.assertIn("likeness_consent_missing", support.codes(run_checks(ctx, self.cfg)))

    def test_ai_persona_plus_sensitive_blocks(self):
        flags = dict(support.CLEAN_FLAGS, ai_persona=True, sensitive_topic=True)
        ctx = support.clean_context(self.cfg, flags=flags)
        self.assertIn("ai_persona_sensitive_topic", support.codes(run_checks(ctx, self.cfg)))

    def test_overlong_title_blocks(self):
        ctx = support.clean_context(self.cfg, topic=support.make_topic(title="长" * 200))
        self.assertIn("title_too_long", support.codes(run_checks(ctx, self.cfg)))

    def test_blockers_sorted_first(self):
        ctx = support.clean_context(self.cfg, flags={})
        findings = run_checks(ctx, self.cfg)
        severities = [f.severity for f in findings]
        self.assertEqual(severities, sorted(severities, key=lambda s: 0 if s == "blocker" else 1))


class WarningTest(unittest.TestCase):
    def setUp(self):
        self.cfg = support.shipped_config()

    def test_sensitive_keyword_warns(self):
        topic = support.make_topic(title="AI 帮你做理财规划")
        ctx = support.clean_context(self.cfg, topic=topic)
        self.assertIn("sensitive_keywords", support.codes(run_checks(ctx, self.cfg)))

    def test_unassessed_sensitive_topic_warns(self):
        flags = dict(support.CLEAN_FLAGS, sensitive_topic=None)
        ctx = support.clean_context(self.cfg, flags=flags)
        self.assertIn("sensitive_topic_unassessed", support.codes(run_checks(ctx, self.cfg)))

    def test_template_similarity_warns(self):
        script = support.clean_script(support.make_topic())
        registry = [{"title": "旧视频", "signature": skeleton_signature(script)}]
        ctx = support.clean_context(self.cfg, script=script, registry=registry)
        findings = run_checks(ctx, self.cfg)
        self.assertIn("template_similarity", support.codes(findings))
        self.assertEqual(similarity("abc", "abc"), 1.0)

    def test_disclosure_ask_mode_blocks_when_unassessed(self):
        cfg = support.shipped_config()
        object.__setattr__(cfg.youtube, "disclosure_default_when_unknown", "ask")
        ctx = support.clean_context(cfg, signals={})
        self.assertIn("disclosure_unassessed", support.codes(run_checks(ctx, cfg)))


if __name__ == "__main__":
    unittest.main()
