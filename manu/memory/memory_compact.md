# manu/memory/memory_compact.md — 5 分钟速览卡（tubeforge）

> **新会话第一眼读这个。** 完整上下文在 `manu/memory/memory.md`，铁律正文在 `manu/memory/rules.md`。
> 🔴 **要贴给别的模型 / 换模型接手 ⇒ 先给 `manu/memory/.slim_memory.md`（精简档）**。
> **版本**：2026-12-28 · **四层 memory**（精简档 `.slim_memory.md` → 速览卡（本文件）→ 主档 `memory.md` → 铁律 `rules.md`）

---

## 30 秒摘要

- `tubeforge` 是**独立 git 仓库**（`workspace/tubeforge/`，首个 commit `d44bd7c`；远端 `ortegahz` → `github.com/ortegahz/tubeforge.git`，由用户或其 IDE 事后添加（推断，未确认）），用来做「AI 辅助的 YouTube 视频创作」。
- 核心是**纯标准库**的 dry-run 流水线：选题 → 脚本 → 分镜 → 元数据 → 发布闸门；**不联网、不花钱、不生成媒体、不上传**。
- 外部能力（LLM / TTS / 图像 / 视频 / 上传 / 分析）**只有接口 + stub**，调用即抛异常。
- **赛道已定**（用户 2026-12-16 规格书）：英文数据科普 / 量化金融解说长视频（8.5~9.5 分钟），EP01 = sequence of returns risk；
  **频道名已定**（`Math of Money` / `@MathOfMoneySim`，2026-12-17 用户在 Studio 设定）；受众细分 / 变现路径 / 预算 / 单价仍未确定 —— 等用户确认，**不许替用户编造**。
- 平台事实（YPP 门槛、AI 披露、Data API 配额等）**只写带来源 URL + 核实日期的**，其余标「未核实」。
- **EP02 视频工程已建成（2026-12-21）**：`tubeforge/ep02_coin_paradox/` —— 11 幕 / 550 s / 16,500 帧 @30fps / 1920×1080，
  **全代码渲染**（纯 HTML/CSS/SVG + Canvas 2D，零外部素材）；数学核验 **49 项断言全绿**（浏览器只画不算）；
  **左上角无场景标签**（去 PPT/AI 味）＋ **全片旁白统一 150 wpm**（极差 1.0），时间轴按旁白长度重排。
  程序化 SFX + 98 BPM 音乐床 + 127 条 cue 混音；edge-tts 旁白**全片统一 150 wpm**（极差 1.0）；产物在 `cache/` 下。
- **每幕不许死静**（2026-12-21 补做）：11 幕接确定性微动效 + `scripts/check_motion.py`（`psnr` 自检，可直接查成片）。
- **投资包装口径（2026-12-22 新增铁律十六）**：标题 / 封面 / 简介前两行要让普通投资者 **1 秒内**看出「这是我的钱 / 收益 / 亏损风险」；
  已上线的一期改包装**只改元数据 + 封面，不重传视频、不动可见性**。
- **EP03 已建成并上线（2026-12-28）**：`tubeforge/ep03_shannons_demon/` ——《How Two 0% Return Investments Turn $10,000 Into $105,451》
  （Shannon's Demon），**8 幕 / 458.648 s / 13,759 帧 @30fps / 1920×1080** ＋ Short 38.948 s；全代码渲染、零外部素材；
  `sim.py` 25 项断言全绿、`check_numbers.py` 65 项全过、qa_report **33/33**；成片 **−14.3 LUFS / TP −2.0 dBFS**；
  **两轮三方审核**（M4 / M3.1-Flash / DeepSeek-Flash）后**三方全 PASS**；`video_id = i1y8g9UnqAg`、**public**、封面 / 播放列表 / 字幕均已设。

## 当前状态（2026-12-16 实测）

| 项 | 事实 |
|:--|:--|
| 单测 | **139** 条全绿（`unittest`；2026-12-17 实测，含上传脚本 59 条；2026-12-16 时为 80 条） |
| dry-run 端到端 | 草稿态 = `blocked`（6 blocker / 8 warning）；补齐人工确认项 = `ready_for_review`（0 blocker / 2 warning） |
| 单次 run 产物 | 13（草稿态）/ 14（补齐确认态）个文件（`prompts/`、`storyboard.md`、`metadata.md`、`thumbnail_brief.md`、`publish_checklist.md`、`generation_plan.json`、`topic_score.json`、`package.json`） |
| 媒体 / 联网 | **零**（dry-run 只写文本与 JSON） |
| 花费 | 0（台账 `outputs/ledger/spend.jsonl` 为空） |
| EP01（2026-12-16；2026-12-17 起**含 BGM 版**） | 成片 `cache/ep01_sequence_risk/ep01_sequence_risk_final.mp4` = **527.800 s**，封面 / 字幕 / 发布包齐全；BGM = CC0 铺底 −33.0 LUFS（纯旁白版 `ep01_sequence_risk_final_nobgm.mp4`）；管线在 `cache/ep01_sequence_risk/src/`（**不在本仓库内**）；真实花费 TTS 11 次 ＋ ASR 10 次，**金额未核实**（需查 MiniMax 控制台） |
| EP01 发布 | `video_id = vCGjysGKpcQ`，2026-12-17 已公开；封面 `thumbnail_v2.jpg`；播放列表 `Math of Money: Visual Simulations`（公开） |
| 频道包装 | 名称 `Math of Money` / `@MathOfMoneySim` / 纯图形头像 + 横幅 / 简介变体 A / 关键词已保存 / 联系信息留空（用户在 Studio 手工完成） |
| 上传管线 | `src/publish_youtube.py` ＋ `src/generate_channel_art.py` ＋ `tests/test_publish_youtube.py` ＋ `channel/`；dry-run 22 ok / 0 error / 0 warn；方法 `manu/skills/youtube-upload/SKILL.md`；凭证 `~/.config/tubeforge/`（不入库） |
| 远端 | `ortegahz` → `github.com/ortegahz/tubeforge.git`（首个 commit 之后由用户或其 IDE 添加（推断，未确认）；URL 内含明文 PAT ⇒ 不写入任何文件，建议改 SSH / credential helper）；**2026-12-21 实测远端 master = `0671835`** |
| EP02（2026-12-21） | 11 幕 / 550 s / 16,500 帧 @30fps / 1920×1080 代码渲染成片；`math_verify.py` 49 项断言全绿；
  `ep02_visuals.mp4`（无声）+ `ep02_final.mp4`（混音终版）+ 封面 1280×720 / 168×94；旁白 edge-tts **统一 150 wpm**（149.4~150.3）；**逐幕微动效消除死静尾段**（`check_motion.py` 抽帧 `psnr` 自检，最小 18.05 dB（S1）～ 22.38 dB（S10））；产物全在 `cache/tubeforge/ep02_coin_paradox/` |
| EP02 上传（2026-12-21，用户授权） | `video_id = 8K1k8j5uHB4`，上传时 private、**用户当晚自行改为 public**（2026-12-22 回读确认），`uploadStatus=processed`；categoryId 28 / en；已入播放列表 `Math of Money: Visual Simulations`；**字幕已传**（en）（captions.insert 需 `youtube.force-ssl` scope，已补授权） |
| EP02 外包装改版（2026-12-22） | 标题 →《Why a +5% Edge Still Bankrupts Most Investors》（45 字符）；简介前两行 → 投资口径（194 / 269 字符，总 2605 B，11 章节不变）；封面加投资语境腰线（保留 `$10,000 → $52` ＋ `+5% EDGE`）；标签 15 → 16 个投资垂类；**视频未重传、可见性仍 public**；ytimg 本次能取到新封面（92,477 B） |
| 《龙舟》（2026-12-21） | `tubeforge/dragonboat/`：4 分钟中英双语口播+转写交付件，15 段 ×2 语 = 30 句，总长 **241.864 s**（已入库 `19fbaf6`）；转写按 TTS 实测时长对齐，**未跑 ASR 回环** |
| EP03（2026-12-28） | 8 幕 / 458.648 s / 13,759 帧 @30fps / 1920×1080 ＋ Short 38.948 s / 1080×1920；`sim.py` 25 断言全绿（seed 20261225 / 1,000 路径）、`check_numbers.py` 65 项全过；旁白 edge-tts 统一 150 wpm（极差 0.9）；成片 −14.3 LUFS / TP −2.0 dBFS / 音视频差 0.015 s；字幕 121 cue；封面 1280×720 / 521,134 B（右下留空）；`qa_report.py` **33/33**；产物全在 `cache/tubeforge/ep03_shannons_demon/` |
| EP03 审核（2026-12-28） | 两轮三方审核（DeepSeek-Flash / MiniMax-M3.1-Flash / MiniMax-M4）：第一轮 DeepSeek-Flash **FAIL**（S4 尾段红字与绿胶囊重叠）⇒ 修 `web/engine.js`（红字 `m.y0+40` → `m.y0+150`）＋ 重渲 chunk_03 ⇒ 第二轮**三方全 PASS**；**M4 子代理三次派发跑偏 ⇒ M4 审核由主会话执行** |
| EP03 上传（2026-12-28，用户当轮授权） | `video_id = i1y8g9UnqAg`，**privacyStatus = public**、categoryId 28、en、16 tags；封面 `thumbnails.set` 成功；已入播放列表 `Math of Money: Visual Simulations`（PLVPkNHECUS4A）；字幕 en 已传（status = serving）；上传后回读 `uploadStatus = uploaded`（processed 待确认）；花费 0 |

## 十六条铁律（速览，正文见 `rules.md`）

授权闸门 · 花钱闸门 · 发布闸门 · 原创与合规 · 数字纪律 · 零数据（**图片 / 视频 / 音频不入库，放 `cache/`；内容提炼成 md 或留生成命令 / prompt**）· 密钥 · 事实进 memory 方法进 skill ·
可复现 · 资源闸门 · 非破坏 · 外部 skill 只引用 · **画面闸门（不许死静尾段）** · **语速一致（全片统一 wpm）** · **去模板感（不许场景标签）** · **投资包装口径（1 秒看出是我的钱；改包装只改元数据 + 封面）**。

## 关键真值

- 产物根 `outputs/<run_id>/`（gitignored；**run 目录已存在 ⇒ 拒绝覆盖，退出码 3**）。
- 发布状态只有 `blocked` / `ready_for_review`，**没有「已发布」态**；请求体预览恒显式 `privacyStatus` / `hasPaidProductPlacement` / `containsSyntheticMedia`。
- 单价一律留空；缺单价 ⇒ 估算标 `unknown`；单条上限未设 ⇒ 有付费计划即 blocker。
- 分镜时长按 **4.5 字/秒**估算（来源 `duanju/cost_model.py`，**本工程未实测**）。

## 导航

| 主题 | 文件 |
|:--|:--|
| 入口说明 | `README.md` |
| 工程结构 / 能力边界 / 外部依赖 md5 | `project_structure.md` |
| 频道定位与变现（全部待确认） | `channel_and_monetization.md` |
| 决策日志 | `decisions.md` |
| 平台规则与合规（含未核实清单） | `platform_rules.md` |
| 逐次事实记录 | `records/README.md` |

## 未决

受众细分 / 语言 / 变现路径 / 预算币种与上限 / 各服务单价 / 平台未核实项（`platform_rules.md` §8）/ 真实后端（TTS / 图像 / 视频 / LLM / 分析仍未实现；上传已由 `src/publish_youtube.py` 实现）/ EP01 上线后未核实项（`containsSyntheticMedia` 是否生效、软字幕轨是否被自动导入、`categoryId=28` 映射、quota 单价、播放列表 id）/ **EP02 未上传未发布、旁白未人耳试听、TTS 换引擎需重跑** / **《龙舟》转写未跑 ASR 回环**。

补充（2026-12-28）：**EP03 上线后未核实项** —— `uploadStatus` 是否转 `processed`；`containsSyntheticMedia` 已随 insert 写入但 `videos.list` 不回显（以 Studio 为准）；旁白未人耳试听；审核建议项未修（不阻断）：S5 开头约 5.6 s 正文区近空、S6 胶囊「TOP 10% > $1.69M」比 p90 = 1,687,215 高 0.17%（`money()` 取整）、`publish_kit.md` AI disclosure 行引号未闭合、dry-run 唯一 warn = `PRODUCTION_LOG.md` 缺失、categoryId 28 离线推定。
