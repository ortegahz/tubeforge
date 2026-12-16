"""端到端 dry-run：产物齐全、零媒体、零联网、重复 run 拒绝覆盖、publish-check 可重跑。"""

from __future__ import annotations

import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

import support
from tubeforge.models import Asset
from tubeforge.pipeline import (
    PlanRequest,
    RunDirExists,
    load_registry,
    make_run_id,
    recheck_package,
    register_from_package,
    run_plan,
)
from tubeforge.providers import (
    NoBackendImplemented,
    PaidCallNotAuthorized,
    execute,
    paid_gate_open,
)

MEDIA_SUFFIXES = {".mp4", ".mp3", ".wav", ".jpg", ".jpeg", ".png", ".m4a", ".srt"}


class PipelineTest(unittest.TestCase):
    def setUp(self):
        self.cfg = support.shipped_config()
        self.tmp = Path(tempfile.mkdtemp())
        self.out = self.tmp / "outputs"

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _draft_request(self, **kw):
        data = dict(
            topic=support.make_topic(),
            media_mode="ai",
            out_dir=str(self.out),
            run_id="t-draft",
        )
        data.update(kw)
        return PlanRequest(**data)

    def _clean_request(self, **kw):
        data = dict(
            topic=support.make_topic(target_seconds=120),
            script_path=str(support.ROOT / "examples" / "sample_script.md"),
            media_mode="manual",
            signals=dict.fromkeys(
                ("realistic_person", "altered_real_event", "realistic_scene", "ai_music_focus"),
                False,
            ),
            assets=[Asset(kind="music", name="示例音乐", license="自有", source="示例来源")],
            flags=dict(support.CLEAN_FLAGS),
            category_id="28",
            out_dir=str(self.out),
            run_id="t-clean",
        )
        data.update(kw)
        return PlanRequest(**data)

    def test_draft_run_writes_artifacts_and_no_media(self):
        result = run_plan(self._draft_request(), self.cfg)
        self.assertEqual(result.publish.status, "blocked")
        names = {p.name for p in result.artifacts}
        for expected in (
            "package.json",
            "storyboard.md",
            "metadata.md",
            "thumbnail_brief.md",
            "publish_checklist.md",
            "generation_plan.json",
        ):
            self.assertIn(expected, names)
        produced = [p for p in result.run_dir.rglob("*") if p.is_file()]
        self.assertEqual([p for p in produced if p.suffix.lower() in MEDIA_SUFFIXES], [])

    def test_generation_plan_is_never_executed(self):
        result = run_plan(self._draft_request(), self.cfg)
        self.assertTrue(result.generation_plan)
        self.assertTrue(all(p.executed is False for p in result.generation_plan))
        plan_json = json.loads((result.run_dir / "generation_plan.json").read_text("utf-8"))
        self.assertTrue(all(item["executed"] is False for item in plan_json))

    def test_package_json_declares_dry_run(self):
        result = run_plan(self._draft_request(), self.cfg)
        data = json.loads((result.run_dir / "package.json").read_text("utf-8"))
        self.assertTrue(any("dry-run" in n for n in data["notes"]))
        self.assertEqual(data["run_id"], "t-draft")

    def test_clean_run_is_ready_for_review(self):
        result = run_plan(self._clean_request(), self.cfg)
        self.assertEqual(result.publish.status, "ready_for_review")
        self.assertEqual([f for f in result.findings if f.severity == "blocker"], [])
        self.assertEqual(result.budget.paid_calls, 0)

    def test_rerun_same_run_id_refuses(self):
        run_plan(self._draft_request(), self.cfg)
        with self.assertRaises(RunDirExists):
            run_plan(self._draft_request(), self.cfg)

    def test_recheck_reproduces_status(self):
        result = run_plan(self._draft_request(), self.cfg)
        findings, plan = recheck_package(result.run_dir / "package.json", self.cfg)
        self.assertEqual(plan.status, "blocked")
        self.assertEqual(support.codes(findings), support.codes(result.findings))

    def test_register_then_similarity_warning(self):
        result = run_plan(self._clean_request(), self.cfg)
        register_from_package(result.run_dir / "package.json", self.out, "vid-001")
        registry = load_registry(self.out)
        self.assertEqual(len(registry), 1)
        again = run_plan(self._clean_request(run_id="t-clean-2"), self.cfg)
        self.assertIn("template_similarity", support.codes(again.findings))

    def test_score_entries_land_in_package(self):
        entries = [
            {"title": "甲", "scores": {"demand": 80, "monetization": 70, "originality": 80,
                                        "feasibility": 70, "competition": 30, "policy_risk": 10}},
            {"title": "乙", "scores": {"demand": 20, "monetization": 20, "originality": 80,
                                        "feasibility": 70, "competition": 90, "policy_risk": 10}},
        ]
        result = run_plan(self._draft_request(score_entries=entries), self.cfg)
        self.assertEqual(len(result.scores), 2)
        self.assertTrue((result.run_dir / "topic_score.json").is_file())


class GuardTest(unittest.TestCase):
    def test_paid_gate_default_closed(self):
        os.environ.pop("TUBEFORGE_ENABLE_PAID_CALLS", None)
        self.assertFalse(paid_gate_open(False))
        self.assertFalse(paid_gate_open(True))

    def test_paid_call_without_authorization_raises(self):
        from tubeforge.models import ProviderPlan

        p = ProviderPlan(step="voiceover", provider="mmx-speech", command="x",
                         paid=True, requires_authorization=True)
        os.environ.pop("TUBEFORGE_ENABLE_PAID_CALLS", None)
        with self.assertRaises(PaidCallNotAuthorized):
            execute(p, approve_paid=True)

    def test_even_with_gate_open_no_backend(self):
        from tubeforge.models import ProviderPlan

        p = ProviderPlan(step="voiceover", provider="mmx-speech", command="x",
                         paid=True, requires_authorization=True)
        os.environ["TUBEFORGE_ENABLE_PAID_CALLS"] = "1"
        try:
            with self.assertRaises(NoBackendImplemented):
                execute(p, approve_paid=True)
        finally:
            os.environ.pop("TUBEFORGE_ENABLE_PAID_CALLS", None)


class RunIdTest(unittest.TestCase):
    def test_slug_falls_back_for_non_ascii(self):
        self.assertTrue(make_run_id("全中文标题").endswith("-run"))
        self.assertIn("ai-video", make_run_id("AI Video Tips"))


if __name__ == "__main__":
    unittest.main()
