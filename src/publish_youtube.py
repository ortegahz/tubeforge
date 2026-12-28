#!/usr/bin/env python3
"""YouTube 发布流水线：离线整理 + 强校验 + dry-run 预览 +（可选）真实上传。

默认零联网、零线上写入：
  --build-manifest / --dry-run 只用标准库 + 本机 ffprobe，不导入任何 Google 库，
  也不创建 / 不修改 <EP>/upload_state.json。

只有 --auth / --upload / --update-metadata-only / --apply-channel-branding
才延迟导入 google-api-python-client + google-auth-oauthlib（本机未安装，见
requirements-upload.txt；缺包时只打印指引，不 pip install）。

退出码：0 成功；1 校验失败 / 拒绝执行；2 用法或环境错误（缺目录、缺依赖、缺凭证）。

可见性口径（2026-12-22 补）：
  --update-metadata-only **只发 snippet**（标题 / 简介 / 标签 / 分类），
  不写 status.privacyStatus ⇒ 线上已公开的视频不会被改回 private；
  更新后会回读一次线上可见性并打印 / 记进 upload_state.json。
  新建视频仍恒为 private（--privacy 默认 private，public 不在允许集内）。
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "1.0"
TOOL_NAME = "src/publish_youtube.py"

# ── 硬约束常量 ────────────────────────────────────────────────────────────────
FORBIDDEN_NAME_TOKENS = ("_nobgm", "_v1", "draft", "tmp")
ALLOWED_PRIVACY = ("private", "unlisted")
# 「直接公开」是**双钥匙**：--privacy public 还必须同时给 --allow-public（2026-12-25 用户当轮授权
# 「自动上传并公开」时加）。默认仍只允许 private / unlisted，manifest 校验照旧拒绝 public。
EXTENDED_PRIVACY = ALLOWED_PRIVACY + ("public",)
_ALLOW_PUBLIC = False


def privacy_allowed(value: object) -> bool:
    """当前是否放行该可见性（只有显式 --allow-public 才放行 public）。"""
    return value in (EXTENDED_PRIVACY if _ALLOW_PUBLIC else ALLOWED_PRIVACY)


ALLOWED_CATEGORY_IDS = {
    "27": "Education",
    "28": "Science & Technology",
}
CATEGORY_REASONS = {
    "27": "Education：主体是数学 / 金融机制的分步教学模拟，讲解成分重于技术评测。",
    "28": "Science & Technology：主体是代码渲染的数据可视化与量化模拟（与 publish_kit.md 一致）。",
}
DEFAULT_PLAYLIST_TITLE = "Math of Money: Visual Simulations"
MAX_TITLE_CHARS = 100
MAX_DESCRIPTION_BYTES = 5000
MAX_TAG_STRING_CHARS = 500
MAX_THUMBNAIL_BYTES = 2 * 1024 * 1024
THUMBNAIL_ASPECT = 16 / 9
THUMBNAIL_ASPECT_TOL = 0.01
MIN_CHAPTERS = 3
MIN_CHAPTER_GAP_S = 10
DEFAULT_EXPECT = {"width": 1920, "height": 1080, "vcodec": "h264", "acodec": "aac"}
SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube",
    # captions.insert 只接受 force-ssl / youtubepartner（见 youtube.v3 discovery）：
    # 没有它，传视频 / 设封面 / 加播放列表都正常，但传字幕会 403 insufficientScopes。
    "https://www.googleapis.com/auth/youtube.force-ssl",
]

# quota 单位：离线环境未核实，上传前请用官方计算器核对。
QUOTA_SOURCE_URL = "https://developers.google.com/youtube/v3/determine_quota_cost"
QUOTA_UNITS = {
    "videos.insert": 1600,
    "videos.update": 50,
    "videos.list": 1,
    "thumbnails.set": 50,
    "playlists.list": 1,
    "playlists.insert": 50,
    "playlistItems.insert": 50,
    "captions.insert": 400,
    "channels.list": 1,
    "channels.update": 50,
}
QUOTA_DAILY_DEFAULT = 10000

RETRIABLE_STATUS = (500, 502, 503, 504)
MAX_RETRIES = 5

CHAPTER_RE = re.compile(
    r"^(?P<a>\d{1,3}):(?P<b>\d{2})(?::(?P<c>\d{2}))?\s+(?P<label>\S.*)$"
)
SRT_TIME_RE = re.compile(r"^(\d{2}):(\d{2}):(\d{2})[,.](\d{1,3})$")

SECRET_KEY_HINTS = ("token", "secret", "password", "credential", "refresh", "authorization")


class UsageError(Exception):
    """用法 / 环境错误（退出码 2）。"""


class MissingDependency(UsageError):
    """google-api-python-client / google-auth-oauthlib 未安装。"""


# ── 小工具 ────────────────────────────────────────────────────────────────────
@dataclass
class Report:
    checks: list[tuple[str, str, str]] = field(default_factory=list)

    def add(self, status: str, name: str, detail: str = "") -> None:
        self.checks.append((status, name, detail))

    def ok(self, name: str, detail: str = "") -> None:
        self.add("ok", name, detail)

    def fail(self, name: str, detail: str) -> None:
        self.add("FAIL", name, detail)

    def warn(self, name: str, detail: str) -> None:
        self.add("warn", name, detail)

    def info(self, name: str, detail: str = "") -> None:
        self.add("info", name, detail)

    @property
    def errors(self) -> list[str]:
        return [f"{n}: {d}" for s, n, d in self.checks if s == "FAIL"]

    @property
    def warnings(self) -> list[str]:
        return [f"{n}: {d}" for s, n, d in self.checks if s == "warn"]

    def render(self) -> str:
        tags = {"ok": "[ ok ]", "FAIL": "[FAIL]", "warn": "[warn]", "info": "[info]"}
        lines = []
        for status, name, detail in self.checks:
            lines.append(f"{tags[status]} {name}" + (f" — {detail}" if detail else ""))
        return "\n".join(lines)


def md5_file(path: Path, chunk_size: int = 1 << 20) -> str:
    digest = hashlib.md5()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def ffprobe(path: Path) -> dict[str, Any]:
    exe = shutil.which("ffprobe")
    if not exe:
        raise UsageError("找不到 ffprobe（离线校验视频必需）；请先安装 ffmpeg。")
    proc = subprocess.run(
        [exe, "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)],
        capture_output=True,
        text=True,
        check=False,
        timeout=300,
    )
    if proc.returncode != 0:
        raise UsageError(f"ffprobe 失败：{proc.stderr.strip()[:300]}")
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError as exc:  # pragma: no cover
        raise UsageError(f"ffprobe 输出不是 JSON：{exc}") from exc


def probe_summary(probe: dict[str, Any]) -> dict[str, Any]:
    streams = probe.get("streams", [])
    fmt = probe.get("format", {})
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    subs = [s for s in streams if s.get("codec_type") == "subtitle"]
    summary: dict[str, Any] = {
        "duration_s": round(float(fmt.get("duration", 0) or 0), 3),
        "size_bytes": int(fmt.get("size", 0) or 0),
        "format_name": fmt.get("format_name", ""),
        "video": None,
        "audio": None,
        "subtitle_streams": len(subs),
        "subtitle_codecs": [s.get("codec_name") for s in subs],
    }
    if video:
        summary["video"] = {
            "codec_name": video.get("codec_name"),
            "width": int(video.get("width", 0) or 0),
            "height": int(video.get("height", 0) or 0),
            "r_frame_rate": video.get("r_frame_rate"),
            "pix_fmt": video.get("pix_fmt"),
            "nb_frames": video.get("nb_frames"),
            "duration_s": round(float(video.get("duration", 0) or 0), 3),
        }
    if audio:
        summary["audio"] = {
            "codec_name": audio.get("codec_name"),
            "sample_rate": audio.get("sample_rate"),
            "channels": audio.get("channels"),
            "duration_s": round(float(audio.get("duration", 0) or 0), 3),
        }
    return summary


def image_size(path: Path) -> tuple[int, int] | None:
    """纯标准库读 PNG / JPEG 宽高（不依赖 Pillow，dry-run 可离线跑）。"""
    try:
        with path.open("rb") as fh:
            head = fh.read(32)
            if head[:8] == b"\x89PNG\r\n\x1a\n" and len(head) >= 24:
                width, height = struct.unpack(">II", head[16:24])
                return int(width), int(height)
            if head[:2] == b"\xff\xd8":
                fh.seek(2)
                while True:
                    marker = fh.read(1)
                    if not marker:
                        return None
                    if marker != b"\xff":
                        continue
                    code = fh.read(1)
                    while code == b"\xff":
                        code = fh.read(1)
                    if not code:
                        return None
                    value = code[0]
                    if value in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB):
                        fh.read(3)  # 段长度(2) + 精度(1)
                        height, width = struct.unpack(">HH", fh.read(4))
                        return int(width), int(height)
                    if value in (0xD8, 0x01) or 0xD0 <= value <= 0xD7:
                        continue
                    raw = fh.read(2)
                    if len(raw) < 2:
                        return None
                    fh.seek(struct.unpack(">H", raw)[0] - 2, os.SEEK_CUR)
    except OSError:
        return None
    return None


def scrub(obj: Any) -> Any:
    """递归剔除任何看起来像凭证的键（防止 token / secret 进 stdout / 日志）。"""
    if isinstance(obj, dict):
        out = {}
        for key, value in obj.items():
            lowered = str(key).lower()
            if any(hint in lowered for hint in SECRET_KEY_HINTS):
                out[key] = "<redacted>"
            else:
                out[key] = scrub(value)
        return out
    if isinstance(obj, list):
        return [scrub(v) for v in obj]
    return obj


def credential_paths() -> tuple[Path, Path]:
    secret = os.environ.get("TUBEFORGE_YOUTUBE_CLIENT_SECRET") or str(
        Path.home() / ".config" / "tubeforge" / "youtube_client_secret.json"
    )
    token = os.environ.get("TUBEFORGE_YOUTUBE_TOKEN") or str(
        Path.home() / ".config" / "tubeforge" / "youtube_token.json"
    )
    return Path(secret).expanduser(), Path(token).expanduser()


def describe_credential(path: Path) -> dict[str, Any]:
    """只描述路径 / 是否存在 / 权限位；绝不读内容。"""
    info: dict[str, Any] = {"path": str(path), "exists": path.is_file()}
    if path.is_file():
        mode = path.stat().st_mode & 0o777
        info["mode"] = f"{mode:04o}"
        info["world_readable"] = bool(mode & 0o077)
    return info


def write_private(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(text)


# ── 解析 EP 素材 ──────────────────────────────────────────────────────────────
def _chapter_seconds(match: re.Match[str]) -> int:
    """两段式按 MM:SS 解析（YouTube 章节惯例），三段式按 H:MM:SS。"""
    first = int(match.group("a"))
    second = int(match.group("b"))
    third = match.group("c")
    if third is None:
        minutes, seconds, hours = first, second, 0
    else:
        hours, minutes, seconds = first, second, int(third)
        if minutes >= 60:
            raise ValueError("H:MM:SS 形式的分钟越界")
    if seconds >= 60:
        raise ValueError("时间戳秒越界")
    return hours * 3600 + minutes * 60 + seconds


def parse_publish_kit(path: Path) -> dict[str, Any]:
    return parse_publish_kit_text(path.read_text(encoding="utf-8"))


def parse_publish_kit_text(text: str) -> dict[str, Any]:
    """解析 publish_kit.md 文本（测试与复用入口）。"""
    sections: dict[str, list[str]] = {}
    current = ""
    for line in text.splitlines():
        head = re.match(r"^##\s+(.+?)\s*$", line)
        if head:
            current = head.group(1).strip().lower()
            sections.setdefault(current, [])
            continue
        if current:
            sections[current].append(line)

    kit: dict[str, Any] = {"sections": sorted(sections)}

    title_lines = sections.get("title", [])
    kit["title"] = ""
    for line in title_lines:
        bold = re.match(r"^\*\*(.+)\*\*\s*$", line.strip())
        if bold:
            kit["title"] = bold.group(1).strip()
            break
    alternatives: list[str] = []
    for line in title_lines:
        numbered = re.match(r"^\d+\.\s+(.+)$", line.strip())
        if numbered:
            alternatives.append(numbered.group(1).strip())
    kit["title_alternatives"] = alternatives

    paragraphs: list[str] = []
    chapters: list[dict[str, Any]] = []
    buffer: list[str] = []
    in_chapters = False

    def flush() -> None:
        if buffer:
            paragraphs.append(" ".join(part.strip() for part in buffer).strip())
            buffer.clear()

    for line in sections.get("description", []):
        stripped = line.strip()
        chapter = CHAPTER_RE.match(stripped)
        if chapter:
            flush()
            in_chapters = True
            chapters.append(
                {"start_s": _chapter_seconds(chapter), "label": chapter.group("label").strip()}
            )
            continue
        if not stripped:
            flush()
            in_chapters = False
            continue
        if stripped.lower().rstrip(":") == "chapters":
            flush()
            in_chapters = True
            continue
        if in_chapters:
            if chapters:
                chapters[-1]["label"] = f"{chapters[-1]['label']} {stripped}"
            continue
        buffer.append(stripped)
    flush()
    kit["description_paragraphs"] = paragraphs
    kit["chapters"] = chapters

    meta: dict[str, str] = {}
    key = ""
    for line in sections.get("metadata", []):
        stripped = line.strip()
        bullet = re.match(r"^-\s+([^:：]+)[:：]\s*(.*)$", stripped)
        if bullet:
            key = bullet.group(1).strip().lower()
            meta[key] = bullet.group(2).strip()
        elif key and stripped:
            meta[key] = f"{meta[key]} {stripped}".strip()
    kit["metadata"] = meta

    category_raw = meta.get("category", "")
    category = re.match(r"^(\d+)\s*(?:\((.+?)\))?", category_raw)
    kit["category_id"] = category.group(1) if category else ""
    kit["category_name"] = (category.group(2) or "").strip() if category else ""

    kids_raw = meta.get("made for kids", "").strip().lower()
    if kids_raw.startswith("no"):
        kit["made_for_kids"] = False
    elif kids_raw.startswith("yes"):
        kit["made_for_kids"] = True
    else:
        kit["made_for_kids"] = None

    visibility = meta.get("visibility at upload", "").strip().lower()
    kit["visibility"] = visibility.split()[0] if visibility else ""
    kit["tags_raw"] = [t.strip() for t in meta.get("tags", "").split(",") if t.strip()]

    language_raw = meta.get("language", "").strip().lower()
    kit["language_raw"] = language_raw
    kit["language"] = "en" if language_raw.startswith("english") else ""

    thumb_raw = meta.get("thumbnail", "").strip()
    kit["thumbnail_name"] = thumb_raw.split()[0] if thumb_raw else ""

    kit["ai_disclosure"] = " ".join(
        line.strip() for line in sections.get("ai disclosure", []) if line.strip()
    )
    # 可选小节：按期定制简介里「如实说明」与「画面工具链」两句
    kit["chart_note"] = " ".join(
        line.strip() for line in sections.get("chart note", []) if line.strip()
    )
    kit["visuals_note"] = " ".join(
        line.strip() for line in sections.get("visuals", []) if line.strip()
    )
    kit["music_section"] = " ".join(
        line.strip() for line in sections.get("music", []) if line.strip()
    )
    return kit


def parse_script_scenes(path: Path) -> list[dict[str, Any]]:
    scenes: list[dict[str, Any]] = []
    row_re = re.compile(
        r"^\|\s*(\d{2})\s*\|\s*(.+?)\s*\|\s*(\d+)\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)\s*\|\s*(\d{2}):(\d{2})\s*\|"
    )
    for line in path.read_text(encoding="utf-8").splitlines():
        row = row_re.match(line.strip())
        if not row:
            continue
        scenes.append(
            {
                "id": int(row.group(1)),
                "title": row.group(2).strip(),
                "words": int(row.group(3)),
                "audio_s": float(row.group(4)),
                "video_s": float(row.group(5)),
                "start_s": int(row.group(6)) * 60 + int(row.group(7)),
            }
        )
    return scenes


def parse_production_log(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    lowered = text.lower()
    return {
        "bytes": path.stat().st_size,
        "mentions_soft_subtitle_track": "soft subtitle track" in lowered,
        "mentions_burned_in": "burned" in lowered or "burnt" in lowered,
        "mentions_damodaran": "damodaran" in lowered,
        "mentions_minneapolis": "minneapolis" in lowered,
    }


def _srt_seconds(value: str) -> float:
    match = SRT_TIME_RE.match(value)
    if not match:
        raise ValueError(f"SRT 时间格式错误：{value!r}")
    hours, minutes, seconds = int(match.group(1)), int(match.group(2)), int(match.group(3))
    fraction = match.group(4).ljust(3, "0")
    return hours * 3600 + minutes * 60 + seconds + int(fraction) / 1000


def parse_srt(path: Path) -> list[dict[str, Any]]:
    text = path.read_bytes().decode("utf-8")  # 严格 UTF-8
    cues: list[dict[str, Any]] = []
    for block in re.split(r"\r?\n\r?\n+", text.strip()):
        lines = [ln for ln in block.splitlines() if ln.strip()]
        if not lines:
            continue
        index = None
        cursor = 0
        if re.fullmatch(r"\d+", lines[0].strip()):
            index = int(lines[0].strip())
            cursor = 1
        if cursor >= len(lines):
            raise ValueError(f"块缺少时间轴：{block[:60]!r}")
        timing = re.match(r"^\s*(\S+)\s*-->\s*(\S+)", lines[cursor])
        if not timing:
            raise ValueError(f"时间轴格式错误：{lines[cursor]!r}")
        cues.append(
            {
                "index": index,
                "start": _srt_seconds(timing.group(1)),
                "end": _srt_seconds(timing.group(2)),
                "text": "\n".join(lines[cursor + 1 :]),
            }
        )
    return cues


# ── 校验逻辑（纯函数，测试直接打这些）────────────────────────────────────────
def check_video_name(name: str) -> list[str]:
    errors: list[str] = []
    lowered = name.lower()
    for token in FORBIDDEN_NAME_TOKENS:
        if token in lowered:
            errors.append(f"文件名命中黑名单 {token!r}：{name}")
    if not lowered.endswith(".mp4"):
        errors.append(f"只接受 .mp4：{name}")
    return errors


def validate_video_probe(summary: dict[str, Any], expect: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    video = summary.get("video")
    audio = summary.get("audio")
    if not video:
        errors.append("没有视频轨")
    else:
        if video["codec_name"] != expect["vcodec"]:
            errors.append(f"视频编码 {video['codec_name']} != 期望 {expect['vcodec']}")
        if video["width"] != expect["width"] or video["height"] != expect["height"]:
            errors.append(
                f"分辨率 {video['width']}x{video['height']} != 期望 "
                f"{expect['width']}x{expect['height']}"
            )
    if not audio:
        errors.append("没有音频轨")
    elif audio["codec_name"] != expect["acodec"]:
        errors.append(f"音频编码 {audio['codec_name']} != 期望 {expect['acodec']}")
    if summary.get("duration_s", 0) <= 0:
        errors.append("时长为 0 或缺失")
    return errors


def normalize_tags(raw: list[str]) -> list[str]:
    seen: set[str] = set()
    tags: list[str] = []
    for item in raw:
        tag = item.strip().lstrip("#").strip()
        if not tag:
            continue
        key = tag.casefold()
        if key in seen:
            continue
        seen.add(key)
        tags.append(tag)
    return tags


def tag_string_estimate(tags: list[str]) -> int:
    """按 YouTube 的逗号分隔 + 必要时加引号估算长度（含引号与逗号）。"""
    parts = []
    for tag in tags:
        needs_quote = any(ch in tag for ch in (" ", ",", '"'))
        parts.append(f'"{tag}"' if needs_quote else tag)
    return len(",".join(parts))


def validate_tags(tags: list[str]) -> list[str]:
    errors: list[str] = []
    if not tags:
        errors.append("标签为空")
    for tag in tags:
        if "," in tag:
            errors.append(f"标签含逗号（会被 YouTube 拆开）：{tag!r}")
        if tag.startswith("#"):
            errors.append(f"标签仍带 #：{tag!r}")
    raw_total = sum(len(t) for t in tags)
    if raw_total > MAX_TAG_STRING_CHARS:
        errors.append(f"标签字符总和 {raw_total} > {MAX_TAG_STRING_CHARS}")
    estimate = tag_string_estimate(tags)
    if estimate > MAX_TAG_STRING_CHARS:
        errors.append(f"标签串估算长度 {estimate}（含引号/逗号）> {MAX_TAG_STRING_CHARS}")
    return errors


def validate_chapters(chapters: list[dict[str, Any]], duration_s: float) -> list[str]:
    errors: list[str] = []
    if len(chapters) < MIN_CHAPTERS:
        errors.append(f"章节数 {len(chapters)} < {MIN_CHAPTERS}")
        return errors
    if chapters[0]["start_s"] != 0:
        errors.append(f"第一章必须从 00:00 开始（实际 {chapters[0]['start_s']}s）")
    for prev, cur in zip(chapters, chapters[1:]):
        gap = cur["start_s"] - prev["start_s"]
        if gap <= 0:
            errors.append(f"章节未升序：{prev['start_s']}s -> {cur['start_s']}s")
        elif gap < MIN_CHAPTER_GAP_S:
            errors.append(f"相邻章节间隔 {gap}s < {MIN_CHAPTER_GAP_S}s")
    last = chapters[-1]["start_s"]
    if last >= duration_s:
        errors.append(f"末章起点 {last}s 不小于视频时长 {duration_s}s")
    for chapter in chapters:
        if not chapter["label"].strip():
            errors.append(f"章节 {chapter['start_s']}s 缺少标题")
    return errors


def split_hook(paragraph: str, max_line: int = 230) -> tuple[str, str]:
    sentences = [s for s in re.split(r"(?<=[.!?])\s+", paragraph.strip()) if s]
    line1: list[str] = []
    line2: list[str] = []
    for sentence in sentences:
        if not line2 and (not line1 or len(" ".join(line1 + [sentence])) <= max_line):
            line1.append(sentence)
        else:
            line2.append(sentence)
    if not line2 and len(line1) > 1:
        line2.append(line1.pop())
    return " ".join(line1), " ".join(line2)


def format_chapter(start_s: int, label: str) -> str:
    hours, rem = divmod(start_s, 3600)
    minutes, seconds = divmod(rem, 60)
    stamp = f"{hours}:{minutes:02d}:{seconds:02d}" if hours else f"{minutes:02d}:{seconds:02d}"
    return f"{stamp} {label}"


def compose_description(kit: dict[str, Any], bgm: dict[str, Any]) -> str:
    paragraphs = kit.get("description_paragraphs", [])
    hook_source = paragraphs[0] if paragraphs else ""
    line1, line2 = split_hook(hook_source)
    sources = next((p for p in paragraphs if p.lower().startswith("sources")), "")
    honesty = kit.get("chart_note", "").strip() or EP01_CHART_NOTE
    music = (
        f'Music: "{bgm.get("title", "")}" by {bgm.get("artist", "")} — '
        f'{bgm.get("license", "")} ({bgm.get("license_url", "")}). '
        f'Source: {bgm.get("track_page_url", "")}'
    )
    visuals_note = kit.get("visuals_note", "").strip() or EP01_VISUALS_NOTE
    disclaimer = (
        "This video is an educational mathematical simulation only — not financial advice. "
        "Past performance does not predict future results. "
        "Narration: AI-generated voice (synthetic speech). "
        f"{visuals_note}"
    )
    chapters = "\n".join(
        format_chapter(c["start_s"], c["label"]) for c in kit.get("chapters", [])
    )
    parts = [line1, line2, "", "Chapters:", chapters, ""]
    parts += [f"{sources} {honesty}".strip(), ""] if sources else [honesty, ""]
    parts += [music, "", disclaimer]
    return "\n".join(parts).strip() + "\n"


EP01_CHART_NOTE = (
    "Chart note: the History segment plots the S&P 500 annual total return including "
    "dividends only (no bond series is plotted), while the narration refers to a "
    "stock-and-bond portfolio."
)
EP01_VISUALS_NOTE = (
    "Visuals: code-rendered (Python + Cairo); no AI-generated images or video."
)

# 通用要求：任何一期都必须有
DESCRIPTION_REQUIRED_PATTERNS_GENERIC = (
    (r"(?i)educational", "educational 声明"),
    (r"(?i)simulation", "simulation 声明"),
    (r"(?i)not financial advice", "not financial advice 免责声明"),
    (r"(?i)(ai-generated|synthetic (voice|speech))", "合成语音 / AI 披露"),
)
# EP01 专属要求：只有该期确实引用了历史行情数据（Damodaran / Minneapolis Fed）时才生效
DESCRIPTION_REQUIRED_PATTERNS_EP01 = (
    (r"(?i)s&p 500", "第 6 幕 S&P 500 数据来源"),
    (r"(?i)damodaran", "Damodaran / NYU Stern 来源"),
    (r"(?i)minneapolis", "Minneapolis Fed CPI-U 来源"),
    (r"(?i)(s&p 500[^\n]*only|only[^\n]*s&p 500)",
     "如实标注画面只画了 S&P 500"),
)
DESCRIPTION_REQUIRED_PATTERNS = (
    DESCRIPTION_REQUIRED_PATTERNS_EP01 + DESCRIPTION_REQUIRED_PATTERNS_GENERIC
)


def required_description_patterns(
    kit: dict[str, Any] | None,
) -> tuple[tuple[str, str], ...]:
    """按期决定简介里必须出现的内容。

    EP01 引用了 Damodaran / Minneapolis Fed 的历史数据 => 额外要求标注数据来源与「只画了 S&P 500」；
    不引用历史行情的一期（如纯数学模拟的 EP02）不套用这组要求，避免逼出假声明。
    kit=None 时按最严的一组（EP01）处理，保持历史行为。
    """
    if kit is None:
        return DESCRIPTION_REQUIRED_PATTERNS
    probe = " ".join(kit.get("description_paragraphs", []))
    probe += " " + kit.get("chart_note", "")
    if re.search(r"(?i)s&p 500|damodaran|minneapolis", probe):
        return DESCRIPTION_REQUIRED_PATTERNS
    return DESCRIPTION_REQUIRED_PATTERNS_GENERIC


def validate_description(
    description: str,
    duration_s: float,
    bgm: dict[str, Any] | None = None,
    kit: dict[str, Any] | None = None,
) -> list[str]:
    errors: list[str] = []
    encoded = description.encode("utf-8")
    if len(encoded) > MAX_DESCRIPTION_BYTES:
        errors.append(f"简介 UTF-8 字节数 {len(encoded)} > {MAX_DESCRIPTION_BYTES}")
    lines = description.splitlines()
    if len(lines) < 2 or not lines[0].strip() or not lines[1].strip():
        errors.append("前两行必须是非空钩子摘要")
    else:
        for idx in (0, 1):
            if CHAPTER_RE.match(lines[idx].strip()):
                errors.append(f"第 {idx + 1} 行是章节时间戳，不是钩子摘要")
            elif len(lines[idx].strip()) < 40:
                errors.append(f"第 {idx + 1} 行钩子信息密度过低（< 40 字符）")
    for pattern, label in required_description_patterns(kit):
        if not re.search(pattern, description):
            errors.append(f"简介缺少必需内容：{label}")
    if bgm:
        for key, label in (
            ("title", "BGM 曲名"),
            ("artist", "BGM 作者"),
            ("license", "BGM 许可"),
        ):
            value = str(bgm.get(key, "")).strip()
            if value and value not in description:
                errors.append(f"简介缺少 BGM 授权归属：{label}")
    chapters = []
    for line in lines:
        match = CHAPTER_RE.match(line.strip())
        if match:
            chapters.append(
                {"start_s": _chapter_seconds(match), "label": match.group("label").strip()}
            )
    errors += [f"简介内章节：{e}" for e in validate_chapters(chapters, duration_s)]
    return errors


def validate_srt_cues(cues: list[dict[str, Any]], duration_s: float) -> list[str]:
    errors: list[str] = []
    if not cues:
        errors.append("SRT 没有任何 cue")
        return errors
    for pos, cue in enumerate(cues, start=1):
        if cue["end"] < cue["start"]:
            errors.append(f"cue #{pos} 时间倒序（{cue['start']} -> {cue['end']}）")
        elif cue["end"] == cue["start"]:
            errors.append(f"cue #{pos} 空时间轴（起止相同）")
        if not cue["text"].strip():
            errors.append(f"cue #{pos} 文本为空")
        if pos > 1 and cue["start"] < cues[pos - 2]["end"] - 1e-6:
            errors.append(
                f"cue #{pos} 与上一条重叠（{cues[pos - 2]['end']} > {cue['start']}）"
            )
    if cues[-1]["end"] > duration_s + 1.0:
        errors.append(f"末条字幕结束 {cues[-1]['end']}s 超出视频时长 {duration_s}s")
    return errors


def check_thumbnail(path: Path) -> dict[str, Any]:
    """只做判定，不写文件（压缩由 ensure_thumbnail_upload 负责）。"""
    info: dict[str, Any] = {"path": str(path), "exists": path.is_file()}
    if not path.is_file():
        info["errors"] = ["封面文件不存在"]
        return info
    size_bytes = path.stat().st_size
    dims = image_size(path)
    info.update(
        {
            "bytes": size_bytes,
            "width": dims[0] if dims else None,
            "height": dims[1] if dims else None,
        }
    )
    errors: list[str] = []
    if dims is None:
        errors.append("无法解析封面宽高（非 PNG/JPEG 或文件损坏）")
    else:
        ratio = dims[0] / dims[1]
        info["aspect"] = round(ratio, 4)
        if abs(ratio - THUMBNAIL_ASPECT) > THUMBNAIL_ASPECT_TOL:
            errors.append(f"封面宽高比 {ratio:.4f} 不是 16:9")
    if size_bytes >= MAX_THUMBNAIL_BYTES:
        info["needs_compress"] = True
        errors.append(f"封面 {size_bytes} B >= 2 MB 上限，需要压缩为 thumbnail_upload.jpg")
    else:
        info["needs_compress"] = False
    info["errors"] = errors
    return info


def ensure_thumbnail_upload(path: Path, out_path: Path) -> Path:
    """超限时按高质量 JPEG 压缩另存（延迟导入 Pillow；不下载任何素材）。"""
    from PIL import Image  # 仅压缩路径需要

    image = Image.open(path).convert("RGB")
    for quality in (95, 90, 85, 80, 75, 70):
        image.save(out_path, format="JPEG", quality=quality, optimize=True, progressive=True)
        if out_path.stat().st_size < MAX_THUMBNAIL_BYTES:
            return out_path
    width, height = image.size
    while out_path.stat().st_size >= MAX_THUMBNAIL_BYTES and width > 640:
        width, height = int(width * 0.85), int(height * 0.85)
        resized = image.resize((width, height), Image.LANCZOS)
        resized.save(out_path, format="JPEG", quality=85, optimize=True, progressive=True)
    return out_path


def detect_synthetic_media_field() -> dict[str, Any]:
    """只查本地已安装的 discovery schema（find_spec，不执行模块）；查不到即 unknown。"""
    candidates: list[Path] = []
    env = os.environ.get("TUBEFORGE_YOUTUBE_DISCOVERY")
    if env:
        candidates.append(Path(env).expanduser())
    try:
        spec = importlib.util.find_spec("googleapiclient")
        if spec and spec.submodule_search_locations:
            for loc in spec.submodule_search_locations:
                candidates.append(Path(loc) / "discovery_cache" / "documents" / "youtube.v3.json")
    except Exception:  # noqa: BLE001 - 未安装即 unknown
        pass
    candidates.append(
        Path.home() / ".cache" / "google-api-python-client" / "documents" / "youtube.v3.json"
    )
    for candidate in candidates:
        if not candidate.is_file():
            continue
        try:
            doc = json.loads(candidate.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        props = doc.get("schemas", {}).get("VideoStatus", {}).get("properties", {})
        supported = "containsSyntheticMedia" in props
        return {
            "supported": supported,
            "source": str(candidate),
            "action": "write" if supported else "manual_studio",
        }
    return {
        "supported": None,
        "source": None,
        "action": "manual_studio",
        "note": "本机没有已安装的 YouTube Data API v3 discovery schema（未联网查询）",
    }


# ── 幂等状态 ──────────────────────────────────────────────────────────────────
def state_path_for(episode_dir: Path, override: str | None = None) -> Path:
    return Path(override).expanduser() if override else episode_dir / "upload_state.json"


def load_state(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def save_state(path: Path, state: dict[str, Any]) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def new_state(
    episode_slug: str, video_name: str, md5: str, size_bytes: int, privacy: str
) -> dict[str, Any]:
    def step() -> dict[str, Any]:
        return {"done": False, "at": None}

    return {
        "schema_version": SCHEMA_VERSION,
        "episode": episode_slug,
        "video": {"filename": video_name, "md5": md5, "bytes": size_bytes},
        "video_id": None,
        "privacy": privacy,
        "playlist_id": None,
        "steps": {
            "video": step(),
            "thumbnail": step(),
            "playlist": step(),
            "captions": step(),
        },
        "updated_at": None,
    }


def plan_actions(
    state: dict[str, Any] | None,
    md5: str,
    *,
    force_new: bool = False,
    update_metadata_only: bool = False,
    upload_captions: bool = False,
) -> dict[str, Any]:
    """决定「建新视频 / 只更新元数据 / 断点续跑剩余步骤」。"""
    plan: dict[str, Any] = {
        "create_video": False,
        "update_metadata": False,
        "refuse_new_video": None,
        "steps": [],
        "notes": [],
    }
    full_steps = ["thumbnail", "playlist"] + (["captions"] if upload_captions else [])

    if state and state.get("video", {}).get("md5") == md5 and state.get("video_id"):
        video_id = state["video_id"]
        done = {k: v.get("done", False) for k, v in state.get("steps", {}).items()}
        if force_new:
            plan["create_video"] = True
            plan["steps"] = list(full_steps)
            plan["notes"].append(
                f"--force-new-video：忽略已存在的 video_id={video_id}，将新建视频"
            )
        elif update_metadata_only:
            plan["update_metadata"] = True
            plan["steps"] = ["thumbnail"]
            plan["notes"].append(
                f"只更新 video_id={video_id} 的元数据与封面，不重传视频"
            )
        else:
            plan["refuse_new_video"] = (
                f"同一 MD5 已上传为 video_id={video_id}，拒绝新建视频；"
                "剩余步骤可断点续跑（--force-new-video 强制新建，"
                "--update-metadata-only 只改元数据）"
            )
            plan["steps"] = [s for s in full_steps if not done.get(s, False)]
    else:
        if state and state.get("video", {}).get("md5") not in (None, md5):
            plan["notes"].append(
                "upload_state.json 记录的是另一个 MD5（视频文件已变更），按新视频处理"
            )
        if update_metadata_only:
            plan["refuse_new_video"] = (
                "--update-metadata-only 需要 upload_state.json 中已有 video_id"
            )
        else:
            plan["create_video"] = True
            plan["steps"] = list(full_steps)
    return plan


# ── manifest ──────────────────────────────────────────────────────────────────
class _ManifestAbort(Exception):
    def __init__(self, report: Report) -> None:
        super().__init__("manifest 校验中止")
        self.report = report


def _extract_verified_date(paragraphs: list[str]) -> str:
    for paragraph in paragraphs:
        match = re.search(r"verified\s+(\d{4}-\d{2}-\d{2})", paragraph, re.IGNORECASE)
        if match:
            return match.group(1)
    return ""


def build_manifest(
    episode_dir: Path,
    *,
    privacy: str = "private",
    video_name: str | None = None,
    playlist_title: str = DEFAULT_PLAYLIST_TITLE,
    expect: dict[str, Any] | None = None,
    probe: dict[str, Any] | None = None,
    upload_captions: bool = False,
    allow_thumbnail_write: bool = True,
) -> tuple[dict[str, Any], Report]:
    episode_dir = Path(episode_dir).expanduser().resolve()
    if not episode_dir.is_dir():
        raise UsageError(f"--episode 目录不存在：{episode_dir}")
    expect = {**DEFAULT_EXPECT, **(expect or {})}
    report = Report()
    slug = episode_dir.name
    name = video_name or f"{slug}_final.mp4"
    video_path = episode_dir / name

    report.ok("episode 目录", str(episode_dir))
    name_errors = check_video_name(name)
    if name_errors:
        for err in name_errors:
            report.fail("视频文件名", err)
    else:
        report.ok(
            "视频文件名",
            f"{name}（黑名单 {', '.join(FORBIDDEN_NAME_TOKENS)} 未命中）",
        )
    if not video_path.is_file():
        report.fail("视频文件", f"不存在：{video_path}")
        raise _ManifestAbort(report)
    report.ok("视频文件存在", f"{video_path.stat().st_size} B")

    probe_data = probe if probe is not None else ffprobe(video_path)
    summary = probe_summary(probe_data)
    probe_errors = validate_video_probe(summary, expect)
    if probe_errors:
        for err in probe_errors:
            report.fail("ffprobe", err)
    else:
        video = summary["video"]
        audio = summary["audio"]
        report.ok(
            "ffprobe",
            f"{video['codec_name']} {video['width']}x{video['height']} "
            f"{video['r_frame_rate']} fps + {audio['codec_name']} "
            f"{audio['sample_rate']} Hz {audio['channels']}ch，"
            f"{summary['duration_s']}s，字幕轨 {summary['subtitle_streams']} 条",
        )
    md5 = md5_file(video_path)
    report.ok("视频 MD5", md5)
    duration_s = summary["duration_s"]

    kit_path = episode_dir / "publish_kit.md"
    if not kit_path.is_file():
        report.fail("publish_kit.md", f"不存在：{kit_path}")
        raise _ManifestAbort(report)
    kit = parse_publish_kit(kit_path)
    report.ok("publish_kit.md", f"{kit_path.stat().st_size} B，章节 {len(kit['chapters'])} 条")

    bgm_path = episode_dir / "assets" / "bgm" / "bgm.json"
    bgm: dict[str, Any] = {}
    if bgm_path.is_file():
        bgm = json.loads(bgm_path.read_text(encoding="utf-8"))
        missing = [
            k
            for k in ("title", "artist", "license", "license_url", "track_page_url")
            if not bgm.get(k)
        ]
        if missing:
            for key in missing:
                report.fail("bgm.json", f"缺字段 {key}")
        else:
            report.ok("bgm.json", f"{bgm['title']} / {bgm['artist']} / {bgm['license']}")
    else:
        report.fail("bgm.json", f"不存在：{bgm_path}")

    script_path = episode_dir / "script.md"
    scenes = parse_script_scenes(script_path) if script_path.is_file() else []
    if scenes:
        report.ok("script.md", f"{len(scenes)} 幕")
        starts = [s["start_s"] for s in scenes]
        chapter_starts = [c["start_s"] for c in kit["chapters"]]
        if len(starts) == len(chapter_starts) and any(
            abs(a - b) > 2 for a, b in zip(starts, chapter_starts)
        ):
            report.warn(
                "章节 vs script.md 分幕起点",
                f"script={starts} chapters={chapter_starts}",
            )
        else:
            report.ok("章节 vs script.md 分幕起点", "一致（±2s）")
    else:
        report.warn("script.md", "未找到分幕表，跳过交叉校验")

    log_path = episode_dir / "PRODUCTION_LOG.md"
    production_log: dict[str, Any] = {}
    if log_path.is_file():
        production_log = parse_production_log(log_path)
        note = (
            "提到 soft subtitle track"
            if production_log["mentions_soft_subtitle_track"]
            else "未提字幕轨"
        )
        report.ok("PRODUCTION_LOG.md", f"{production_log['bytes']} B，{note}")
    else:
        report.warn("PRODUCTION_LOG.md", "缺失")

    title = kit["title"]
    if not title.strip():
        report.fail("title", "为空")
    elif len(title) > MAX_TITLE_CHARS:
        report.fail("title", f"{len(title)} 字符 > {MAX_TITLE_CHARS}")
    else:
        report.ok("title", f"{len(title)} 字符：{title}")
    if kit["title_alternatives"]:
        report.ok(
            "A/B 备选标题",
            f"{len(kit['title_alternatives'])} 条（只在 manifest.title_alternatives，不进上传字段）",
        )

    description = compose_description(kit, bgm)
    desc_errors = validate_description(description, duration_s, bgm=bgm, kit=kit)
    if desc_errors:
        for err in desc_errors:
            report.fail("description", err)
    else:
        report.ok(
            "description",
            f"{len(description.encode('utf-8'))} B / 上限 {MAX_DESCRIPTION_BYTES}，"
            f"前两行钩子 + {len(kit['chapters'])} 章节 + 来源 + BGM + 免责/AI 披露",
        )
    chapter_errors = validate_chapters(kit["chapters"], duration_s)
    if chapter_errors:
        for err in chapter_errors:
            report.fail("chapters", err)
    else:
        report.ok(
            "chapters",
            f"{len(kit['chapters'])} 章，首章 00:00，间隔 >= {MIN_CHAPTER_GAP_S}s，"
            f"末章 {kit['chapters'][-1]['start_s']}s < {duration_s}s",
        )

    tags = normalize_tags(kit["tags_raw"])
    tag_errors = validate_tags(tags)
    if tag_errors:
        for err in tag_errors:
            report.fail("tags", err)
    else:
        report.ok(
            "tags",
            f"{len(tags)} 个，字符总和 {sum(len(t) for t in tags)}，"
            f"含引号/逗号估算 {tag_string_estimate(tags)} / 上限 {MAX_TAG_STRING_CHARS}",
        )

    category_id = kit["category_id"]
    if category_id not in ALLOWED_CATEGORY_IDS:
        report.fail("categoryId", f"{category_id!r} 不在 {sorted(ALLOWED_CATEGORY_IDS)} 内")
        category_name = kit["category_name"]
        category_reason = ""
    else:
        category_name = ALLOWED_CATEGORY_IDS[category_id]
        category_reason = CATEGORY_REASONS[category_id]
        report.ok("categoryId", f"{category_id} = {category_name}；理由：{category_reason}")
    report.info(
        "categoryId 核实状态",
        "未用 videoCategories.list 核实（离线）；上传前请人工确认",
    )

    if kit["language"] != "en":
        report.fail(
            "defaultLanguage", f"publish_kit 语言 {kit['language_raw']!r} != English"
        )
    else:
        report.ok("defaultLanguage / defaultAudioLanguage", "en / en")

    if kit["made_for_kids"] is not False:
        report.fail(
            "selfDeclaredMadeForKids",
            f"publish_kit 写的是 {kit['made_for_kids']!r}，本管线只接受 false",
        )
    else:
        report.ok("selfDeclaredMadeForKids", "false")

    if not privacy_allowed(privacy):
        report.fail(
            "privacyStatus",
            f"{privacy!r} 不在 {ALLOWED_PRIVACY} 内（禁止默认 public；"
            f"要公开须同时给 --allow-public）",
        )
    else:
        report.ok("privacyStatus", f"{privacy}（publish_kit 声明 {kit['visibility'] or '未写'}）")

    thumb_name = kit["thumbnail_name"] or "thumbnail.jpg"
    thumb_path = episode_dir / thumb_name
    if not thumb_path.is_file() and (episode_dir / "thumbnail.jpg").is_file():
        thumb_path = episode_dir / "thumbnail.jpg"
    thumb_info = check_thumbnail(thumb_path)
    thumb_upload_path = thumb_path
    if thumb_info["exists"]:
        hard = [e for e in thumb_info["errors"] if "2 MB" not in e]
        for err in hard:
            report.fail("thumbnail", err)
        if thumb_info.get("needs_compress"):
            if not allow_thumbnail_write:
                report.fail("thumbnail", "需要压缩但已禁用写入")
            else:
                out = episode_dir / "thumbnail_upload.jpg"
                try:
                    ensure_thumbnail_upload(thumb_path, out)
                    thumb_upload_path = out
                    report.ok(
                        "thumbnail",
                        f"原图超 2 MB，已压缩为 {out.name}（{out.stat().st_size} B）",
                    )
                except Exception as exc:  # noqa: BLE001
                    report.fail("thumbnail", f"压缩失败：{exc}")
        elif not hard:
            report.ok(
                "thumbnail",
                f"{thumb_path.name} {thumb_info['width']}x{thumb_info['height']} "
                f"{thumb_info['bytes']} B（16:9，< 2 MB，直接上传）",
            )
    else:
        report.fail("thumbnail", f"不存在：{thumb_path}")

    srt_path = episode_dir / "subtitles.srt"
    cues: list[dict[str, Any]] = []
    if srt_path.is_file():
        try:
            cues = parse_srt(srt_path)
            srt_errors = validate_srt_cues(cues, duration_s)
        except UnicodeDecodeError as exc:
            srt_errors = [f"不是合法 UTF-8：{exc}"]
        except ValueError as exc:
            srt_errors = [str(exc)]
        if srt_errors:
            for err in srt_errors:
                report.fail("subtitles.srt", err)
        else:
            report.ok(
                "subtitles.srt",
                f"UTF-8，{len(cues)} 条 cue，无空轴 / 倒序 / 重叠；"
                f"末条结束 {cues[-1]['end']:.3f}s",
            )
    else:
        report.fail("subtitles.srt", f"不存在：{srt_path}")

    if summary["subtitle_streams"]:
        report.info(
            "视频内嵌字幕轨",
            f"{summary['subtitle_streams']} 条 {summary['subtitle_codecs']}（软字幕轨，非烧录）",
        )

    if not playlist_title.strip():
        report.fail("playlist", "播放列表标题为空")
    else:
        report.ok("playlist", f"{playlist_title}（不存在则创建）")

    synthetic = detect_synthetic_media_field()
    if synthetic["supported"] is True:
        report.ok(
            "status.containsSyntheticMedia", f"本地 schema 支持（{synthetic['source']}）"
        )
    elif synthetic["supported"] is False:
        report.warn(
            "status.containsSyntheticMedia",
            "本地 schema 不支持 → 不写入，改走 Studio 手动勾选",
        )
    else:
        report.warn(
            "status.containsSyntheticMedia",
            f"本地无 discovery schema，无法确认 → 不盲写；{synthetic.get('note', '')}",
        )

    manifest: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "generated_by": TOOL_NAME,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "episode": {"slug": slug, "dir": str(episode_dir)},
        "video": {
            "path": str(video_path),
            "filename": name,
            "bytes": video_path.stat().st_size,
            "md5": md5,
            "probe": summary,
        },
        "upload": {
            "snippet": {
                "title": title,
                "description": description,
                "tags": tags,
                "categoryId": category_id,
                "defaultLanguage": kit["language"],
                "defaultAudioLanguage": kit["language"],
            },
            "status": {
                "privacyStatus": privacy,
                "selfDeclaredMadeForKids": False,
            },
        },
        "title_alternatives": kit["title_alternatives"],
        "title_alternatives_note": "仅供人工 A/B 决策；不属于上传字段",
        "chapters": kit["chapters"],
        "category": {
            "id": category_id,
            "name": category_name,
            "reason": category_reason,
            "allowed": sorted(ALLOWED_CATEGORY_IDS),
            "verified_against_videoCategories_list": False,
        },
        "language": {
            "defaultLanguage": kit["language"],
            "defaultAudioLanguage": kit["language"],
            "selfDeclaredMadeForKids": False,
        },
        "disclosure": {
            "narration": "AI-generated voice (synthetic speech)",
            "visuals": "code-rendered (Python + Cairo); no AI-generated images or video",
            "kit_ai_disclosure": kit["ai_disclosure"],
            "contains_synthetic_media_field": synthetic,
        },
        "bgm": {
            "title": bgm.get("title", ""),
            "artist": bgm.get("artist", ""),
            "license": bgm.get("license", ""),
            "license_url": bgm.get("license_url", ""),
            "track_page_url": bgm.get("track_page_url", ""),
            "attribution_required": bgm.get("attribution_required"),
            "sha256": bgm.get("sha256", ""),
            "license_evidence": bgm.get("license_evidence", []),
        },
        "data_sources": {
            "raw": next(
                (p for p in kit["description_paragraphs"] if p.lower().startswith("sources")),
                "",
            ),
            "honesty_note": (
                "第 6 幕画面只画了 S&P 500 年总回报（含股息），未画债券序列；旁白说的是股债组合。"
            ),
            "local_evidence": sorted(
                str(p.relative_to(episode_dir))
                for p in (episode_dir / "qa").glob("*.html")
            ),
            "verified_date": _extract_verified_date(kit["description_paragraphs"]),
        },
        "thumbnail": {
            "source": str(thumb_path),
            "upload_path": str(thumb_upload_path),
            "width": thumb_info.get("width"),
            "height": thumb_info.get("height"),
            "bytes": thumb_info.get("bytes"),
            "needs_compress": thumb_info.get("needs_compress", False),
        },
        "captions": {
            "path": str(srt_path),
            "cues": len(cues),
            "upload_by_default": False,
            "upload_this_run": upload_captions,
            "pros": "上传 SRT 有助 SEO、无障碍与多语种自动翻译。",
            "cons": (
                "若画面已烧录字幕，观众开 CC 会双层重叠；本片画面未烧录（只有软字幕轨），"
                "仍默认关闭，需显式 --upload-captions。"
            ),
        },
        "playlist": {
            "title": playlist_title,
            "create_if_missing": True,
            "note": "首个系列播放列表；上传时按标题查重，不存在才创建",
        },
        "scenes": scenes,
        "production_log": production_log,
        "checks": {
            "errors": report.errors,
            "warnings": report.warnings,
            "passed": sum(1 for s, _, _ in report.checks if s == "ok"),
        },
    }
    return manifest, report


def assert_upload_fields_clean(manifest: dict[str, Any]) -> list[str]:
    """上传字段里只允许 snippet / status，且不得混入 A/B 备选标题。"""
    errors: list[str] = []
    upload = manifest.get("upload", {})
    extra = sorted(set(upload) - {"snippet", "status"})
    if extra:
        errors.append(f"upload 含多余字段：{extra}")
    if "title_alternatives" in upload or "title_alternatives" in upload.get("snippet", {}):
        errors.append("A/B 备选标题混进了上传字段")
    snippet = upload.get("snippet", {})
    for key in (
        "title",
        "description",
        "tags",
        "categoryId",
        "defaultLanguage",
        "defaultAudioLanguage",
    ):
        if key not in snippet:
            errors.append(f"snippet 缺字段 {key}")
    status = upload.get("status", {})
    if not privacy_allowed(status.get("privacyStatus")):
        errors.append(f"privacyStatus 非法：{status.get('privacyStatus')!r}")
    if status.get("selfDeclaredMadeForKids") is not False:
        errors.append("selfDeclaredMadeForKids 必须为 false")
    return errors


# ── API body / quota ──────────────────────────────────────────────────────────
def build_upload_body(
    manifest: dict[str, Any], privacy: str, *, include_status: bool = True
) -> dict[str, Any]:
    """拼 API body。

    include_status=False 时**只发 snippet**：可见性（privacyStatus）保持线上原样。
    「只更新元数据」必须走这条路径 —— 否则会把已经公开的视频改回 private。
    """
    body: dict[str, Any] = {"snippet": dict(manifest["upload"]["snippet"])}
    if not include_status:
        return body
    body["status"] = {
        "privacyStatus": privacy,
        "selfDeclaredMadeForKids": False,
    }
    synthetic = manifest.get("disclosure", {}).get("contains_synthetic_media_field", {})
    if synthetic.get("supported") is True:
        body["status"]["containsSyntheticMedia"] = True
    return body


def read_live_privacy(service: Any, video_id: str) -> str:
    """回读线上真实可见性（只读）；读不到返回空串，不中断主流程。"""
    try:
        resp = service.videos().list(part="status", id=video_id).execute()
    except Exception:
        return ""
    items = resp.get("items") or []
    if not items:
        return ""
    status = items[0].get("status") or {}
    return str(status.get("privacyStatus") or "")


def estimate_quota(plan: dict[str, Any]) -> list[tuple[str, int, str]]:
    rows: list[tuple[str, int, str]] = []
    if plan["create_video"]:
        rows.append(("videos.insert", QUOTA_UNITS["videos.insert"], "视频上传（可续传分块）"))
        rows.append(("videos.list", QUOTA_UNITS["videos.list"], "上传后回读校验"))
    if plan["update_metadata"]:
        rows.append(
            (
                "videos.update",
                QUOTA_UNITS["videos.update"],
                "只更新标题/简介/标签（不写可见性）",
            )
        )
        rows.append(("videos.list", QUOTA_UNITS["videos.list"], "回读线上可见性（只读）"))
    if "thumbnail" in plan["steps"]:
        rows.append(("thumbnails.set", QUOTA_UNITS["thumbnails.set"], "设自定义封面（需已验证账号）"))
    if "playlist" in plan["steps"]:
        rows.append(("playlists.list", QUOTA_UNITS["playlists.list"], "按标题查同名播放列表"))
        rows.append(("playlists.insert", QUOTA_UNITS["playlists.insert"], "不存在才创建"))
        rows.append(("playlistItems.insert", QUOTA_UNITS["playlistItems.insert"], "加入播放列表"))
    if "captions" in plan["steps"]:
        rows.append(("captions.insert", QUOTA_UNITS["captions.insert"], "仅 --upload-captions"))
    return rows


# ── Google 客户端（延迟导入）──────────────────────────────────────────────────
def _google() -> Any:
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
        from googleapiclient.errors import HttpError
        from googleapiclient.http import MediaFileUpload
    except ImportError as exc:
        raise MissingDependency(
            "缺少 google-api-python-client / google-auth-oauthlib（未安装，本脚本不会 pip install）。\n"
            "  离线校验（--build-manifest / --dry-run）不需要它们；\n"
            "  真实上传前请自行安装：pip install -r requirements-upload.txt"
        ) from exc

    class _G:
        pass

    g = _G()
    g.Request = Request
    g.Credentials = Credentials
    g.InstalledAppFlow = InstalledAppFlow
    g.build = build
    g.HttpError = HttpError
    g.MediaFileUpload = MediaFileUpload
    return g


def load_credentials(g: Any, secret_path: Path, token_path: Path, *, interactive: bool) -> Any:
    creds = None
    if token_path.is_file():
        creds = g.Credentials.from_authorized_user_file(str(token_path), SCOPES)
    if creds and creds.valid:
        return creds
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(g.Request())
        write_private(token_path, creds.to_json())
        return creds
    if not interactive:
        raise UsageError("没有可用 token，且未指定 --auth（拒绝静默弹浏览器）")
    if not secret_path.is_file():
        raise UsageError(
            f"找不到 OAuth client secret：{secret_path}\n"
            "  见 channel/MANUAL_STUDIO_STEPS.md 第 1 步（GCP 开通 YouTube Data API v3）"
        )
    flow = g.InstalledAppFlow.from_client_secrets_file(str(secret_path), SCOPES)
    creds = flow.run_local_server(port=0)
    write_private(token_path, creds.to_json())
    return creds


def build_service(g: Any, creds: Any) -> Any:
    return g.build(
        "youtube", "v3", credentials=creds, cache_discovery=False, static_discovery=True
    )


def resumable_upload(g: Any, request: Any, label: str) -> dict[str, Any]:
    response = None
    retries = 0
    while response is None:
        try:
            status, response = request.next_chunk()
            if status is not None:
                print(f"  {label}: {int(status.progress() * 100)}%")
        except g.HttpError as exc:
            if exc.resp.status not in RETRIABLE_STATUS:
                raise
            retries += 1
            if retries > MAX_RETRIES:
                raise
            time.sleep(2**retries)
        except OSError:
            retries += 1
            if retries > MAX_RETRIES:
                raise
            time.sleep(2**retries)
    return response


# ── 子命令 ────────────────────────────────────────────────────────────────────
def _print_header(title: str) -> None:
    print(f"\n=== {title} ===")


def _manifest_from_args(args: argparse.Namespace) -> tuple[dict[str, Any], Report]:
    expect = {
        "width": args.expect_width,
        "height": args.expect_height,
        "vcodec": args.expect_vcodec,
        "acodec": args.expect_acodec,
    }
    probe = None
    if getattr(args, "probe_json", None):
        probe = json.loads(Path(args.probe_json).expanduser().read_text(encoding="utf-8"))
    try:
        return build_manifest(
            Path(args.episode),
            privacy=args.privacy,
            video_name=args.video_name,
            playlist_title=args.playlist_title,
            expect=expect,
            probe=probe,
            upload_captions=args.upload_captions,
        )
    except _ManifestAbort as exc:
        print(exc.report.render())
        for err in exc.report.errors:
            print(f"ERROR: {err}")
        raise SystemExit(1) from exc


def cmd_build_manifest(args: argparse.Namespace, *, print_report: bool = True) -> int:
    manifest, report = _manifest_from_args(args)
    if print_report:
        _print_header("校验结果")
        print(report.render())
    if report.errors:
        print("\n校验失败，未写 manifest：")
        for err in report.errors:
            print(f"ERROR: {err}")
        return 1
    out = (
        Path(args.manifest_out).expanduser()
        if args.manifest_out
        else Path(args.episode).expanduser().resolve() / "publish_manifest.json"
    )
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    except OSError as exc:
        print(f"ERROR: 无法写 manifest：{exc}")
        print("  提示：episode 目录只读时用 --manifest-out <可写路径>")
        return 2
    print(f"\nmanifest 已写入：{out}")
    return 0


def cmd_dry_run(args: argparse.Namespace) -> int:
    manifest, report = _manifest_from_args(args)
    episode_dir = Path(args.episode).expanduser().resolve()
    _print_header("校验结果")
    print(report.render())

    clean_errors = assert_upload_fields_clean(manifest)
    for err in clean_errors:
        print(f"ERROR: upload 字段：{err}")

    state_file = state_path_for(episode_dir, args.state_file)
    state = load_state(state_file)
    plan = plan_actions(
        state,
        manifest["video"]["md5"],
        force_new=args.force_new_video,
        update_metadata_only=args.update_metadata_only,
        upload_captions=args.upload_captions,
    )

    _print_header("幂等 / 防重复")
    print(f"upload_state.json：{state_file}（{'存在' if state else '不存在'}；本次 dry-run 不写）")
    print(f"视频 MD5：{manifest['video']['md5']}")
    if plan["refuse_new_video"]:
        print(f"拒绝新建视频：{plan['refuse_new_video']}")
    for note in plan["notes"]:
        print(f"note: {note}")
    print(f"将新建视频：{plan['create_video']}；只更新元数据：{plan['update_metadata']}")
    print(f"后续步骤：{plan['steps'] or '无'}")

    _print_header("待上传文件")
    for label, path in (
        ("video", manifest["video"]["path"]),
        ("thumbnail", manifest["thumbnail"]["upload_path"]),
        ("captions", manifest["captions"]["path"]),
    ):
        p = Path(path)
        mark = "" if label != "captions" or args.upload_captions else "（本次不上传）"
        size = p.stat().st_size if p.is_file() else -1
        print(f"  {label:9s} {size:>12d} B  {p}{mark}")

    _print_header("videos.insert 请求体（已剔除任何凭证字段）")
    body = scrub(build_upload_body(manifest, args.privacy))
    print(json.dumps(body, ensure_ascii=False, indent=2))

    _print_header("quota 预估（单位未核实，见来源 URL）")
    rows = estimate_quota(plan)
    total = 0
    for op, units, note in rows:
        total += units
        print(f"  {op:20s} {units:>6d}  {note}")
    print(f"  {'合计':20s} {total:>6d}  （默认日配额 {QUOTA_DAILY_DEFAULT}，未核实）")
    print(f"  来源：{QUOTA_SOURCE_URL}")

    _print_header("AI / 合成内容披露")
    synthetic = manifest["disclosure"]["contains_synthetic_media_field"]
    print(
        f"status.containsSyntheticMedia 支持情况：{synthetic['supported']}"
        f"（来源 {synthetic['source']}）"
    )
    print(f"动作：{synthetic['action']}")
    if synthetic["action"] == "manual_studio":
        print("  → 不盲写该字段；请在 YouTube Studio 手动勾选「Altered or synthetic content」。")

    _print_header("字幕取舍")
    print(f"默认上传：否（--upload-captions 开启）；本次：{args.upload_captions}")
    print(f"利：{manifest['captions']['pros']}")
    print(f"弊：{manifest['captions']['cons']}")

    _print_header("凭证状态（只打印路径，不读内容）")
    secret_path, token_path = credential_paths()
    for label, path in (("client_secret", secret_path), ("token", token_path)):
        info = describe_credential(path)
        extra = f" mode={info.get('mode')}" if info.get("mode") else ""
        if info.get("world_readable"):
            extra += " ⚠ 其他用户可读，建议 chmod 600"
        print(f"  {label:13s} exists={info['exists']}{extra}  {info['path']}")

    if not (secret_path.is_file() and token_path.is_file()):
        _print_header("待用户手动完成（无凭证 ⇒ 停在离线校验）")
        print("  1. GCP 项目开通 YouTube Data API v3，创建 OAuth 桌面客户端")
        print(f"  2. 下载 client secret 到 {secret_path}（chmod 600）")
        print("  3. 手机号验证账号（解锁自定义封面）")
        print(
            f"  4. python3 {TOOL_NAME} --episode <EP> --auth  "
            f"（浏览器授权，token 落 {token_path}）"
        )
        print("  5. 详见 channel/MANUAL_STUDIO_STEPS.md")

    if report.errors or clean_errors:
        print("\n校验失败：")
        for err in report.errors + clean_errors:
            print(f"ERROR: {err}")
        return 1
    print("\n结论：离线校验通过；本次未发起任何网络请求，未创建 / 修改 upload_state.json。")
    return 0


def cmd_auth(args: argparse.Namespace) -> int:
    g = _google()
    secret_path, token_path = credential_paths()
    load_credentials(g, secret_path, token_path, interactive=True)
    print(f"token 已写入：{token_path}（内容不打印）")
    return 0


def cmd_upload(args: argparse.Namespace) -> int:
    g = _google()
    manifest, report = _manifest_from_args(args)
    if report.errors:
        for err in report.errors:
            print(f"ERROR: {err}")
        return 1
    episode_dir = Path(args.episode).expanduser().resolve()
    state_file = state_path_for(episode_dir, args.state_file)
    state = load_state(state_file)
    md5 = manifest["video"]["md5"]
    plan = plan_actions(
        state,
        md5,
        force_new=args.force_new_video,
        update_metadata_only=args.update_metadata_only,
        upload_captions=args.upload_captions,
    )
    if not plan["create_video"] and not plan["update_metadata"] and not plan["steps"]:
        print(f"ERROR: {plan['refuse_new_video'] or '没有可执行步骤'}")
        return 1
    if plan["refuse_new_video"]:
        print(f"note: {plan['refuse_new_video']}")

    secret_path, token_path = credential_paths()
    creds = load_credentials(g, secret_path, token_path, interactive=False)
    service = build_service(g, creds)
    body = build_upload_body(manifest, args.privacy)

    if state is None:
        state = new_state(
            manifest["episode"]["slug"],
            manifest["video"]["filename"],
            md5,
            manifest["video"]["bytes"],
            args.privacy,
        )

    def touch(step: str) -> None:
        state["steps"][step] = {"done": True, "at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
        state["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        save_state(state_file, state)

    if plan["create_video"]:
        media = g.MediaFileUpload(
            manifest["video"]["path"],
            mimetype="video/mp4",
            chunksize=8 * 1024 * 1024,
            resumable=True,
        )
        request = service.videos().insert(part="snippet,status", body=body, media_body=media)
        response = resumable_upload(g, request, "视频")
        video_id = response.get("id")
        if not video_id:
            print(f"ERROR: 上传返回异常：{scrub(response)}")
            return 1
        state["video_id"] = video_id
        state["privacy"] = args.privacy
        touch("video")
        print(f"视频已上传：video_id={video_id}")
    elif plan["update_metadata"]:
        video_id = state["video_id"]
        # 只发 snippet：不写 status ⇒ 线上可见性保持不变（已公开不会被改回 private）
        update_body = build_upload_body(manifest, args.privacy, include_status=False)
        service.videos().update(part="snippet", body={"id": video_id, **update_body}).execute()
        live_privacy = read_live_privacy(service, video_id)
        state["privacy"] = live_privacy or state.get("privacy", "")
        touch("video")
        print(
            f"元数据已更新：video_id={video_id}"
            f"（可见性未改动，线上仍为 {live_privacy or '未知'}）"
        )

    video_id = state.get("video_id")
    if not video_id:
        print("ERROR: 没有 video_id，停止后续步骤")
        return 1

    if "thumbnail" in plan["steps"]:
        thumb = manifest["thumbnail"]["upload_path"]
        mime = "image/png" if str(thumb).lower().endswith(".png") else "image/jpeg"
        service.thumbnails().set(
            videoId=video_id, media_body=g.MediaFileUpload(thumb, mimetype=mime)
        ).execute()
        touch("thumbnail")
        print("封面已设置")

    if "playlist" in plan["steps"]:
        title = manifest["playlist"]["title"]
        playlist_id = None
        page = None
        while playlist_id is None:
            resp = (
                service.playlists()
                .list(part="snippet", mine=True, maxResults=50, pageToken=page)
                .execute()
            )
            for item in resp.get("items", []):
                if item["snippet"]["title"] == title:
                    playlist_id = item["id"]
                    break
            page = resp.get("nextPageToken")
            if playlist_id is None and not page:
                created = service.playlists().insert(
                    part="snippet,status",
                    body={
                        "snippet": {
                            "title": title,
                            "description": manifest["playlist"]["note"],
                        },
                        "status": {"privacyStatus": args.privacy},
                    },
                ).execute()
                playlist_id = created["id"]
        service.playlistItems().insert(
            part="snippet",
            body={
                "snippet": {
                    "playlistId": playlist_id,
                    "resourceId": {"kind": "youtube#video", "videoId": video_id},
                }
            },
        ).execute()
        state["playlist_id"] = playlist_id
        touch("playlist")
        print(f"播放列表已就绪：{title}（{playlist_id}）")

    if "captions" in plan["steps"]:
        service.captions().insert(
            part="snippet",
            body={
                "snippet": {
                    "videoId": video_id,
                    "language": manifest["language"]["defaultLanguage"],
                    "name": "English",
                }
            },
            media_body=g.MediaFileUpload(
                manifest["captions"]["path"],
                mimetype="application/octet-stream",
                resumable=True,
            ),
        ).execute()
        touch("captions")
        print("字幕已上传")

    print(f"\nupload_state.json 已更新：{state_file}")
    return 0


def load_channel_branding(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise UsageError(f"找不到 {path}（先按 channel/channel_profile.md 填好再跑）")
    data = json.loads(path.read_text(encoding="utf-8"))
    description = data.get("description", "")
    if len(description) > 1000:
        raise UsageError(f"频道简介 {len(description)} 字符 > 1000")
    keywords = data.get("keywords", [])
    if isinstance(keywords, list):
        keyword_string = " ".join(str(k).strip() for k in keywords if str(k).strip())
    else:
        keyword_string = str(keywords)
    if len(keyword_string) > 500:
        raise UsageError(f"频道关键词串 {len(keyword_string)} 字符 > 500")
    return {
        "description": description,
        "keywords_string": keyword_string,
        "defaultLanguage": data.get("defaultLanguage", "en"),
        "country": data.get("country", ""),
    }


def cmd_apply_channel_branding(args: argparse.Namespace) -> int:
    branding_path = Path(args.channel_branding).expanduser()
    desired = load_channel_branding(branding_path)
    print(f"来源：{branding_path}")
    print(f"  description（{len(desired['description'])} 字符）")
    print(f"  keywords（{len(desired['keywords_string'])} 字符）")
    print(f"  defaultLanguage={desired['defaultLanguage']}  country={desired['country']}")

    schema = detect_synthetic_media_field()
    schema_ok = schema["supported"] is not None
    if not args.confirm_channel_write:
        print("\n默认只打印 diff，不写入（需要 --confirm-channel-write 才写）。")
    if not schema_ok:
        print("本机无本地 discovery schema，无法确认字段可写性 ⇒ 写入已禁用（fail-closed）。")
        print("请在 YouTube Studio 手动填：频道简介 / 关键词 / 默认语言 / 国家。")
        return 0

    g = _google()
    secret_path, token_path = credential_paths()
    creds = load_credentials(g, secret_path, token_path, interactive=False)
    service = build_service(g, creds)
    current = service.channels().list(part="brandingSettings,snippet", mine=True).execute()
    items = current.get("items", [])
    if not items:
        print("ERROR: 没有可管理的频道")
        return 1
    channel = items[0]
    channel_settings = channel.get("brandingSettings", {}).get("channel", {})
    now = {
        "description": channel_settings.get("description", ""),
        "keywords": channel_settings.get("keywords", ""),
    }
    for field_name in ("description", "keywords"):
        want = (
            desired["description"] if field_name == "description" else desired["keywords_string"]
        )
        have = now[field_name]
        print(f"\n[{field_name}] {'相同' if have == want else '将变更'}")
        print(f"  线上：{have[:200]}{'…' if len(have) > 200 else ''}")
        print(f"  目标：{want[:200]}{'…' if len(want) > 200 else ''}")
    print("\ndefaultLanguage / country：API 可写性未核实 ⇒ 一律留给 Studio 手动设置。")
    if not args.confirm_channel_write:
        return 0
    service.channels().update(
        part="brandingSettings",
        body={
            "id": channel["id"],
            "brandingSettings": {
                "channel": {
                    "description": desired["description"],
                    "keywords": desired["keywords_string"],
                }
            },
        },
    ).execute()
    print("已写入 brandingSettings.channel.description / keywords")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="publish_youtube.py",
        description="YouTube 发布流水线（默认离线；上传需显式 --upload）",
    )
    parser.add_argument("--episode", required=True, help="EP 目录（绝对或相对路径）")
    parser.add_argument(
        "--build-manifest", action="store_true", help="写 publish_manifest.json"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="全量校验 + 打印 payload / quota / 待上传文件清单",
    )
    parser.add_argument(
        "--auth", action="store_true", help="浏览器 OAuth，token 落 ~/.config/tubeforge/"
    )
    parser.add_argument(
        "--upload", action="store_true", help="真实上传（视频 → 封面 → 播放列表 → 字幕）"
    )
    parser.add_argument("--privacy", default="private",
                        help=f"{'/'.join(ALLOWED_PRIVACY)}（public 需同时给 --allow-public）")
    parser.add_argument(
        "--allow-public",
        action="store_true",
        help="配合 --privacy public 使用：允许把新视频直接上传为公开（默认禁止）",
    )
    parser.add_argument("--update-metadata-only", action="store_true")
    parser.add_argument("--force-new-video", action="store_true")
    parser.add_argument(
        "--upload-captions", action="store_true", help="上传 SRT（默认关闭）"
    )
    parser.add_argument(
        "--apply-channel-branding",
        action="store_true",
        help="频道简介/关键词 diff（默认只打印，不写入）",
    )
    parser.add_argument(
        "--confirm-channel-write", action="store_true", help="配合上一项才真正写入"
    )
    parser.add_argument("--channel-branding", default="channel/channel_branding.json")
    parser.add_argument("--manifest-out", help="manifest 输出路径（EP 目录只读时用）")
    parser.add_argument(
        "--state-file", help="upload_state.json 路径（默认 <EP>/upload_state.json）"
    )
    parser.add_argument("--video-name", help="视频文件名（默认 <EP 目录名>_final.mp4）")
    parser.add_argument("--playlist-title", default=DEFAULT_PLAYLIST_TITLE)
    parser.add_argument("--expect-width", type=int, default=DEFAULT_EXPECT["width"])
    parser.add_argument("--expect-height", type=int, default=DEFAULT_EXPECT["height"])
    parser.add_argument("--expect-vcodec", default=DEFAULT_EXPECT["vcodec"])
    parser.add_argument("--expect-acodec", default=DEFAULT_EXPECT["acodec"])
    parser.add_argument(
        "--probe-json",
        help="离线注入 ffprobe 结果（JSON 文件）；不传则对视频真跑 ffprobe",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    global _ALLOW_PUBLIC
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.privacy not in ALLOWED_PRIVACY and not (
        args.allow_public and args.privacy in EXTENDED_PRIVACY
    ):
        parser.error(
            f"--privacy {args.privacy!r} 不在 {ALLOWED_PRIVACY} 内"
            f"（public 需同时给 --allow-public）"
        )
    _ALLOW_PUBLIC = bool(args.allow_public)
    if not (
        args.build_manifest
        or args.dry_run
        or args.auth
        or args.upload
        or args.apply_channel_branding
    ):
        parser.error(
            "至少给一个动作：--build-manifest / --dry-run / --auth / --upload / "
            "--apply-channel-branding"
        )
    try:
        if args.apply_channel_branding:
            return cmd_apply_channel_branding(args)
        if args.auth:
            rc = cmd_auth(args)
            if rc or not args.upload:
                return rc
        if args.upload:
            return cmd_upload(args)
        rc = 0
        if args.build_manifest:
            rc = cmd_build_manifest(args, print_report=not args.dry_run)
            if rc:
                return rc
        if args.dry_run:
            rc = cmd_dry_run(args)
        return rc
    except UsageError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
