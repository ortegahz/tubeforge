# manu/memory/decisions.md — 决策日志

> **版本**：2026-12-16 · 每条：**日期 / 决策 / 理由 / 备选 / 影响**。只增不改；决策变了 ⇒ 追加新条并标旧条作废。

---

## D1 · 2026-12-16 · 工程名 `tubeforge`，独立 git 仓库，不 commit / 不建远端

- **决策**：新工程目录 `workspace/tubeforge/`，`git init` 成独立仓库；本轮**不** commit / push / 建远端 / 改 git 全局配置。
- **理由**：用户要求「新建工程」，未授权提交或远端；workspace 根不是 git 仓库，每个子目录是独立 repo。
- **备选**：`tubeforge-ai/`（仅当 `tubeforge/` 已存在时用；本轮 `tubeforge/` 不存在，未启用）。
- **影响**：收工用 `git status --porcelain` 证明「未 commit、无数据 / 媒体 / key 入库」。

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

---

## 附注：默认口径与来源

| 口径 | 值 | 来源 / 状态 |
|:--|:--|:--|
| 中文语速 | 4.5 字/秒 | `workspace/duanju/cost_model.py` 第 93 行注释（**本工程未实测**；换成真实配音时长后应回写） |
| 元数据限额 | 标题 100 字符 / 描述 5000 字节 / 标签合计 500 字符 / 章节 ≥3 条且每条 ≥10 秒且首条 0:00 | **未核实**，按保守值取用；官方口径确认前超限即 blocker |
| 默认隐私 | `private` | 保守默认；未指定时的服务端默认值见 `platform_rules.md` |
| 分类 ID | 留空 = 未确定 | 权威来源是 `videoCategories.list`；示例值未核实 |
