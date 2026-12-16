"""选题打分：红线否决 → 帕累托前沿 → 前沿内加权排序。

维度方向：demand / monetization / originality / feasibility 越高越好；
competition（竞争强度）/ policy_risk（政策风险）越低越好。

加权分**只用于帕累托前沿内部的排序**，不作为跨轨判决（沿用 yolo「绝不加权求和」）：
推荐集 = 整个前沿，而不是「加权第一名」。竞争度 / 政策风险只进帕累托比较与红线，
**不进**排序加权分。缺任何维度 = unscored（不猜、不补默认值）。
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .config import ScoringConfig

RANKING_DIMS = ("demand", "monetization", "originality", "feasibility")
CONTEXT_DIMS = ("competition", "policy_risk")
ALL_DIMS = RANKING_DIMS + CONTEXT_DIMS
# 竞争强度 / 政策风险：越低越好（帕累托比较时反向）
LOWER_IS_BETTER = ("competition", "policy_risk")
STATUS_ORDER = {"frontier": 0, "dominated": 1, "vetoed": 2, "unscored": 3}


class ScoreInputError(ValueError):
    """打分输入文件不可用。"""


@dataclass
class TopicScore:
    title: str
    status: str  # frontier | dominated | vetoed | unscored
    reasons: list[str] = field(default_factory=list)
    weighted_score: float | None = None
    dominated_by: list[str] = field(default_factory=list)
    evidence: dict[str, str] = field(default_factory=dict)


def parse_scores(raw: dict[str, Any]) -> tuple[dict[str, float | None], list[str]]:
    """把原始分数字典规范化到 0–100；非法 / 缺失 ⇒ None（并记原因）。"""
    scores: dict[str, float | None] = {}
    problems: list[str] = []
    for dim in ALL_DIMS:
        value = raw.get(dim)
        if value is None:
            scores[dim] = None
            continue
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            scores[dim] = None
            problems.append(f"{dim} 取值非法（不是数字）：{value!r}")
            continue
        fval = float(value)
        if not 0.0 <= fval <= 100.0:
            scores[dim] = None
            problems.append(f"{dim} 越界（须 0–100）：{fval}")
            continue
        scores[dim] = fval
    return scores, problems


def red_lines(scores: dict[str, float | None], cfg: ScoringConfig) -> list[str]:
    """红线否决理由；空列表 = 通过。"""
    reasons: list[str] = []
    risk = scores.get("policy_risk")
    if risk is not None and risk > cfg.max_policy_risk:
        reasons.append(f"政策风险 {risk} > 上限 {cfg.max_policy_risk} ⇒ 红线否决")
    originality = scores.get("originality")
    if originality is not None and originality < cfg.min_originality:
        reasons.append(f"原创度 {originality} < 下限 {cfg.min_originality} ⇒ 红线否决")
    return reasons


def _better_or_equal(a: float, b: float, dim: str) -> bool:
    return a <= b if dim in LOWER_IS_BETTER else a >= b


def dominates(a: dict[str, float | None], b: dict[str, float | None]) -> bool:
    """a 是否帕累托支配 b（全部不差且至少一项更好）。"""
    better = False
    for dim in ALL_DIMS:
        av, bv = a.get(dim), b.get(dim)
        if av is None or bv is None:
            return False
        if not _better_or_equal(av, bv, dim):
            return False
        if (av < bv) if dim in LOWER_IS_BETTER else (av > bv):
            better = True
    return better


def weighted_score(scores: dict[str, float | None], cfg: ScoringConfig) -> float:
    """前沿内部排序分（0–100）。缺权重维度直接报错，不静默当 0。"""
    missing = [d for d in RANKING_DIMS if d not in cfg.weights]
    if missing:
        raise ScoreInputError(f"scoring.weights 缺排序维度：{', '.join(missing)}")
    total_w = sum(cfg.weights[d] for d in RANKING_DIMS)
    if total_w <= 0:
        raise ScoreInputError("scoring.weights 排序维度权重之和必须 > 0")
    acc = 0.0
    for dim in RANKING_DIMS:
        value = scores.get(dim)
        if value is None:  # 走到这里说明已被 unscored 拦掉，防御性断言
            raise ScoreInputError(f"{dim} 未评估，不能算加权分")
        acc += cfg.weights[dim] * value
    return round(acc / total_w, 2)


def score_topics(entries: list[dict[str, Any]], cfg: ScoringConfig) -> list[TopicScore]:
    """对一批候选选题打分。entries 每项：{title, scores{...}, evidence{...}}。"""
    parsed: list[tuple[TopicScore, dict[str, float | None]]] = []
    for entry in entries:
        title = str(entry.get("title") or "(未命名选题)")
        scores, problems = parse_scores(entry.get("scores", {}) or {})
        item = TopicScore(
            title=title,
            status="unscored",
            reasons=list(problems),
            evidence={str(k): str(v) for k, v in (entry.get("evidence") or {}).items()},
        )
        missing = [d for d in ALL_DIMS if scores.get(d) is None]
        if missing:
            item.reasons.append("缺维度（未评估，不猜）：" + ", ".join(missing))
        else:
            veto = red_lines(scores, cfg)
            if veto:
                item.status = "vetoed"
                item.reasons.extend(veto)
            else:
                item.status = "candidate"
        parsed.append((item, scores))

    candidates = [(item, sc) for item, sc in parsed if item.status == "candidate"]
    for item, sc in candidates:
        dominators = sorted(o.title for o, osc in candidates if o is not item and dominates(osc, sc))
        if dominators:
            item.status = "dominated"
            item.dominated_by = dominators
        else:
            item.status = "frontier"
            item.weighted_score = weighted_score(sc, cfg)

    return sorted(
        (item for item, _ in parsed),
        key=lambda t: (STATUS_ORDER[t.status], -(t.weighted_score or 0.0), t.title),
    )


def load_score_file(path: str | Path) -> list[dict[str, Any]]:
    """读打分输入：{"topics": [...]} 或直接 [...]。"""
    p = Path(path)
    if not p.is_file():
        raise ScoreInputError(f"打分输入不存在：{p}")
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ScoreInputError(f"打分输入不是合法 JSON：{p}（{exc}）") from exc
    entries = data.get("topics") if isinstance(data, dict) else data
    if not isinstance(entries, list) or not entries:
        raise ScoreInputError(f"打分输入里没有 topics 列表：{p}")
    return entries


def render_scores_md(scores: list[TopicScore]) -> str:
    lines = ["# 选题打分", ""]
    lines.append("口径：红线否决 → 帕累托前沿 → 前沿内加权排序；加权分只在前沿内部排序，不作跨轨判决。")
    lines.append("")
    lines.append("| 选题 | 状态 | 前沿内排序分 | 理由 / 支配者 |")
    lines.append("|:--|:--|:--|:--|")
    for s in scores:
        score = "-" if s.weighted_score is None else f"{s.weighted_score:.2f}"
        notes = list(s.reasons)
        if s.dominated_by:
            notes.append("被支配：" + "、".join(s.dominated_by))
        lines.append(f"| {s.title} | {s.status} | {score} | {'；'.join(notes) or '-'} |")
    lines.append("")
    frontier = [s.title for s in scores if s.status == "frontier"]
    lines.append(f"推荐集（帕累托前沿，共 {len(frontier)} 条）：{'、'.join(frontier) or '无'}")
    return "\n".join(lines) + "\n"
