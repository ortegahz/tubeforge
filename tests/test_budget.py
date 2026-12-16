"""成本护栏：单价缺失 ⇒ unknown；预算未设 / 超限 / 调用过多 ⇒ blocker。"""

from __future__ import annotations

import unittest

import support
from tubeforge.budget import check_budget, estimate_cost
from tubeforge.config import BudgetConfig
from tubeforge.models import ProviderPlan


def plan(step="voiceover", price_key="tts_per_1k_chars", units=1.0, paid=True):
    return ProviderPlan(
        step=step,
        provider="mmx-speech",
        command="x",
        paid=paid,
        requires_authorization=True,
        price_key=price_key,
        units=units,
    )


class EstimateTest(unittest.TestCase):
    def test_no_paid_calls_no_findings(self):
        cfg = BudgetConfig(currency="", per_video_cap=0.0, max_paid_calls_per_run=20)
        est = estimate_cost([plan(paid=False)], cfg)
        self.assertEqual(est.paid_calls, 0)
        self.assertEqual(check_budget(est, cfg), [])

    def test_missing_price_is_unknown_not_zero(self):
        cfg = BudgetConfig(currency="USD", per_video_cap=10.0, max_paid_calls_per_run=20)
        est = estimate_cost([plan(units=2.0)], cfg)
        self.assertEqual(est.known_total, 0.0)
        self.assertEqual(est.unknown_steps, ["voiceover"])
        self.assertIsNone(est.lines[0].subtotal)
        codes = [f.code for f in check_budget(est, cfg)]
        self.assertIn("price_unknown", codes)
        self.assertIn("budget_unverifiable", codes)
        self.assertNotIn("budget_cap_exceeded", codes)

    def test_known_price_within_cap(self):
        cfg = BudgetConfig(currency="USD", per_video_cap=10.0, max_paid_calls_per_run=20,
                           prices={"tts_per_1k_chars": 2.0})
        est = estimate_cost([plan(units=2.0)], cfg)
        self.assertAlmostEqual(est.known_total, 4.0)
        self.assertEqual(check_budget(est, cfg), [])

    def test_cap_exceeded_blocks(self):
        cfg = BudgetConfig(currency="USD", per_video_cap=1.0, max_paid_calls_per_run=20,
                           prices={"tts_per_1k_chars": 2.0})
        est = estimate_cost([plan(units=2.0)], cfg)
        self.assertIn("budget_cap_exceeded", [f.code for f in check_budget(est, cfg)])

    def test_cap_unset_blocks_when_paid(self):
        cfg = BudgetConfig(currency="USD", per_video_cap=0.0, max_paid_calls_per_run=20,
                           prices={"tts_per_1k_chars": 0.1})
        est = estimate_cost([plan()], cfg)
        self.assertIn("budget_cap_unset", [f.code for f in check_budget(est, cfg)])

    def test_too_many_calls_blocks(self):
        cfg = BudgetConfig(currency="USD", per_video_cap=100.0, max_paid_calls_per_run=1,
                           prices={"tts_per_1k_chars": 0.1})
        est = estimate_cost([plan(step="a"), plan(step="b")], cfg)
        self.assertIn("too_many_paid_calls", [f.code for f in check_budget(est, cfg)])

    def test_unknown_steps_deduped(self):
        cfg = BudgetConfig(currency="USD", per_video_cap=10.0, max_paid_calls_per_run=20)
        est = estimate_cost([plan(step="visuals"), plan(step="visuals")], cfg)
        self.assertEqual(est.unknown_steps, ["visuals"])


class ShippedBudgetTest(unittest.TestCase):
    def test_shipped_config_ships_no_prices(self):
        cfg = support.shipped_config().budget
        self.assertEqual(cfg.prices, {})
        self.assertEqual(cfg.per_video_cap, 0.0)
        self.assertEqual(cfg.currency, "")


if __name__ == "__main__":
    unittest.main()
