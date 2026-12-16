"""测试公用：把工程根与 tests 目录加进 sys.path，并提供 fixture 构造。

零第三方依赖：全部用 unittest + 标准库。
"""

from __future__ import annotations

import sys
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
ROOT = TESTS_DIR.parent
for _p in (str(ROOT), str(TESTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from tubeforge.budget import estimate_cost  # noqa: E402
from tubeforge.config import Config, load_config  # noqa: E402
from tubeforge.metadata import build_metadata  # noqa: E402
from tubeforge.models import Asset, CheckContext, Topic  # noqa: E402
from tubeforge.providers import build_generation_plan  # noqa: E402
from tubeforge.script import build_storyboard, draft_script  # noqa: E402


def shipped_config() -> Config:
    return load_config(ROOT / "configs")


def make_topic(**kwargs) -> Topic:
    data = {
        "title": "示例选题",
        "angle": "示例角度",
        "key_points": ["要点一", "要点二"],
        "format": "long",
        "target_seconds": 120,
    }
    data.update(kwargs)
    return Topic(**data)


def make_context(cfg: Config, *, media_mode: str = "manual", flags: dict | None = None,
                 assets: list[Asset] | None = None, signals: dict | None = None,
                 registry: list[dict] | None = None, topic: Topic | None = None) -> CheckContext:
    topic = topic or make_topic()
    script = draft_script(topic)
    storyboard = build_storyboard(script, cfg.script, topic.target_seconds)
    metadata = build_metadata(topic, storyboard, cfg, signals or {})
    plans = build_generation_plan(storyboard, cfg, ROOT / "outputs" / "test-run", media_mode)
    return CheckContext(
        script=script,
        storyboard=storyboard,
        metadata=metadata,
        assets=assets if assets is not None else [],
        flags=flags if flags is not None else {},
        budget=estimate_cost(plans, cfg.budget),
        registry=registry or [],
    )


def codes(findings) -> list[str]:
    return [f.code for f in findings]


# --------------------------------------------------------------------------- 「干净」上下文
# 干净 = 无 blocker 的最小可用组合：非草稿脚本 + 素材有授权 + 人工已确认各项 + 零付费调用。

from tubeforge.metadata import DISCLOSURE_SIGNALS  # noqa: E402
from tubeforge.models import Script, Section  # noqa: E402

CLEAN_FLAGS = {
    "made_for_kids": False,
    "paid_placement": False,
    "ai_disclosure_confirmed": True,
    "originality_statement": "示例：原创视角说明（测试用）",
    "ai_persona": False,
    "sensitive_topic": False,
}
CLEAN_ASSETS = [Asset(kind="music", name="示例音乐", license="自有", source="示例来源")]


def clean_script(topic) -> Script:
    sections = [
        Section(id="s01", heading="开场钩子", text="这是示例开场，用一句话说清问题。"),
        Section(id="s02", heading="要点一", text="这是示例要点一的正文，讲清楚一件事。"),
        Section(id="s03", heading="要点二", text="这是示例要点二的正文，讲清楚另一件事。"),
        Section(id="s04", heading="结尾", text="这是示例结尾，给出行动号召。"),
    ]
    return Script(title=topic.title, sections=sections, source="file")


def clean_context(cfg: Config, **overrides) -> CheckContext:
    topic = overrides.pop("topic", None) or make_topic()
    script = overrides.pop("script", None) or clean_script(topic)
    storyboard = build_storyboard(script, cfg.script, topic.target_seconds)
    signals = overrides.pop("signals", None)
    if signals is None:  # 注意：空 dict = 全部未评估，不能用 or 吞掉
        signals = dict.fromkeys(DISCLOSURE_SIGNALS, False)
    category_id = overrides.pop("category_id", "28")
    metadata = build_metadata(topic, storyboard, cfg, signals, category_id=category_id)
    media_mode = overrides.pop("media_mode", "manual")
    plans = build_generation_plan(storyboard, cfg, ROOT / "outputs" / "test-run", media_mode)
    assets = overrides.pop("assets", None)
    flags = overrides.pop("flags", None)
    registry = overrides.pop("registry", None)
    assert not overrides, f"未知的构造参数：{sorted(overrides)}"
    return CheckContext(
        script=script,
        storyboard=storyboard,
        metadata=metadata,
        assets=list(CLEAN_ASSETS) if assets is None else assets,
        flags=dict(CLEAN_FLAGS) if flags is None else flags,
        budget=estimate_cost(plans, cfg.budget),
        registry=registry or [],
    )
