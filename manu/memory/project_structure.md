# manu/memory/project_structure.md — 工程结构与约定（事实）

> **版本**：2026-12-28 · 本文件是**事实层**：结构、约定、能力边界、外部依赖 md5。
> 「怎么做」在 `manu/skills/yt-video-producer/SKILL.md`；本文件**不写操作步骤**。

---

## 1. 定位

`workspace/tubeforge/` —— **AI YouTube 视频创作工程**，独立 git 仓库（`git init`，**已有首个 commit `d44bd7c`；已有远端** `ortegahz` → `github.com/ortegahz/tubeforge.git`，首个 commit 之后由用户或其 IDE 添加（推断，未确认））。
EP01 的制作管线与产物在 `cache/ep01_sequence_risk/`（**不属于本仓库**，本仓库不含任何渲染 / TTS 代码）。
EP01 的制作管线与产物在 `cache/ep01_sequence_risk/`（**不属于本仓库**，本仓库不含任何渲染 / TTS 代码）；该目录 2026-12-17 起是**独立 git 仓库**（首个 commit `175674c`，无远端）。
参考 `ultralytics/manu/`（yolo）与 `qlib/manu/`（qlib）的工程约定建立，**沿用同一套 memory / skill / AGENTS / CMDS 机制**。

## 2. 目录结构（2026-12-21 实测）

| 路径 | 作用 | 入库 |
|:--|:--|:--|
| `AGENTS.md` | 工程级规约（继承全局 `~/.codex/AGENTS.md`） | ✅ |
| `CMDS.md` | 全部可跑命令 | ✅ |
| `README.md` | 工程说明 | ✅ |
| `pyproject.toml` | 打包元数据（**零第三方依赖**；dev extra 仅 ruff） | ✅ |
| `.gitignore` | 产物 / 数据 / 媒体 / 密钥 / 缓存一律排除 | ✅ |
| `.env.example` | 环境变量**占位符**（绝无真 key） | ✅ |
| `configs/channel.toml` | 频道定位（**全部未确定**） | ✅ |
| `configs/pipeline.toml` | 流水线参数（语速 / 打分 / 合规 / 元数据限额 / 预算） | ✅ |
| `configs/youtube.toml` | 发布默认值（默认 `private`；分类未确定） | ✅ |
| `tubeforge/` | 核心包（纯标准库） | ✅ |
| `tubeforge/config.py` | 配置加载（`tomllib`） | ✅ |
| `tubeforge/models.py` | 数据模型（Topic / Script / Storyboard / Metadata / Asset / Finding / CheckContext） | ✅ |
| `tubeforge/niche.py` | 选题打分（红线否决 → 帕累托前沿 → 前沿内加权） | ✅ |
| `tubeforge/script.py` | 脚本载入 / 草稿骨架 / 脚本→分镜 | ✅ |
| `tubeforge/metadata.py` | 标题 / 描述 / 章节 / 标签 / AI 披露判定 | ✅ |
| `tubeforge/compliance.py` | 合规闸门（blocker / warning） | ✅ |
| `tubeforge/budget.py` | 成本估算与预算护栏 | ✅ |
| `tubeforge/ledger.py` | 花费台账（append-only） | ✅ |
| `tubeforge/providers.py` | 外部能力**接口 + dry-run stub**（提示词 / 生成计划） | ✅ |
| `tubeforge/publish.py` | 发布闸门（待审清单 + 请求体预览） | ✅ |
| `tubeforge/pipeline.py` | 端到端编排与产物落盘 | ✅ |
| `tubeforge/cli.py` | CLI（`plan` / `score` / `publish-check` / `register` / `ledger`） | ✅ |
| `tests/` | 纯 `unittest` 单测（本机零安装可跑） | ✅ |
| `examples/` | 示例输入（脚本 / 素材清单 / 打分输入） | ✅ |
| `docs/` | 流水线说明 + 变现与合规 | ✅ |
| `manu/AGENTS.md` | 自研层规约 | ✅ |
| `manu/memory/` | 事实层（四层 + 专题档 + `records/`） | ✅ |
| `manu/skills/` | 方法层（`REGISTRY.md` + `install_project_skills.sh` + `yt-video-producer/`） | ✅ |
| `manu/tools/` | 工具脚本（`check_memory.py`） | ✅ |
| `src/publish_youtube.py` | **真实上传脚本**（独立于 `tubeforge/` 包）：manifest 强校验 / `--dry-run` / `--auth` / `--upload` / `--update-metadata-only` / 幂等 / 默认 `private`；**2026-12-22：`--update-metadata-only` 只发 snippet（不写 `status.privacyStatus`）⇒ 改元数据不动线上可见性**，并回读线上可见性写入 upload_state.json | ✅ |
| `src/generate_channel_art.py` | 频道头像 / 横幅纯代码渲染（`--name` / `--initials` / `--tagline` / `--outdir`） | ✅ |
| `tests/test_publish_youtube.py` | 上传脚本单测（63 条；2026-12-22 新增 4 条：更新不写 status / 回读可见性 / 失败兜底） | ✅ |
| `requirements-upload.txt` | 上传依赖清单（`google-api-python-client` / `google-auth-oauthlib` / `google-auth` / `PySocks`） | ✅ |
| `channel/` | 频道包装**文本源**：`channel_profile.md` / `MANUAL_STUDIO_STEPS.md` / `BRANDING_KIT.md` / `ASSETS.md` / `channel_branding.json`；**图片不入库**，现存 `<workspace>/cache/tubeforge/channel_art/`（占位套 + 6 套候选） | ✅ |
| `manu/skills/youtube-upload/` | 上传方法 skill 源（2026-12-17 新增） | ✅ |
| `.venv-upload/` | 上传依赖虚拟环境（**gitignored**） | ❌ |
| `.codex/skills/yt-video-producer/` | skill **部署副本**（repo 级） | ✅（由安装脚本生成） |
| `outputs/` | 运行产物 / 台账 / 登记（**gitignored**） | ❌ |
| `ep02_coin_paradox/` | **EP02 视频工程**（2026-12-21 新增）：`math_verify.py`（数学核验 + 断言 + 导出 `data/sim_data.json`）+ `web/`（`index.html` / `styles.css` / `engine.js` / `thumbnail.html`，确定性 `window.__setTime(t)`）+ `scripts/`（`render_video.py` / `render_thumb.py` / `build_voiceover.py` / `check_determinism.py` / `check_motion.py` 运动度自检（抽帧 `psnr`，`--mp4` 可查成片）/ `qa_report.py` 汇总自检）+ `audio/`（`build_audio.py` 程序化音效 + `cue_sheet.json` **幕内局部时刻** + `timeline.json` **时间轴唯一真值**）+ `voiceover/script.txt`（逐字旁白稿） | ✅（纯文本源） |
| `ep02_coin_paradox/data/sim_data.json` | EP02 片中数字的**唯一真值**（由 `math_verify.py` 生成，49 项断言） | ❌（`data/` 被 gitignore；可重跑再生） |
| `dragonboat/` | **《龙舟》双语短视频口播 / 转写交付件**（2026-12-21 新增，来源未提供口播稿，稿件为本次自拟）：`script_bilingual.md` / `script_bilingual.json` / `timing.json` / `TTS_TIMING.md` + 4 个 Python 脚本；30 句 edge-tts 逐句实测，总长 **241.864 s**（2026-12-21 commit `19fbaf6` 入库） | ✅（文本源；`*.srt`/`*.vtt` 不入库） |
| `ep03_shannons_demon/` | **EP03 视频工程**（2026-12-25 新增，2026-12-28 整片重渲后上线）：`README.md` / `script_ep03.md` / `short_script_ep03.txt` / `metadata_ep03.md` / `qa_report.md` + `src/sim.py`（数学核验 + 25 项断言 + 导出 `data/metrics.json`）+ `web/`（`index.html` / `kit.js` / `engine.js` / `short.*` / `thumbnail.*`，确定性 `window.__setTime(t)`）+ `scripts/`（`render_video.py` / **`render_chunks.sh` 分块可续渲** / `render_thumb.py` / `build_voiceover.py` / `build_subtitles.py` / `build_metadata.py` / `check_determinism.py` / `check_motion.py` / `check_numbers.py` 零手填数字闸门 / `mux_final.py` / `qa_report.py`）+ `audio/`（`build_audio.py` + `timeline.json` 时间轴唯一真值 + `words.json` / `cue_sheet.json` / `short_*`） | ✅（纯文本源） |
| `ep03_shannons_demon/data/metrics.json` | EP03 片中数字的**唯一真值**（由 `src/sim.py` 生成，25 项断言） | ❌（`data/` 被 gitignore；可重跑再生） |
| `ep03_shannons_demon/data/script_numbers.json` | **手写源**：口播 / 画面每个数字 → `metrics.json` 字段 + 取整口径的契约，`scripts/check_numbers.py` 逐条核验（65 项） | ✅ **必须入库**（2026-12-28 `git add -f` 跟踪；⚠️ `data/` 整目录被 `.gitignore` 忽略，会**静默漏掉这个手写源**） |
| `manu/skills/yt-video-producer/references/multi-agent-review.md` | **上传前多 agent 审核闸门 SOP**（2026-12-28 新增）：三方独立审 ＋ 主 M4 裁定 ＋ 返工复审；`SKILL.md` §6.1 与 `youtube-upload` §4 引用 | ✅ |

## 2.1 外部工具链事实（2026-12-21 实测，本机）

| 工具 | 位置 / 版本 | 用途 |
|:--|:--|:--|
| 系统 Chrome | `/usr/bin/google-chrome` 158.0.8127.36 | Playwright 用 `channel="chrome"` 驱动，**免下 Chromium** |
| venv（EP02） | `workspace/cache/tubeforge/venv-ep02`（python 3.14.6 / numpy 2.5.5 / playwright 1.66.1） | 音频合成 + 抓帧渲染（gitignored，在 `cache/` 下） |
| edge-tts | `workspace/cache/dragonboat/venv-tts/bin/edge-tts` 7.4.2 | **免费**英文 TTS（无 key / 无付费），复用 dragonboat 工程的 venv |
| ffmpeg / ffprobe | 系统自带 | 编码 / 混音 / 时长核验 |
| 可用字体 | Liberation Sans / DejaVu Sans / DejaVu Sans Mono / Noto Sans（**无** Space Grotesk / Inter） | 视觉系统走文档允许的 fallback 栈 |
| Python（系统） | `/usr/bin/python3` 3.14.4，**无 pip / 无 numpy** | 纯标准库脚本（`math_verify.py`）可直接跑 |

## 3. 目录约定

- **源 vs 产物**：能重跑出来的（产物 / 媒体 / 台账 / 数据）一律落 `outputs/` 并 gitignore；版本库只放源。
- **二进制不入库**（rules 六）：图片 / 视频 / 音频放 `cache/`（本工程 `<workspace>/cache/tubeforge/`），仓库内只留 md / py / json / toml / sh；图片内容提炼成 md（`channel/ASSETS.md`）或留生成命令 / prompt。
- **事实 vs 方法**：事实进 `manu/memory/`，方法进 `manu/skills/`。
- **skill 源 vs 部署**：唯一编辑源 `manu/skills/<name>/`；部署副本 `tubeforge/.codex/skills/<name>/` +
  `~/.codex/skills/<name>/`，由 `manu/skills/install_project_skills.sh` 复制 + 逐文件 md5 校验。
- **新增目录前先问**：是事实还是方法？是源还是产物？

## 4. 能力边界（已实现 / 未实现）

| 能力 | 状态 | 说明 |
|:--|:--|:--|
| 配置加载 / 数据模型 / CLI | ✅ 已实现 | 纯标准库 |
| 选题打分（含变现潜力维度） | ✅ 已实现 | 红线否决 → 帕累托前沿 → 前沿内加权 |
| 脚本 → 分镜 / 元数据 / 章节 / AI 披露标记 | ✅ 已实现 | 文本与 JSON 产物 |
| 合规闸门 / 发布闸门 / 成本护栏 / 台账 | ✅ 已实现 | 只出 `blocked` / `ready_for_review` |
| LLM 扩写 / TTS 配音 / 图像 / 视频生成 | ❌ **未实现** | 只有提示词文本 + 生成计划；`providers.execute` 抛 `NoBackendImplemented` |
| 媒体合成（ffmpeg 等） | ❌ **未实现** | 本工程不渲染、不出片 |
| 真实上传 | ✅ **已实现（独立脚本）** | `src/publish_youtube.py`（2026-12-17）；`tubeforge/publish.execute_upload` 仍恒抛 `PublishNotAuthorized`（包内闸门未放宽） |
| 数据分析 / 复盘取数 | ❌ **未实现** | 无后端；复盘靠人工记录进 `manu/memory/records/` |

## 5. 外部依赖（只读引用，2026-12-16 实测 md5）

| 文件 | md5 | 本工程怎么用 |
|:--|:--|:--|
| `~/.codex/skills/ai-video-gen/SKILL.md` | `cdbe673c6dca19521648855ff2352a00` | 人物视频生成 / 换配乐规程；**只引用**，不复制不改 |
| `~/.codex/skills/ai-image-edit/SKILL.md` | `c9568a4eebd833bbb292a16371c89e75` | AI 改图 / 出图规程；**只引用** |
| `~/.agents/skills/mmx-cli/SKILL.md` | `e29b9002bf94217179d476e0ecf0a59b` | MiniMax CLI（文本 / 图像 / 视频 / 语音）；**只引用** |
| `~/.agents/skills/mmx-cli/h3-video/SKILL.md` | `37b289ad79898b690293210204815a06` | H3 视频生成；**只引用** |
| `workspace/duanju/cost_model.py` | `f55b4a9d70c1031827926a612d257808` | 短剧成本测算；**只读参考**，本工程只取其第 93 行「中文约 4.5 字/秒」假设 |

🔴 `duanju/cost_model.py` 自述其单价来源为 MiniMax 官方 Pay-as-you-go 定价页；**本工程未核实**，因此**不引用其任何单价**
（`configs/pipeline.toml` 的 `[budget.prices]` 一律留空）。功能上也不重复它：duanju 是「短剧成本测算」，
tubeforge 是「YouTube 视频创作流水线 + 发布闸门」。

## 6. 与其它工程的关系

- `ultralytics/`（yolo）、`qlib/`：**只读**。本工程沿用其 memory / skill / AGENTS 约定，不改其任何文件。
- `duanju/`：**只读**。仅引用一条语速假设。
- workspace 根、其它 skill、`~/.codex/config.toml`、`~/.codex/AGENTS.md`：**只读**。
