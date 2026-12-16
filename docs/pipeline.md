# docs/pipeline.md —— 流水线说明

> **定位**：讲**这条流水线怎么串起来、每步产出什么、闸门在哪里**。
> 可复制命令在 [`../CMDS.md`](../CMDS.md)；操作规程在 `manu/skills/yt-video-producer/SKILL.md`；
> 事实与口径在 `manu/memory/`。

---

## 1. 数据流（一条 `plan` 命令）

```
configs/*.toml ─┐
CLI 参数 ───────┼─→ Topic ─→ Script ─→ Storyboard ─→ Metadata ─→ prompts / generation_plan
--script ───────┘                │            │             │
--assets-json ─→ Asset[]         └────────────┴─────────────┴─→ CheckContext ─→ findings
--score-json ──→ score_topics()                                        │
outputs/registry ─→ 已发布骨架（相似度）                                ├─→ PublishPlan（blocked / ready_for_review）
configs.budget ─→ estimate_cost() ─────────────────────────────────────┘
                                        ↓
                         outputs/<run_id>/  （gitignored；已存在 ⇒ 拒绝覆盖，退出码 3）
```

## 2. 十步与产物

| # | 步骤 | 实现 | 产物（`outputs/<run_id>/`） | 闸门 |
|:--|:--|:--|:--|:--|
| 1 | 选题 | `niche.score_topics`：红线否决 → 帕累托前沿 → 前沿内加权 | `topic_score.json` | 政策风险超阈值 / 原创度低于阈值 ⇒ 直接否决 |
| 2 | 脚本 | `script.load_script` / `draft_script` | `prompts/script_expand.md` | 草稿态 ⇒ `script_is_draft` blocker |
| 3 | 分镜 | `script.build_storyboard`（4.5 字/秒估时长） | `storyboard.md` | 时长偏差超容忍 ⇒ `storyboard_warning` |
| 4 | 配音 | 只出旁白文本 | `prompts/voiceover.txt` | 真实 TTS 未实现（付费 ＋ 授权） |
| 5 | 画面 | 只出逐镜提示词 | `prompts/scene_sNN.txt` | 真实生成未实现（付费 ＋ 授权） |
| 6 | 合成 | **不做** | — | 本工程不渲染、不出片 |
| 7 | 封面 | 只出 brief | `prompts/thumbnail.txt`、`thumbnail_brief.md` | 出图走 `ai-image-edit` ＋ 授权 |
| 8 | 元数据 | `metadata.build_metadata`：标题 / 描述 / 章节 / 标签 / 披露判定 | `metadata.md` | 超限即 blocker（**不静默截断**）；披露信号未评估 ⇒ 保守披露 ＋ blocker |
| 9 | 发布 | `publish.build_publish_plan` | `publish_checklist.md`、`package.json` | 只有 `blocked` / `ready_for_review`；真实上传恒抛异常 |
| 10 | 复盘 | `pipeline.register_from_package` ＋ `ledger` | `outputs/registry/videos.jsonl`、`outputs/ledger/spend.jsonl` | 取数未实现；读数须写取数日 ＋ 口径 |

另：`generation_plan.json` 列出计划中的外部调用（步骤 / provider / price_key / 估算量），**是计划不是执行**。

## 3. 闸门清单

**blocker（清零才可能 ready_for_review）**

`script_is_draft` · `missing_originality_statement` · `asset_license_missing` · `likeness_consent_missing` ·
`ai_persona_sensitive_topic` · `made_for_kids_unconfirmed` · `paid_placement_unconfirmed` ·
`ai_disclosure_unconfirmed` · `disclosure_unassessed` · `title_too_long` · `description_too_long` ·
`tags_too_long` · 预算类（单价未知 / 上限未设 / 付费调用超限）。

**warning（必须人工看）**

`storyboard_warning` · `sensitive_keywords` · `sensitive_topic_unassessed` · `chapters_too_few` ·
`chapter_too_short` · `first_chapter_not_zero` · `category_unset` · `template_similarity` ·
`channel_profile_unset` · 预算 unknown 步骤。

## 4. 退出码

| 码 | 含义 |
|:--|:--|
| 0 | 成功（`publish-check` 无 blocker） |
| 1 | `publish-check` 发现 blocker |
| 2 | 用法 / 配置 / 输入错 |
| 3 | run 目录已存在（拒绝覆盖） |

## 5. 成本护栏

- `configs/pipeline.toml` 的 `[budget.prices]` **一律留空**：不凭记忆写价。
- 缺单价 ⇒ 该步骤估算标 `unknown` ＋ warning（不是 0）。
- `per_video_cap = 0`（未设上限）⇒ 只要计划里有付费调用就是 blocker。
- 实际花费写 `outputs/ledger/spend.jsonl`（append-only，gitignored），note 写**单价来源 URL ＋ 核实日期**。

## 6. 扩展点（**均未实现，且不得在用户授权前开工**）

| 想加什么 | 入口 | 现状 |
|:--|:--|:--|
| 真实 TTS / 图像 / 视频后端 | `providers.execute(plan, approve_paid=…)` | 抛 `NoBackendImplemented` |
| 真实上传 | `publish.execute_upload(plan, authorize=…)` | 恒抛 `PublishNotAuthorized` |
| 数据复盘 | 无 | 无后端；人工记录进 `manu/memory/records/` |

接后端的前提：用户**当轮明确授权** ＋ 单价核实并回写 ＋ 预算上限确认 ＋ 花费登记。
