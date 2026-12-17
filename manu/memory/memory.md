# manu/memory/memory.md — 主索引（tubeforge · AI YouTube 视频创作工程）

> **定位**：**活文档**。只保留**当前状态、当前结论、铁律速览、导航表**。
> **怎么用**：① 日常先读本文件；② 动手前读 `manu/memory/rules.md`；③ 单一主题跳 §3 导航表的专题档；
> ④ 需要「怎么做」而非「做过什么」时用 `manu/skills/`。
>
> **版本**：2026-12-17 · **工程**：`workspace/tubeforge/`（独立 git 仓库；首个 commit `d44bd7c`；远端 `ortegahz` → `github.com/ortegahz/tubeforge.git`，由用户或其 IDE 事后添加（推断，未确认））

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

---

## 1. 当前状态快照（2026-12-17）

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

---

## 3. 导航表（专题档）

| 主题 | 文件 |
|:--|:--|
| 入口说明 / 新条目写哪 / 怎么验 | `README.md` |
| 工程结构与约定 / 能力边界 / 外部依赖 md5 | `project_structure.md` |
| 频道定位与变现（**全部待用户确认**） | `channel_and_monetization.md` |
| 决策日志 | `decisions.md` |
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

### 2026-12-17 · EP01 BGM 铺底 ＋ 上传管线落地 ＋ EP01 上线 ＋ 频道包装发布

- **BGM**：CC0 铺底（`Ambient music test, Yamaha CK61` / Wilfredo Rodríguez），侧链后 −33.0 LUFS、ducking 均值 −2.98 dB；成片为含 BGM 版（纯旁白版另存）。详见 `records/20261216.md` 追加条。
- **上传管线落地**：`src/publish_youtube.py` ＋ `src/generate_channel_art.py` ＋ `tests/test_publish_youtube.py` ＋ `channel/`（含 `MANUAL_STUDIO_STEPS.md` / `BRANDING_KIT.md` / `candidates/`）；单测 139 条全绿；上传脚本 dry-run 22 ok / 0 error / 0 warn。
- **EP01 已上线**：`video_id = vCGjysGKpcQ`；上传时 `private` ＋ `containsSyntheticMedia=true`；`thumbnails.set` 首次 403（需手机号验证）⇒ 封面 / 播放列表 / 公开由用户在 Studio 手工完成。
- **频道包装已发布**：名称 `Math of Money`、标识名 `@MathOfMoneySim`、纯图形头像 + 横幅、简介变体 A、关键词已保存、联系信息留空；播放列表 `Math of Money: Visual Simulations` 公开。
- **方法**：`manu/skills/youtube-upload/SKILL.md`（2026-12-17 新增并双部署）；事实明细见 `records/20261217.md`。
- **已 commit（2026-12-17 用户授权）**：`4a6304a`（memory 层 ＋ `src/` `channel/` `tests/` `manu/skills/youtube-upload/` ＋ `.gitignore` / `check_memory.py` 闸门）＋ `57fdd71`（回写 commit 状态）；未触碰 `ultralytics/` `qlib/` `duanju/` 及其它 skill。
- **已 push（2026-12-17 11:26:03）**：本仓库 reflog 记 `refs/remotes/ortegahz/master` `update by push`；13:2x 只读 `git ls-remote --heads ortegahz master` 复核 ⇒ 远端 master = `57fdd71`（与本地 HEAD 一致，ahead 0）。**推送执行者未确认**（Agent 侧规则仍为「不 push」，本次推送非本轮 Agent 发起）。
