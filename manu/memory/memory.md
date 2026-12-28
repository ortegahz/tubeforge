# manu/memory/memory.md — 主索引（tubeforge · AI YouTube 视频创作工程）

> **定位**：**活文档**。只保留**当前状态、当前结论、铁律速览、导航表**。
> **怎么用**：① 日常先读本文件；② 动手前读 `manu/memory/rules.md`；③ 单一主题跳 §3 导航表的专题档；
> ④ 需要「怎么做」而非「做过什么」时用 `manu/skills/`。
>
> **版本**：2026-12-28 · **工程**：`workspace/tubeforge/`（独立 git 仓库；首个 commit `d44bd7c`；远端 `ortegahz` → `github.com/ortegahz/tubeforge.git`，由用户或其 IDE 事后添加（推断，未确认））

---

## 0. 铁律速览（正文在 `manu/memory/rules.md`，**动手前必读**）

| # | 铁律 | 一句话 |
|:--|:--|:--|
| 一 | **授权闸门** | 真实上传 / 付费生成 / 任何下载**默认关闭**，须用户**当轮明确授权** |
| 二 | **花钱闸门** | 单价未核实 ⇒ 估算标 unknown；单条预算上限未设 ⇒ 只要计划里有付费调用就是 blocker |
| 三 | **发布闸门** | 只产出「待审清单 + dry-run 计划」；状态只有 blocked / ready_for_review，**没有「已发布」态** |
| 四 | **原创与合规** | 原创声明 / 素材授权 / 肖像同意 / AI 披露 / 儿童内容 / 付费推广，缺一即 blocker |
| 五 | **数字纪律** | 平台数字只许带来源 URL + 核实日期；否则写「未核实，需用户确认」；不替用户编造赛道 / 收益 |
| 六 | **零数据** | 版本库只放「源」（md / py / json / toml / sh 等文本）；产物 / 媒体 / 台账 / 数据集一律 gitignore；**图片 / 视频 / 音频放 `cache/`，内容提炼成 md 或留生成命令 / prompt，不存图片本身** |
| 七 | **密钥** | 密钥只进 `.env`（gitignored）；永不进 argv / 日志 / 仓库 / memory / 文档 |
| 八 | **事实进 memory、方法进 skill** | 回写触发器：结论 / 口径 / 缺陷定性 / 交付件 / 旧数字作废 / 交接 / 工程结构任一变化 ⇒ 当轮回写四层 |
| 九 | **可复现** | 每条结论带脚本相对路径 + 可复制完整命令 + 执行机 + 产物路径 |
| 十 | **资源闸门** | 动手前量 `free -m` / `uptime` / `nproc`；重活需授权；本工程默认零重活 |
| 十一 | **非破坏** | 只改本工程；`ultralytics/` `qlib/` `duanju/` 及其它 skill 只读；不 commit / push / 建远端 |
| 十二 | **外部 skill 只引用** | `ai-video-gen` / `ai-image-edit` / `mmx-cli` / `mmx-h3-video` 只引用，不复制、不修改 |
| 十三 | **画面闸门** | 长视频每幕须持续有可见变化，不许死静尾段（`psnr` 自检钉住） |
| 十四 | **语速一致** | 全片旁白统一 wpm（不许逐幕自适应），时间轴按旁白长度重排 |
| 十五 | **去模板感** | 画面不许出现「SCENE NN · …」页眉式场景标签 |
| 十六 | **投资包装口径** | 标题 / 封面 / 简介前两行要让普通投资者 1 秒内看出「这是我的钱 / 收益 / 亏损风险」；改包装只改元数据 + 封面，不重传、不动可见性 |

---

## 1. 当前状态快照（2026-12-28）

- **工程已建**：`workspace/tubeforge/`，独立 git 仓库（`git init`，**已有首个 commit `d44bd7c`；已有远端** `ortegahz` → `github.com/ortegahz/tubeforge.git`，首个 commit 之后由用户或其 IDE 添加（推断，未确认））。
- **EP01 已制作（2026-12-16，2026-12-17 起成片为含 BGM 版）**：成片 / 封面 / 字幕 / 发布包在 `cache/ep01_sequence_risk/`（**不在本仓库内**），制作管线在 `cache/ep01_sequence_risk/src/`；明细见 §5 活章与 `records/20261216.md`。
- **EP01 已上线（2026-12-17）**：`video_id = vCGjysGKpcQ`（含 BGM 成片，md5 `03c37263bc64c6a668ae69d4caf8e212`），已公开；封面 `thumbnail_v2.jpg`；播放列表 `Math of Money: Visual Simulations`（公开）。明细见 `records/20261217.md`。
- **频道包装已发布（2026-12-17，用户在 Studio 手工完成）**：名称 `Math of Money`、标识名 `@MathOfMoneySim`、纯图形头像 + 横幅（`channel/candidates/01_math_of_money_logo/`）、简介变体 A、关键词已保存、联系信息留空。
- **上传管线已落地（2026-12-17）**：`src/publish_youtube.py`（manifest 强校验 / `--dry-run` / `--auth` / `--upload` / 幂等 / 默认 `private`）＋ `src/generate_channel_art.py` ＋ `tests/test_publish_youtube.py` ＋ `channel/`；方法见 `manu/skills/youtube-upload/SKILL.md`；凭证在 `~/.config/tubeforge/`（不入库）。
- **核心实现**：纯标准库 `tubeforge/` 包 —— 配置加载 / 数据模型 / 选题打分 / 脚本→分镜 / 元数据 / 合规检查 /
  成本预算 / 花费台账 / providers（dry-run stub）/ 发布闸门 / CLI。
- **外部能力全部是接口 + dry-run stub**（`tubeforge/` 包）：不联网、不调付费 API、不生成媒体、不上传；真实上传由**独立脚本** `src/publish_youtube.py` 承担（不在包内，2026-12-17 落地）。
- **验收事实（2026-12-17 实测）**：单测 **139** 条全绿（`unittest`，含上传脚本 59 条；2026-12-16 时为 80 条）；dry-run 端到端跑通（草稿态 = blocked；补齐人工确认项后 = ready_for_review）；
  单次 run 产物 13（草稿态）/ 14（补齐确认态）个文件，**零媒体、零联网**；上传脚本 `--dry-run` 22 ok / 0 error / 0 warn。
- **memory / 专属 skill / 文档**：本轮一并落盘（见 §3 导航表）。
- **EP02 视频工程已建成（2026-12-21）**：`tubeforge/ep02_coin_paradox/` ——《Why a +5% Edge Still Bankrupts Most Investors》（2026-12-22 改外包装；原标题《Why a Winning Coin Flip Bankrupts Almost Everyone》），
  **11 幕 / 550 s（9:10）/ 16,500 帧 @30fps / 1920×1080**，**全代码渲染**（纯 HTML/CSS/SVG + Canvas 2D，零外部图片视频素材）；
  产物在 `workspace/cache/tubeforge/ep02_coin_paradox/`（仓库零数据，源码只进仓库）。
  - **数学核验**：`math_verify.py` **49 项断言全绿**（2026-12-21 实测），导出 `data/sim_data.json`；**浏览器只画不算**。
  - **确定性渲染**：唯一时钟 `window.__setTime(t)`（无 rAF / Date.now / Math.random）；Playwright 驱动**系统 Chrome**
    （`channel="chrome"`，免下 Chromium）；`--workers N` 分片并行编码后 concat。
  - **音频**：程序化 SFX 9 个（numpy 合成，各 −6 dBFS）+ 98 BPM 音乐床 550 s（RMS −25.5 dBFS）+ **127 条 cue**（存**幕内局部时刻**，绝对时刻由时间轴换算）音效混音（峰值 **−3.00 dBFS** ≤ −3）。
  - **旁白**：`voiceover/script.txt` 逐字保存（1,300 词 / 11 幕）；TTS 用 **edge-tts（免费、无 key）**，
    **全片统一 150 wpm**（实测 149.4 ~ 150.3，极差 1.0）；幕窗口按旁白长度重排（每幕 = 旁白时长 + 2.73 s 间隔，合计 550 s）；
    实际发声 356.6 s / 550 s（语音密度每幕 55.9% ~ 62.0%）。
    ⚠️ 旧口径「逐幕自适应 rate（+0% ~ +32%）把旁白塞进固定窗口」已作废（各幕 128.8 ~ 183.0 wpm，用户听着忽快忽慢）。
  - **封面**：`output/thumbnail.png` 1280×720 + `output/thumbnail_mobile_168x94.png` 168×94（纯 CSS/SVG，零外部素材）。
  - **语速统一 + 去场景标签（2026-12-21 第二轮）**：用户指出「左上角的 SCENE 标签像 AI 做的 PPT」＋「有的幕很拖、有的幕很赶」⇒ ① 删掉 11 幕左上角场景眉标；② 旁白改为**全片统一 150 wpm**（实测 149.4~150.3，极差 1.0；旧版 128.8~183.0，极差 54.2），**时间轴按旁白长度重排**（每幕窗口 = 旁白实测时长 + 统一间隔 2.73 s，合计 550 s），画面 / 音效 / 旁白共用 `audio/timeline.json`；③ 顺带修掉 `build_audio.py` 把 dB 当线性比值导致**音效混合被反相**的缺陷。
  - **逐幕微动效 + 运动度自检（2026-12-21 补做）**：目标文档要求「每 2~4 秒画面必须变化一次」，审计发现 **11 幕全部有死静尾段**（最长 S8 31 s / S6 27 s / S5 24 s）⇒ `web/engine.js` 每幕接入**由唯一时钟 `t` 驱动的确定性微动效**（脉动 / 光晕 / 环形 / 扫光 / 流动虚线），新增 `scripts/check_motion.py`（抽帧 + ffmpeg `psnr` 判相邻帧是否完全相同，**最小 PSNR 最小 17.18 dB（S1）～ 22.54 dB（S7）**），支持 `--mp4` 直接查成片。
  - ⚠️ **本轮踩坑并已固化**：凯利公式 `f* = p/a − q/b` 的 a/b 口径极易写反（写成「p/盈利 − q/亏损」会得 −25%）；
    正确口径是 **p/亏损比例 − q/盈利比例**（由 E[ln(1+f·g)] 导数为 0 推出），已写进脚本注释与断言。
- **EP02 已上传 YouTube（2026-12-21，用户当轮授权「帮我上传吧」＋「帮我添加封面」）**：
  `video_id = 8K1k8j5uHB4`，上传时**隐私 = private**（工程铁律默认 private）；**用户当晚自行改为 public**
  （2026-12-22 API 回读确认 privacyStatus = public、uploadStatus = processed）；
  标题《Why a Winning Coin Flip Bankrupts Almost Everyone》（**2026-12-22 已改为**《Why a +5% Edge Still Bankrupts Most Investors》）、
  categoryId 28、15 个 tags（**2026-12-22 改为 16 个投资垂类标签**）、language en、
  publishedAt 2026-12-21T06:52:09Z、duration PT9M11S、definition hd；
  **自定义封面 `thumbnails.set` 成功**（EP01 当年 403 只能手工做，这次 API 接受了）；
  已加入播放列表 `Math of Money: Visual Simulations`（PLVPkNHECUS4A，与 EP01 同列）。
  **字幕已传**（`captions.list` 回读 = `('en', 'English')`）：`captions.insert` 只接受 `youtube.force-ssl` scope，
  原 token 只有 upload+youtube ⇒ 403 insufficientScopes；已把 `youtube.force-ssl` 加进脚本 `SCOPES`，
  用户在浏览器重新授权后拿到 `~/.config/tubeforge/youtube_token_v2.json`，重跑（幂等，只补字幕）即成功。
  ⚠️ **封面只能确认「API 接受」**：ytimg 取回的 maxresdefault 对 EP01（本就有封面）与 EP02 返回**同一个占位图**，
  该路径无法独立验证；最终以 Studio 里看到的封面为准。
- **EP02 外包装改版已上线（2026-12-22，用户授权「根据这份定位文档修改 EP02」）**：**只改元数据 + 封面，视频本体未重传**；
  `video_id` 仍 `8K1k8j5uHB4`、`uploadStatus=processed`、duration 不变、**privacyStatus 仍 public**。
  ① 标题 →《Why a +5% Edge Still Bankrupts Most Investors》（45 字符）；② 简介前两行 → 投资口径（L1 194 字符 / L2 269 字符，简介总 2605 B、11 章节不变）；
  ③ 封面 → 底部加投资语境腰线（保留 `$10,000 → $52` 与 `+5% EDGE` 徽章）；④ 标签 15 个谜题向 → 16 个投资垂类。
  上线后 API 回读已确认四项全部生效；ytimg `maxresdefault` 本次**能取到新封面**（92,477 B），不再返回占位图。
- **《龙舟》双语短视频交付件已入库未提交（2026-12-21 新增，此前未进 memory）**：`tubeforge/dragonboat/`
  —— 4 分钟中英双语 AIGC 短视频的**口播与转写交付件**：15 段 × 中英各 1 句 = 30 句，edge-tts 逐句实测，
  总长 **241.864 s（4:01.9，目标 240 s，偏差 +0.8%）**；音频/混音等二进制在 `workspace/cache/dragonboat/`，
  `*.srt` / `*.vtt` 命中 `.gitignore` **不入库**；转写口径 = **按 TTS 实测时长对齐**，**未跑独立 ASR 回环**（未授权下模型）。
- **EP03 视频工程已建成并上线（2026-12-28；用户当轮授权「审核通过后自动上传 + 设封面 + 公开」）**：`tubeforge/ep03_shannons_demon/`
  ——《How Two 0% Return Investments Turn $10,000 Into $105,451》（Shannon's Demon；**2026-12-22 记录的「EP03 题材待定」作废**），
  **8 幕 / 458.648 s（7:38.65）/ 13,759 帧 @30fps / 1920×1080** ＋ **竖屏 Short 38.948 s / 1080×1920**，
  全代码渲染（纯 HTML/CSS + Canvas 2D，零外部素材，唯一时钟 `window.__setTime`）；产物在 `cache/tubeforge/ep03_shannons_demon/`（仓库零数据）。
  - **数学核验**：`src/sim.py` **25 项断言全绿**（seed 20261225，1,000 条路径，导出 `data/metrics.json`）；`scripts/check_numbers.py` **65 项全过**（口播 53 / 画面 10）。
  - **旁白 / 音频**：edge-tts `en-US-ChristopherNeural` **全片统一 150 wpm**（149.79~150.64，极差 0.9）；程序化 SFX ＋ EP01 已核验的 CC0 音乐床；
    成片 **−14.3 LUFS / TP −2.0 dBFS / 音视频时长差 0.015 s**。
  - **封面 / 字幕 / 运动度**：`output/thumbnail_ep03.png` 1280×720 / 521,134 B（右下角 240×120 留空，max luma 39.6）；`subtitles.srt` 121 cue（末条 455.898 s）；
    `scripts/check_motion.py` 8 幕无死静段（最小 PSNR 16.89 dB @S7）。
  - **机检**：`scripts/qa_report.py` **33/33 通过**（含 `publish_youtube.py --dry-run` 0 ERROR）。
  - **两轮三方审核**（用户当轮要求：MiniMax-M4 / MiniMax-M3.1-Flash / DeepSeek-Flash 各审一遍，主 M4 综合）：
    第一轮 DeepSeek-Flash 判 **FAIL**（唯一阻断项 = S4 尾段 t=195.1~198.7 s 红字「SWINGS EAT YOU」与绿胶囊「×10.5 IN 40 ROUNDS」重叠）；
    修复并重渲后**第二轮三方全 PASS**、无阻断项。
  - **上传**：`video_id = i1y8g9UnqAg`，**privacyStatus = public**、categoryId 28、en、16 tags、简介 1,976 字符（8 章节 / 来源 / CC0 署名 / AI 披露 / 免责声明）；
    **封面 `thumbnails.set` 成功**；已入播放列表 `Math of Money: Visual Simulations`（PLVPkNHECUS4A）；**字幕 en 已传**（`captions.list` 回读 status = serving）；
    上传后回读 `uploadStatus = uploaded`（processed 待确认）。**花费 0**（YouTube 上传不收费；无 `outputs/ledger`）。

---

## 2. 关键真值（唯一来源，别处没有第二份）

| 项 | 值 |
|:--|:--|
| 工程根 | `workspace/tubeforge/` |
| 产物根 | `outputs/<run_id>/`（gitignored；run 目录已存在 ⇒ **拒绝覆盖**，退出码 3） |
| 花费台账 | `outputs/ledger/spend.jsonl`（append-only，gitignored） |
| 已发布登记 | `outputs/registry/videos.jsonl`（gitignored） |
| 配置 | `configs/channel.toml` · `configs/pipeline.toml` · `configs/youtube.toml` |
| 频道定位 | 赛道 = **英文数据科普 / 量化金融解说长视频（8.5~9.5 分钟）**，用户 2026-12-16 规格书确定；EP01 = sequence of returns risk。**频道名 = `Math of Money`、标识名 `@MathOfMoneySim`（2026-12-17 用户在 Studio 设定）**；受众细分仍未确定；`configs/channel.toml` 仍未同步（`confirmed = false`） |
| EP01 成片 | `cache/ep01_sequence_risk/ep01_sequence_risk_final.mp4` = **527.800 s（08:47.8）· 含 BGM 版**（2026-12-17 加 CC0 铺底 −33.0 LUFS，见 `records/20261216.md` 追加条）；纯旁白版留作 `ep01_sequence_risk_final_nobgm.mp4`，旧版 `ep01_sequence_risk_final_v1.mp4`（528.533 s）供对照 / 回退 |
| EP01 管线 | `cache/ep01_sequence_risk/src/`（**不在 tubeforge 仓库内**）：pycairo ＋ Pillow 文字 ＋ ffmpeg 逐帧渲染；MiniMax `speech-2.8-hd` TTS（voice `English_expressive_narrator`，speed 0.85，44.1 kHz）；ASR 回转写做客观质检 |
| EP01 花费 | TTS **11 次** ＋ ASR **10 次**（制作日志记 10 / 9，本轮第 3 幕修正各 ＋1）；**金额未核实**（CLI 不返回金额，需查 MiniMax 控制台） |
| EP01 发布 | `video_id = vCGjysGKpcQ`（含 BGM 成片，md5 `03c37263bc64c6a668ae69d4caf8e212`）；2026-12-17 已公开；封面 `thumbnail_v2.jpg`；播放列表 `Math of Money: Visual Simulations`（公开）；脚本状态 `cache/ep01_sequence_risk/upload_state.json` |
| 上传管线 | `src/publish_youtube.py`（独立脚本，**不在 `tubeforge/` 包内**）：manifest 强校验 / `--dry-run` / `--auth` / `--upload` / 幂等 / 默认 `private`；`src/generate_channel_art.py` 出头像 + 横幅；方法见 `manu/skills/youtube-upload/SKILL.md` |
| 上传凭证 | `~/.config/tubeforge/youtube_client_secret.json` + `youtube_token.json`（**不入库**；可用 `TUBEFORGE_YOUTUBE_CLIENT_SECRET` / `TUBEFORGE_YOUTUBE_TOKEN` 覆盖）；依赖装在 `.venv-upload/`（gitignored） |
| 预算 | 币种未确定、单条上限未设（`[budget]` 留空） |
| 单价 | 一律留空（**不凭记忆写价**；填之前先核实官方定价页并回写 `platform_rules.md`） |
| 默认隐私 | `private`（预览请求体里**总是显式**写 `privacyStatus`） |
| 中文语速假设 | 4.5 字/秒，来源 `workspace/duanju/cost_model.py`（**本工程未实测**） |
| 外部依赖 md5 | 见 `project_structure.md` |
| EP02 工程 | `tubeforge/ep02_coin_paradox/`（源码）· 产物 `workspace/cache/tubeforge/ep02_coin_paradox/` |
| EP02 成片 | `cache/tubeforge/ep02_coin_paradox/ep02_final.mp4`（550 s，H.264 + AAC；渲染件 `ep02_visuals.mp4` 无声） |
| EP02 数学真值 | `ep02_coin_paradox/data/sim_data.json`（由 `math_verify.py` 生成，49 项断言） |
| EP02 工具链 | venv `cache/tubeforge/venv-ep02`（numpy 2.5.5 + playwright 1.66.1）· 系统 Chrome 158 · edge-tts 复用 `cache/dragonboat/venv-tts` |

---

## 3. 导航表（专题档）

| 主题 | 文件 |
|:--|:--|
| 入口说明 / 新条目写哪 / 怎么验 | `README.md` |
| 工程结构与约定 / 能力边界 / 外部依赖 md5 | `project_structure.md` |
| 频道定位与变现（**全部待用户确认**） | `channel_and_monetization.md` |
| 决策日志 | `decisions.md` |
| EP02 视频工程结构 / 复现命令 | `tubeforge/ep02_coin_paradox/README.md`（工程内文档，非 memory 专题档） |
| 外部平台规则与合规（来源 + 核实日期 + 核实方式） | `platform_rules.md` |
| 逐次事实记录载体 | `records/README.md` |

---

## 4. 未决 / 待用户确认

1. **频道名 / 受众细分 / 语言** —— 频道名已定（`Math of Money` / `@MathOfMoneySim`，2026-12-17）；**受众细分 / 语言仍未确定**；`configs/channel.toml` 仍未同步频道名（`confirmed = false`）。
2. **变现路径** —— 未确定（候选仅作提示：广告分成 / 粉丝赞助 / 会员 / 商品 / 品牌合作）。
3. **预算币种 / 单条上限 / 各服务单价** —— 未确定；单价须核实官方定价页后回写。
4. **平台未核实项** —— 见 `platform_rules.md` §8（标题 / 描述 / 标签 / 章节限额、Shorts 时长、hashtags、
   付费推广 part 挂载位置、OAuth 测试 refresh token 有效期、每日上传上限、任何 RPM / CPM / 收益预测）。
5. **真实后端** —— TTS / 图像 / 视频 / LLM / 分析**均未实现**（`providers.execute` 抛 `NoBackendImplemented`）；
   `publish.execute_upload` 仍抛 `PublishNotAuthorized`；**真实上传已由独立脚本 `src/publish_youtube.py` 实现**（不在 `tubeforge/` 包内，2026-12-17）。
   EP01 **不是** tubeforge 流水线产出：它由 `cache/ep01_sequence_risk/src/` 下的独立脚本完成，本工程包本身仍是 dry-run。
6. **EP01 上线后未核实项** —— `status.containsSyntheticMedia` 是否生效（API 不回显，以 Studio 为准）；MP4 内 `mov_text` 软字幕轨是否被 YouTube 自动导入；`categoryId=28` 映射；quota 单价；播放列表 id（Studio 手工创建，脚本未记录）。
7. **复盘数据** —— 未取数（无 analytics 授权）。
8. **EP02 展示数据未取**（2026-12-22）：`8K1k8j5uHB4` 已上传并由用户于 2026-12-21 晚**自行公开**；
   2026-12-22 按频道定位分析完成外包装改版（标题 / 简介前两行 / 标签 / 封面，**视频未重传**）。
   **无 analytics 授权 ⇒ 展示次数取不到**；用户定的下一步是 2026-12-23~24 看展示次数，必要时在**原视频上**继续微调外包装。
9. **EP02 旁白未经人耳试听** —— 只做客观检查（逐幕时长装得下、峰值 −0.50 dBFS、无重叠）；
   TTS 引擎若换 MiniMax（EP01 用的 `speech-2.8-hd`）需重跑逐幕适配。
10. **《龙舟》转写未经 ASR 回环** —— 转写按 TTS 实测时长对齐，未跑独立 ASR（未授权下模型）。
11. **EP03 上线后未核实项（2026-12-28）** —— ① `uploadStatus` 是否已由 `uploaded` 转 `processed`；
    ② `status.containsSyntheticMedia` 已随 `videos.insert` 写入，但本地 discovery 注明该字段**只在写响应回显、`videos.list` 不返回**
    ⇒ API 侧无法回读，以 Studio 为准（与 EP01 同一条未核实项）；③ **旁白未人耳试听**（只做客观检查）；
    ④ 审核建议项**未修**（不阻断）：S5 开头约 5.6 s 正文区近空（只有标题 + 页脚）、S6 胶囊「TOP 10% > $1.69M」比 p90 = 1,687,215 高 0.17%
    （`money()` 两位小数取整所致，口播「clears one point seven million」是 `nearest_100000` 口径）、`publish_kit.md` 的 AI disclosure 行引号未闭合、
    dry-run 唯一 warn = `PRODUCTION_LOG.md` 缺失、categoryId 28 为离线推定（未用 `videoCategories.list` 核实）。
12. **三方审核机制已写进 skill（2026-12-28，用户要求）** —— 「MiniMax-M4 / MiniMax-M3.1-Flash / DeepSeek-Flash 分别审 ＋ 主 M4 综合裁定，
    三方全 PASS 且无阻断项才放行上传」已落成**方法层**：`manu/skills/yt-video-producer/SKILL.md` §6.1 ＋ 新增 `references/multi-agent-review.md`，
    `youtube-upload` §4 与 `REGISTRY.md` 路由表已引用，双部署 md5 全绿。**铁律未改**（用户只要求写进 skill）；是否升级为铁律条目仍**待用户确认**。

---

## 5. 活章

### 2026-12-16 · 建工程（memory + 专属 skill + dry-run 流水线）

- 沿用 yolo / qlib 约定：四层 memory + 专题档 + `records/`；skill 源在 `manu/skills/<name>/`，
  `install_project_skills.sh` 白名单双部署 + 逐文件 md5；`manu/AGENTS.md` 骨架；根 `AGENTS.md` + `CMDS.md`；文档中文。
- 新增工程专属 skill `yt-video-producer`（源 `manu/skills/yt-video-producer/`，
  部署 `tubeforge/.codex/skills/yt-video-producer/` + `~/.codex/skills/yt-video-producer/`）。
- 决策 D1–D10 见 `decisions.md`；平台事实核实结果（含未核实清单）见 `platform_rules.md`。
- 本轮**未** commit / push / 建远端；**未** 触碰 `ultralytics/` `qlib/` `duanju/` 及其它 skill。

### 2026-12-16 · 首个 commit（用户明确授权）

- 用户当轮授权「做第一个 commit」⇒ 建首个 commit（hash 用 `git log -1 --format=%h` 查）；仍**无远端 / 不 push / 不写任何 git 配置**。
- 2026-12-16 追加：远端已由用户或其 IDE 事后添加（推断，未确认）（`ortegahz` → `github.com/ortegahz/tubeforge.git`），本条「无远端」已作废；远端跟踪引用 `refs/remotes/ortegahz/master` 现指向 `d44bd7c`（16:10 实测为 0）⇒ 远端已有首个 commit，由谁推送未确认（Agent 未 push）。
- 作者沿用用户其它仓库统一身份 `manu <zxthz@126.com>`（仅 `git -c` 传参，不落配置）。
- 入库 = 全部「源」＋ repo 级 skill 部署副本 `.codex/skills/yt-video-producer/`；`outputs/` / `__pycache__/` / `.idea/` 仍被 ignore。
- 决策见 `decisions.md` D11；**未**触碰 `ultralytics/` `qlib/` `duanju/` 及其它 skill。

### 2026-12-16 · EP01 制作完成 ＋ 第 3 幕旁白修正 ＋ 远端口径修正（未 commit / 未 push）

- **EP01 已出片**：成片 `cache/ep01_sequence_risk/ep01_sequence_risk_final.mp4`（**527.800 s**）、封面、字幕、发布包齐全；
  管线在 `cache/ep01_sequence_risk/src/`（**不在 tubeforge 仓库内**）。Scene 6 用真实数据（Damodaran S&P 500 总回报
  `https://www.stern.nyu.edu/~adamodar/pc/datasets/histretSP.xls` ＋ Minneapolis Fed CPI-U；2026-12-16 核实，
  Minneapolis Fed 的具体 URL 本地副本未留存 ⇒ **未核实**）。
- **决策（主线程决定，已向用户明示）**：规格书旁白说 Alice 峰值在 "year fifteen"，模拟峰值 $4,728,130 在**第 16 年**
  （第 15 年 $4,564,885），画面标注 `Peak $4.73M · Year 16` ⇒ 音画打架；只改这一个词（fifteen → sixteen），
  重合成并重渲染第 3 幕后重装成片；其余 7 幕旁白与全部画面设计未动（见 `decisions.md` D12）。
- **修正后验收（2026-12-16 实测）**：成片 527.800 s（旧 528.533 s）；第 3 幕 |视频 −（音频＋0.6）| = 0.430 帧；
  第 3 幕 ASR 词级比对 150/150 = 1.000，转写含 "sixteen"、**不含** "fifteen"；响度 −14.0 LUFS；
  blackdetect / silencedetect 无；单测 10 条全绿；`script.md` / `subtitles.srt` / `publish_kit.md` 章节时间戳已随之更新。
- **花费**：TTS 11 次 ＋ ASR 10 次；**金额未核实**（CLI 不返回金额，需查 MiniMax 控制台）。
- **已知局限**：未经人耳试听（只做客观检查）；无背景音乐；Scene 6 画面只画 S&P 500，旁白说 "stock-and-bond portfolio"。
- **远端口径修正**：仓库现有远端 `ortegahz` → `github.com/ortegahz/tubeforge.git`（首个 commit 之后由用户或其 IDE 添加（推断，未确认））。
  该 URL 内含明文 PAT ⇒ ⛔ **不把 PAT 写进任何文件**；建议改用 SSH 或 credential helper（未执行，待用户决定）。
- **未 commit / 未 push**：本轮回写后工作区有未提交改动（仅 memory 层）；未触碰代码 / 配置 / skill / 规则条文。

### 2026-12-21 · EP02 视频工程建成（代码渲染 9:10 成片）＋ 四层 memory 回写

- **新增**：`tubeforge/ep02_coin_paradox/`（11 幕 / 550 s / 16,500 帧 @30fps / 1920×1080，纯 HTML/CSS/SVG + Canvas 2D）；
  数学核验脚本 49 项断言全绿；确定性渲染（唯一时钟 `__setTime(t)`）；程序化 SFX + 98 BPM 音乐床 + 127 条 cue 混音；
  edge-tts 旁白（**本轮语速口径「逐幕自适应 +0%~+32%」已于同日第二轮作废**，见下条）；封面 1280×720 + 168×94。
  产物全部落在 `cache/`（仓库零数据）。
- **修正旧事实**：`memory.md` 原记「远端 `ortegahz/master` = `57fdd71`」已被 **2026-12-21 实测的 `0671835`** 超越。
- **补记**：`tubeforge/dragonboat/`（《龙舟》中英双语短视频口播/转写交付件，241.864 s）此前不在 memory，本轮补入。
- **未 commit / 未 push**（本工程规则：不 commit / 不 push）；产物与缓存均在 `cache/` 下，仓库工作区新增
  `ep02_coin_paradox/`（文本源）与 `dragonboat/`（当日稍后单独 commit `19fbaf6` 入库）。
- **方法留在工程 README**（`ep02_coin_paradox/README.md`），**未**新建 skill（待用户决定是否沉淀为工程专属 skill）。

### 2026-12-21 · EP02 补做：消除 11 幕死静尾段（逐幕微动效 + 运动度自检 + 重渲重混）

- **缺陷定性**：目标文档要求「每 2~4 秒画面必须变化一次（NO dead static slides）」；审计发现**原 11 幕全部带死静尾段**
  （S5 24 s · S6 27 s · S8 31 s · S9 17 s · S7 17 s · S3 15 s · S10 12 s · S11 11 s · S1 7 s · S2 5 s · S4 4.5 s）。
- **修法**：`web/engine.js` 每幕接入**由唯一时钟 `t` 驱动的确定性微动效**（`pulse` / `lifeHalo` / `lifeRing` / `lifeSweep`
  ＋ 全局 `NOW`），不引入 rAF / `Date.now()` / `Math.random()` ⇒ 确定性不受影响。
- **新自检**：`scripts/check_motion.py`（按固定间隔抽帧，用 ffmpeg `psnr` 判相邻帧是否**完全相同**；PSNR = inf ⇒ 死静）
  ＋ `--mp4` 模式可**直接检查已渲染成片**（交付前必跑）。成片级自检（`check_motion.py --mp4 cache/tubeforge/ep02_coin_paradox/ep02_visuals.mp4 --step 4`）11 幕全部 OK、无死静段：S1 17.18 / S2 20.51 / S3 19.60 / S4 22.36 / S5 19.63 / S6 20.88 / S7 22.54 / S8 21.56 / S9 19.96 / S10 20.47 / S11 20.04 dB（实时页面级 `--step 4` 同判）
- **重渲重混**：全片重渲 16,500 帧 / 1511.1 s（25.2 min，3 分片，10.9 fps，0 条 JS 异常）⇒ `ep02_visuals.mp4` 83,441,054 B（79.57 MiB）；按 README §7 的 amix 命令重混 ⇒ `ep02_final.mp4` 96,929,459 B（92.45 MiB，550.000 s，h264 1920×1080 + aac 48 kHz stereo）；开场试片 `ep02_open.mp4` 6,470,648 B（1,050 帧 / 35.000 s）；11 张关键帧同步重出（0 条 JS 异常 / 0 条 console 错误）
- **可复现性修复**：旧成片（11:52 产出，72,090,200 B）**早于** `web/engine.js` 最后一次改动（12:09，sha256 `0c788ddf2a01b96c6741f123ab7d12e9b030b904ab9a767d5f6e3dc84955e7a7`）⇒ 旧成片无法由仓库当前源码复现，已作废并整体重渲重混；交付前改跑**成片级**自检 `check_motion.py --mp4`
- **混音路径修正**：`render_video.py` 的 `mux_final()` 原先把增益算成死代码（脚本路径按 unity 增益混音，音乐床 1.0 而非 0.35，与 README 所述「同一条命令」不符）⇒ 已按 1.0 / 0.85 / 0.35 显式加 `volume`，实测两条路径解码 PCM md5 相同。
- **新增铁律**：rules.md 第十三条「画面闸门（长视频不许死静）」；四层 memory 版本日期统一 2026-12-21。

### 2026-12-21 · EP02 第二轮：去「SCENE」标签 + 旁白语速统一 + 时间轴重排（用户反馈后重出片）

- **用户反馈（两条）**：① 左上角的 `SCENE NN · …` 标签「一看就是 AI 生成的，好像 PPT，一点不自然」；
  ② 「有的场景字少语速慢、有的场景台词多语速超快」，要求语速一致。
- **去标签**：`web/engine.js` 删除 11 幕左上角场景眉标（含 S1 的 `EP02 · THE ARCADE TABLE · SCENE 01`）；
  保留内容型标签与页脚水印。关键帧肉眼复核左上角已净空。
- **语速统一**：口径改为**统一 wpm（每分钟词数）**而非统一 TTS rate —— rate 一致时文本疏密不同，
  观众听到的快慢仍不一致。新版每幕迭代 rate 直到 wpm 落在目标 ±1.5 内：
  **目标 150 wpm，实测 149.4 ~ 150.3（极差 1.0）**；旧版逐幕自适应 rate（+0% ~ +32%）对应
  **128.8 ~ 183.0 wpm（极差 54.2）**。各幕 TTS rate = +10 / +20 / +6 / +10 / +8 / +16 / +23 / +7 / +5 / +16 / −11 %（rate 仍随文本疏密自适应，**但交付的词/分钟一致**）。
- **时间轴重排**：每幕窗口 = 该幕旁白实测时长 + 统一间隔（2.73 s），11 幕合计精确 550 s；
  台词多的幕自动变长、少的幕自动变紧 ⇒ 没有长段空白也没有挤压。
  **画面 / 音效 / 旁白共用 `audio/timeline.json`**：画面按 `lt = 局部进度 × 设计时长` 播放（动画节奏不变）、
  音效 cue 改存**幕内局部时刻**、旁白放在窗口中点。
- **缺陷修复**：`audio/build_audio.py` 的 dB→线性换算写成 `(-3.0 - peak) / -peak`（把 dB 当线性比值），
  因子变成**负数** ⇒ 整个音效混合**被反相且更响**（实测相关系数 −1.16）；已改为 `10 ** ((-3.0 - peak) / 20)`，
  现音效混合峰值 **−3.00 dBFS**、与原始混音相关系数 **+1.0000**。
- **本轮产物**：重渲 16,500 帧 / 1486.4 s（24.8 min，3 分片，11.1 fps，0 条 JS 异常）⇒ `ep02_visuals.mp4` 81,227,467 B（77.48 MiB）；混音终版 `ep02_final.mp4` 94,682,320 B（90.30 MiB，550.000 s，h264 1920×1080 + aac 48 kHz stereo，0 削波样本）；开场试片 `ep02_open.mp4` 7,197,471 B（1,050 帧 / 35.000 s）；成片级运动度自检 11/11 幕 OK（最小 PSNR 18.05 ~ 22.38 dB）；确定性 3 帧 × 2 独立会话 sha256 IDENTICAL；终版每幕语音密度 55.9% ~ 62.0%（极差 6.2 个百分点）。

### 2026-12-21 · EP02 上传 YouTube（用户当轮授权）＋ 上传脚本简介生成改为「按期通用」

- **授权**：用户当轮说「帮我上传吧」＋「你还要帮我添加封面」⇒ 本轮明确授权真实上传。
- **上传**：`src/publish_youtube.py --upload --privacy private --upload-captions`（EP01 同款管线，代理 127.0.0.1:10808）；
  `video_id = 8K1k8j5uHB4`，**private**，categoryId 28 / 15 tags / en，duration PT9M11S（成片 550.000 s）；
  **封面 `thumbnails.set` 成功**（EP01 当年 403 只能 Studio 手工做）；已入 `Math of Money: Visual Simulations`（PLVPkNHECUS4A）。
- **字幕先卡后通（有据）**：`captions.insert` 只接受 `youtube.force-ssl` scope，原 token 只有
  `youtube.upload` + `youtube` ⇒ HTTP 403 insufficientScopes；已把 `youtube.force-ssl` 加进脚本 `SCOPES`，
  用户浏览器重新授权 ⇒ 新 token 落 `~/.config/tubeforge/youtube_token_v2.json`（含三 scope），
  重跑 `--upload --upload-captions`（幂等：只补字幕，不重传视频）⇒ **字幕已传**，回读 `('en','English')`。
- **上传后回读**：`uploadStatus=processed`、`failureReason=None`、duration PT9M11S、definition hd、
  categoryId 28、15 tags、lang en；播放列表内 EP01 `vCGjysGKpcQ` + EP02 `8K1k8j5uHB4` 并列。
- **封面验证的坑**：ytimg 取回的 `maxresdefault.jpg` 对「有封面的 EP01」与「新传的 EP02」返回**同一个 1,097 B 占位图**
  ⇒ 该路径不能用来证明封面是否生效；本次只能确认 `thumbnails.set` 未报错（EP01 当年是 403）。
- **代码改动（上传脚本）**：简介生成器原为 **EP01 硬编码**（固定写 S&P 500 / Damodaran / Minneapolis 来源声明 +
  「Python + Cairo」画面说明）⇒ 直接拿来传 EP02 会把假声明发出去。已改为**按期通用**：
  publish_kit 新增可选小节 `## Chart note` / `## Visuals`；EP01 专属的 S&P 500 组要求**只在该期确实引用历史行情时生效**
  （按 kit 文本判定），EP02 不套用 ⇒ 不会逼出假声明。
  回归：EP01 用新代码生成的简介与历史 `publish_manifest.json` **逐字节一致**；单测 **139** 条全绿。
- **字幕生成**：新增 `ep02_coin_paradox/scripts/build_subtitles.py`（按逐字旁白稿 + 时间轴**比例**对齐生成 105 条 cue；
  ⚠️ 不是 ASR 对齐，本轮无 ASR 授权）⇒ 交付前建议人工抽查。
- **已 commit（2026-12-21 用户当轮授权「commit吧」）**：`4278b77`（26 个文件 / +5,075）——EP02 工程源码 + 上传脚本按期化改造 +
  skill 与四层 memory；**未 push**（无 push 授权；远端 master 仍是 `0671835`）。作者沿用 `manu <zxthz@126.com>`（仅 `git -c` 传参）。
  《龙舟》交付件（`dragonboat/`）当日**另开一个 commit `19fbaf6`** 单独入库（9 个文件 / +1,364）。

### 2026-12-17 · EP01 BGM 铺底 ＋ 上传管线落地 ＋ EP01 上线 ＋ 频道包装发布

- **BGM**：CC0 铺底（`Ambient music test, Yamaha CK61` / Wilfredo Rodríguez），侧链后 −33.0 LUFS、ducking 均值 −2.98 dB；成片为含 BGM 版（纯旁白版另存）。详见 `records/20261216.md` 追加条。
- **上传管线落地**：`src/publish_youtube.py` ＋ `src/generate_channel_art.py` ＋ `tests/test_publish_youtube.py` ＋ `channel/`（含 `MANUAL_STUDIO_STEPS.md` / `BRANDING_KIT.md` / `candidates/`）；单测 139 条全绿；上传脚本 dry-run 22 ok / 0 error / 0 warn。
- **EP01 已上线**：`video_id = vCGjysGKpcQ`；上传时 `private` ＋ `containsSyntheticMedia=true`；`thumbnails.set` 首次 403（需手机号验证）⇒ 封面 / 播放列表 / 公开由用户在 Studio 手工完成。
- **频道包装已发布**：名称 `Math of Money`、标识名 `@MathOfMoneySim`、纯图形头像 + 横幅、简介变体 A、关键词已保存、联系信息留空；播放列表 `Math of Money: Visual Simulations` 公开。
- **方法**：`manu/skills/youtube-upload/SKILL.md`（2026-12-17 新增并双部署）；事实明细见 `records/20261217.md`。
- **已 commit（2026-12-17 用户授权）**：`4a6304a`（memory 层 ＋ `src/` `channel/` `tests/` `manu/skills/youtube-upload/` ＋ `.gitignore` / `check_memory.py` 闸门）＋ `57fdd71`（回写 commit 状态）；未触碰 `ultralytics/` `qlib/` `duanju/` 及其它 skill。
- **已 push（2026-12-17 11:26:03）**：本仓库 reflog 记 `refs/remotes/ortegahz/master` `update by push`；13:2x 只读 `git ls-remote --heads ortegahz master` 复核 ⇒ 远端 master = `57fdd71`（与本地 HEAD 一致，ahead 0）。**推送执行者未确认**（Agent 侧规则仍为「不 push」，本次推送非本轮 Agent 发起）。

### 2026-12-22 · EP02 外包装改版（投资垂类）＋ 上传脚本「只改元数据不碰可见性」

- **触发**：用户给了一份频道定位分析文档（2026-12-22）：EP02 的数学内核（方差拖累 / 凯利仓位 / 亏损不对称 /
  1x vs 3x ETF 压力测试）**不需要改**；要改的是「外包装」——它从**谜题包装**滑向了**概率谜题**，
  标签要拉回「钱 / 收益 / 风险 / 投资」垂类。文档同时明确：EP02 **不删别重传**，48~72 h 后（12/23~24）再看展示次数，
  若仍低再在**原视频上**微调外包装；每期发前做「10 秒检查」（标题 + 封面能否让普通投资者 1 秒内看出「这讲的是我的钱」）。
- **改了哪三处（线上 API 回读已确认）**：
  ① **标题**：`Why a Winning Coin Flip Bankrupts Almost Everyone` → **`Why a +5% Edge Still Bankrupts Most Investors`**（45 字符；
  关键词落在 Investors / +5% Edge，封面 `+5% EDGE` 徽章呼应；文档另两个标题留作 A/B 备选，写在 publish_kit 的 `title_alternatives`，不进上传字段）；
  ② **简介前两行**：从「抛硬币」改成投资口径 —— L1（194 字符）= 波动率损耗吃掉正期望 + `$10,000 → $51.54` + 复利；
  L2（269 字符）= 组合里的波动率损耗 / 凯利仓位 / 职业选手半仓 / 3x 每日杠杆 ETF 把震荡磨成 99.1% 亏损（明写「stated hypothetical stress test」）；
  简介总 **2605 B**（≤5000）、**11 个章节不变**、来源段 / AI 披露 / BGM 归属 / 免责声明原样保留；
  ③ **封面**：底部空白区加**投资语境腰线** —— 绿字 `VOLATILITY DRAG · COMPOUND RETURNS · POSITION SIZING` ＋
  白/琥珀字 `A WINNING STRATEGY STILL WIPES OUT YOUR CAPITAL`；**保留 `$10,000 → $52` 数字对比、金币、`+5% EDGE` 徽章**；
  ④ **标签**：15 个谜题向（含 `coin flip paradox` / `volatility tax`）→ **16 个投资垂类**
  （investing / investment strategy / portfolio returns / compound returns / volatility drag / expected return / kelly criterion /
  position sizing / risk of ruin / drawdown / leveraged etf / volatility / portfolio allocation / risk management / geometric mean / compound interest）。
- **视频本体未重传**：只调 `videos.update`（snippet）＋ `thumbnails.set`；`video_id` 不变、`uploadStatus=processed`、duration 不变。
- **可见性未动**：线上 privacyStatus 仍 **public**（用户 2026-12-21 晚自行公开）。
- **代码改动（上传脚本）**：`--update-metadata-only` 原本会把 `status.privacyStatus` 一并写回，而 `--privacy` 默认 `private`
  ⇒ **会把已 public 的 EP02 悄悄改回 private**（本轮实测前先修掉的坑）。已改为：更新路径**只发 snippet**（不写 status），
  更新后**回读线上可见性**并写进 upload_state.json（新增 `read_live_privacy()`）；单测 **139 → 143** 条全绿；
  `ruff check` 输出与 HEAD 基线**逐条一致**（10 条历史告警未新增）。
- **本轮踩坑**：默认 token `~/.config/tubeforge/youtube_token.json` 刷新报 `invalid_scope: Bad Request` ⇒ 必须用带三 scope 的
  `youtube_token_v2.json`（或用 `TUBEFORGE_YOUTUBE_TOKEN` 指向它）。
- **与文档的时间差**：文档建议「等 48~72 h 看完展示次数再微调」，本轮按用户**当轮指令**先把三处外包装改完
  （元数据 / 封面改动零重传、可逆、可再微调）；**展示数据本轮取不到**（无 analytics 授权）。
- **待办（2026-12-23~24）**：看展示次数；仍低就在**原视频上**继续微调外包装（备选标题已在 publish_kit 的 A/B 列表里）。

### 2026-12-28 · EP03 建成（整片重渲）＋ 两轮三方审核 ＋ 上传公开

- **起点**：2026-12-25 的 EP03 长视频渲染**崩在半路** —— 3 个 worker 在 10500/13759 帧抛 Playwright `TargetClosedError`，
  `ep03_visuals.concat.txt` 为 0 B ⇒ ffmpeg concat 退出码 183；只留下 3 个残缺分片（合计 10,909 帧 / 363.63 s，缺 2,850 帧 ≈ 95 s）。
  **崩溃根因未定性**（日志只见 TargetClosedError，疑似内存 / 浏览器被杀）。**旧分片已作废**并移入 `cache/tubeforge/ep03_shannons_demon/stale_20261225/`。
- **关键发现：旧分片与当前源码不一致** —— `web/engine.js`（mtime 17:51）与 `data/metrics.json`（17:42）**晚于**渲染开始时刻（按日志帧率反推 ≈17:41）
  ⇒ 12-25 的分片是**旧版画面**（首帧无标题 / 无曲线，与 README「第 1 帧就在画三条曲线 + 计数器」不符）。
  实测：首帧与当前源码 PSNR 仅 **21.8 dB**，而中段帧 39~45 dB ⇒ **决定整片重渲，不复用旧分片**。
- **分块可续渲（新增 `scripts/render_chunks.sh`）**：8 块 × 1720 帧、3 worker、块级续渲（已完成的块按帧数跳过）＋ 30 s 内存看门狗（地板 2200 MB）；
  整片 **13,759 帧 / 0 条 JS 异常 / 0 条 console 错误**；实测渲染期间最低 available **2,560 MB**（起渲 4,394 MB），整片约 32 min。
  渲染日志 `cache/.../logs/render_full.log`（12-25 崩溃日志改名 `render_full_20261225_crashed.log`）；分块产物在 `cache/.../chunks/`。
- **`scripts/mux_final.py` 缺陷已修** —— WAV 侧 TP −1.5 dBFS，但 **AAC 编码后成片 TP 抬到 −1.4** ⇒ 脚本自检判 FAIL。
  改为「成片真峰值不达标时自动把 alimiter 上限每次降 0.5 dB 重做 3)~5)」（本片最终 limit **−3.0 dBFS** ⇒ TP **−2.0 dBFS**、I −14.3 LUFS）。
- **审核发现的阻断项已修** —— S4（THE ALLOCATION CURVE）尾段 t=195.1~198.7 s 红字「SWINGS EAT YOU」与绿胶囊「×10.5 IN 40 ROUNDS」重叠；
  根因 `web/engine.js` 两条失效区红字 `m.y0 + 40` 与胶囊同 y ⇒ 改为 `m.y0 + 150`（左「NOTHING TO HARVEST」同步下移保持对称）；
  **重渲 chunk_03（帧 5160–6880）＋ 重新拼接 ＋ 重新混音封装**；`stills_qa/` 补 `qa_04_t196.50.png`（29 → 30 张）。
- **三方审核机制落地情况**（用户当轮要求 M4 / M3.1-Flash / DeepSeek-Flash 分别审、主 M4 综合）：
  DeepSeek-Flash 与 MiniMax-M3.1-Flash 子代理正常；**M4 子代理三次派发全部跑偏**（去勘察本工作区其它工程，结论作废）
  ⇒ **M4 审核改由主会话（MiniMax-M4）执行**，并已按同一份任务书独立复核（自抽 10 帧目检 + 独立 ffprobe / ebur128 + 数字对账）。
  第二轮结论：**三方全 PASS，无阻断项**；审核抽帧留在 `cache/.../review/{DeepSeek-Flash,DeepSeek-Flash-round2,MiniMax-M3.1-Flash,main_m4}/`。
- **上传（用户当轮授权）**：`video_id = i1y8g9UnqAg`、public、封面已设、已入播放列表 PLVPkNHECUS4A、字幕 en 已传；
  用带 `youtube.force-ssl` 的 `~/.config/tubeforge/youtube_token_v2.json`（默认 token 无该 scope，传字幕会 403）。上传后 API 回读已确认四项全部生效。
- **方法层落地（用户当轮要求）**：多 agent 审核机制写进 `manu/skills/yt-video-producer/`（`SKILL.md` §6.1 ＋ 新增 `references/multi-agent-review.md`），
  `youtube-upload` §4 与 `REGISTRY.md` 路由表引用；`bash manu/skills/install_project_skills.sh` 双部署 md5 全绿（repo 级 `.codex/skills/` ＋ `~/.codex/skills/`）。
- **入库时发现的坑**：`.gitignore` 的 `data/` **整目录**忽略会**静默漏掉 `ep03_shannons_demon/data/script_numbers.json`**
  （手写源 = 零手填数字闸门的契约，`check_numbers.py` 的 65 项核验全靠它）；`data/metrics.json` 是 `sim.py` 产物、可重跑再生 ⇒ 保持不入库。
  已把 `script_numbers.json` **force-add 跟踪**（详见 `project_structure.md`）。
