#!/usr/bin/env python3
"""频道包装图：纯代码渲染（Pillow），不下载任何素材、不联网。

产物（默认写到 channel/）：
  avatar_800x800.png            800x800 头像（主体与文字全部落在圆形裁切安全半径内）
  avatar_circle_preview.png     圆形裁切预览（红圈 = 裁切边界）
  banner_2560x1440.png          2560x1440 横幅（主视觉 + 标语都在 1546x423 安全区内）
  banner_safe_area_preview.png  安全区验收图（红线 = 安全区）

用法：
  python3 src/generate_channel_art.py --name "CHANNEL NAME" --tagline "..."

频道简介 / 关键词的 API 写入不在这里：见 src/publish_youtube.py --apply-channel-branding
（默认只打印 diff，不写入线上）。
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BG = "#0F1117"
GRID = "#1E222D"
GREEN = "#00E676"
RED = "#FF5252"
CYAN = "#38BDF8"
WHITE = "#F8FAFC"
GOLD = "#FFD54F"
PANEL = "#151924"
PREVIEW_BG = "#3A3F4B"

AVATAR_SIZE = 800
AVATAR_CROP_RADIUS = 400
AVATAR_CONTENT_RADIUS = 340  # 内容安全半径（比裁切半径留 60 px 余量）
BANNER_W, BANNER_H = 2560, 1440
SAFE_W, SAFE_H = 1546, 423
SAFE_X0 = (BANNER_W - SAFE_W) // 2
SAFE_Y0 = (BANNER_H - SAFE_H) // 2

FONT_BOLD_CANDIDATES = (
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
)
FONT_REGULAR_CANDIDATES = (
    "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
)

DEFAULT_NAME = "CHANNEL NAME"
DEFAULT_TAGLINE = "Data simulations · visual quant · counter-intuitive money math"


def _font_path(candidates: tuple[str, ...]) -> str:
    for candidate in candidates:
        if Path(candidate).is_file():
            return candidate
    raise SystemExit(f"找不到可用字体：{candidates}")


def _load_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def _fit_font(
    draw: ImageDraw.ImageDraw,
    text: str,
    path: str,
    max_w: int,
    max_h: int,
    start: int,
    min_size: int = 16,
) -> tuple[ImageFont.FreeTypeFont, tuple[int, int]]:
    size = start
    while size >= min_size:
        font = _load_font(path, size)
        left, top, right, bottom = draw.textbbox((0, 0), text, font=font)
        width, height = right - left, bottom - top
        if width <= max_w and height <= max_h:
            return font, (width, height)
        size -= 2
    raise SystemExit(f"文字放不下：{text!r}（max {max_w}x{max_h}）")


def _draw_text(
    draw: ImageDraw.ImageDraw,
    xy: tuple[float, float],
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: str,
) -> None:
    """按字形 bbox 的左上角定位（Pillow 默认按字体原点画，会整体下移）。"""
    left, top, _, _ = draw.textbbox((0, 0), text, font=font)
    draw.text((xy[0] - left, xy[1] - top), text, font=font, fill=fill)


def _curve(kind: str, box: tuple[float, float, float, float], n: int = 240) -> list[tuple[float, float]]:
    """两条同起点、相反路径的曲线（EP01 主题：同样的起点，顺序相反结果相反）。"""
    x0, y0, x1, y1 = box
    points: list[tuple[float, float]] = []
    for i in range(n + 1):
        t = i / n
        if kind == "bull":
            if t <= 0.75:
                y = 0.55 + 0.40 * math.sin((t / 0.75) * math.pi / 2)
            else:
                y = 0.95 - 0.15 * ((t - 0.75) / 0.25) ** 1.5
        else:
            if t <= 0.35:
                y = 0.55 - 0.37 * math.sin((t / 0.35) * math.pi / 2)
            else:
                y = 0.18 + 0.44 * ((t - 0.35) / 0.65) ** 1.6
        points.append((x0 + t * (x1 - x0), y1 - y * (y1 - y0)))
    return points


def _draw_emblem(
    draw: ImageDraw.ImageDraw,
    box: tuple[float, float, float, float],
    *,
    line_w: int,
    dot_r: int,
    with_panel: bool = True,
) -> None:
    x0, y0, x1, y1 = box
    if with_panel:
        draw.rounded_rectangle([x0, y0, x1, y1], radius=int((x1 - x0) * 0.12), fill=PANEL)
    pad = (x1 - x0) * 0.10
    inner = (x0 + pad, y0 + pad, x1 - pad, y1 - pad)
    axis_y = inner[1] + (inner[3] - inner[1]) * 0.55
    draw.line([(inner[0], axis_y), (inner[2], axis_y)], fill=GRID, width=max(2, line_w // 3))
    for kind, color in (("bear", RED), ("bull", GREEN)):
        draw.line(_curve(kind, inner), fill=color, width=line_w, joint="curve")
    start = _curve("bull", inner)[0]
    draw.ellipse(
        [start[0] - dot_r, start[1] - dot_r, start[0] + dot_r, start[1] + dot_r], fill=WHITE
    )
    for kind, color in (("bull", GREEN), ("bear", RED)):
        end = _curve(kind, inner)[-1]
        draw.ellipse(
            [end[0] - dot_r, end[1] - dot_r, end[0] + dot_r, end[1] + dot_r], fill=color
        )


def _monogram(name: str) -> str:
    words = [w for w in name.replace("-", " ").split() if w]
    if not words:
        return "?"
    if len(words) == 1:
        return words[0][:2].upper()
    return "".join(w[0] for w in words[:3]).upper()


def _grid(draw: ImageDraw.ImageDraw, width: int, height: int, step: int) -> None:
    for x in range(0, width, step):
        draw.line([(x, 0), (x, height)], fill=GRID, width=1)
    for y in range(0, height, step):
        draw.line([(0, y), (width, y)], fill=GRID, width=1)


def _max_content_radius(layer: Image.Image, center: tuple[float, float]) -> float:
    alpha = layer.getchannel("A")
    pixels = alpha.load()
    width, height = alpha.size
    cx, cy = center
    best = 0.0
    for y in range(height):
        row_best = 0.0
        for x in range(width):
            if pixels[x, y] > 8:
                d = math.hypot(x - cx, y - cy)
                if d > row_best:
                    row_best = d
        if row_best > best:
            best = row_best
    return best


def render_avatar(
    name: str, outdir: Path, scale: int = 3, initials: str | None = None
) -> dict[str, float]:
    size = AVATAR_SIZE * scale
    decor = Image.new("RGB", (size, size), BG)
    decor_draw = ImageDraw.Draw(decor)
    _grid(decor_draw, size, size, 80 * scale)

    content = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(content)
    cx, cy = size / 2, size / 2
    emblem_half = 170 * scale
    mono = initials if initials is not None else _monogram(name)
    emblem_cy = 340 * scale if mono else cy
    _draw_emblem(
        draw,
        (cx - emblem_half, emblem_cy - emblem_half, cx + emblem_half, emblem_cy + emblem_half),
        line_w=7 * scale,
        dot_r=9 * scale,
    )

    if mono:
        text_cy = 640 * scale
        text_bottom = text_cy + 70 * scale
        dy = text_bottom - cy
        chord_half = math.sqrt(max(AVATAR_CONTENT_RADIUS**2 - (dy / scale) ** 2, 1.0)) * scale
        max_text_w = int(2 * chord_half * 0.92)
        font_path = _font_path(FONT_BOLD_CANDIDATES)
        font, (text_w, text_h) = _fit_font(
            draw, mono, font_path, max_text_w, 140 * scale, 120 * scale
        )
        _draw_text(draw, (cx - text_w / 2, text_cy - text_h / 2), mono, font, WHITE)

    merged = Image.alpha_composite(decor.convert("RGBA"), content).convert("RGB")
    avatar = merged.resize((AVATAR_SIZE, AVATAR_SIZE), Image.LANCZOS)
    avatar.save(outdir / "avatar_800x800.png")

    content_small = content.resize((AVATAR_SIZE, AVATAR_SIZE), Image.LANCZOS)
    radius = _max_content_radius(content_small, (AVATAR_SIZE / 2, AVATAR_SIZE / 2))

    mask_hi = Image.new("L", (AVATAR_SIZE * 4, AVATAR_SIZE * 4), 0)
    ImageDraw.Draw(mask_hi).ellipse(
        [0, 0, AVATAR_SIZE * 4 - 1, AVATAR_SIZE * 4 - 1], fill=255
    )
    mask = mask_hi.resize((AVATAR_SIZE, AVATAR_SIZE), Image.LANCZOS)
    preview = Image.new("RGB", (AVATAR_SIZE, AVATAR_SIZE), PREVIEW_BG)
    preview.paste(avatar, (0, 0), mask)
    ring = Image.new("RGBA", (AVATAR_SIZE, AVATAR_SIZE), (0, 0, 0, 0))
    ImageDraw.Draw(ring).ellipse(
        [1, 1, AVATAR_SIZE - 2, AVATAR_SIZE - 2], outline=RED, width=3
    )
    preview = Image.alpha_composite(preview.convert("RGBA"), ring).convert("RGB")
    preview.save(outdir / "avatar_circle_preview.png")
    return {"content_radius": radius, "limit": float(AVATAR_CONTENT_RADIUS)}


def render_banner(name: str, tagline: str, outdir: Path, scale: int = 2) -> dict[str, object]:
    width, height = BANNER_W * scale, BANNER_H * scale
    decor = Image.new("RGB", (width, height), BG)
    decor_draw = ImageDraw.Draw(decor)
    _grid(decor_draw, width, height, 80 * scale)
    # 安全区外的装饰曲线（很暗，不抢主视觉）
    for kind, color in (("bull", "#141A22"), ("bear", "#191518")):
        decor_draw.line(
            _curve(kind, (0, height * 0.12, width, height * 0.92)),
            fill=color,
            width=6 * scale,
            joint="curve",
        )

    content = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(content)
    sx0, sy0 = SAFE_X0 * scale, SAFE_Y0 * scale
    safe_w, safe_h = SAFE_W * scale, SAFE_H * scale

    emblem = 300 * scale
    ex0 = sx0 + 40 * scale
    ey0 = sy0 + (safe_h - emblem) // 2
    _draw_emblem(
        draw,
        (ex0, ey0, ex0 + emblem, ey0 + emblem),
        line_w=6 * scale,
        dot_r=8 * scale,
    )

    text_x = ex0 + emblem + 40 * scale
    max_text_w = sx0 + safe_w - 40 * scale - text_x
    bold_path = _font_path(FONT_BOLD_CANDIDATES)
    reg_path = _font_path(FONT_REGULAR_CANDIDATES)
    name_font, (name_w, name_h) = _fit_font(
        draw, name, bold_path, max_text_w, 170 * scale, 150 * scale
    )
    tag_font, (tag_w, tag_h) = _fit_font(
        draw, tagline, reg_path, max_text_w, 60 * scale, 46 * scale
    )
    rule_h = 6 * scale
    gap = 26 * scale
    block_h = name_h + gap + rule_h + gap + tag_h
    top = sy0 + max(0, (safe_h - block_h) // 2)
    _draw_text(draw, (text_x, top), name, name_font, WHITE)
    rule_y = top + name_h + gap
    draw.rectangle(
        [text_x, rule_y, text_x + min(name_w, max_text_w), rule_y + rule_h], fill=GOLD
    )
    _draw_text(draw, (text_x, rule_y + rule_h + gap), tagline, tag_font, CYAN)

    merged = Image.alpha_composite(decor.convert("RGBA"), content).convert("RGB")
    banner = merged.resize((BANNER_W, BANNER_H), Image.LANCZOS)
    banner.save(outdir / "banner_2560x1440.png")

    bbox = content.getchannel("A").getbbox()
    content_small = content.resize((BANNER_W, BANNER_H), Image.LANCZOS)
    bbox_small = content_small.getchannel("A").getbbox()

    preview = banner.copy()
    pdraw = ImageDraw.Draw(preview)
    pdraw.rectangle(
        [SAFE_X0, SAFE_Y0, SAFE_X0 + SAFE_W, SAFE_Y0 + SAFE_H], outline=RED, width=4
    )
    label_font = _load_font(_font_path(FONT_BOLD_CANDIDATES), 28)
    pdraw.text(
        (SAFE_X0, SAFE_Y0 - 40),
        f"SAFE AREA {SAFE_W}x{SAFE_H}",
        font=label_font,
        fill=RED,
    )
    preview.save(outdir / "banner_safe_area_preview.png")
    return {
        "content_bbox": bbox_small,
        "safe_area": (SAFE_X0, SAFE_Y0, SAFE_X0 + SAFE_W, SAFE_Y0 + SAFE_H),
        "raw_bbox": bbox,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="渲染频道头像 / 横幅（纯代码，不下载素材）")
    parser.add_argument("--name", default=DEFAULT_NAME, help="频道名占位（选定后重渲）")
    parser.add_argument(
        "--initials",
        default=None,
        help="头像字母；默认取频道名首字母，传空串则只画图形（不印字）",
    )
    parser.add_argument("--tagline", default=DEFAULT_TAGLINE)
    # 图片不入库（rules 六）：默认输出到 workspace cache，不往仓库里写 PNG
    _default_outdir = (
        Path(__file__).resolve().parents[1].parent / "cache" / "tubeforge" / "channel_art"
    )
    parser.add_argument("--outdir", default=str(_default_outdir))
    parser.add_argument(
        "--no-self-check", action="store_true", help="跳过安全区 / 圆形裁切自检"
    )
    args = parser.parse_args(argv)

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    avatar_stats = render_avatar(args.name, outdir, initials=args.initials)
    banner_stats = render_banner(args.name, args.tagline, outdir)

    print(f"name    : {args.name}")
    print(f"tagline : {args.tagline}")
    print(f"outdir  : {outdir.resolve()}")
    print(
        f"avatar  : 内容最大半径 {avatar_stats['content_radius']:.1f} px "
        f"（安全上限 {avatar_stats['limit']:.0f} px，裁切半径 {AVATAR_CROP_RADIUS} px）"
    )
    bbox = banner_stats["content_bbox"]
    safe = banner_stats["safe_area"]
    print(f"banner  : 内容 bbox {bbox}，安全区 {safe}")

    if args.no_self_check:
        return 0

    failures = []
    if avatar_stats["content_radius"] > avatar_stats["limit"]:
        failures.append(
            f"头像内容半径 {avatar_stats['content_radius']:.1f} > 安全上限 {avatar_stats['limit']:.0f}"
        )
    if bbox is None:
        failures.append("横幅内容为空")
    else:
        left, upper, right, lower = bbox
        if left < safe[0] or upper < safe[1] or right > safe[2] or lower > safe[3]:
            failures.append(f"横幅内容 {bbox} 超出安全区 {safe}")
    for failure in failures:
        print(f"FAIL: {failure}", file=sys.stderr)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
