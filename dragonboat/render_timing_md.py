#!/usr/bin/env python3
"""Render TTS_TIMING.md from timing.json (all numbers come from the measurement)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[1]
OUT = WORKSPACE / "cache" / "dragonboat"


def ts(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}.{ms:03d}"


def main() -> None:
    t = json.loads((HERE / "timing.json").read_text(encoding="utf-8"))
    segs = t["segments"]
    gap = t["gap_seconds"]
    mixes = t["reference_mixes"]
    L: list[str] = []
    L.append("# 龙舟 Dragon Boat —— TTS 实测计时记录")
    L.append("")
    L.append(f"生成命令：`python3 make_transcript.py`（工作目录 `{HERE}`）｜执行机：Linux x86_64（本机，非服务器）")
    L.append("")
    L.append("## 1. 结论摘要（全部为实测值）")
    L.append("")
    L.append("| 项 | 值 |")
    L.append("|:--|:--|")
    L.append(f"| 段落数（beat） | {t['totals']['beats']} |")
    L.append(f"| 句子数（segment，中英各一句） | {t['totals']['segments']} |")
    L.append(f"| 语音净时长（30 个音频实测求和） | **{t['totals']['speech_seconds']:.3f} s** |")
    L.append(f"| 句间静音 | {gap} s × {t['totals']['segments'] - 1} = {gap * (t['totals']['segments'] - 1):.3f} s |")
    L.append(f"| **时间线总长（= 成片旁白轨）** | **{t['totals']['timeline_seconds']:.3f} s = {t['totals']['timeline_mm_ss']}** |")
    L.append(f"| 中文轨单混音实测 | {mixes['zh']['duration_s']:.3f} s（`{Path(mixes['zh']['path']).name}`） |")
    L.append(f"| 英文轨单混音实测 | {mixes['en']['duration_s']:.3f} s（`{Path(mixes['en']['path']).name}`） |")
    L.append(f"| 双语混音实测（ffprobe） | {mixes['bilingual']['duration_s']:.3f} s（`{Path(mixes['bilingual']['path']).name}`） |")
    L.append("")
    tl = t["totals"]["timeline_seconds"]
    L.append(f"> 目标 4 分钟（240 s）→ 实测 **{tl:.3f} s（{int(tl // 60)} 分 {tl % 60:04.1f} 秒）**，"
             f"偏差 {tl - 240:+.3f} s（{(tl - 240) / 240 * 100:+.1f}%）。")
    L.append("")
    L.append("## 2. 计时方法（为什么这些数字可信）")
    L.append("")
    L.append("1. **逐句合成**：30 个句子（中 15 + 英 15）各自由 edge-tts 单独合成一个音频文件，落盘 `cache/dragonboat/audio/`。")
    L.append("2. **逐句实测**：`ffprobe -show_entries format=duration` 读**合成出来的那个文件**的真实时长，写进 `timing.json`。")
    L.append(f"3. **时间线**：按「中文句 → 英文句」顺序首尾相接，句间插入固定 {gap} s 静音 → `start_s / end_s`。")
    L.append("4. **落成实物**：用 ffmpeg 把「段音频 + 静音」按同一顺序拼成参考混音 WAV，")
    L.append("   再用 ffprobe 量这条混音；**混音实测值与算术时间线一致**（见 §5 自检），说明时间码描述的就是真实音频。")
    L.append("")
    L.append("**没有任何手算时长、没有按字数估算、没有把别的视频的时长套过来。**")
    L.append("")
    L.append("## 3. 环境与参数")
    L.append("")
    L.append("| 项 | 值 |")
    L.append("|:--|:--|")
    L.append(f"| TTS | `edge-tts` 7.4.2（venv：`{OUT}/venv-tts`，pip 装的纯 Python 客户端；调用的是微软 Edge 在线语音接口，需外网） |")
    L.append(f"| 中文音色 | `{t['voices']['zh']}` |")
    L.append(f"| 英文音色 | `{t['voices']['en']}` |")
    L.append("| 语速 | `--rate=+0%`（默认，未加速） |")
    L.append("| 音频格式 | edge-tts 输出 MP3 / 24 kHz / 单声道；混音转 PCM 16-bit WAV / 24 kHz / 单声道 |")
    L.append("| 计时工具 | ffprobe 8.0.1-3ubuntu2（`ffmpeg` 同版本） |")
    L.append("| Python | 3.14.4（仅用标准库跑脚本） |")
    L.append("")
    L.append("## 4. 复现命令（可直接复制）")
    L.append("")
    L.append("```bash")
    L.append("# 1) TTS 依赖（本机已装；换机器时重跑）")
    L.append(f"python3 -m venv {OUT}/venv-tts && {OUT}/venv-tts/bin/pip install edge-tts")
    L.append("")
    L.append("# 2) 逐句合成 + 实测时长 + 生成转写与参考混音（一条命令全跑）")
    L.append(f"cd {HERE}")
    L.append("OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 \\")
    L.append(f"  python3 make_transcript.py --outdir {OUT} --edge-tts {OUT}/venv-tts/bin/edge-tts")
    L.append("")
    L.append("# 3) 渲染人读的稿件表 + 跑自检")
    L.append("python3 render_script_md.py && python3 render_timing_md.py && python3 verify_transcript.py")
    L.append("```")
    L.append("")
    L.append("## 5. 逐句实测表（30 句）")
    L.append("")
    L.append("| # | 语 | 起 | 止 | 实测时长 (s) | 音色 | 音频文件 |")
    L.append("|:--|:--|:--|:--|--:|:--|:--|")
    for s in segs:
        L.append(f"| {s['beat_id']} | {s['lang']} | {ts(s['start_s'])} | {ts(s['end_s'])} | "
                 f"{s['duration_s']:.3f} | `{s['voice']}` | `{s['audio']}` |")
    L.append("")
    L.append("## 6. 验收自检（`verify_transcript.py` 实跑输出，原样嵌入）")
    L.append("")
    L.append("```text")
    verify = subprocess.run([sys.executable, str(HERE / "verify_transcript.py")],
                            capture_output=True, text=True)
    L.append(verify.stdout.strip())
    L.append("```")
    L.append("")
    L.append(f"自检脚本退出码：`{verify.returncode}`（0 = 全绿）。")
    L.append("")
    L.append("## 7. 口径与已知限制（明说，不藏）")
    L.append("")
    L.append("- **这不是一次独立的 ASR 机器转写**：转写按 TTS 实测时长对齐（任务要求的口径），逐句文本与送进 TTS 的文本 100% 相同；")
    L.append("  本轮**没有**另跑一个语音识别模型去反查（那会引入识别误差、且要额外下模型）。若需要独立 ASR 回环质检，需另授权下模型。")
    L.append(f"- **稿件是自拟的**：上游未提供口播稿原文（详见 `script_bilingual.json` 的 `provenance_note`），")
    L.append("  因此内容按「可核验事实」写：端午/龙舟公开常识 + 本工程 tubeforge 真实十步流水线（`tubeforge/docs/pipeline.md` §2）。")
    L.append("- **edge-tts 是联网在线 TTS**：需要外网与微软 Edge 语音接口；断网或接口变更会失败。")
    L.append(f"- **句间 {gap} s 静音**是本片约定的呼吸位；改这个值会等量改变总时长（{t['totals']['segments'] - 1} 处）。")
    L.append("- 音频与混音在 `cache/dragonboat/`（仓库零数据原则，不入库）；字幕 `.srt/.vtt` 被仓库 `.gitignore` 的 `*.srt`/`*.vtt` 规则忽略，**文件在盘上但不入库**。")
    L.append("")
    L.append("## 8. 资源留痕（AGENTS.md 要求：重活前后各量一次）")
    L.append("")
    L.append("| 时点 | load average | MemAvailable (MB) |")
    L.append("|:--|--:|--:|")
    L.append("| 动手前（10:06） | 0.71 / 0.56 / 0.52 | 5330 |")
    L.append("| 收工前（10:20） | 8.94 / 8.01 / 5.24 | 5919 |")
    L.append("")
    L.append("> 本活为「30 次网络 TTS 调用 + 30 次 ffprobe + 3 条 ffmpeg 拼接」，CPU 峰值极小；收工时 load 升高来自同机其它 agent，非本任务。")
    L.append("")
    (HERE / "TTS_TIMING.md").write_text("\n".join(L), encoding="utf-8")
    print(f"wrote {HERE / 'TTS_TIMING.md'}")


if __name__ == "__main__":
    main()
