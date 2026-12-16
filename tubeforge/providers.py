"""外部能力：只有接口 + dry-run stub。**永不执行**，只产出可复制命令文本。

命令形状来源：~/.agents/skills/mmx-cli 与 mmx-cli/h3-video 的 SKILL.md（2026-12-16 只读），
**本工程未实测**。真实调用必须由用户当轮明确授权，且本工程没有真实后端。
"""

from __future__ import annotations

import os
from pathlib import Path

from .config import Config
from .models import Metadata, ProviderPlan, Script, Storyboard, Topic
from .script import count_chars

PAID_ENV = "TUBEFORGE_ENABLE_PAID_CALLS"
NO_BACKEND_NOTE = "本工程不联网、不调付费 API、不生成媒体；这里只有命令文本。"


class PaidCallNotAuthorized(RuntimeError):
    """付费调用未获当轮授权。"""


class NoBackendImplemented(RuntimeError):
    """真实后端未实现（本工程刻意不做）。"""


def paid_gate_open(approve_paid: bool) -> bool:
    """付费闸门：CLI 显式批准 + 环境变量双保险（默认关闭）。"""
    return bool(approve_paid) and os.environ.get(PAID_ENV) == "1"


def execute(plan: ProviderPlan, *, approve_paid: bool = False) -> None:
    """真实执行入口 —— 永远抛异常。闸门结构保留，能力未实现。"""
    if plan.paid and not paid_gate_open(approve_paid):
        raise PaidCallNotAuthorized(
            f"步骤 {plan.step}（{plan.provider}）是付费调用，未获授权："
            f"需 --approve-paid 且 {PAID_ENV}=1，且仍需用户当轮明确授权。"
        )
    raise NoBackendImplemented(f"步骤 {plan.step}（{plan.provider}）没有真实后端。{NO_BACKEND_NOTE}")


def build_prompts(
    topic: Topic, script: Script, storyboard: Storyboard, metadata: Metadata
) -> dict[str, str]:
    """生成提示词 / 旁白文本（**模板 + 原文**，不替用户编内容）。"""
    prompts: dict[str, str] = {}
    draft_lines = [f"## {s.heading}\n{s.text}" for s in script.sections]
    prompts["script_expand.md"] = "\n".join(
        [
            "# 脚本扩写提示词（待人工确认后才用）",
            "",
            "角色：你是本频道的脚本写手。",
            "要求：",
            "1. 只扩写下列草稿，**不新增任何未核实的事实、数字、引用**；",
            "2. 保留每段的顺序与标题；缺信息的地方写【待补】而不是猜；",
            "3. 输出纯文本，按 ## 标题分段。",
            "",
            f"选题：{topic.title}",
            f"角度：{topic.angle or '未确定'}",
            f"受众：{topic.audience or '未确定'}",
            "",
            *draft_lines,
            "",
        ]
    )
    narration = "\n\n".join(f"[{sc.heading}]\n{sc.text}" for sc in storyboard.scenes)
    prompts["voiceover.txt"] = narration + "\n"
    for sc in storyboard.scenes:
        prompts[f"scene_{sc.id}.txt"] = "\n".join(
            [
                f"# 场景 {sc.id}：{sc.heading}",
                "",
                "【待补：画面描述】按下面这段旁白写画面，须与旁白一致。",
                "【待补：风格】频道视觉风格未确定，由用户给定。",
                "禁止：真实人物肖像 / 品牌标识 / 可识别的真实地点门牌 / 画面内出现未核实数字。",
                "",
                "旁白：",
                sc.text,
                "",
            ]
        )
    prompts["thumbnail.txt"] = "\n".join(
        [
            "# 封面提示词（brief，不是成品）",
            "",
            f"标题：{metadata.title}",
            "【待补：主体与构图】",
            "【待补：风格】",
            "禁止：真实人物肖像 / 未核实数字 / 夸大承诺式文案。",
            "注意：封面由 AI 生成时，按 YouTube 披露规则可能需要标 AI use（见 manu/memory/platform_rules.md）。",
            "",
        ]
    )
    return prompts


def _r(run_dir: Path, rel: str) -> str:
    return str(run_dir / rel)


def build_generation_plan(
    storyboard: Storyboard,
    cfg: Config,
    run_dir: Path,
    media_mode: str = "ai",
    with_video: bool = False,
) -> list[ProviderPlan]:
    """产出**计划中**的外部调用清单（不执行）。media_mode=manual ⇒ 零付费调用。"""
    if media_mode not in ("ai", "manual"):
        raise ValueError(f"media_mode 必须是 ai / manual，当前 {media_mode!r}")
    plans: list[ProviderPlan] = []
    total_chars = sum(count_chars(sc.text) for sc in storyboard.scenes)

    if media_mode == "manual":
        for step, note in (
            ("script", "脚本由用户自己写 / 扩写"),
            ("voiceover", "配音由用户自己录或用外部工具"),
            ("visuals", "画面由用户自己准备"),
            ("assembly", "合成由用户自己做（本工程不出片）"),
            ("thumbnail", "封面由用户自己做"),
            ("analytics", "复盘数据由用户从 YouTube Studio 看"),
        ):
            plans.append(
                ProviderPlan(
                    step=step,
                    provider="manual",
                    command="",
                    paid=False,
                    requires_authorization=False,
                    note=note + "；未计划任何付费调用。",
                )
            )
        return plans

    plans.append(
        ProviderPlan(
            step="script",
            provider="mmx-text",
            command=(
                "mmx text chat --message "
                + '"user:$(cat ' + _r(run_dir, "prompts/script_expand.md") + ')"'
                + " --output json --quiet"
            ),
            paid=True,
            requires_authorization=True,
            price_key="llm_per_1k_tokens",
            units=round(total_chars / 1000.0, 3),
            note="命令形状来自 mmx-cli skill 文档，**未在本工程实测**；字数当 token 数只是近似。",
        )
    )
    plans.append(
        ProviderPlan(
            step="voiceover",
            provider="mmx-speech",
            command=(
                "mmx speech synthesize --text-file "
                + _r(run_dir, "prompts/voiceover.txt")
                + " --out "
                + _r(run_dir, "media/voiceover.mp3")
                + " --subtitles"
            ),
            paid=True,
            requires_authorization=True,
            price_key="tts_per_1k_chars",
            units=round(total_chars / 1000.0, 3),
            note="音色 / 模型参数未核实；--subtitles 产出的字幕格式未核实。",
        )
    )
    for sc in storyboard.scenes:
        plans.append(
            ProviderPlan(
                step="visuals",
                provider="mmx-image",
                command=(
                    "mmx image generate --model MiniMax-H3-Image --prompt "
                    + '"$(cat ' + _r(run_dir, f"prompts/scene_{sc.id}.txt") + ')"'
                    + " --aspect-ratio 16:9 --area 2K --n 1 --out "
                    + _r(run_dir, f"media/scene_{sc.id}.jpg")
                ),
                paid=True,
                requires_authorization=True,
                price_key="image_per_image",
                units=1.0,
                note=f"场景 {sc.id}；一次一张（n=1）；多张落盘参数未核实。",
            )
        )
        if with_video:
            dur = max(4, min(15, round(sc.duration)))
            plans.append(
                ProviderPlan(
                    step="video",
                    provider="mmx-video",
                    command=(
                        "mmx video generate --model MiniMax-H3 --prompt "
                        + '"$(cat ' + _r(run_dir, f"prompts/scene_{sc.id}.txt") + ')"'
                        + f" --duration {dur} --resolution 768P --ratio 16:9 --download "
                        + _r(run_dir, f"media/scene_{sc.id}.mp4")
                        + " --poll-interval 10 --timeout 1800 --non-interactive"
                    ),
                    paid=True,
                    requires_authorization=True,
                    price_key="video_per_second",
                    units=float(dur),
                    note=(
                        f"场景 {sc.id}，时长取 {dur}s（文档口径 4–15 整数，未实测）；"
                        "H3 历史行为见 workspace/ai-image-edit/manu/memory/video_tool_facts.md（只读引用）。"
                    ),
                )
            )
    plans.append(
        ProviderPlan(
            step="assembly",
            provider="ffmpeg",
            command=(
                "ffmpeg -y -f concat -safe 0 -i "
                + _r(run_dir, "media/concat.txt")
                + " -i "
                + _r(run_dir, "media/voiceover.mp3")
                + " -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest "
                + _r(run_dir, "media/final.mp4")
            ),
            paid=False,
            requires_authorization=True,
            note="**命令形状未核实**，须按实际素材调整；本工程不渲染、不出片。",
        )
    )
    plans.append(
        ProviderPlan(
            step="thumbnail",
            provider="mmx-image",
            command=(
                "mmx image generate --model MiniMax-H3-Image --prompt "
                + '"$(cat ' + _r(run_dir, "prompts/thumbnail.txt") + ')"'
                + " --aspect-ratio 16:9 --area 2K --n 1 --out "
                + _r(run_dir, "media/thumbnail.jpg")
            ),
            paid=True,
            requires_authorization=True,
            price_key="image_per_image",
            units=1.0,
            note="封面 brief 见 thumbnail_brief.md；缩略图体积上限口径见 manu/memory/platform_rules.md。",
        )
    )
    plans.append(
        ProviderPlan(
            step="analytics",
            provider="youtube-data-api",
            command="",
            paid=False,
            requires_authorization=True,
            note="上传后复盘用（需频道所有者 OAuth + 配额）；本工程不联网、不取数。",
        )
    )
    return plans
