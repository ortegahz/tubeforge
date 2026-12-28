# EP03 · QA 核验报告（qa_report.md）

> 由 `scripts/qa_report.py` 生成；33/33 项通过。
> 复现：`python3 src/sim.py && python3 scripts/build_voiceover.py && python3 audio/build_audio.py && python3 scripts/render_video.py --full --workers 3 && python3 scripts/mux_final.py ... && python3 scripts/check_motion.py --mp4 <final> && python3 scripts/qa_report.py`

| # | 门禁 | 结果 | 实测 |
|---|------|------|------|
| 1 | sim.py --check 一致 | PASS | [check] metrics.json 与本次计算一致 |
| 2 | 断言全绿 | PASS | 25/25 |
| 3 | metrics.json 无 NaN/Inf | PASS |  |
| 4 | check_numbers.py | PASS | [numbers] 全部通过：稿子与画面里的每个具体数字都来自 metrics.json |
| 5 | 关键帧 >= 20 张 | PASS | 实际 30 |
| 6 | 关键帧尺寸 1920x1080 | PASS | 1920x1080 |
| 7 | 整片渲染 0 条 JS 异常 | PASS | 日志 114 行 |
| 8 | 整片渲染 0 条 console 错误 | PASS |  |
| 9 | 封面 1280x720 | PASS | 1280x720 |
| 10 | 封面 < 2 MB | PASS | 509 KB |
| 11 | 封面右下角 240x120 留空 | PASS | max luminance 39.6 |
| 12 | thumbnail_ep03_320x180.png = 320x180 | PASS |  |
| 13 | thumbnail_ep03_mobile_check.png = 168x94 | PASS |  |
| 14 | final_ep03.mp4 分辨率 1920x1080 | PASS | 1920x1080 @ 30/1 |
| 15 | final_ep03.mp4 音视频时长差 < 0.15 s | PASS | v=458.633s a=458.648s 差 0.015s |
| 16 | final_ep03.mp4 综合响度约 -14 LUFS | PASS | -14.3 LUFS |
| 17 | final_ep03.mp4 真峰值 <= -1.5 dBTP | PASS | -2.0 dBFS |
| 18 | short_ep03.mp4 分辨率 1080x1920 | PASS | 1080x1920 @ 30/1 |
| 19 | short_ep03.mp4 音视频时长差 < 0.15 s | PASS | v=38.933s a=38.948s 差 0.015s |
| 20 | short_ep03.mp4 综合响度约 -14 LUFS | PASS | -14.2 LUFS |
| 21 | short_ep03.mp4 真峰值 <= -1.5 dBTP | PASS | -2.3 dBFS |
| 22 | 时间轴连续无缝 | PASS | 最大错位 0.000000 |
| 23 | 总长 7:30~8:30 | PASS | 458.65s = 7:38.65 |
| 24 | 全片语速一致（wpm 极差 <= 3） | PASS | 149.7~150.6（极差 0.9） |
| 25 | Short 时长 35~45 s | PASS | 38.95s |
| 26 | Short 语速极差 <= 6 wpm | PASS | 155.4~160.0 |
| 27 | 长视频 无死静段 | PASS | 最小 PSNR S1=27.9, S2=21.0, S3=21.9, S4=25.2, S5=21.0, S6=24.6, S7=16.9, S8=21.9 |
| 28 | Short 无死静段 | PASS | 最小 PSNR S1=20.8, S2=18.1, S3=18.4, S4=21.7 |
| 29 | 字幕 cue 数 >= 100 | PASS | 121 条 |
| 30 | 末条字幕不超时长 | PASS | 末条 455.90s / 458.65s |
| 31 | git status 未触及 ep02_coin_paradox / dragonboat | PASS | 变更 2 项：src/publish_youtube.py, ep03_shannons_demon/ |
| 32 | EP01 / EP02 产物目录无新改动 | PASS | 0 个 |
| 33 | publish_youtube.py --dry-run 无 ERROR | PASS | rc=0，ERROR 0 条 |

## 说明

- 「关键帧 / 封面」里的文字裁切 / 重叠由 Agent 逐张目检（`cache/tubeforge/ep03_shannons_demon/stills_qa/`），机检只覆盖尺寸、JS 异常与封面右下角留空。
- 旁白为 edge-tts 合成语音，未经人耳试听（只做客观检查：逐幕时长、语速一致、响度、峰值）。
- 字幕时间来自 edge-tts 的真实 word boundary（不是按比例估算），仍建议抽查 2~3 处数字。
