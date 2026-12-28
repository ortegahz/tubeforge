# EP03 · How Two 0% Return Investments Turn $10,000 Into $105,451

《Math of Money》第 3 期：**7 分 38.65 秒（458.648 s / 13,759 帧 @30fps / 1920×1080）** +
**38.95 秒竖屏 Short（1080×1920）**，全代码渲染（纯 HTML/CSS + Canvas 2D，零外部图片 / 视频素材），
唯一时钟 `window.__setTime(t)`，无随机源，可逐帧复现。

```
ep03_shannons_demon/
├── src/sim.py                  # 数学核验 + 25 项断言 + 导出 data/metrics.json（纯标准库）
├── data/metrics.json           # 片中所有数字的唯一真值（浏览器只画、不算）
├── data/script_numbers.json    # 「零手填数字」闸门：稿子/画面每个数字 -> metrics 字段
├── script_ep03.md              # 英文旁白原稿（8 幕，含 [[cue:...]] 画面/音效同步点）
├── short_script_ep03.txt       # 竖屏 Short 口播稿（4 段）
├── metadata_ep03.md            # 发布文案（标题 / 简介 / 章节 / 置顶评论 / Short 文案 / 标签）
├── qa_report.md                # QA 门禁逐项结果（scripts/qa_report.py 生成）
├── web/
│   ├── kit.js                  # Canvas 绘制工具箱（文本 / 图表 / 缓动 / 时间轴 / 数据加载）
│   ├── engine.js               # 长视频 8 幕（1920×1080）
│   ├── index.html              # 长视频时间轴播放器（?preview=1 出预览条）
│   ├── short.js / short.html   # 竖屏 Short（1080×1920，独立排版 + 逐词字幕）
│   └── thumbnail.js / .html    # 封面 1280×720（EP01 视觉模板 + 右下角 240×120 留空）
├── scripts/
│   ├── build_voiceover.py      # edge-tts（WordBoundary）+ 统一 150 wpm + cue 时间轴
│   ├── render_video.py         # Playwright 抓帧 → FFmpeg 编码（--full/--segment/--test-stills）
│   ├── render_thumb.py         # 封面 + 320x180 / 168x94 + 右下角留空机检
│   ├── build_subtitles.py      # 由真实词级时间戳生成 SRT
│   ├── check_numbers.py        # 零手填数字闸门
│   ├── check_motion.py         # 画面闸门（成片级 psnr，裁掉底部进度条）
│   ├── check_determinism.py    # 两次独立会话逐字节比对
│   ├── build_metadata.py       # 由时间轴 + metrics 生成 metadata_ep03.md / publish_kit.md
│   ├── mux_final.py            # 混音 + -14 LUFS / TP <= -1.5 dBTP + 封装 + 回测
│   └── qa_report.py            # 9 组门禁一次性自检
├── audio/
│   ├── build_audio.py          # 程序化 SFX + CC0 音乐床循环 + 按 cue 排布音效
│   ├── cue_sheet.json          # cue 名 → 音效（时间来自 timeline 的真实 word boundary）
│   ├── timeline.json           # 时间轴唯一真值（画面 / 音效 / 旁白 / 章节共用）
│   ├── words.json              # 长视频词级时间戳
│   ├── short_timeline.json     # Short 时间轴
│   └── short_words.json        # Short 词级时间戳
```

**零数据原则**：源码只进仓库；所有二进制产物写到 `workspace/cache/tubeforge/ep03_shannons_demon/`（gitignored）。

---

## 0. 环境

```bash
cd /run/media/manu/3061aec8-10bf-45ee-abd2-03ec85b7f084/workspace
cache/tubeforge/venv-ep02/bin/pip install numpy playwright edge-tts   # 复用 EP02 的 venv
# 渲染用系统 Chrome（/usr/bin/google-chrome），无需 playwright install chromium
```

## 1. 数学核验（任何数字都以它为准）

```bash
cd tubeforge/ep03_shannons_demon
python3 src/sim.py            # 25 项断言 + 写 data/metrics.json
python3 src/sim.py --check    # 校验已导出的 metrics.json 与本次计算一致
python3 scripts/check_numbers.py   # 稿子 / 画面里的每个数字都来自 metrics.json
```

## 2. 旁白（edge-tts，统一 150 wpm）+ 时间轴

```bash
cd /run/media/manu/3061aec8-10bf-45ee-abd2-03ec85b7f084/workspace
OMP_NUM_THREADS=4 cache/tubeforge/venv-ep02/bin/python \
  tubeforge/ep03_shannons_demon/scripts/build_voiceover.py --target-wpm 150 --gap 1.5 --tail 2.0
# 竖屏 Short（160 wpm）
OMP_NUM_THREADS=4 cache/tubeforge/venv-ep02/bin/python \
  tubeforge/ep03_shannons_demon/scripts/build_voiceover.py \
  --script tubeforge/ep03_shannons_demon/short_script_ep03.txt \
  --outdir cache/tubeforge/ep03_shannons_demon/short --tag short_ \
  --timeline-out tubeforge/ep03_shannons_demon/audio/short_timeline.json \
  --words-out tubeforge/ep03_shannons_demon/audio/short_words.json \
  --target-wpm 160 --gap 0.5 --tail 1.5 --max-rate 50
```

口径：**语速一致 = 统一 wpm**（铁律十四）。每幕迭代 rate 直到实测 wpm 落在目标 ±1.5；
时间轴按旁白长度重排（每幕窗口 = 旁白实测时长 + 统一间隔）；cue 同步点用 edge-tts 的 **WordBoundary**
换算成绝对秒数（不是按比例估算）⇒ 画面 / 音效 / 字幕都跟真实配音走。

## 3. 音频（SFX + CC0 音乐床）

```bash
OMP_NUM_THREADS=4 cache/tubeforge/venv-ep02/bin/python tubeforge/ep03_shannons_demon/audio/build_audio.py
OMP_NUM_THREADS=4 cache/tubeforge/venv-ep02/bin/python tubeforge/ep03_shannons_demon/audio/build_audio.py \
  --outdir cache/tubeforge/ep03_shannons_demon/short \
  --timeline tubeforge/ep03_shannons_demon/audio/short_timeline.json
```

音乐床沿用 EP01 已核验的 **CC0** 曲目（Wilfredor「Ambient music test, Yamaha CK61」，CC0 1.0），
按 `usable_loop_region_s = [0, 194.6]` 循环 + 2 s 等功率交叉淡化，裁到成片长度并归一到 −26 dBFS RMS。

## 4. 封面 / 关键帧 / 渲染

```bash
C=cache/tubeforge/ep03_shannons_demon
OMP_NUM_THREADS=4 cache/tubeforge/venv-ep02/bin/python tubeforge/ep03_shannons_demon/scripts/render_thumb.py
OMP_NUM_THREADS=4 cache/tubeforge/venv-ep02/bin/python tubeforge/ep03_shannons_demon/scripts/render_video.py --test-stills
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 cache/tubeforge/venv-ep02/bin/python \
  tubeforge/ep03_shannons_demon/scripts/render_video.py --full --workers 3 --out $C/ep03_visuals.mp4
OMP_NUM_THREADS=4 cache/tubeforge/venv-ep02/bin/python tubeforge/ep03_shannons_demon/scripts/render_video.py \
  --page web/short.html --timeline tubeforge/ep03_shannons_demon/audio/short_timeline.json \
  --width 1080 --height 1920 --outdir $C/short --out $C/short/short_visuals.mp4 --full --workers 2
```

## 5. 字幕 / 混音 / 门禁

```bash
python3 tubeforge/ep03_shannons_demon/scripts/build_subtitles.py
python3 tubeforge/ep03_shannons_demon/scripts/build_subtitles.py \
  --words tubeforge/ep03_shannons_demon/audio/short_words.json --out $C/short/subtitles.srt
cache/tubeforge/venv-ep02/bin/python tubeforge/ep03_shannons_demon/scripts/mux_final.py \
  --visuals $C/ep03_visuals.mp4 --voiceover $C/audio/voiceover.wav --sfx $C/audio/sfx_mix.wav \
  --bed $C/audio/music_bed.wav --out $C/final_ep03.mp4 --report $C/final_report.json
cache/tubeforge/venv-ep02/bin/python tubeforge/ep03_shannons_demon/scripts/mux_final.py \
  --visuals $C/short/short_visuals.mp4 --voiceover $C/short/audio/short_voiceover.wav \
  --sfx $C/short/audio/sfx_mix.wav --bed $C/short/audio/music_bed.wav \
  --out $C/short/short_ep03.mp4 --report $C/short/final_report.json
OMP_NUM_THREADS=4 cache/tubeforge/venv-ep02/bin/python tubeforge/ep03_shannons_demon/scripts/check_motion.py \
  --mp4 $C/ep03_visuals.mp4 --step 4 --report $C/motion_report.json
python3 tubeforge/ep03_shannons_demon/scripts/build_metadata.py
python3 tubeforge/ep03_shannons_demon/scripts/qa_report.py
```

## 6. 上传（须用户当轮授权；默认 private）

```bash
cd tubeforge
python3 src/publish_youtube.py --episode ../cache/tubeforge/ep03_shannons_demon --video-name final_ep03.mp4 \
  --dry-run                                              # 离线全量校验
python3 src/publish_youtube.py --episode ../cache/tubeforge/ep03_shannons_demon --video-name final_ep03.mp4 \
  --upload --upload-captions --privacy public --allow-public   # 双钥匙：public 必须显式放行
```

## 与原始需求的差异（已在本轮处理）

| 需求 | 本实现 | 说明 |
|:--|:--|:--|
| 视觉渲染规范写「Python + Cairo」 | 沿用 EP02 已验证的 **HTML/CSS + Canvas 2D + Playwright** 管线 | 同一套确定性时钟 / 运动度自检 / 分片渲染；视觉风格按 EP01 模板（深底 + 顶部大词 + 黄色强调 + 红绿对比线）重做 |
| 总长目标 7:30–8:30 | **7:38.65**（458.648 s） | 旁白 1,113 词 @ 统一 150 wpm + 幕间 1.5 s |
| Short 35–45 s | **38.95 s** | 94 词 @ 160 wpm（155.4~160.0） |
| 「前 18 秒冷开场」 | 第 1 帧就在画三条曲线 + 计数器，2.6 s 内数到 $105,451 | 旁白第 19 s 才说到结果（画面先给结果，再解释） |
| 画面数字「全部由 metrics.json 读」 | 绝大多数直接读 metrics；S5 等式里的 `1.5 / 0.75 / 1.125 / +50% / −25%` 是 engine.js 字面量 | 这 5 个字面量由 `scripts/check_numbers.py` 的 `onscreen_literals` 逐条对着 metrics 断言钉住（值相等），不是「凭印象写」 |
| 音乐 | 沿用 EP01 已核验的 CC0 曲目（循环 + 交叉淡化） | 归属信息复制到 `assets/bgm/bgm.json`，简介里自动署名 |
