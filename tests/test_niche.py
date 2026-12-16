"""选题打分：红线否决 → 帕累托前沿 → 前沿内加权排序。"""

from __future__ import annotations

import unittest

import support
from tubeforge.niche import ScoreInputError, dominates, score_topics, weighted_score


def entry(title, **scores):
    base = {
        "demand": 50,
        "monetization": 50,
        "originality": 70,
        "feasibility": 50,
        "competition": 50,
        "policy_risk": 10,
    }
    base.update(scores)
    return {"title": title, "scores": base}


class RedLineTest(unittest.TestCase):
    def setUp(self):
        self.cfg = support.shipped_config().scoring

    def test_policy_risk_veto(self):
        result = score_topics([entry("高风险", policy_risk=90)], self.cfg)
        self.assertEqual(result[0].status, "vetoed")
        self.assertTrue(any("政策风险" in r for r in result[0].reasons))

    def test_low_originality_veto(self):
        result = score_topics([entry("低原创", originality=10)], self.cfg)
        self.assertEqual(result[0].status, "vetoed")

    def test_missing_dimension_is_unscored_not_guessed(self):
        result = score_topics([{"title": "缺项", "scores": {"demand": 80}}], self.cfg)
        self.assertEqual(result[0].status, "unscored")
        self.assertIsNone(result[0].weighted_score)

    def test_out_of_range_is_unscored(self):
        result = score_topics([entry("越界", demand=120)], self.cfg)
        self.assertEqual(result[0].status, "unscored")


class ParetoTest(unittest.TestCase):
    def setUp(self):
        self.cfg = support.shipped_config().scoring

    def test_dominated_topic_not_on_frontier(self):
        good = entry("A", demand=80, monetization=80, feasibility=80, competition=20)
        bad = entry("B", demand=40, monetization=40, feasibility=40, competition=60)
        result = {r.title: r for r in score_topics([good, bad], self.cfg)}
        self.assertEqual(result["A"].status, "frontier")
        self.assertEqual(result["B"].status, "dominated")
        self.assertEqual(result["B"].dominated_by, ["A"])
        self.assertIsNone(result["B"].weighted_score)

    def test_incomparable_topics_both_on_frontier(self):
        a = entry("A", demand=90, monetization=40)
        b = entry("B", demand=40, monetization=90)
        result = {r.title: r for r in score_topics([a, b], self.cfg)}
        self.assertEqual(result["A"].status, "frontier")
        self.assertEqual(result["B"].status, "frontier")

    def test_lower_competition_is_better(self):
        self.assertTrue(dominates(
            {"demand": 50, "monetization": 50, "originality": 70, "feasibility": 50,
             "competition": 20, "policy_risk": 10},
            {"demand": 50, "monetization": 50, "originality": 70, "feasibility": 50,
             "competition": 80, "policy_risk": 10},
        ))

    def test_weighted_score_only_for_frontier(self):
        good = entry("A", demand=80)
        bad = entry("B", demand=80, policy_risk=95)
        result = {r.title: r for r in score_topics([good, bad], self.cfg)}
        self.assertIsNotNone(result["A"].weighted_score)
        self.assertIsNone(result["B"].weighted_score)

    def test_frontier_sorted_by_weighted_score(self):
        a = entry("A", demand=90, monetization=90, originality=90, feasibility=90)
        b = entry("B", demand=60, monetization=60, originality=60, feasibility=60, competition=10)
        result = score_topics([b, a], self.cfg)
        self.assertEqual([r.title for r in result], ["A", "B"])

    def test_missing_weight_dimension_raises(self):
        broken = support.shipped_config().scoring
        object.__setattr__(broken, "weights", {"demand": 1.0})
        with self.assertRaises(ScoreInputError):
            weighted_score(
                {"demand": 50, "monetization": 50, "originality": 50, "feasibility": 50},
                broken,
            )


if __name__ == "__main__":
    unittest.main()
