# 龙舟 Dragon Boat —— TTS 实测计时记录

生成命令：`python3 make_transcript.py`（工作目录 `/run/media/manu/3061aec8-10bf-45ee-abd2-03ec85b7f084/workspace/tubeforge/dragonboat`）｜执行机：Linux x86_64（本机，非服务器）

## 1. 结论摘要（全部为实测值）

| 项 | 值 |
|:--|:--|
| 段落数（beat） | 15 |
| 句子数（segment，中英各一句） | 30 |
| 语音净时长（30 个音频实测求和） | **236.064 s** |
| 句间静音 | 0.2 s × 29 = 5.800 s |
| **时间线总长（= 成片旁白轨）** | **241.864 s = 4:01** |
| 中文轨单混音实测 | 121.576 s（`dragonboat_zh_mix.wav`） |
| 英文轨单混音实测 | 120.088 s（`dragonboat_en_mix.wav`） |
| 双语混音实测（ffprobe） | 241.864 s（`dragonboat_zh-en_mix.wav`） |

> 目标 4 分钟（240 s）→ 实测 **241.864 s（4 分 01.9 秒）**，偏差 +1.864 s（+0.8%）。

## 2. 计时方法（为什么这些数字可信）

1. **逐句合成**：30 个句子（中 15 + 英 15）各自由 edge-tts 单独合成一个音频文件，落盘 `cache/dragonboat/audio/`。
2. **逐句实测**：`ffprobe -show_entries format=duration` 读**合成出来的那个文件**的真实时长，写进 `timing.json`。
3. **时间线**：按「中文句 → 英文句」顺序首尾相接，句间插入固定 0.2 s 静音 → `start_s / end_s`。
4. **落成实物**：用 ffmpeg 把「段音频 + 静音」按同一顺序拼成参考混音 WAV，
   再用 ffprobe 量这条混音；**混音实测值与算术时间线一致**（见 §5 自检），说明时间码描述的就是真实音频。

**没有任何手算时长、没有按字数估算、没有把别的视频的时长套过来。**

## 3. 环境与参数

| 项 | 值 |
|:--|:--|
| TTS | `edge-tts` 7.4.2（venv：`/run/media/manu/3061aec8-10bf-45ee-abd2-03ec85b7f084/workspace/cache/dragonboat/venv-tts`，pip 装的纯 Python 客户端；调用的是微软 Edge 在线语音接口，需外网） |
| 中文音色 | `zh-CN-XiaoxiaoNeural` |
| 英文音色 | `en-US-AriaNeural` |
| 语速 | `--rate=+0%`（默认，未加速） |
| 音频格式 | edge-tts 输出 MP3 / 24 kHz / 单声道；混音转 PCM 16-bit WAV / 24 kHz / 单声道 |
| 计时工具 | ffprobe 8.0.1-3ubuntu2（`ffmpeg` 同版本） |
| Python | 3.14.4（仅用标准库跑脚本） |

## 4. 复现命令（可直接复制）

```bash
# 1) TTS 依赖（本机已装；换机器时重跑）
python3 -m venv /run/media/manu/3061aec8-10bf-45ee-abd2-03ec85b7f084/workspace/cache/dragonboat/venv-tts && /run/media/manu/3061aec8-10bf-45ee-abd2-03ec85b7f084/workspace/cache/dragonboat/venv-tts/bin/pip install edge-tts

# 2) 逐句合成 + 实测时长 + 生成转写与参考混音（一条命令全跑）
cd /run/media/manu/3061aec8-10bf-45ee-abd2-03ec85b7f084/workspace/tubeforge/dragonboat
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 \
  python3 make_transcript.py --outdir /run/media/manu/3061aec8-10bf-45ee-abd2-03ec85b7f084/workspace/cache/dragonboat --edge-tts /run/media/manu/3061aec8-10bf-45ee-abd2-03ec85b7f084/workspace/cache/dragonboat/venv-tts/bin/edge-tts

# 3) 渲染人读的稿件表 + 跑自检
python3 render_script_md.py && python3 render_timing_md.py && python3 verify_transcript.py
```

## 5. 逐句实测表（30 句）

| # | 语 | 起 | 止 | 实测时长 (s) | 音色 | 音频文件 |
|:--|:--|:--|:--|--:|:--|:--|
| 1 | zh | 00:00:00.000 | 00:00:07.728 | 7.728 | `zh-CN-XiaoxiaoNeural` | `audio/beat01_zh.mp3` |
| 1 | en | 00:00:07.928 | 00:00:15.776 | 7.848 | `en-US-AriaNeural` | `audio/beat01_en.mp3` |
| 2 | zh | 00:00:15.976 | 00:00:24.328 | 8.352 | `zh-CN-XiaoxiaoNeural` | `audio/beat02_zh.mp3` |
| 2 | en | 00:00:24.528 | 00:00:30.792 | 6.264 | `en-US-AriaNeural` | `audio/beat02_en.mp3` |
| 3 | zh | 00:00:30.992 | 00:00:38.744 | 7.752 | `zh-CN-XiaoxiaoNeural` | `audio/beat03_zh.mp3` |
| 3 | en | 00:00:38.944 | 00:00:47.464 | 8.520 | `en-US-AriaNeural` | `audio/beat03_en.mp3` |
| 4 | zh | 00:00:47.664 | 00:00:55.272 | 7.608 | `zh-CN-XiaoxiaoNeural` | `audio/beat04_zh.mp3` |
| 4 | en | 00:00:55.472 | 00:01:03.176 | 7.704 | `en-US-AriaNeural` | `audio/beat04_en.mp3` |
| 5 | zh | 00:01:03.376 | 00:01:11.488 | 8.112 | `zh-CN-XiaoxiaoNeural` | `audio/beat05_zh.mp3` |
| 5 | en | 00:01:11.688 | 00:01:20.328 | 8.640 | `en-US-AriaNeural` | `audio/beat05_en.mp3` |
| 6 | zh | 00:01:20.528 | 00:01:28.472 | 7.944 | `zh-CN-XiaoxiaoNeural` | `audio/beat06_zh.mp3` |
| 6 | en | 00:01:28.672 | 00:01:36.472 | 7.800 | `en-US-AriaNeural` | `audio/beat06_en.mp3` |
| 7 | zh | 00:01:36.672 | 00:01:42.768 | 6.096 | `zh-CN-XiaoxiaoNeural` | `audio/beat07_zh.mp3` |
| 7 | en | 00:01:42.968 | 00:01:51.224 | 8.256 | `en-US-AriaNeural` | `audio/beat07_en.mp3` |
| 8 | zh | 00:01:51.424 | 00:01:58.960 | 7.536 | `zh-CN-XiaoxiaoNeural` | `audio/beat08_zh.mp3` |
| 8 | en | 00:01:59.160 | 00:02:06.864 | 7.704 | `en-US-AriaNeural` | `audio/beat08_en.mp3` |
| 9 | zh | 00:02:07.064 | 00:02:13.904 | 6.840 | `zh-CN-XiaoxiaoNeural` | `audio/beat09_zh.mp3` |
| 9 | en | 00:02:14.104 | 00:02:20.968 | 6.864 | `en-US-AriaNeural` | `audio/beat09_en.mp3` |
| 10 | zh | 00:02:21.168 | 00:02:29.088 | 7.920 | `zh-CN-XiaoxiaoNeural` | `audio/beat10_zh.mp3` |
| 10 | en | 00:02:29.288 | 00:02:36.272 | 6.984 | `en-US-AriaNeural` | `audio/beat10_en.mp3` |
| 11 | zh | 00:02:36.472 | 00:02:42.040 | 5.568 | `zh-CN-XiaoxiaoNeural` | `audio/beat11_zh.mp3` |
| 11 | en | 00:02:42.240 | 00:02:48.456 | 6.216 | `en-US-AriaNeural` | `audio/beat11_en.mp3` |
| 12 | zh | 00:02:48.656 | 00:02:58.496 | 9.840 | `zh-CN-XiaoxiaoNeural` | `audio/beat12_zh.mp3` |
| 12 | en | 00:02:58.696 | 00:03:06.928 | 8.232 | `en-US-AriaNeural` | `audio/beat12_en.mp3` |
| 13 | zh | 00:03:07.128 | 00:03:15.288 | 8.160 | `zh-CN-XiaoxiaoNeural` | `audio/beat13_zh.mp3` |
| 13 | en | 00:03:15.488 | 00:03:23.288 | 7.800 | `en-US-AriaNeural` | `audio/beat13_en.mp3` |
| 14 | zh | 00:03:23.488 | 00:03:34.240 | 10.752 | `zh-CN-XiaoxiaoNeural` | `audio/beat14_zh.mp3` |
| 14 | en | 00:03:34.440 | 00:03:43.968 | 9.528 | `en-US-AriaNeural` | `audio/beat14_en.mp3` |
| 15 | zh | 00:03:44.168 | 00:03:52.736 | 8.568 | `zh-CN-XiaoxiaoNeural` | `audio/beat15_zh.mp3` |
| 15 | en | 00:03:52.936 | 00:04:01.864 | 8.928 | `en-US-AriaNeural` | `audio/beat15_en.mp3` |

## 6. 验收自检（`verify_transcript.py` 实跑输出，原样嵌入）

```text
[PASS] beat count matches — json=15 timing=15
[PASS] segment count = 2 x beats (zh + en per beat) — segments=30
[PASS] every segment audio exists and matches its recorded duration
[PASS] bilingual SRT cue count = segment count — cues=30 segments=30
[PASS] bilingual SRT timecodes and texts match timing.json
[PASS] single-language cue counts — zh=15 en=15
[PASS] single-language timecodes identical to the bilingual track
[PASS] no overlapping cues in the bilingual track
[PASS] timeline = sum(segments) + gaps — 241.864 vs 241.864
[PASS] last SRT cue ends at the timeline end — 241.864 vs 241.864
[PASS] reference mix (ffprobe) equals the timeline — mix=241.864 timeline=241.864

ALL CHECKS PASSED
```

自检脚本退出码：`0`（0 = 全绿）。

## 7. 口径与已知限制（明说，不藏）

- **这不是一次独立的 ASR 机器转写**：转写按 TTS 实测时长对齐（任务要求的口径），逐句文本与送进 TTS 的文本 100% 相同；
  本轮**没有**另跑一个语音识别模型去反查（那会引入识别误差、且要额外下模型）。若需要独立 ASR 回环质检，需另授权下模型。
- **稿件是自拟的**：上游未提供口播稿原文（详见 `script_bilingual.json` 的 `provenance_note`），
  因此内容按「可核验事实」写：端午/龙舟公开常识 + 本工程 tubeforge 真实十步流水线（`tubeforge/docs/pipeline.md` §2）。
- **edge-tts 是联网在线 TTS**：需要外网与微软 Edge 语音接口；断网或接口变更会失败。
- **句间 0.2 s 静音**是本片约定的呼吸位；改这个值会等量改变总时长（29 处）。
- 音频与混音在 `cache/dragonboat/`（仓库零数据原则，不入库）；字幕 `.srt/.vtt` 被仓库 `.gitignore` 的 `*.srt`/`*.vtt` 规则忽略，**文件在盘上但不入库**。

## 8. 资源留痕（AGENTS.md 要求：重活前后各量一次）

| 时点 | load average | MemAvailable (MB) |
|:--|--:|--:|
| 动手前（10:06） | 0.71 / 0.56 / 0.52 | 5330 |
| 收工前（10:20） | 8.94 / 8.01 / 5.24 | 5919 |

> 本活为「30 次网络 TTS 调用 + 30 次 ffprobe + 3 条 ffmpeg 拼接」，CPU 峰值极小；收工时 load 升高来自同机其它 agent，非本任务。
