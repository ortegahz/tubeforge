# AGENTS.md — manu/（tubeforge · AI YouTube 视频创作工程）

> 本文件是**本工程自研层 `manu/`** 的规约。
> 根 `AGENTS.md` 管工程整体；全局 `~/.codex/AGENTS.md` 管跨工程约定（资源闸门、路由、委派）。
> **完整铁律正文：`manu/memory/rules.md`（动手前必读）。**

---

## 0. 不可协商约束（违反即事故）

| # | 铁律 | 落地动作 |
|:--|:--|:--|
| 一 | **授权闸门** | 真实上传 / 付费生成 / 任何下载**默认关闭**；须用户**当轮明确授权**。`providers.execute` / `publish.execute_upload` 未授权即抛异常 |
| 二 | **花钱闸门** | 单价未核实 ⇒ 估算标 `unknown`；单条上限未设 ⇒ 有付费计划即 blocker；实际花费进 `outputs/ledger/spend.jsonl`（append-only） |
| 三 | **发布闸门** | 只出 `blocked` / `ready_for_review`；预览请求体恒显式 `privacyStatus` / `hasPaidProductPlacement` / `containsSyntheticMedia`；默认 `private` |
| 四 | **原创与合规** | 原创声明 / 素材授权 / 肖像同意 / AI 披露 / 儿童内容 / 付费推广缺一即 blocker；敏感话题 ＋ AI 人格直接 blocker |
| 五 | **数字纪律** | 平台数字只许带来源 URL ＋ 核实日期；否则写「未核实，需用户确认」；不替用户编造赛道 / 频道名 / 收益 / 单价 |
| 六 | **零数据** | 版本库只放源；`outputs/` `data/` `media/` `logs/` `tmp/` 与媒体扩展名一律 gitignore |
| 七 | **密钥** | 只进 `.env`（gitignored）；永不进 argv / 日志 / 仓库 / memory / 文档；`.env.example` 只有占位符 |
| 八 | **事实进 memory、方法进 skill** | 回写触发器：结论 / 口径 / 缺陷定性 / 交付件 / 旧数字作废 / 交接 / 工程结构**任一变化** ⇒ **当轮回写四层**；没变就别重写 |
| 九 | **可复现** | 每条结论带脚本相对路径 ＋ 可复制完整命令 ＋ 执行机 ＋ 产物路径；GUI 成功 ≠ CLI 可复现 |
| 十 | **资源闸门** | 动手前量 `free -m` / `uptime` / `nproc`；本工程默认**零重活**；重活须授权；python 一律钉线程数 ≤ 4 |
| 十一 | **非破坏** | 只改本工程；`ultralytics/` `qlib/` `duanju/`、其它 skill、`~/.codex/config.toml`、`~/.codex/AGENTS.md` **只读**；不 commit / push / 建远端 / 改 git 全局配置 |
| 十二 | **外部 skill 只引用** | `ai-video-gen` / `ai-image-edit` / `mmx-cli` / `mmx-h3-video` 只引用，不复制、不修改、不重部署 |

---

## 1. 事实层 vs 方法层（分工硬约束）

| 内容 | 去处 |
| --- | --- |
| 「做过什么 / 当前是什么」（状态、结论、平台事实、决策） | `manu/memory/`（主档 `memory.md` / 速览卡 `memory_compact.md` / 精简档 `.slim_memory.md` / 铁律 `rules.md` / 专题档 / `records/`） |
| 「怎么做」（SOP、命令、判别标准、排查表） | `manu/skills/`（`yt-video-producer/SKILL.md` ＋ `references/` ＋ `REGISTRY.md` 索引） |

**不要在 skill 里写实验历史，也不要在 memory 里写操作步骤**（memory 里不得出现代码围栏，`manu/tools/check_memory.py` 会拦）。

---

## 2. 动手前必读（顺序固定）

1. `manu/memory/memory_compact.md` —— 5 分钟建立上下文
2. `manu/memory/rules.md` —— 铁律正文（尤其 一 / 二 / 三 / 五 / 十一）
3. `manu/memory/memory.md` —— 当前状态快照 ＋ 关键真值 ＋ 导航表
4. 需要平台规则 → `manu/memory/platform_rules.md`（**用前复核来源**）
5. 需要「怎么做」→ `manu/skills/REGISTRY.md` → `yt-video-producer/SKILL.md`

---

## 3. 目录结构约定

```
tubeforge/                     # 本工程（独立 git 仓库）
├── AGENTS.md  CMDS.md  README.md  pyproject.toml  .gitignore  .env.example
├── configs/                   # 频道 / 流水线 / 发布默认值（TOML）
├── tubeforge/                 # 核心包（纯标准库）
├── tests/                     # unittest 单测
├── examples/                  # 示例输入
├── docs/                      # 流水线说明 + 变现与合规
├── outputs/                   # 运行产物 / 台账 / 登记（gitignored）
└── manu/                      # 自研层
    ├── AGENTS.md              # 本文件
    ├── memory/                # 事实层（四层 + 专题档 + records/）
    ├── skills/                # 方法层（REGISTRY.md + install_project_skills.sh + yt-video-producer/）
    └── tools/                 # 工具脚本（check_memory.py）
```

**新增目录前先问**：这个东西是「事实」还是「方法」？是「源」还是「产物」？
事实 ⇒ `memory/`；方法 ⇒ `skills/`；产物 ⇒ `outputs/`（gitignored）；源 ⇒ 版本库。

---

## 4. 环境

| 项 | 值 |
| --- | --- |
| 工程 checkout | `workspace/tubeforge/`（**唯一可写编辑区**） |
| Python | ≥ 3.11（`tomllib`）；**核心零第三方依赖**；测试用 `unittest` |
| 本机实测（2026-12-16） | 无 pytest、无 PyYAML ⇒ **不 `pip install`** |
| 产物根 | `outputs/<run_id>/`（gitignored；run 目录已存在 ⇒ 拒绝覆盖，退出码 3） |
| 台账 / 登记 | `outputs/ledger/spend.jsonl` · `outputs/registry/videos.jsonl` |
| 部署副本 | `tubeforge/.codex/skills/yt-video-producer/` ＋ `~/.codex/skills/yt-video-producer/` |
| 同步脚本 | `bash manu/skills/install_project_skills.sh`（`--check` 只比对） |
| 闸门脚本 | `python3 manu/tools/check_memory.py`（退出码 0 才算干净） |

### 4.1 实测坑（每次都会撞）

1. **run 目录已存在 ⇒ 退出码 3**（不是 bug，是防覆盖）；重跑换 `--run-id` 或 `--out`。
2. **不给 `--script` 必然 `script_is_draft` blocker**。
3. **四个披露信号不给 ＝ 未评估** ⇒ 保守披露 ＋ blocker。
4. **元数据超限不静默截断** ⇒ 直接 blocker（限额口径未核实）。
5. **产物全在 `outputs/`**，不要贴进 memory，也不要提交。

---

## 5. 费用与算力归属

| 事实 | 值 |
| --- | --- |
| 本工程默认重活 | **零**：不训练、不推理、不渲染、不出片、不下载 |
| 付费调用 | 默认关闭；`TUBEFORGE_ENABLE_PAID_CALLS` 未设 ＝ 关闭；即使打开也无真实后端 |
| 真实上传 | **未实现**（`execute_upload` 恒抛异常）；上传须频道所有者 OAuth |
| 重活 / 付费 / 下载 | **须用户当轮明确授权**；授权后按 `SKILL.md` §7 走外部 skill，产物落 `outputs/` |
| 花费留痕 | 每笔实际花费登记 `outputs/ledger/spend.jsonl`，note 写**单价来源 URL ＋ 核实日期** |
| host 侧纪律 | 起活前 `uptime` / `free -m`；load ≥ 核数或 available < 2 GB ⇒ 不起；python 钉 `OMP/MKL/OPENBLAS ≤ 4`；**禁止裸 `nohup &`** |

---

## 6. 交付与汇报

- 每个交付物必须能回答：**怎么复现**（命令）、**在哪跑**（机器）、**产物在哪**（路径）、**数字怎么来的**（口径 ＋ 来源）。
- 汇报里凡写平台数字，**必须同时给来源 URL ＋ 核实日期**；未核实就写未核实。
- **不确定就说不确定**；不用「应该」「大概」掩盖未验证的事实。
- 收工自检：单测全绿 · dry-run 产物路径 · `install_project_skills.sh --check` 双侧 md5 · `check_memory.py` 退出码 0 ·
  `git status --porcelain`（未 commit、无数据 / 媒体 / key 入库）· 只读工程状态行数前后一致。

---

## 有效 skill 位置与同步（tubeforge）

| 角色 | 路径 | 允许 |
|:--|:--|:--|
| 唯一编辑源 | `tubeforge/manu/skills/yt-video-producer/` | ✅ 只改这里 |
| 部署副本 | `tubeforge/.codex/skills/yt-video-producer/` ＋ `~/.codex/skills/yt-video-producer/` | ❌ 禁止直接编辑 |
| 索引 | `tubeforge/manu/skills/REGISTRY.md` | ✅ |
| 安装脚本 | `tubeforge/manu/skills/install_project_skills.sh`（白名单只含本工程 skill） | ✅ |

固定流程：**改源 → `bash manu/skills/install_project_skills.sh` → `--check` 双侧 md5 全绿 ⇒ 才算改完**。

🔴 **外部 skill（`ai-video-gen` / `ai-image-edit` / `mmx-cli` / `mmx-h3-video`）不在白名单里，也不在本工程部署范围内**
⇒ 本工程只**引用**它们（`SKILL.md` §7），其 md5 记在 `manu/memory/project_structure.md`。

🔴 **生效时机**：`AGENTS.md` / `SKILL.md` 只在**新会话启动**时载入；改完当前会话不会自动生效。
