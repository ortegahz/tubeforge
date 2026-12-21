# 龙舟 Dragon Boat —— 4 分钟中英双语 AIGC 短视频：口播稿 + ASR 转写

本目录是《龙舟》双语短视频的**口播与转写交付件**。音频、混音等二进制产物在
`workspace/cache/dragonboat/`（仓库零数据原则），这里只放源稿、计时数据、字幕和脚本。

## 一句话结论

15 段 × 中英各 1 句 = **30 句**；逐句用 edge-tts 合成并用 ffprobe **实测**时长，
时间线总长 **241.864 s = 4 分 01.9 秒**（目标 240 s，偏差 +0.8%）。

## 文件导航

| 文件 | 作用 | 谁读它 |
|:--|:--|:--|
| `script_bilingual.md` | **人读的主交付件**：15 段中英逐句对照表（含实测时长 + 时间码）+ 中文全文 + 英文全文 | 配音、剪辑、字幕 |
| `script_bilingual.json` | 同上的机器可读源（唯一编辑源，改稿改这里） | 脚本 `make_transcript.py` |
| `timing.json` | 每句：文本、音色、音频路径、实测时长、起止时间码 | 剪辑、渲染、复现 |
| `subtitles.zh-en.srt` | **双语音轨转写**（30 条 cue，中英按播放顺序） | 成片字幕轨 |
| `subtitles.zh.srt` / `subtitles.en.srt` | 单语字幕轨（时间码与双语轨一致） | 分语言发布 |
| `subtitles.zh-en.vtt` | 同上，VTT 格式 | 平台上传 |
| `TTS_TIMING.md` | 计时方法、环境版本、复现命令、30 句实测表、验收自检输出 | 复核、复现 |
| `make_transcript.py` | 合成 + 计时 + 出转写 + 出参考混音（一条命令重跑） | 复现 |
| `render_script_md.py` / `render_timing_md.py` | 由 `timing.json` 渲染两个 Markdown | 改稿后重渲染 |
| `verify_transcript.py` | 自检（句数 / 时间码单调 / 与混音实测一致），全绿才退出 0 | 验收 |

## 三条命令复现

```bash
cd tubeforge/dragonboat
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 \
  python3 make_transcript.py --outdir ../../cache/dragonboat \
                            --edge-tts ../../cache/dragonboat/venv-tts/bin/edge-tts
python3 render_script_md.py && python3 render_timing_md.py && python3 verify_transcript.py
```

## 口径提醒（不要误读）

- 转写是**按 TTS 实测时长对齐**的口径，逐句文本与送进 TTS 的文本完全一致；
  本轮**没有**另跑独立 ASR 模型做回环识别（需额外下模型，未获授权）。
- 稿件是**本次自拟**（上游未提供口播稿原文），事实只取公开常识与本工程真实流水线，详见
  `script_bilingual.json` 的 `provenance_note` 与 `TTS_TIMING.md` §7。
- 字幕 `.srt/.vtt` 命中仓库 `.gitignore` 的 `*.srt` / `*.vtt` 规则：**文件在盘上，不入库**。
