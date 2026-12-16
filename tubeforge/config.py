"""配置加载：configs/*.toml（tomllib，纯标准库）。

缺文件 / 缺必填字段 / 取值不合法 ⇒ ConfigError（CLI 退出码 2）。
配置里**不写任何单价与平台数字的事实来源**：事实来源在 manu/memory/platform_rules.md。
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

VALID_PRIVACY = ("private", "unlisted", "public")
VALID_DISCLOSURE_DEFAULT = ("disclose", "ask")


class ConfigError(RuntimeError):
    """配置不可用（缺文件 / 缺字段 / 取值非法）。"""


def _load(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise ConfigError(f"缺配置文件：{path}")
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:  # pragma: no cover - 语法错直接抛给用户
        raise ConfigError(f"配置文件语法错：{path}（{exc}）") from exc


def _req(data: dict[str, Any], key: str, where: str) -> Any:
    if key not in data:
        raise ConfigError(f"配置缺字段：{where}.{key}")
    return data[key]


def _section(data: dict[str, Any], name: str, file: str) -> dict[str, Any]:
    sec = data.get(name)
    if not isinstance(sec, dict):
        raise ConfigError(f"配置缺段：{file} 的 [{name}]")
    return sec


@dataclass(frozen=True)
class ScriptConfig:
    chars_per_second: float
    min_scene_seconds: float
    max_shot_chars: int
    target_tolerance: float


@dataclass(frozen=True)
class ScoringConfig:
    weights: dict[str, float]
    max_policy_risk: float
    min_originality: float


@dataclass(frozen=True)
class ComplianceConfig:
    sensitive_keywords: tuple[str, ...]
    template_similarity_threshold: float


@dataclass(frozen=True)
class MetadataConfig:
    max_title_chars: int
    max_description_bytes: int
    min_chapters: int
    min_chapter_seconds: float
    max_tags_total_chars: int
    tags: tuple[str, ...]


@dataclass(frozen=True)
class BudgetConfig:
    currency: str
    per_video_cap: float
    max_paid_calls_per_run: int
    prices: dict[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class ChannelConfig:
    name: str
    niche: str
    audience: str
    language: str
    monetization_paths: tuple[str, ...]
    confirmed: bool


@dataclass(frozen=True)
class YouTubeConfig:
    default_privacy: str
    category_id: str
    disclosure_default_when_unknown: str


@dataclass(frozen=True)
class Config:
    channel: ChannelConfig
    script: ScriptConfig
    scoring: ScoringConfig
    compliance: ComplianceConfig
    metadata: MetadataConfig
    budget: BudgetConfig
    youtube: YouTubeConfig
    source_dir: str


def load_config(config_dir: str | Path = "configs") -> Config:
    root = Path(config_dir)
    channel_raw = _load(root / "channel.toml")
    pipe_raw = _load(root / "pipeline.toml")
    yt_raw = _load(root / "youtube.toml")

    ch = channel_raw
    channel = ChannelConfig(
        name=str(_req(ch, "name", "channel.toml")),
        niche=str(_req(ch, "niche", "channel.toml")),
        audience=str(_req(ch, "audience", "channel.toml")),
        language=str(_req(ch, "language", "channel.toml")),
        monetization_paths=tuple(ch.get("monetization_paths", [])),
        confirmed=bool(ch.get("confirmed", False)),
    )

    sc = _section(pipe_raw, "script", "pipeline.toml")
    script = ScriptConfig(
        chars_per_second=float(_req(sc, "chars_per_second", "pipeline.toml [script]")),
        min_scene_seconds=float(_req(sc, "min_scene_seconds", "pipeline.toml [script]")),
        max_shot_chars=int(_req(sc, "max_shot_chars", "pipeline.toml [script]")),
        target_tolerance=float(_req(sc, "target_tolerance", "pipeline.toml [script]")),
    )
    if script.chars_per_second <= 0:
        raise ConfigError("script.chars_per_second 必须 > 0")
    if script.max_shot_chars < 10:
        raise ConfigError("script.max_shot_chars 太小（<10）")

    sg = _section(pipe_raw, "scoring", "pipeline.toml")
    weights = {str(k): float(v) for k, v in _req(sg, "weights", "pipeline.toml [scoring]").items()}
    if not weights or any(v < 0 for v in weights.values()) or sum(weights.values()) <= 0:
        raise ConfigError("scoring.weights 必须非空、非负且总和 > 0")
    scoring = ScoringConfig(
        weights=weights,
        max_policy_risk=float(_req(sg, "max_policy_risk", "pipeline.toml [scoring]")),
        min_originality=float(_req(sg, "min_originality", "pipeline.toml [scoring]")),
    )

    cp = _section(pipe_raw, "compliance", "pipeline.toml")
    compliance = ComplianceConfig(
        sensitive_keywords=tuple(str(k) for k in cp.get("sensitive_keywords", [])),
        template_similarity_threshold=float(
            _req(cp, "template_similarity_threshold", "pipeline.toml [compliance]")
        ),
    )

    md = _section(pipe_raw, "metadata", "pipeline.toml")
    metadata = MetadataConfig(
        max_title_chars=int(_req(md, "max_title_chars", "pipeline.toml [metadata]")),
        max_description_bytes=int(_req(md, "max_description_bytes", "pipeline.toml [metadata]")),
        min_chapters=int(_req(md, "min_chapters", "pipeline.toml [metadata]")),
        min_chapter_seconds=float(_req(md, "min_chapter_seconds", "pipeline.toml [metadata]")),
        max_tags_total_chars=int(_req(md, "max_tags_total_chars", "pipeline.toml [metadata]")),
        tags=tuple(str(t) for t in md.get("tags", [])),
    )

    bg = _section(pipe_raw, "budget", "pipeline.toml")
    prices_raw = bg.get("prices", {})
    budget = BudgetConfig(
        currency=str(bg.get("currency", "")),
        per_video_cap=float(_req(bg, "per_video_cap", "pipeline.toml [budget]")),
        max_paid_calls_per_run=int(_req(bg, "max_paid_calls_per_run", "pipeline.toml [budget]")),
        prices={str(k): float(v) for k, v in prices_raw.items()},
    )

    disc = _section(yt_raw, "disclosure", "youtube.toml")
    privacy = str(_req(yt_raw, "default_privacy", "youtube.toml"))
    if privacy not in VALID_PRIVACY:
        raise ConfigError(f"youtube.default_privacy 必须属于 {VALID_PRIVACY}，当前 {privacy!r}")
    disclosure_default = str(_req(disc, "default_when_unknown", "youtube.toml [disclosure]"))
    if disclosure_default not in VALID_DISCLOSURE_DEFAULT:
        raise ConfigError(
            f"youtube.disclosure.default_when_unknown 必须属于 {VALID_DISCLOSURE_DEFAULT}"
        )
    youtube = YouTubeConfig(
        default_privacy=privacy,
        category_id=str(yt_raw.get("category_id", "")),
        disclosure_default_when_unknown=disclosure_default,
    )

    return Config(
        channel=channel,
        script=script,
        scoring=scoring,
        compliance=compliance,
        metadata=metadata,
        budget=budget,
        youtube=youtube,
        source_dir=str(root),
    )
