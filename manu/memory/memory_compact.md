# manu/memory/memory_compact.md — 5 分钟速览卡（tubeforge）

> **新会话第一眼读这个。** 完整上下文在 `manu/memory/memory.md`，铁律正文在 `manu/memory/rules.md`。
> 🔴 **要贴给别的模型 / 换模型接手 ⇒ 先给 `manu/memory/.slim_memory.md`（精简档）**。
> **版本**：2026-12-16 · **四层 memory**（精简档 `.slim_memory.md` → 速览卡（本文件）→ 主档 `memory.md` → 铁律 `rules.md`）

---

## 30 秒摘要

- `tubeforge` 是**新建的独立 git 仓库**（`workspace/tubeforge/`，已有首个 commit / 无远端），用来做「AI 辅助的 YouTube 视频创作」。
- 核心是**纯标准库**的 dry-run 流水线：选题 → 脚本 → 分镜 → 元数据 → 发布闸门；**不联网、不花钱、不生成媒体、不上传**。
- 外部能力（LLM / TTS / 图像 / 视频 / 上传 / 分析）**只有接口 + stub**，调用即抛异常。
- **频道赛道 / 频道名 / 受众 / 变现路径 / 预算 / 单价全部未确定** —— 等用户确认，**不许替用户编造**。
- 平台事实（YPP 门槛、AI 披露、Data API 配额等）**只写带来源 URL + 核实日期的**，其余标「未核实」。

## 当前状态（2026-12-16 实测）

| 项 | 事实 |
|:--|:--|
| 单测 | 80 条全绿（`unittest`，纯标准库，本机零安装） |
| dry-run 端到端 | 草稿态 = `blocked`（6 blocker / 8 warning）；补齐人工确认项 = `ready_for_review`（0 blocker / 2 warning） |
| 单次 run 产物 | 13（草稿态）/ 14（补齐确认态）个文件（`prompts/`、`storyboard.md`、`metadata.md`、`thumbnail_brief.md`、`publish_checklist.md`、`generation_plan.json`、`topic_score.json`、`package.json`） |
| 媒体 / 联网 | **零**（dry-run 只写文本与 JSON） |
| 花费 | 0（台账 `outputs/ledger/spend.jsonl` 为空） |

## 十二条铁律（速览，正文见 `rules.md`）

授权闸门 · 花钱闸门 · 发布闸门 · 原创与合规 · 数字纪律 · 零数据 · 密钥 · 事实进 memory 方法进 skill ·
可复现 · 资源闸门 · 非破坏 · 外部 skill 只引用。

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

赛道 / 频道名 / 受众 / 语言 / 变现路径 / 预算币种与上限 / 各服务单价 / 平台未核实项（`platform_rules.md` §8）/ 真实后端。
