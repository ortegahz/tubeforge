"""元数据：标题候选 / 描述 + 章节 / 标签 / AI 披露判定。

限额口径见 configs/pipeline.toml [metadata]（**未直连核实**）⇒ 超限一律交给合规闸门当 blocker，
**本模块绝不静默截断**标题 / 描述 / 标签。
"""

from __future__ import annotations

from .config import Config
from .models import Chapter, DisclosureDecision, Metadata, Storyboard, Topic

# YouTube「altered or synthetic content」披露的四类触发项
# （来源见 manu/memory/platform_rules.md；2026-12-16 web_search 核实）
DISCLOSURE_SIGNALS = ("realistic_person", "altered_real_event", "realistic_scene", "ai_music_focus")
SIGNAL_LABELS = {
    "realistic_person": "真人看似说了 / 做了并未发生的事",
    "altered_real_event": "篡改了真实事件或真实地点的实拍",
    "realistic_scene": "生成了看似真实的场景",
    "ai_music_focus": "AI 音乐是视频的主要内容焦点",
}
SIGNAL_VALUES = {"yes": True, "no": False, "unknown": None}
FENCE = chr(96) * 3  # Markdown 代码围栏（避免在源码里写裸反引号）


class MetadataInputError(ValueError):
    """元数据输入不可用。"""


def parse_signal(name: str, value: str) -> bool | None:
    if name not in DISCLOSURE_SIGNALS:
        raise MetadataInputError(
            f"未知披露信号 {name!r}；可用：{', '.join(DISCLOSURE_SIGNALS)}"
        )
    key = value.strip().lower()
    if key not in SIGNAL_VALUES:
        raise MetadataInputError(f"披露信号 {name} 取值须为 yes/no/unknown，当前 {value!r}")
    return SIGNAL_VALUES[key]


def decide_disclosure(
    signals: dict[str, bool | None], default_when_unknown: str
) -> DisclosureDecision:
    """任一触发项为真 ⇒ 披露；否则只要有「未评估」⇒ 按保守默认处理。"""
    normalized = {k: signals.get(k) for k in DISCLOSURE_SIGNALS}
    triggered = [k for k, v in normalized.items() if v is True]
    unassessed = [k for k, v in normalized.items() if v is None]
    if triggered:
        return DisclosureDecision(
            disclose=True,
            reason="命中披露触发项：" + "；".join(SIGNAL_LABELS[k] for k in triggered),
            signals=normalized,
            unassessed=unassessed,
        )
    if unassessed:
        disclose = default_when_unknown == "disclose"
        return DisclosureDecision(
            disclose=disclose,
            reason=(
                "以下触发项未评估："
                + "；".join(SIGNAL_LABELS[k] for k in unassessed)
                + f" ⇒ 按 default_when_unknown={default_when_unknown} 处理"
            ),
            signals=normalized,
            unassessed=unassessed,
        )
    return DisclosureDecision(
        disclose=False,
        reason="四类触发项均评估为「否」⇒ 无需披露",
        signals=normalized,
        unassessed=[],
    )


def build_chapters(storyboard: Storyboard) -> list[Chapter]:
    """章节直接取分镜的场景起点（首条必然 0:00）。"""
    return [Chapter(title=sc.heading, start=sc.start) for sc in storyboard.scenes]


def _fmt_ts(seconds: float) -> str:
    total = int(seconds)
    return f"{total // 60}:{total % 60:02d}"


def build_metadata(
    topic: Topic,
    storyboard: Storyboard,
    cfg: Config,
    signals: dict[str, bool | None],
    extra_tags: list[str] | None = None,
    category_id: str | None = None,
) -> Metadata:
    title = topic.title.strip()
    if not title:
        raise MetadataInputError("选题标题为空，无法生成元数据")
    candidates = [title]
    if topic.angle:
        candidates.append(f"{title}｜{topic.angle}")
    if topic.key_points:
        candidates.append(f"{title}（{len(topic.key_points)} 个要点）")

    chapters = build_chapters(storyboard)
    summary = topic.angle.strip() or "【待补：一句话简介】"
    desc_lines = [summary, "", "章节"]
    for ch in chapters:
        desc_lines.append(f"{_fmt_ts(ch.start)} {ch.title}")
    desc_lines.append("")
    disclosure = decide_disclosure(signals, cfg.youtube.disclosure_default_when_unknown)
    if disclosure.disclose:
        desc_lines.append("【AI 披露】本视频含 AI 生成 / 合成的画面或声音（上传时在 Studio 勾选 AI use）")
    desc_lines.append("【待补】相关链接 / 字幕 / 音乐与素材署名")
    description = "\n".join(desc_lines)

    tags: list[str] = []
    for tag in list(cfg.metadata.tags) + list(extra_tags or []):
        t = tag.strip()
        if t and t not in tags:
            tags.append(t)

    starts = [ch.start for ch in chapters]
    gaps: list[float] = []
    for i, start in enumerate(starts):
        nxt = starts[i + 1] if i + 1 < len(starts) else storyboard.total_seconds
        gaps.append(round(nxt - start, 3))
    limits = {
        "title_chars": len(title),
        "description_bytes": len(description.encode("utf-8")),
        "tags_total_chars": sum(len(t) for t in tags),
        "chapter_count": len(chapters),
        "min_chapter_seconds": min(gaps) if gaps else None,
        "first_chapter_start": starts[0] if starts else None,
        "total_seconds": storyboard.total_seconds,
    }
    notes = [
        "标题 / 描述 / 标签 / 章节的限额口径**未直连核实**（见 configs/pipeline.toml [metadata] 注释），"
        "超限按 blocker 处理。",
        "标题候选只是从选题派生出来的备选，选用哪一个由人决定；本模块不替用户改写标题。",
    ]
    if not tags:
        notes.append("未设置标签（配置与 CLI 都没给）⇒ 不替用户编标签。")
    cat = category_id if category_id is not None else cfg.youtube.category_id
    if not cat:
        notes.append("categoryId 未确定：须用 videoCategories.list 核实后填写。")
    return Metadata(
        title=title,
        title_candidates=candidates,
        description=description,
        tags=tags,
        chapters=chapters,
        disclosure=disclosure,
        category_id=cat,
        limits=limits,
        notes=notes,
    )


def render_metadata_md(metadata: Metadata) -> str:
    lines = ["# 元数据（待审）", "", "## 标题", ""]
    for i, cand in enumerate(metadata.title_candidates, start=1):
        mark = "（选用）" if cand == metadata.title else ""
        lines.append(f"{i}. {cand}{mark}")
    lines += ["", "## 描述", "", FENCE + "text", metadata.description, FENCE, "", "## 标签", ""]
    lines.append("、".join(metadata.tags) if metadata.tags else "（未设置）")
    lines += ["", "## 章节", "", "| 起点 | 标题 |", "|:--|:--|"]
    for ch in metadata.chapters:
        lines.append(f"| {_fmt_ts(ch.start)} | {ch.title} |")
    d = metadata.disclosure
    lines += [
        "",
        "## AI 披露判定",
        "",
        f"- 结论：{'需要披露' if d.disclose else '不需要披露'}",
        f"- 理由：{d.reason}",
        "",
        "| 触发项 | 评估 |",
        "|:--|:--|",
    ]
    for key in DISCLOSURE_SIGNALS:
        val = d.signals.get(key)
        label = "未评估" if val is None else ("是" if val else "否")
        lines.append(f"| {SIGNAL_LABELS[key]} | {label} |")
    lines += ["", "## 实测限额", ""]
    for k, v in metadata.limits.items():
        lines.append(f"- {k}: {v}")
    lines += ["", "## 备注", ""]
    for n in metadata.notes:
        lines.append(f"- {n}")
    lines.append("")
    return "\n".join(lines)
