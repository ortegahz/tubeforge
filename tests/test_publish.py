"""发布闸门：只出待审清单 + 请求体预览；真实上传恒抛异常。"""

from __future__ import annotations

import unittest

import support
from tubeforge.compliance import run_checks
from tubeforge.publish import (
    PublishNotAuthorized,
    build_publish_plan,
    execute_upload,
    render_publish_checklist_md,
)


class PublishPlanTest(unittest.TestCase):
    def setUp(self):
        self.cfg = support.shipped_config()

    def _plan(self, ctx=None):
        ctx = ctx or support.clean_context(self.cfg)
        findings = run_checks(ctx, self.cfg)
        return build_publish_plan(ctx, findings, self.cfg), findings

    def test_clean_context_is_ready_for_review_not_published(self):
        plan, _ = self._plan()
        self.assertEqual(plan.status, "ready_for_review")
        self.assertNotIn("published", plan.status)

    def test_blocker_makes_status_blocked(self):
        ctx = support.clean_context(self.cfg, flags={})
        plan, _ = self._plan(ctx)
        self.assertEqual(plan.status, "blocked")
        self.assertTrue(plan.blockers)

    def test_request_preview_always_explicit(self):
        plan, _ = self._plan()
        status = plan.request_preview["status"]
        self.assertEqual(status["privacyStatus"], "private")
        self.assertIs(status["selfDeclaredMadeForKids"], False)
        self.assertIn("containsSyntheticMedia", status)
        self.assertIn(
            "hasPaidProductPlacement", plan.request_preview["paidProductPlacementDetails"]
        )

    def test_disclosure_flag_follows_decision(self):
        ctx = support.clean_context(
            self.cfg, signals={"realistic_scene": True}
        )
        plan, _ = self._plan(ctx)
        self.assertTrue(plan.request_preview["status"]["containsSyntheticMedia"])

    def test_checklist_and_notes_present(self):
        plan, _ = self._plan()
        self.assertGreaterEqual(len(plan.checklist), 8)
        self.assertTrue(any("真实上传未实现" in n for n in plan.notes))
        md = render_publish_checklist_md(plan, "run-x")
        self.assertIn("run-x", md)
        self.assertIn("- [ ]", md)

    def test_execute_upload_always_raises(self):
        plan, _ = self._plan()
        with self.assertRaises(PublishNotAuthorized):
            execute_upload(plan)
        with self.assertRaises(PublishNotAuthorized):
            execute_upload(plan, authorize=True)


if __name__ == "__main__":
    unittest.main()
