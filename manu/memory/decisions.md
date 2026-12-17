# manu/memory/decisions.md — 决策日志

> **版本**：2026-12-16 · 每条：**日期 / 决策 / 理由 / 备选 / 影响**。只增不改；决策变了 ⇒ 追加新条并标旧条作废。

---

## D1 · 2026-12-16 · 工程名 `tubeforge`，独立 git 仓库，不 commit / 不建远端

- **决策**：新工程目录 `workspace/tubeforge/`，`git init` 成独立仓库；本轮**不** commit / push / 建远端 / 改 git 全局配置。
- **理由**：用户要求「新建工程」，未授权提交或远端；workspace 根不是 git 仓库，每个子目录是独立 repo。
- **备选**：`tubeforge-ai/`（仅当 `tubeforge/` 已存在时用；本轮 `tubeforge/` 不存在，未启用）。
- **影响**：收工用 `git status --porcelain` 证明「未 commit、无数据 / 媒体 / key 入库」。
- 2026-12-16 追加（不改正文）：远端已由用户或其 IDE 事后添加（推断，未确认），本条「不建远端」的**状态描述已作废**（见 D13）；「Agent 不建远端 / 不 push」的禁令本身仍有效。

## D2 · 2026-12-16 · 沿用 yolo / qlib 的 memory 机制，不发明新体系

- **决策**：四层 memory（`.slim_memory.md` → `memory_compact.md` → `memory.md` → `rules.md`）＋ 专题档 ＋ `records/`；
  入口说明 `README.md`；事实进 memory、方法进 skill。
- **理由**：用户明确要求「参考 yolo 工程以及 qlib 工程」「沿用同一套约定，不要发明另一套」。
- **备选**：单文件 memory（放弃：与两个参考工程不一致，交接成本高）。
- **影响**：`manu/tools/check_memory.py` 校验必需文件 / 导航表引用 / 四层版本日期 / 无代码围栏 / skill frontmatter。

## D3 · 2026-12-16 · skill 源在 `manu/skills/`，用 `install_project_skills.sh` 白名单双部署

- **决策**：源 `manu/skills/yt-video-producer/`；部署 `tubeforge/.codex/skills/yt-video-producer/` +
  `~/.codex/skills/yt-video-producer/`；脚本支持 `--check`，逐文件 md5，覆盖前 `.bak_<ts>` 备份。
- **理由**：Codex 只认 repo 级 `.codex/skills` 与用户级 `~/.codex/skills`；`manu/skills/` 本身不生效（两个参考工程同款）。
- **备选**：只部署用户级（放弃：cwd = repo 根时 repo 级优先，缺一份会掩盖同步问题）。
- **影响**：改 skill 的固定流程 = 改源 → 跑安装脚本 → md5 双侧全绿。

## D4 · 2026-12-16 · 核心纯标准库，测试用 `unittest`

- **决策**：`tubeforge/` 只用标准库（`tomllib` / `argparse` / `dataclasses` / `unittest`）；配置格式用 TOML；**不引入** PyYAML / pytest。
- **理由**：本机无 pytest、无 PyYAML（2026-12-16 实测）；要求「本机零安装可跑」；任务禁止 `pip install`。
- **备选**：YAML 配置 + PyYAML（放弃：需安装依赖）。
- **影响**：`pyproject.toml` 的 `dependencies = []`；dev extra 只留 ruff（本轮未跑 ruff，未安装）。

## D5 · 2026-12-16 · 外部能力只做「接口 + dry-run stub」

- **决策**：LLM / TTS / 图像 / 视频 / 上传 / 分析只产出**提示词文本与生成计划**；`providers.execute` 抛
  `PaidCallNotAuthorized` / `NoBackendImplemented`；`publish.execute_upload` 恒抛 `PublishNotAuthorized`。
- **理由**：任务硬约束禁止付费 API、真实上传、媒体渲染、下载；闸门结构要留，能力不实现。
- **备选**：直接接真实后端（放弃：未授权且违反硬约束）。
- **影响**：dry-run 端到端可跑通，但**零媒体、零联网、零花费**。

## D6 · 2026-12-16 · 发布闸门只有两态，请求体预览恒显式三字段

- **决策**：状态只有 `blocked` / `ready_for_review`，**没有「已发布」态**；预览请求体总是显式写
  `privacyStatus`（默认 `private`）、`hasPaidProductPlacement`、`containsSyntheticMedia`。
- **理由**：未指定 `privacyStatus` 的服务端默认值已变（见 `platform_rules.md`），依赖默认值等于赌；
  付费推广字段也不再默认 false。`ready_for_review` 仍需人工逐条过清单。
- **备选**：依赖服务端默认值（放弃：不可控）。
- **影响**：任何「直接 public」的做法都要人工改配置，工具不会替人发布。

## D7 · 2026-12-16 · 选题打分：红线否决 → 帕累托前沿 → 前沿内加权

- **决策**：先红线否决（政策风险过高 / 原创度过低），再取帕累托前沿，最后**只在前沿内部**加权排序
  （`demand` / `monetization` / `originality` / `feasibility` 越高越好，`competition` / `policy_risk` 越低越好）；缺维度 = unscored。
- **理由**：沿用 yolo 的「绝不加权求和多轨判据」；变现潜力是**维度之一**，不是唯一目标。
- **备选**：直接加权总分排序（放弃：会把「高变现但高风险」的选题推到前面）。
- **影响**：权重可在 `configs/pipeline.toml` 调；红线阈值同上。

## D8 · 2026-12-16 · 成本护栏：缺单价 = unknown，缺上限 = blocker，台账 append-only

- **决策**：单价留空 ⇒ 估算标 `unknown` + warning（不是 0）；单条上限未设 ⇒ 有付费计划即 blocker；
  实际花费写 `outputs/ledger/spend.jsonl`（append-only，gitignored）。
- **理由**：不凭记忆写价；没有上限就等于没有护栏；台账口径变了不改旧行。
- **备选**：给个默认估算价（放弃：等于凭空造数字）。
- **影响**：用户确认币种 / 上限 / 单价之前，带付费步骤的计划一律 blocked。

## D9 · 2026-12-16 · 数字纪律：带来源 + 核实日期，否则标未核实

- **决策**：平台事实只写**带来源 URL + 核实日期 + 核实方式**的；其余一律标「未核实，需用户确认」；
  官方与第三方冲突时两条都记并标分歧；不替用户编造赛道 / 频道名 / 收益。
- **理由**：任务硬约束；凭记忆写数字会直接误导变现决策。
- **备选**：只记官方页（放弃：部分条目官方页直连抓取失败，第三方转述是唯一线索，丢掉可惜）。
- **影响**：`platform_rules.md` §8 维护未核实清单；元数据限额按保守值取用且超限即 blocker，不静默截断。

## D10 · 2026-12-16 · run 目录已存在 ⇒ 拒绝覆盖（退出码 3）

- **决策**：同一 `run_id` 的产物目录已存在时直接拒绝执行，不覆盖、不合并。
- **理由**：产物是「当时的判断快照」，静默覆盖会毁掉复盘依据；重跑请换 `run_id` 或换输出目录。
- **备选**：覆盖 / 加时间戳后缀（放弃：会让同一选题出现多份无法区分的产物）。
- **影响**：CLI 退出码 3 = run 目录已存在；与 0 / 1 / 2 区分开。

## D11 · 2026-12-16 · 用户明确授权后建首个 commit；仍无远端 / 不 push

- **决策**：用户当轮授权「做第一个 commit」⇒ 建首个 commit；仍**不** push / 不建远端 / 不写任何 git 配置。
  作者身份沿用用户其它仓库（qlib / ultralytics / TradingAgents / SPIRE-IRSTD）统一的 `manu <zxthz@126.com>`，
  仅用 `git -c user.name=… -c user.email=…` 传参，不落配置。
- **理由**：D1 的「不 commit」是「未授权时不提交」的默认禁令；用户显式授权覆盖它，禁令本身保留。
- **备选**：把身份写进仓库本地 git 配置（放弃：本轮约束禁止写任何 git 配置）；编造身份（放弃：绝不编造）。
- **影响**：D1 的「本轮不 commit」只对建工程那一轮成立；入库范围 = 全部「源」＋ repo 级 skill 部署副本
  `.codex/skills/yt-video-producer/`；`outputs/` / `__pycache__/` / `.idea/` 仍被 ignore。
- 2026-12-16 追加（不改正文）：远端已由用户或其 IDE 事后添加（推断，未确认），本条「仍无远端」的**状态描述已作废**（见 D13）；仍未 push。

## D12 · 2026-12-16 · EP01 第 3 幕旁白 "year fifteen" → "year sixteen"，只重出第 3 幕并重装成片

- **决策**：规格书旁白说 Alice 峰值在 "year fifteen"，模拟峰值 $4,728,130 在第 16 年（第 15 年 $4,564,885），
  画面标注已是 `Peak $4.73M · Year 16` ⇒ 音画打架。只改这一个词（fifteen → sixteen），重新合成第 3 幕并重渲染该幕，
  然后重装成片；其余 7 幕旁白与全部画面设计一字不动。**主线程决定，已向用户明示。**
- **理由**：画面与模拟一致，旁白才是与事实不符的一方；改动面最小、可复现（覆盖写在 EP01 的抽取脚本里，锚点必须恰好出现一次）。
- **备选**：改画面标注为 Year 15（放弃：会把正确的模拟结果改错）；整片 8 幕重新合成（放弃：其余 7 幕未变，只会引入不必要差异与花费）。
- **影响**：成片 528.533 s → 527.800 s；第 3 幕 ASR 词级比对 150/150 = 1.000，转写含 "sixteen"、不含 "fifteen"；
  多花 1 次 TTS ＋ 1 次 ASR（金额未核实）；旧成片保留为 `ep01_sequence_risk_final_v1.mp4` 供对照 / 回退。

## D13 · 2026-12-16 · 远端口径修正：仓库已有远端 `ortegahz`（用户或其 IDE 添加，推断）

- **决策**：memory 中所有「无远端」的状态描述改为与事实一致：远端 `ortegahz` → `github.com/ortegahz/tubeforge.git`，
  首个 commit `d44bd7c` 之后由用户添加。**Agent 仍不 commit / 不 push / 不改 git 配置。**
- **理由**：口径与事实不符会误导后续会话；远端 URL 内含明文 PAT ⇒ 不把 PAT 写进任何文件（memory / 文档 / 日志一律不写）。
- **备选**：把 URL 里的凭据换掉（放弃：属用户侧凭据管理，未经授权不动）；改用 SSH / credential helper（**建议，待用户决定，未执行**）。
- **影响**：D1 / D11 的「无远端」状态描述作废（正文保留，追加作废标注）；本轮 memory 回写后工作区有未提交改动。

## D14 · 2026-12-17 · 真实上传走独立脚本 `src/publish_youtube.py`，默认 private ＋ 人工放行 ＋ 幂等

- **决策**：真实上传不进 `tubeforge/` 包（包内 `publish.execute_upload` 继续抛 `PublishNotAuthorized`），而是独立脚本 `src/publish_youtube.py`；默认 `privacyStatus=private`（只接受 `private|unlisted`）；黑名单拦截 `_nobgm` / `_v1` / `draft` / `tmp`；同 MD5 已有 `video_id` 即拒绝新建（`--force-new-video` 才新建），允许断点续跑补封面 / 字幕 / 播放列表；`--build-manifest` / `--dry-run` 不写 `upload_state.json`；无凭证即停在离线校验，不伪造成功。
- **理由**：把「会真的写线上」的能力与 dry-run 包隔离，闸门更硬；幂等 ＋ 状态文件让中断可续跑而不重复上传。
- **备选**：把上传塞进 `tubeforge/publish.py`（放弃：会削弱包内「只出待审清单」的闸门）；允许默认 `public`（放弃：未审核 API 项目本来也会被锁私享，且违背默认不公开）。
- **影响**：新增 `src/` `tests/test_publish_youtube.py` `requirements-upload.txt` `.venv-upload/`（gitignored）；方法进 `manu/skills/youtube-upload/SKILL.md`；EP01 上线由该脚本完成（`video_id = vCGjysGKpcQ`）。

## D15 · 2026-12-17 · 频道名定为 Math of Money / @MathOfMoneySim；头像用纯图形版

- **决策**：频道名 `Math of Money`、标识名 `@MathOfMoneySim`（首选 `@MathOfMoney` 被占用，由用户在 Studio 现场处理）；头像 / 横幅用 `<workspace>/cache/tubeforge/channel_art/candidates/01_math_of_money_logo/` **纯图形**套（不印首字母）。
- **理由**：频道名与旗舰播放列表 `Math of Money: Visual Simulations` 同名；无暴富 / 预测暗示；`Math of Money` 首字母为 **MOM**，印在头像上会读成「妈妈」，故改纯图形。
- **备选**：Quant Canvas / Curve & Cash / Paradox Ledger / Drawdown Lab（均已渲好备选套，未选用）；头像印 `MoM`（放弃：与 finance 的 month-over-month 撞义）。
- **影响**：频道名 / 标识名 14 天内各只能改 2 次 ⇒ 定名前不发布；`configs/channel.toml` 仍未同步（待用户确认后改）。

## D16 · 2026-12-17 · 封面 v2 高对比大字版；封面 / 播放列表 / 公开由用户在 Studio 手工完成

- **决策**：重做封面 `thumbnail_v2.jpg`（1920×1080，283 KB；标题与两个结果数字放大、条件行改亮青蓝、右下留空给时长角标）；`thumbnails.set` 首次 403（需手机号验证）后，封面 / 播放列表 / 视频公开改由用户在 Studio 手工完成，脚本不再调用相关 API；`upload_state.json` 按用户回报标记 thumbnail / playlist done 并加 `manual_studio` 注记（`playlist_id` 脚本未知）。
- **理由**：脚本无法绕过手机号验证；手工完成后若不标记，后续 `--upload` 会重复把视频加入播放列表。
- **备选**：等脚本重试（放弃：403 与权限相关，重试无效）；把封面 / 播放列表步骤做成可跳过（放弃：仍需人工执行）。
- **影响**：EP01 已公开上线；`upload_state.json` 与 Studio 现状一致（后续 `--upload` 会拒绝新建且无剩余步骤）；封面脚本 `cache/ep01_sequence_risk/src/make_thumbnail_v2.py` 可重跑。

---

## 附注：默认口径与来源

| 口径 | 值 | 来源 / 状态 |
|:--|:--|:--|
| 中文语速 | 4.5 字/秒 | `workspace/duanju/cost_model.py` 第 93 行注释（**本工程未实测**；换成真实配音时长后应回写） |
| 元数据限额 | 标题 100 字符 / 描述 5000 字节 / 标签合计 500 字符 / 章节 ≥3 条且每条 ≥10 秒且首条 0:00 | **未核实**，按保守值取用；官方口径确认前超限即 blocker |
| 默认隐私 | `private` | 保守默认；未指定时的服务端默认值见 `platform_rules.md` |
| 分类 ID | 留空 = 未确定 | 权威来源是 `videoCategories.list`；示例值未核实 |
