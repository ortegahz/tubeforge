"""端到端 dry-run：选题 → 脚本 → 分镜 → 元数据 → 生成计划 → 成本 → 合规 → 发布闸门 → 落盘。

全程**不联网、不调付费 API、不生成媒体、不上传**；产物落 outputs/<run_id>/（已 gitignore）。
run 目录已存在 ⇒ 拒绝执行（非破坏，CLI 退出码 3）。
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from . import __version__
from .budget import estimate_cost
from .compliance import run_checks, skeleton_signature
from .config import Config
from .metadata import build_metadata, render_metadata_md
from .models import (
    Asset,
    CheckContext,
    CostEstimate,
    Finding,
    Metadata,
    ProviderPlan,
    Script,
    Storyboard,
    Topic,
    to_dict,
)
from .niche import TopicScore, score_topics
from .providers import build_generation_plan, build_prompts
from .publish import PublishPlan, build_publish_plan, render_publish_checklist_md
from .script import build_storyboard, draft_script, load_script, render_storyboard_md

DRY_RUN_NOTE = "dry-run：未联网、未调用付费 API、未生成媒体、未上传。"
FENCE = chr(96) * 3
_SLUG = re.compile(r"[^a-z0-9]+")


class RunDirExists(RuntimeError):
    """run 目录已存在（拒绝覆盖）。"""


@dataclass
class PlanRequest:
    topic: Topic
    script_path: str | None = None
    score_entries: list[dict[str, Any]] | None = None
    media_mode: str = "ai"
    with_video: bool = False
    signals: dict[str, bool | None] = field(default_factory=dict)
    tags: list[str] = field(default_factory=list)
    assets: list[Asset] = field(default_factory=list)
    flags: dict[str, Any] = field(default_factory=dict)
    category_id: str | None = None
    out_dir: str = "outputs"
    run_id: str | None = None


@dataclass
class PlanResult:
    run_id: str
    run_dir: Path
    topic: Topic
    script: Script
    storyboard: Storyboard
    metadata: Metadata
    generation_plan: list[ProviderPlan]
    budget: CostEstimate
    context: CheckContext
    findings: list[Finding]
    publish: PublishPlan
    scores: list[TopicScore]
    artifacts: list[Path]


def make_run_id(title: str, now: datetime | None = None) -> str:
    stamp = (now or datetime.now()).strftime("%Y%m%d-%H%M%S")
    slug = _SLUG.sub("-", title.lower()).strip("-")[:24].strip("-")
    return f"{stamp}-{slug or 'run'}"


def registry_path(out_dir: str | Path) -> Path:
    return Path(out_dir) / "registry" / "videos.jsonl"


def load_registry(out_dir: str | Path) -> list[dict[str, Any]]:
    p = registry_path(out_dir)
    if not p.is_file():
        return []
    return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]


def register_video(
    out_dir: str | Path, video_id: str, title: str, signature: str, note: str = ""
) -> Path:
    p = registry_path(out_dir)
    p.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "video_id": video_id,
        "title": title,
        "signature": signature,
        "registered_at": datetime.now().isoformat(timespec="seconds"),
        "note": note,
    }
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return p


def render_thumbnail_brief(topic: Topic, metadata: Metadata) -> str:
    lines = [
        "# 封面 brief（**不是成品图**）",
        "",
        f"- 标题：{metadata.title}",
        f"- 选题角度：{topic.angle or '未确定'}",
        f"- 受众：{topic.audience or '未确定'}",
        "",
        "## 必须由人补的",
        "",
        "- 主体与构图（放什么、怎么摆）",
        "- 视觉风格（频道风格未确定）",
        "- 封面文案（不得含未核实数字 / 夸大承诺）",
        "",
        "## 禁止项",
        "",
        "- 真实人物肖像（无同意证据一律不用）",
        "- 品牌标识 / 第三方素材",
        "- 与正文不符的「标题党」画面",
        "",
        "## 合规提醒",
        "",
        "- 封面由 AI 生成时，按 YouTube 披露规则可能需要标 AI use（见 manu/memory/platform_rules.md）",
        "- 缩略图体积上限：2026-09-14 起 50MB（此前 2MB）—— 上传前用 ffprobe / 实际文件大小核对",
        "",
    ]
    return "\n".join(lines)


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def run_plan(req: PlanRequest, cfg: Config) -> PlanResult:
    """跑完整条 dry-run 流水线并落盘。"""
    out_root = Path(req.out_dir)
    run_id = req.run_id or make_run_id(req.topic.title)
    run_dir = out_root / run_id
    if run_dir.exists():
        raise RunDirExists(f"run 目录已存在，拒绝覆盖：{run_dir}")

    script = load_script(req.script_path) if req.script_path else draft_script(req.topic)
    if not script.title:
        script.title = req.topic.title
    storyboard = build_storyboard(script, cfg.script, req.topic.target_seconds)
    metadata = build_metadata(
        req.topic, storyboard, cfg, req.signals, req.tags, req.category_id
    )
    prompts = build_prompts(req.topic, script, storyboard, metadata)
    plans = build_generation_plan(storyboard, cfg, run_dir, req.media_mode, req.with_video)
    budget = estimate_cost(plans, cfg.budget)
    registry = load_registry(out_root)
    context = CheckContext(
        script=script,
        storyboard=storyboard,
        metadata=metadata,
        assets=list(req.assets),
        flags=dict(req.flags),
        budget=budget,
        registry=registry,
    )
    findings = run_checks(context, cfg)
    publish = build_publish_plan(context, findings, cfg)
    scores = score_topics(req.score_entries, cfg.scoring) if req.score_entries else []

    artifacts: list[Path] = []
    try:
        run_dir.mkdir(parents=True, exist_ok=False)
    except FileExistsError as exc:  # pragma: no cover - 上面已拦，防御性
        raise RunDirExists(f"run 目录已存在，拒绝覆盖：{run_dir}") from exc

    for name, text in sorted(prompts.items()):
        artifacts.append(_write(run_dir / "prompts" / name, text))
    artifacts.append(_write(run_dir / "storyboard.md", render_storyboard_md(storyboard)))
    artifacts.append(_write(run_dir / "metadata.md", render_metadata_md(metadata)))
    artifacts.append(_write(run_dir / "thumbnail_brief.md", render_thumbnail_brief(req.topic, metadata)))
    artifacts.append(
        _write(run_dir / "publish_checklist.md", render_publish_checklist_md(publish, run_id))
    )
    artifacts.append(
        _write(
            run_dir / "generation_plan.json",
            json.dumps([to_dict(p) for p in plans], ensure_ascii=False, indent=2) + "\n",
        )
    )
    if scores:
        artifacts.append(
            _write(
                run_dir / "topic_score.json",
                json.dumps([to_dict(s) for s in scores], ensure_ascii=False, indent=2) + "\n",
            )
        )

    package = {
        "tubeforge_version": __version__,
        "run_id": run_id,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "config_dir": cfg.source_dir,
        "notes": [DRY_RUN_NOTE],
        "topic": to_dict(req.topic),
        "script": to_dict(script),
        "storyboard": to_dict(storyboard),
        "metadata": to_dict(metadata),
        "generation_plan": [to_dict(p) for p in plans],
        "budget": to_dict(budget),
        "findings": [to_dict(f) for f in findings],
        "publish": to_dict(publish),
        "scores": [to_dict(s) for s in scores],
        "context": to_dict(context),
        "artifacts": [str(p.relative_to(run_dir)) for p in artifacts],
    }
    artifacts.append(
        _write(
            run_dir / "package.json",
            json.dumps(package, ensure_ascii=False, indent=2) + "\n",
        )
    )

    return PlanResult(
        run_id=run_id,
        run_dir=run_dir,
        topic=req.topic,
        script=script,
        storyboard=storyboard,
        metadata=metadata,
        generation_plan=plans,
        budget=budget,
        context=context,
        findings=findings,
        publish=publish,
        scores=scores,
        artifacts=artifacts,
    )


def load_package(path: str | Path) -> dict[str, Any]:
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(f"package.json 不存在：{p}")
    return json.loads(p.read_text(encoding="utf-8"))


def recheck_package(path: str | Path, cfg: Config) -> tuple[list[Finding], PublishPlan]:
    """用**当前配置**重跑合规闸门（配置改了就能重新判）。"""
    data = load_package(path)
    context = CheckContext.from_dict(data.get("context", {}))
    findings = run_checks(context, cfg)
    return findings, build_publish_plan(context, findings, cfg)


def register_from_package(path: str | Path, out_dir: str | Path, video_id: str, note: str = "") -> Path:
    """把一条已发布视频登记进 outputs/registry/videos.jsonl（供相似度检查用）。"""
    data = load_package(path)
    script = Script.from_dict(data.get("context", {}).get("script", {}))
    return register_video(
        out_dir,
        video_id=video_id,
        title=str(data.get("metadata", {}).get("title", "")),
        signature=skeleton_signature(script),
        note=note,
    )
