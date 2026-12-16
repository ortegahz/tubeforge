"""合规闸门：blocker / warning 清单。

规则依据见 manu/memory/platform_rules.md（带来源 URL + 核实日期）。
本模块只做**可机检**的部分；最终判断永远是人 —— 闸门通过 ≠ 可以发布。
"""

from __future__ import annotations

import difflib

from .budget import check_budget
from .config import Config
from .models import CheckContext, Finding, Script
from .script import split_sentences


def skeleton_signature(script: Script) -> str:
    """骨架签名：段落标题 + 每段首句（用于模板化 / 重复内容相似度）。"""
    parts: list[str] = []
    for sec in script.sections:
        sentences = split_sentences(sec.text)
        head = sentences[0] if sentences else ""
        parts.append(f"{sec.heading.strip()}::{head.strip()}")
    return " | ".join(parts)


def similarity(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    return difflib.SequenceMatcher(None, a, b).ratio()


def detect_sensitive(text: str, keywords: tuple[str, ...]) -> list[str]:
    return [k for k in keywords if k and k in text]


def run_checks(ctx: CheckContext, cfg: Config) -> list[Finding]:
    findings: list[Finding] = []
    script = ctx.script
    md = ctx.metadata
    flags = ctx.flags

    if script.is_draft:
        findings.append(
            Finding(
                severity="blocker",
                code="script_is_draft",
                message="脚本仍是草稿（含【草稿·待扩写】占位），不能出片也不能发布",
                fix="写好正文后用 --script <文件> 重跑 plan",
            )
        )

    for warn in ctx.storyboard.warnings:
        findings.append(
            Finding(
                severity="warning",
                code="storyboard_warning",
                message=warn,
                fix="按真实配音时长调整脚本或 target-seconds",
            )
        )

    if not str(flags.get("originality_statement") or "").strip():
        findings.append(
            Finding(
                severity="blocker",
                code="missing_originality_statement",
                message="没有 originality_statement（这条视频的原创视角 / 实质修改是什么）",
                fix="用 --originality-statement 写清原创视角（不实内容 / 二次利用政策要求）",
            )
        )

    unlicensed = [a.name for a in ctx.assets if not a.license.strip() or not a.source.strip()]
    if unlicensed:
        findings.append(
            Finding(
                severity="blocker",
                code="asset_license_missing",
                message="素材缺 license 或 source：" + "、".join(unlicensed),
                fix="给每个素材补授权与来源（--assets-json）；没有授权就不要用",
            )
        )
    no_consent = [a.name for a in ctx.assets if a.real_person and not a.consent_evidence.strip()]
    if no_consent:
        findings.append(
            Finding(
                severity="blocker",
                code="likeness_consent_missing",
                message="用到真实人物肖像但没有同意证据：" + "、".join(no_consent),
                fix="补 consent_evidence；拿不到同意就不要用真人形象",
            )
        )

    full_text = "\n".join([md.title, md.description] + [s.text for s in script.sections])
    hits = detect_sensitive(full_text, cfg.compliance.sensitive_keywords)
    flag_sensitive = flags.get("sensitive_topic")
    if hits:
        findings.append(
            Finding(
                severity="warning",
                code="sensitive_keywords",
                message="命中敏感话题关键词：" + "、".join(hits),
                fix="人工判断是否属健康 / 法律 / 金融 / 政治类；是的话按敏感话题处理",
            )
        )
    if flag_sensitive is None and not hits:
        findings.append(
            Finding(
                severity="warning",
                code="sensitive_topic_unassessed",
                message="是否属敏感话题未评估（--sensitive-topic 未给，关键词也没命中）",
                fix="人工确认后用 --sensitive-topic yes|no 显式标注",
            )
        )
    if flags.get("ai_persona") and (bool(flag_sensitive) or bool(hits)):
        findings.append(
            Finding(
                severity="blocker",
                code="ai_persona_sensitive_topic",
                message="AI 人格 + 敏感话题组合：变现政策明确列为不实内容高风险",
                fix="去掉 AI 人格，或改到非敏感话题；不要靠换标题规避",
            )
        )

    if flags.get("made_for_kids") is None:
        findings.append(
            Finding(
                severity="blocker",
                code="made_for_kids_unconfirmed",
                message="selfDeclaredMadeForKids 未确认（API 必填，且 2026-10-15 起有字段口径澄清）",
                fix="人工判断后用 --made-for-kids yes|no",
            )
        )
    if flags.get("paid_placement") is None:
        findings.append(
            Finding(
                severity="blocker",
                code="paid_placement_unconfirmed",
                message="hasPaidProductPlacement 未确认（2026-11-16 起不再默认 false，须显式写）",
                fix="人工判断后用 --paid-placement yes|no",
            )
        )
    if not flags.get("ai_disclosure_confirmed"):
        findings.append(
            Finding(
                severity="blocker",
                code="ai_disclosure_unconfirmed",
                message=(
                    "AI 披露判定未经人工确认（当前判定："
                    + ("需要披露" if md.disclosure.disclose else "不需要披露")
                    + f"；理由：{md.disclosure.reason}）"
                ),
                fix="核对四类触发项后加 --confirm-ai-disclosure；上传时在 Studio 同步勾选",
            )
        )
    if md.disclosure.unassessed and cfg.youtube.disclosure_default_when_unknown == "ask":
        findings.append(
            Finding(
                severity="blocker",
                code="disclosure_unassessed",
                message="披露触发项未评估且 default_when_unknown=ask：" + "、".join(md.disclosure.unassessed),
                fix="用 --signal <项>=yes|no 逐项评估",
            )
        )

    lim = md.limits
    if int(lim.get("title_chars", 0)) > cfg.metadata.max_title_chars:
        findings.append(
            Finding(
                severity="blocker",
                code="title_too_long",
                message=f"标题 {lim.get('title_chars')} 字符 > 上限 {cfg.metadata.max_title_chars}（口径未核实）",
                fix="由人改短标题；本工具不静默截断",
            )
        )
    if int(lim.get("description_bytes", 0)) > cfg.metadata.max_description_bytes:
        findings.append(
            Finding(
                severity="blocker",
                code="description_too_long",
                message=(
                    f"描述 {lim.get('description_bytes')} 字节 > 上限 "
                    f"{cfg.metadata.max_description_bytes}（口径未核实）"
                ),
                fix="由人删减描述；本工具不静默截断",
            )
        )
    if int(lim.get("tags_total_chars", 0)) > cfg.metadata.max_tags_total_chars:
        findings.append(
            Finding(
                severity="blocker",
                code="tags_too_long",
                message=(
                    f"标签合计 {lim.get('tags_total_chars')} 字符 > 上限 "
                    f"{cfg.metadata.max_tags_total_chars}（口径未核实）"
                ),
                fix="减少标签",
            )
        )
    if int(lim.get("chapter_count", 0)) < cfg.metadata.min_chapters:
        findings.append(
            Finding(
                severity="warning",
                code="chapters_too_few",
                message=(
                    f"章节 {lim.get('chapter_count')} 条 < 建议下限 {cfg.metadata.min_chapters}（口径未核实）"
                ),
                fix="确认官方章节规则后再决定是否补章节",
            )
        )
    min_gap = lim.get("min_chapter_seconds")
    if min_gap is not None and float(min_gap) < cfg.metadata.min_chapter_seconds:
        findings.append(
            Finding(
                severity="warning",
                code="chapter_too_short",
                message=(
                    f"最短章节 {min_gap}s < 建议下限 {cfg.metadata.min_chapter_seconds}s（口径未核实）"
                ),
                fix="合并过短的段落，或确认官方规则",
            )
        )
    first = lim.get("first_chapter_start")
    if first is not None and abs(float(first)) > 1e-6:
        findings.append(
            Finding(
                severity="warning",
                code="first_chapter_not_zero",
                message=f"首条章节起点 {first}s ≠ 0:00（口径未核实）",
                fix="让第一个场景从 0 秒开始",
            )
        )
    if not md.category_id:
        findings.append(
            Finding(
                severity="warning",
                code="category_unset",
                message="categoryId 未确定（须用 videoCategories.list 核实）",
                fix="核实后用 --category-id 传入",
            )
        )

    sig = skeleton_signature(script)
    threshold = cfg.compliance.template_similarity_threshold
    for entry in ctx.registry:
        other = str(entry.get("signature", ""))
        ratio = similarity(sig, other)
        if ratio >= threshold:
            findings.append(
                Finding(
                    severity="warning",
                    code="template_similarity",
                    message=(
                        f"与已登记视频「{entry.get('title', '?')}」骨架相似度 {ratio:.2f} "
                        f">= 阈值 {threshold}（模板化 / 重复内容风险）"
                    ),
                    fix="换角度 / 换结构；批量生产的相似内容会被判 spam",
                )
            )

    if not cfg.channel.confirmed:
        findings.append(
            Finding(
                severity="warning",
                code="channel_profile_unset",
                message="频道定位（赛道 / 名称 / 受众 / 变现路径）未经用户确认",
                fix="用户确认后填 configs/channel.toml 并把 confirmed 改成 true",
            )
        )

    findings.extend(check_budget(ctx.budget, cfg.budget))

    order = {"blocker": 0, "warning": 1}
    return sorted(findings, key=lambda f: order.get(f.severity, 9))
