# EP02 · Why a Winning Coin Flip Bankrupts Almost Everyone

《Math of Money》第二期：**9 分 10 秒（550 s / 16,500 帧 @ 30fps / 1920×1080）**，
全代码渲染（纯 HTML/CSS/SVG + Canvas 2D），无任何外部图片 / 视频素材、无随机源、可逐帧复现。

`ep02_coin_paradox/`
├── math_verify.py           # 数学核验 + 断言 + 导出 data/sim_data.json（纯标准库）
├── data/sim_data.json       # 片中所有数字的唯一真值（浏览器只画、不算）
├── web/
│   ├── index.html           # 1920×1080 时间轴播放器（?preview=1 出预览条）
│   ├── styles.css           # 暗色街机赌桌视觉系统
│   ├── engine.js            # 确定性渲染引擎：window.__setTime(t) 驱动 11 幕
│   └── thumbnail.html       # 1280×720 封面（纯 CSS/SVG）
├── scripts/
│   ├── render_video.py      # Playwright 抓帧 → FFmpeg 编码（--test-stills/--segment/--full）
│   ├── render_thumb.py      # 导出封面 PNG（1280×720 与 168×94）
│   ├── build_voiceover.py   # edge-tts 统一语速合成 → 550 s 旁白轨 + 生成时间轴
│   ├── check_determinism.py # 同一时刻两次独立加载 → sha256 逐像素比对
│   ├── check_motion.py      # 运动度自检：抽帧 + psnr 判「死静尾段」（--mp4 可查成片）
│   └── qa_report.py         # 交付件一次性自检（数学 / 音频 / 封面 / 关键帧 / 语速 / 时间轴）
├── audio/
│   ├── build_audio.py       # 程序化 SFX + 550 s 音乐床 + 音效混音（numpy + wave）
│   ├── cue_sheet.json       # 127 条音效事件（**幕内局部时刻**，绝对时刻由时间轴换算）
│   └── timeline.json        # 时间轴唯一真值：每幕 start/end + 设计时长（画面/音效/旁白共用）
└── voiceover/script.txt     # 英文旁白原稿（逐字保存，11 幕）

**零数据原则**：源码只进仓库；所有二进制产物（WAV / PNG / MP4）写到
`workspace/cache/tubeforge/ep02_coin_paradox/`（被仓库 `.gitignore` 覆盖）。
`data/sim_data.json` 可由 `math_verify.py` 一条命令重新生成。

---

## 0. 环境准备

```bash
cd /run/media/manu/3061aec8-10bf-45ee-abd2-03ec85b7f084/workspace
.venv-iqa/bin/python -m venv cache/tubeforge/venv-ep02
cache/tubeforge/venv-ep02/bin/pip install numpy playwright
# 渲染用系统 Chrome（/usr/bin/google-chrome），无需 playwright install chromium
# 旁白用免费 edge-tts（沿用 dragonboat 工程的 venv）
ls cache/dragonboat/venv-tts/bin/edge-tts
```

## 1. 数学核验（先跑，任何数字都以它为准）

```bash
cd tubeforge/ep02_coin_paradox
python3 math_verify.py            # 审计表 + 49 项断言 + 导出 data/sim_data.json
python3 math_verify.py --check    # 校验已导出的 sim_data.json 与本次计算一致
```

## 2. 程序化音频（SFX + 音乐床 + 音效混音）

```bash
cd /run/media/manu/3061aec8-10bf-45ee-abd2-03ec85b7f084/workspace
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 cache/tubeforge/venv-ep02/bin/python \
  tubeforge/ep02_coin_paradox/audio/build_audio.py
```

产出：`audio/sfx/*.wav`（9 个，各归一化到 −6 dBFS）、`audio/music_bed.wav`
（550 s / 98 BPM / 峰值 −13.2 dBFS / RMS −25.5 dBFS）、`audio/sfx_mix.wav`（550 s / 峰值 −3.00 dBFS）。

## 3. 旁白（edge-tts，**全片统一语速**）+ 重排时间轴

```bash
cd /run/media/manu/3061aec8-10bf-45ee-abd2-03ec85b7f084/workspace
OMP_NUM_THREADS=4 cache/tubeforge/venv-ep02/bin/python \
  tubeforge/ep02_coin_paradox/scripts/build_voiceover.py \
  --voice en-US-ChristopherNeural --target-wpm 150
```

口径：**「语速一致」= 每分钟词数（wpm）全片一致**，不是 edge-tts 的 rate 参数一致。
旧版按「塞进固定窗口」逐幕自适应 rate（+0% ~ +32%），实测各幕 **128.8 ~ 183.0 wpm**（极差 54.2）⇒
同一支片子里有的幕很拖、有的幕很赶。新版把每幕都归到同一个目标 wpm：

* 每幕合成后按实测时长反推 rate，最多迭代 4 次，直到 wpm 落在目标 ±1.5 以内；
* 每幕窗口 = 该幕旁白实测时长 + 统一间隔（剩余时间平分，11 幕合计精确 550 s）⇒
  **台词多的幕自动长一点、台词少的幕自动紧一点**，没有长段空白、也没有挤压；
* 实测 2026-12-21：11 幕 **149.4 ~ 150.3 wpm（极差 1.0）**，幕间间隔 2.73 s。

产出：`audio/vo/sceneNN.mp3`（每幕原始 TTS）、`audio/voiceover.wav`（550 s 旁白轨）、
`audio/voiceover_report.json`（每幕 rate / wpm / 时长 / 窗口）、**`audio/timeline.json`（时间轴唯一真值）**。
若要换成 MiniMax TTS：把每幕 mp3 用 `mmx` 合成好放到 `audio/vo/`，
再改脚本里那一段循环为“直接使用已有 mp3”即可。

### 3.1 时间轴怎么被三方共用

`audio/timeline.json` 里每幕记 `start / end`（实际排期）与 `authored_dur`（该幕动画的设计时长）：

| 消费方 | 换算方式 |
|:--|:--|
| 画面 `web/engine.js` | 幕内时间 `lt = (t − start) / (end − start) × authored_dur` ⇒ 画面按**设计节奏**播放，重排时间轴不打乱动画 |
| 音效 `audio/build_audio.py` | cue 记的是**幕内局部秒数**，绝对时刻 `= start + 局部 × (end − start) / authored_dur` ⇒ 音效跟着画面走 |
| 旁白 `scripts/build_voiceover.py` | 音频放在 `start + 间隔 / 2`，前后留白对称 |

改任何一处时长 ⇒ 先重跑 `build_voiceover.py`（它会重写 `audio/timeline.json`），再依次跑
`build_audio.py` → `render_video.py --full` → 混音；不要手改 `timeline.json`。

## 4. 封面

```bash
cd /run/media/manu/3061aec8-10bf-45ee-abd2-03ec85b7f084/workspace
cache/tubeforge/venv-ep02/bin/python tubeforge/ep02_coin_paradox/scripts/render_thumb.py
# -> cache/tubeforge/ep02_coin_paradox/output/thumbnail.png (1280x720)
# -> cache/tubeforge/ep02_coin_paradox/output/thumbnail_mobile_168x94.png (168x94)
```

## 5. 关键帧自检（11 幕各一张，零 JS 异常）

```bash
cd /run/media/manu/3061aec8-10bf-45ee-abd2-03ec85b7f084/workspace
OMP_NUM_THREADS=4 cache/tubeforge/venv-ep02/bin/python \
  tubeforge/ep02_coin_paradox/scripts/render_video.py --test-stills
# -> cache/tubeforge/ep02_coin_paradox/stills/sceneNN_t*.png
```

## 6. 渲染整片（16,500 帧）

```bash
cd /run/media/manu/3061aec8-10bf-45ee-abd2-03ec85b7f084/workspace
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 \
cache/tubeforge/venv-ep02/bin/python tubeforge/ep02_coin_paradox/scripts/render_video.py \
  --full --workers 3
# -> cache/tubeforge/ep02_coin_paradox/ep02_visuals.mp4  (H.264 yuv420p crf18)
```

分段试片：`--segment 0 35 --out .../ep02_open.mp4`（只出前 35 s）。

## 6.5 确定性自检（两次独立加载，同帧逐像素比对）

```bash
cd /run/media/manu/3061aec8-10bf-45ee-abd2-03ec85b7f084/workspace
cache/tubeforge/venv-ep02/bin/python tubeforge/ep02_coin_paradox/scripts/check_determinism.py \
  --times 100 275 425
# 2026-12-21 实测：3 帧 x 2 次独立浏览器会话 -> sha256 全部 IDENTICAL
```

## 6.6 运动度自检（每幕不许死静尾段）

```bash
cd /run/media/manu/3061aec8-10bf-45ee-abd2-03ec85b7f084/workspace
# (a) 渲染前：对实时页面按间隔抽帧
cache/tubeforge/venv-ep02/bin/python tubeforge/ep02_coin_paradox/scripts/check_motion.py --step 4
# (b) 交付前：直接检查已渲染成片（更强）
cache/tubeforge/venv-ep02/bin/python tubeforge/ep02_coin_paradox/scripts/check_motion.py \
  --mp4 cache/tubeforge/ep02_coin_paradox/ep02_visuals.mp4
```

判据：相邻采样帧 PSNR = inf ⇒ 像素完全相同 ⇒ 死静段；出现死静即非零退出。

## 7. 混音成终版

```bash
cd /run/media/manu/3061aec8-10bf-45ee-abd2-03ec85b7f084/workspace
C=cache/tubeforge/ep02_coin_paradox
ffmpeg -y -i $C/ep02_visuals.mp4 -i $C/audio/voiceover.wav -i $C/audio/sfx_mix.wav \
       -i $C/audio/music_bed.wav -filter_complex \
"[1:a]volume=1.0[vo];[2:a]volume=0.85[sfx];[3:a]volume=0.35[bed];[vo][sfx][bed]amix=inputs=3:duration=longest:normalize=0[out]" \
       -map 0:v -map "[out]" -c:v copy -c:a aac -b:a 192k -ar 48000 -ac 2 $C/ep02_final.mp4
```

（`scripts/render_video.py --voiceover … --sfx … --bed … --final …` 内部调同一条 ffmpeg 合成命令，增益 1.0 / 0.85 / 0.35 ⇒ 两条路径产出的音频**逐样本一致**；2026-12-21 实测解码 PCM md5 = `61ef99aa4cd16c8e5f335b4e2e965ba9`（两法相同）。）

---

## 确定性怎么保证

1. **唯一时钟**：`window.__setTime(t)`（t = 帧号 / fps）。页面里没有 `requestAnimationFrame`、
   没有 `Date.now()`、没有 `Math.random()`；预览条里的动画只在 `?preview=1` 下存在，抓帧时不加载。
2. **数学不在浏览器里算**：所有数字由 `math_verify.py` 算完写进 `data/sim_data.json`，
   浏览器只负责画；100 名玩家的轨迹用固定 `seed=42`（`random.Random(42)`）预生成。
3. **逐帧可复现**：同一台机器上重跑 `render_video.py --full`，得到的 PNG 序列逐像素一致。

## 与原始需求的差异（已在本轮处理）

| 需求 | 本实现 | 说明 |
|:--|:--|:--|
| 产物目录 `output/`、`audio/sfx/` | 落在 `cache/tubeforge/ep02_coin_paradox/` | tubeforge 仓库零数据铁律：二进制不入库 |
| TTS（未指定引擎） | `edge-tts`（免费、无 key） | 逐幕自适应语速，保证装进每幕窗口 |
| 目录结构未列 `build_voiceover.py` | 补了这个脚本 | 文档只要求“存旁白稿 + 打印混音命令”，实际把配音也做了 |
| 目录结构未列 `check_determinism.py` | 补了这个脚本 | 用两次独立会话比对同帧字节，证明「无随机源」不是口号 |
| 字体 Space Grotesk / Inter | 本机没有，回退 Liberation Sans / DejaVu Sans Mono | 文档本身允许这两个 fallback |
