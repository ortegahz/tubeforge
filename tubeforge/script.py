"""脚本层：草稿骨架 / 从文件加载 / 分镜与时长估算。

时长估算 = 去空白字数 ÷ chars_per_second（**估算值，不是实测**）；
真实配音时长出来后，应把实测值回写到 configs/pipeline.toml 与 manu/memory/。
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from .config import ScriptConfig
from .models import DRAFT_MARK, Scene, Script, Section, Shot, Storyboard, Topic

_WS = re.compile(r"\s+")
_SENT_SPLIT = re.compile(r"(?<=[。！？!?；;])|\n+")


class ScriptInputError(ValueError):
    """脚本文件不可用。"""


def draft_script(topic: Topic) -> Script:
    """出**骨架草稿**：每段只写占位，绝不替用户编正文。"""
    sections: list[Section] = [
        Section(
            id="s01",
            heading="开场钩子",
            text=f"{DRAFT_MARK}用一句话说清这条视频替观众解决什么问题（角度：{topic.angle or '未确定'}）",
            draft=True,
        ),
        Section(
            id="s02",
            heading="背景与承诺",
            text=f"{DRAFT_MARK}交代背景，并给出看完能带走什么（受众：{topic.audience or '未确定'}）",
            draft=True,
        ),
    ]
    points = topic.key_points or ["（未提供要点，待用户补）"]
    for i, point in enumerate(points, start=1):
        sections.append(
            Section(
                id=f"s{i + 2:02d}",
                heading=f"要点 {i}",
                text=f"{DRAFT_MARK}{point}",
                draft=True,
            )
        )
    sections.append(
        Section(
            id=f"s{len(sections) + 1:02d}",
            heading="结尾与行动号召",
            text=f"{DRAFT_MARK}一句话收尾 + 行动号召（订阅 / 评论区提问 / 下一条预告，待用户定）",
            draft=True,
        )
    )
    return Script(title=topic.title, sections=sections, source="draft")


def _parse_json_script(data: object, path: Path) -> Script:
    if not isinstance(data, dict):
        raise ScriptInputError(f"脚本 JSON 顶层必须是对象：{path}")
    raw_sections = data.get("sections")
    if not isinstance(raw_sections, list) or not raw_sections:
        raise ScriptInputError(f"脚本 JSON 缺 sections 列表：{path}")
    sections: list[Section] = []
    for i, raw in enumerate(raw_sections, start=1):
        if not isinstance(raw, dict):
            raise ScriptInputError(f"脚本 JSON 第 {i} 段不是对象：{path}")
        text = str(raw.get("text", "")).strip()
        sections.append(
            Section(
                id=str(raw.get("id") or f"s{i:02d}"),
                heading=str(raw.get("heading") or f"段落 {i}"),
                text=text,
                draft=DRAFT_MARK in text,
            )
        )
    return Script(title=str(data.get("title", "")), sections=sections, source="file")


def _parse_markdown_script(text: str, path: Path) -> Script:
    title = ""
    sections: list[Section] = []
    heading = ""
    buf: list[str] = []
    for line in text.splitlines():
        if line.startswith("# ") and not title and not sections and not buf:
            title = line[2:].strip()
            continue
        if line.startswith("## "):
            if heading:
                body = "\n".join(buf).strip()
                sections.append(
                    Section(
                        id=f"s{len(sections) + 1:02d}",
                        heading=heading,
                        text=body,
                        draft=DRAFT_MARK in body,
                    )
                )
            heading = line[3:].strip() or f"段落 {len(sections) + 1}"
            buf = []
            continue
        buf.append(line)
    if heading:
        body = "\n".join(buf).strip()
        sections.append(
            Section(
                id=f"s{len(sections) + 1:02d}",
                heading=heading,
                text=body,
                draft=DRAFT_MARK in body,
            )
        )
    if not sections:
        body = text.strip()
        if not body:
            raise ScriptInputError(f"脚本文件是空的：{path}")
        sections = [
            Section(id="s01", heading="全文", text=body, draft=DRAFT_MARK in body)
        ]
    return Script(title=title, sections=sections, source="file")


def load_script(path: str | Path) -> Script:
    """读脚本：.json 或 Markdown（## 标题分段）。带草稿标记的段落仍算草稿。"""
    p = Path(path)
    if not p.is_file():
        raise ScriptInputError(f"脚本文件不存在：{p}")
    raw = p.read_text(encoding="utf-8")
    if p.suffix.lower() == ".json":
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ScriptInputError(f"脚本 JSON 语法错：{p}（{exc}）") from exc
        return _parse_json_script(data, p)
    return _parse_markdown_script(raw, p)


def count_chars(text: str) -> int:
    """去空白、去草稿标记后的字数（估算口径）。"""
    return len(_WS.sub("", text.replace(DRAFT_MARK, "")))


def split_sentences(text: str) -> list[str]:
    parts = [p.strip() for p in _SENT_SPLIT.split(text) if p and p.strip()]
    return parts


def split_shots(text: str, max_chars: int) -> list[str]:
    """按句子合并成镜头；单句超长则硬切（不猜语义）。"""
    shots: list[str] = []
    buf = ""
    for sentence in split_sentences(text):
        candidate = buf + sentence if buf else sentence
        if buf and count_chars(candidate) > max_chars:
            shots.append(buf)
            buf = sentence
        else:
            buf = candidate
        while count_chars(buf) > max_chars:
            shots.append(buf[:max_chars])
            buf = buf[max_chars:]
    if buf.strip():
        shots.append(buf)
    return shots


def build_storyboard(script: Script, cfg: ScriptConfig, target_seconds: int) -> Storyboard:
    """脚本 → 分镜（场景 / 镜头 / 起止秒）。全部是**估算**，不是实测。"""
    scenes: list[Scene] = []
    warnings: list[str] = []
    cursor = 0.0
    shot_index = 1
    for sec in script.sections:
        text = sec.text.strip()
        if not text:
            warnings.append(f"段落「{sec.heading}」正文为空")
        chars = count_chars(text)
        duration = max(chars / cfg.chars_per_second, cfg.min_scene_seconds)
        shot_texts = split_shots(text, cfg.max_shot_chars) or [text]
        total_chars = sum(count_chars(s) for s in shot_texts) or 1
        cur = cursor
        shots: list[Shot] = []
        for st in shot_texts:
            share = duration * count_chars(st) / total_chars
            shots.append(
                Shot(
                    index=shot_index,
                    scene_id=sec.id,
                    text=st,
                    start=round(cur, 3),
                    end=round(cur + share, 3),
                )
            )
            shot_index += 1
            cur += share
        scenes.append(
            Scene(
                id=sec.id,
                heading=sec.heading,
                text=text,
                start=round(cursor, 3),
                end=round(cursor + duration, 3),
                draft=sec.draft,
                shots=shots,
            )
        )
        cursor += duration
    total = round(cursor, 3)
    if target_seconds > 0:
        deviation = abs(total - target_seconds) / target_seconds
        if deviation > cfg.target_tolerance:
            warnings.append(
                f"估算总时长 {total:.1f}s 与目标 {target_seconds}s 偏差 "
                f"{deviation * 100:.0f}% > 允许 {cfg.target_tolerance * 100:.0f}%"
            )
    if script.is_draft:
        warnings.append(f"脚本仍是草稿（含 {DRAFT_MARK}），分镜时长仅供参考，不能据此出片")
    return Storyboard(
        scenes=scenes, total_seconds=total, target_seconds=target_seconds, warnings=warnings
    )


def _fmt_ts(seconds: float) -> str:
    total = int(seconds)
    return f"{total // 60}:{total % 60:02d}"


def render_storyboard_md(storyboard: Storyboard) -> str:
    lines = [
        "# 分镜（估算）",
        "",
        f"- 估算总时长：{storyboard.total_seconds:.1f}s（目标 {storyboard.target_seconds}s）",
        f"- 语速假设：见 configs/pipeline.toml [script].chars_per_second（估算值，非实测）",
        "",
    ]
    for scene in storyboard.scenes:
        flag = "（草稿）" if scene.draft else ""
        lines.append(f"## {scene.heading}{flag} — {_fmt_ts(scene.start)} → {_fmt_ts(scene.end)}")
        lines.append("")
        lines.append("| 镜头 | 起 | 止 | 文本 |")
        lines.append("|:--|:--|:--|:--|")
        for shot in scene.shots:
            text = shot.text.replace("|", "\\|").replace("\n", " ")
            lines.append(
                f"| {shot.index} | {_fmt_ts(shot.start)} | {_fmt_ts(shot.end)} | {text} |"
            )
        lines.append("")
    if storyboard.warnings:
        lines.append("## 警告")
        lines.append("")
        for w in storyboard.warnings:
            lines.append(f"- {w}")
        lines.append("")
    return "\n".join(lines)
