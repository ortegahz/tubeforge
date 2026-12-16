"""发布闸门：只产出「待审清单 + dry-run 请求体预览」。

**真实上传未实现**：execute_upload 恒抛 PublishNotAuthorized。
status 只有两种：blocked / ready_for_review —— 没有任何「已发布」状态。
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from .config import Config
from .models import CheckContext, Finding

FENCE = chr(96) * 3


class PublishNotAuthorized(RuntimeError):
    """真实上传未获授权 / 未实现。"""


@dataclass
class PublishPlan:
    status: str  # blocked | ready_for_review
    blockers: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    checklist: list[str] = field(default_factory=list)
    request_preview: dict[str, Any] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)


def build_publish_plan(ctx: CheckContext, findings: list[Finding], cfg: Config) -> PublishPlan:
    blockers = [f"{f.code}: {f.message}" for f in findings if f.severity == "blocker"]
    warnings = [f"{f.code}: {f.message}" for f in findings if f.severity == "warning"]
    md = ctx.metadata
    flags = ctx.flags

    snippet: dict[str, Any] = {
        "title": md.title,
        "description": md.description,
        "tags": list(md.tags),
    }
    if md.category_id:
        snippet["categoryId"] = md.category_id

    request_preview: dict[str, Any] = {
        "part": "snippet,status",
        "snippet": snippet,
        "status": {
            # 总是显式写：2026-11-02 起未指定 privacyStatus 默认 public（见 manu/memory/platform_rules.md）
            "privacyStatus": cfg.youtube.default_privacy,
            "selfDeclaredMadeForKids": bool(flags.get("made_for_kids")),
            "containsSyntheticMedia": bool(md.disclosure.disclose),
        },
        "paidProductPlacementDetails": {
            # 2026-11-16 起不再默认 false，必须显式写
            "hasPaidProductPlacement": bool(flags.get("paid_placement"))
        },
    }

    notes = [
        "这是**请求体预览**，不是可执行请求；真实上传未实现（execute_upload 恒抛异常）。",
        "privacyStatus 总是显式写出（2026-11-02 起未指定默认 public）⇒ 预览里固定用配置值。",
        "status.containsSyntheticMedia 对应 Studio 的 AI use 标签；两者必须一致。",
        "paidProductPlacementDetails 的 part 名与挂载位置**未核实**（revision history 只给了字段名）。",
        "categoryId 须用 videoCategories.list 核实；上传须频道所有者 OAuth，API key 不能上传。",
        "上传成本 / 配额见 manu/memory/platform_rules.md（videos.insert 独立桶 100 次/天，2026-06-01 起）。",
    ]

    checklist = [
        "逐条确认 blocker 已清零（工具不会替你判断内容好不好）",
        "标题 / 描述 / 标签 / 章节是否在官方限额内（口径未核实，需人工到 Studio 实测）",
        "AI 披露：Studio → Attributes → AI use 是否与 containsSyntheticMedia 一致",
        "selfDeclaredMadeForKids 判定是否正确（判错会影响合规与功能）",
        "付费推广声明 hasPaidProductPlacement 是否正确",
        "版权：画面 / 音乐 / 字体 / 人物肖像的授权与来源是否齐全",
        "重复内容：与本频道历史视频是否有实质差异（模板化批量生产会被判 spam）",
        "封面：是否含未核实数字 / 真实人物肖像 / 夸大承诺",
        "先以 private 上传自查（不要直接 public）",
        "字幕 / 章节是否与成片一致",
        "预算：实际花费是否登记到 outputs/ledger/spend.jsonl",
        "发布后复盘：留存率 / 观看时长 / 订阅转化（数据口径见 memory）",
    ]

    return PublishPlan(
        status="blocked" if blockers else "ready_for_review",
        blockers=blockers,
        warnings=warnings,
        checklist=checklist,
        request_preview=request_preview,
        notes=notes,
    )


def execute_upload(plan: PublishPlan, *, authorize: bool = False) -> None:
    """真实上传入口 —— 永远抛异常（本工程不联网、不上传）。"""
    raise PublishNotAuthorized(
        "真实上传未实现：tubeforge 只产出待审清单与 dry-run 计划。"
        "如需上传，须由用户当轮明确授权，并另行实现 OAuth + videos.insert 调用。"
    )


def render_publish_checklist_md(plan: PublishPlan, run_id: str) -> str:
    lines = [
        "# 发布待审清单（dry-run）",
        "",
        f"- run_id：{run_id}",
        f"- 状态：**{plan.status}**（blocked = 有 blocker；ready_for_review = 仍需人工逐条过）",
        "",
        "## Blocker",
        "",
    ]
    lines += [f"- {b}" for b in plan.blockers] or ["- （无）"]
    lines += ["", "## Warning", ""]
    lines += [f"- {w}" for w in plan.warnings] or ["- （无）"]
    lines += ["", "## 人工复核清单", ""]
    lines += [f"- [ ] {item}" for item in plan.checklist]
    lines += ["", "## 请求体预览（不是可执行请求）", "", FENCE + "json"]
    lines.append(json.dumps(plan.request_preview, ensure_ascii=False, indent=2))
    lines += [FENCE, "", "## 备注", ""]
    lines += [f"- {n}" for n in plan.notes]
    lines.append("")
    return "\n".join(lines)
