# manu/memory/memory.md — 主索引（tubeforge · AI YouTube 视频创作工程）

> **定位**：**活文档**。只保留**当前状态、当前结论、铁律速览、导航表**。
> **怎么用**：① 日常先读本文件；② 动手前读 `manu/memory/rules.md`；③ 单一主题跳 §3 导航表的专题档；
> ④ 需要「怎么做」而非「做过什么」时用 `manu/skills/`。
>
> **版本**：2026-12-16 · **工程**：`workspace/tubeforge/`（独立 git 仓库，无远端）

---

## 0. 铁律速览（正文在 `manu/memory/rules.md`，**动手前必读**）

| # | 铁律 | 一句话 |
|:--|:--|:--|
| 一 | **授权闸门** | 真实上传 / 付费生成 / 任何下载**默认关闭**，须用户**当轮明确授权** |
| 二 | **花钱闸门** | 单价未核实 ⇒ 估算标 unknown；单条预算上限未设 ⇒ 只要计划里有付费调用就是 blocker |
| 三 | **发布闸门** | 只产出「待审清单 + dry-run 计划」；状态只有 blocked / ready_for_review，**没有「已发布」态** |
| 四 | **原创与合规** | 原创声明 / 素材授权 / 肖像同意 / AI 披露 / 儿童内容 / 付费推广，缺一即 blocker |
| 五 | **数字纪律** | 平台数字只许带来源 URL + 核实日期；否则写「未核实，需用户确认」；不替用户编造赛道 / 收益 |
| 六 | **零数据** | 版本库只放「源」；产物 / 媒体 / 台账 / 数据集一律 gitignore |
| 七 | **密钥** | 密钥只进 `.env`（gitignored）；永不进 argv / 日志 / 仓库 / memory / 文档 |
| 八 | **事实进 memory、方法进 skill** | 回写触发器：结论 / 口径 / 缺陷定性 / 交付件 / 旧数字作废 / 交接 / 工程结构任一变化 ⇒ 当轮回写四层 |
| 九 | **可复现** | 每条结论带脚本相对路径 + 可复制完整命令 + 执行机 + 产物路径 |
| 十 | **资源闸门** | 动手前量 `free -m` / `uptime` / `nproc`；重活需授权；本工程默认零重活 |
| 十一 | **非破坏** | 只改本工程；`ultralytics/` `qlib/` `duanju/` 及其它 skill 只读；不 commit / push / 建远端 |
| 十二 | **外部 skill 只引用** | `ai-video-gen` / `ai-image-edit` / `mmx-cli` / `mmx-h3-video` 只引用，不复制、不修改 |

---

## 1. 当前状态快照（2026-12-16）

- **工程已建**：`workspace/tubeforge/`，独立 git 仓库（`git init`，**已有首个 commit / 无远端**）。
- **核心实现**：纯标准库 `tubeforge/` 包 —— 配置加载 / 数据模型 / 选题打分 / 脚本→分镜 / 元数据 / 合规检查 /
  成本预算 / 花费台账 / providers（dry-run stub）/ 发布闸门 / CLI。
- **外部能力全部是接口 + dry-run stub**：不联网、不调付费 API、不生成媒体、不上传。
- **验收事实（2026-12-16 实测）**：单测 80 条全绿；dry-run 端到端跑通（草稿态 = blocked；补齐人工确认项后 = ready_for_review）；
  单次 run 产物 13（草稿态）/ 14（补齐确认态）个文件，**零媒体、零联网**。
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
| 频道定位 | **未确定，待用户确认**（`configs/channel.toml` 的 `confirmed = false`） |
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

1. **频道赛道 / 频道名 / 目标受众 / 语言** —— 未确定（`configs/channel.toml`）。
2. **变现路径** —— 未确定（候选仅作提示：广告分成 / 粉丝赞助 / 会员 / 商品 / 品牌合作）。
3. **预算币种 / 单条上限 / 各服务单价** —— 未确定；单价须核实官方定价页后回写。
4. **平台未核实项** —— 见 `platform_rules.md` §8（标题 / 描述 / 标签 / 章节限额、Shorts 时长、hashtags、
   付费推广 part 挂载位置、OAuth 测试 refresh token 有效期、每日上传上限、任何 RPM / CPM / 收益预测）。
5. **真实后端** —— TTS / 图像 / 视频 / LLM / 上传 / 分析**均未实现**（`providers.execute` 抛 `NoBackendImplemented`；
   `publish.execute_upload` 抛 `PublishNotAuthorized`）。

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
- 作者沿用用户其它仓库统一身份 `manu <zxthz@126.com>`（仅 `git -c` 传参，不落配置）。
- 入库 = 全部「源」＋ repo 级 skill 部署副本 `.codex/skills/yt-video-producer/`；`outputs/` / `__pycache__/` / `.idea/` 仍被 ignore。
- 决策见 `decisions.md` D11；**未**触碰 `ultralytics/` `qlib/` `duanju/` 及其它 skill。
