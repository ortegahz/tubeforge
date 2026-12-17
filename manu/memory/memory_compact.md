# manu/memory/memory_compact.md — 5 分钟速览卡（tubeforge）

> **新会话第一眼读这个。** 完整上下文在 `manu/memory/memory.md`，铁律正文在 `manu/memory/rules.md`。
> 🔴 **要贴给别的模型 / 换模型接手 ⇒ 先给 `manu/memory/.slim_memory.md`（精简档）**。
> **版本**：2026-12-17 · **四层 memory**（精简档 `.slim_memory.md` → 速览卡（本文件）→ 主档 `memory.md` → 铁律 `rules.md`）

---

## 30 秒摘要

- `tubeforge` 是**独立 git 仓库**（`workspace/tubeforge/`，首个 commit `d44bd7c`；远端 `ortegahz` → `github.com/ortegahz/tubeforge.git`，由用户或其 IDE 事后添加（推断，未确认）），用来做「AI 辅助的 YouTube 视频创作」。
- 核心是**纯标准库**的 dry-run 流水线：选题 → 脚本 → 分镜 → 元数据 → 发布闸门；**不联网、不花钱、不生成媒体、不上传**。
- 外部能力（LLM / TTS / 图像 / 视频 / 上传 / 分析）**只有接口 + stub**，调用即抛异常。
- **赛道已定**（用户 2026-12-16 规格书）：英文数据科普 / 量化金融解说长视频（8.5~9.5 分钟），EP01 = sequence of returns risk；
  **频道名已定**（`Math of Money` / `@MathOfMoneySim`，2026-12-17 用户在 Studio 设定）；受众细分 / 变现路径 / 预算 / 单价仍未确定 —— 等用户确认，**不许替用户编造**。
- 平台事实（YPP 门槛、AI 披露、Data API 配额等）**只写带来源 URL + 核实日期的**，其余标「未核实」。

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
| 远端 | `ortegahz` → `github.com/ortegahz/tubeforge.git`（首个 commit 之后由用户或其 IDE 添加（推断，未确认）；URL 内含明文 PAT ⇒ 不写入任何文件，建议改 SSH / credential helper） |

## 十二条铁律（速览，正文见 `rules.md`）

授权闸门 · 花钱闸门 · 发布闸门 · 原创与合规 · 数字纪律 · 零数据（**图片 / 视频 / 音频不入库，放 `cache/`；内容提炼成 md 或留生成命令 / prompt**）· 密钥 · 事实进 memory 方法进 skill ·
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

受众细分 / 语言 / 变现路径 / 预算币种与上限 / 各服务单价 / 平台未核实项（`platform_rules.md` §8）/ 真实后端（TTS / 图像 / 视频 / LLM / 分析仍未实现；上传已由 `src/publish_youtube.py` 实现）/ EP01 上线后未核实项（`containsSyntheticMedia` 是否生效、软字幕轨是否被自动导入、`categoryId=28` 映射、quota 单价、播放列表 id）。
