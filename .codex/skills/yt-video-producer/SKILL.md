---
name: yt-video-producer
description: |
  在 tubeforge 工程里跑「选题 → 脚本 → 分镜 → 配音 → 画面 → 合成 → 封面 → 元数据 → 发布 → 复盘」全流程的规程：
  每一步的可复制命令、产物落点、付费生成与真实上传的硬闸门、常见坑。
  Load this skill whenever the user says 做一条视频 / 选题怎么选 / 脚本写好了帮我出分镜 / 生成发布清单 /
  这条能不能发 / 预算怎么控 / dry-run 跑一遍 / 复盘上一条视频, or asks to run, debug, or extend the
  tubeforge pipeline in this repo.
  Do NOT use it to actually upload to YouTube, to call paid generation APIs, to render or download media,
  or to decide the channel niche / monetization path (those are user-owned facts kept in manu/memory).
---

# yt-video-producer —— AI YouTube 视频创作流水线

> **定位**：本 skill 讲「**怎么跑**」。
> 「频道定位 / 变现口径 / 平台规则 / 上次跑出了什么」属**事实层** ⇒ 写 `manu/memory/`，**不写在这里**。
> 不可协商约束见 `manu/memory/rules.md`（本文件只引用条目号，不复制铁律原文）。

---

## 1. 适用 / 不适用

**适用**

- 从选题一路走到「待审发布清单」的 dry-run；
- 排查为什么 `blocked`、怎么补齐人工确认项；
- 改完配置后重跑发布闸门；登记花费；登记已发布视频。

**不适用**

- ❌ 真实上传（未实现，且须用户当轮授权）；
- ❌ 付费生成（LLM / TTS / 图像 / 视频：本工程**无后端**）；
- ❌ 媒体渲染 / ffmpeg 出片 / 下载素材 / 训练推理；
- ❌ 替用户决定赛道 / 频道名 / 变现路径 / 收益预测。

---

## 2. 前置

| 项 | 要求 | 怎么确认 |
|:--|:--|:--|
| Python | ≥ 3.11（用 `tomllib`），**零第三方依赖** | `python3 -V` |
| cwd | `tubeforge/` 根（配置默认 `configs/`，产物默认 `outputs/`） | `ls configs` |
| 线程数 | 每条 python 命令都带 `OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4` | 见 §3 |
| 频道定位 | `configs/channel.toml` 的 `confirmed = false` ⇒ 只出待审包 ＋ `channel_profile_unset` warning | 读该文件 |
| 预算 | 币种 / 上限 / 单价未确认 ⇒ 带付费步骤的计划一律 blocker | 读 `[budget]` |
| 授权 | 付费生成 / 上传 / 下载**默认关闭**；要开须用户**当轮明确授权** | 铁律一 |

---

## 3. 一条命令端到端（dry-run：零媒体 / 零联网 / 零花费）

```
cd tubeforge
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 \
python3 -m tubeforge plan \
  --topic '给独立开发者的 5 个 AI 编程习惯' \
  --angle '用自己三个项目的踩坑经历讲，不做工具横评' \
  --key-point '先写测试再让 AI 改' \
  --key-point '把需求拆成 30 分钟的小任务' \
  --format long --target-seconds 480 --audience '独立开发者' \
  --script examples/sample_script.md \
  --score-json examples/sample_scores.json \
  --media-mode manual \
  --assets-json examples/sample_assets.json \
  --made-for-kids no --paid-placement no --sensitive-topic no \
  --signal realistic_person=no --signal altered_real_event=no \
  --signal realistic_scene=no --signal ai_music_focus=no \
  --confirm-ai-disclosure \
  --originality-statement '脚本与画面均为本人原创；未使用第三方成片；音乐为自录或已授权曲目。' \
  --category-id 28
```

说明：

- 不给 `--script` ⇒ 只出**草稿骨架**（必然 `script_is_draft` blocker）；
- `--media-mode manual` ＝ 素材由人工提供；`ai` 会计划付费调用（预算未确认 ⇒ blocker）；`--with-video` 额外计划 H3 视频片段（付费）；
- 四个 `--signal` 不给 ⇒ 视为「未评估」⇒ 保守披露 ＋ `disclosure_unassessed` blocker；`unknown` 也算未评估；
- `--category-id` 是**示例值**，须用 `videoCategories.list` 核实后才能用于正式请求；
- `--originality-statement` / `--made-for-kids` / `--paid-placement` / `--confirm-ai-disclosure` 是**人工判断**，工具只记录，不替人决定。
- 示例脚本很短（估算约 50 秒）⇒ 与 `--target-seconds 480` 偏差大会出 `storyboard_warning`，**属预期**；真实脚本按实际字数定目标时长。

**退出码**：0 成功；1 `publish-check` 发现 blocker；2 用法 / 配置 / 输入错；3 run 目录已存在（拒绝覆盖）。

---

## 4. 十步流水线：每步做到哪、产物在哪

| # | 步骤 | 本工程做到哪 | 产物（相对 `outputs/<run_id>/`） | 真实执行还要什么 |
|:--|:--|:--|:--|:--|
| 1 | 选题 | ✅ 打分：红线否决 → 帕累托前沿 → 前沿内加权 | `topic_score.json`（给了 `--score-json` 才有） | 选题由人定；分数只是排序辅助 |
| 2 | 脚本 | ✅ 载入 / 出草稿骨架 / 出扩写提示词 | `prompts/script_expand.md` | 扩写要 LLM（付费，未实现） |
| 3 | 分镜 | ✅ 脚本 → 分镜（按 4.5 字/秒估时长） | `storyboard.md` | 4.5 字/秒**未实测** |
| 4 | 配音 | ⚠️ 只出旁白文本 | `prompts/voiceover.txt` | TTS（付费，未实现）＋ 授权 |
| 5 | 画面 | ⚠️ 只出逐镜提示词 | `prompts/scene_sNN.txt` | 图像 / 视频生成（付费，未实现）＋ 授权 |
| 6 | 合成 | ❌ 不做 | — | 外部剪辑工具 ＋ 授权；本工程不渲染、不出片 |
| 7 | 封面 | ⚠️ 只出 brief | `prompts/thumbnail.txt`、`thumbnail_brief.md` | 出图走 `ai-image-edit` ＋ 授权 |
| 8 | 元数据 | ✅ 标题 / 描述 / 章节 / 标签 / AI 披露标记 | `metadata.md` | 限额口径未核实 ⇒ 超限即 blocker |
| 9 | 发布 | ✅ 只出**待审清单 ＋ 请求体预览** | `publish_checklist.md`、`package.json` | 真实上传**未实现**且须授权 |
| 10 | 复盘 | ⚠️ 只提供登记入口 | `outputs/registry/videos.jsonl` ＋ `manu/memory/records/` | 取数未实现；口径见 memory |

分步命令：

```
# 1 选题打分（可单独跑）
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 \
python3 -m tubeforge score --score-json examples/sample_scores.json

# 9 改完配置后重跑发布闸门（不改产物）
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 \
python3 -m tubeforge publish-check --package outputs/<run_id>/package.json

# 10 人工上传后登记（video_id 由用户在 Studio 取）
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 \
python3 -m tubeforge register --package outputs/<run_id>/package.json --video-id <VIDEO_ID> --note '私享自查后公开'
```

---

## 5. blocker 对照表（blocked 先查这里）

| code | 含义 | 怎么补 |
|:--|:--|:--|
| `script_is_draft` | 脚本还是草稿骨架 | 给 `--script`，或人工把草稿扩写定稿 |
| `missing_originality_statement` | 缺原创声明 | `--originality-statement '…'`（人写，工具不编） |
| `asset_license_missing` | 素材缺授权 / 来源 | 补 `--assets-json` 里每件的 `license` / `source` |
| `likeness_consent_missing` | 真实人物缺肖像同意证据 | 补 `consent_evidence`，或换掉该素材 |
| `ai_persona_sensitive_topic` | AI 人格 ＋ 敏感话题 | 去掉 `--ai-persona` 或换选题（**不靠改标签绕过**） |
| `made_for_kids_unconfirmed` | 儿童内容未判定 | `--made-for-kids yes|no` |
| `paid_placement_unconfirmed` | 付费推广未判定 | `--paid-placement yes|no` |
| `ai_disclosure_unconfirmed` | 披露判定未经人工确认 | 人工核对后加 `--confirm-ai-disclosure` |
| `disclosure_unassessed` | 四个披露信号有未评估 | 四个 `--signal` 全给（`yes` / `no` / `unknown`） |
| `title_too_long` / `description_too_long` / `tags_too_long` | 超限 | 改脚本 / 标签；**工具不静默截断** |
| 预算类 blocker | 单价未知 / 上限未设 / 付费调用超限 | 确认币种与上限、核实单价来源后改 `configs/pipeline.toml` |

warning（不拦发布，但必须人工看）：`chapters_too_few` / `chapter_too_short` / `first_chapter_not_zero` /
`category_unset` / `template_similarity` / `sensitive_keywords` / `sensitive_topic_unassessed` /
`channel_profile_unset` / `storyboard_warning` / 预算 unknown 步骤。

---

## 6. 硬闸门（付费 / 上传 / 下载）

| 闸门 | 现状 | 怎么过 |
|:--|:--|:--|
| 付费生成 | `providers.execute()` 未授权抛 `PaidCallNotAuthorized`；即使授权也无后端（`NoBackendImplemented`） | 用户**当轮明确授权** ＋ 走 §7 外部 skill ＋ 单价核实 ＋ 花费登记 |
| 真实上传 | `publish.execute_upload()` **恒抛** `PublishNotAuthorized`；状态只有 `blocked` / `ready_for_review` | 本工程不做；上传须频道所有者 OAuth，且由用户决定 |
| 下载 / 渲染 / 出片 | 本工程不做 | 用户授权后用外部工具；产物落 `outputs/`（gitignored） |
| 预算 | 缺单价 ⇒ `unknown`；缺上限 ⇒ 有付费计划即 blocker | 确认币种 / 上限 / 单价来源后回写配置与 memory |

🔴 **`ready_for_review` ≠ 可以发布**：它只表示 blocker 清零，仍须人工逐条过 `publish_checklist.md`。

---

## 6.1 成片多 agent 审核闸门（上传前必过）

成片（长视频 ＋ Short ＋ 封面 ＋ 字幕 ＋ 发布包）出完、**真正上传之前**，要过一遍多 agent 独立审核：
三个不同模型各审一遍**同一份交付件**（`MiniMax-M4` / `MiniMax-M3.1-Flash` / `DeepSeek-Flash`），
主会话（`MiniMax-M4`）综合三方结论做**最终裁定**，**三方全 PASS 且无阻断项才放行上传**。

- 任务书模板、审核范围 A~H、派发与资源闸门、跑偏处置、返工与复审：见 `references/multi-agent-review.md`。
- 审核员**只读**：唯一可写目录 `cache/<ep>/review/<审核员模型名>/`；禁止 delegate / 联网 / 付费 / 任何 `--upload`；
  禁止跑会写仓库或重活的脚本（`qa_report.py` / `render_video.py` / `mux_final.py` / `build_*.py`）。
- 画面目检必须**真的看图**（每幕 ≥1 帧 ＋ 首帧 ＋ 末帧 ＋ 幕间边界，≥12 帧），抽帧点要落在 cue 淡入之后。
- 任一方 FAIL ⇒ 修阻断项 → **块级重渲**（`scripts/render_chunks.sh`）→ 重新拼接 / 混音 / 机检 → **第二轮三方复审**
  （复审必须自己重新验证修掉的那一处）。
- 建议项 / 未验证项记进 `manu/memory/records/<YYYYMMDD>.md`，不阻塞上传，但**必须写进汇报**。

---

## 7. 外部 skill 路由（只引用，不复制、不修改）

| 什么时候 | 用哪个 | 注意 |
|:--|:--|:--|
| 生成 / 修改单张图（封面、配图） | `ai-image-edit`（`~/.codex/skills/ai-image-edit`） | 付费 ＋ 下载 ⇒ 须授权；产物落 `outputs/` |
| 人物视频生成 / 换配乐 | `ai-video-gen`（`~/.codex/skills/ai-video-gen`） | 同上 |
| 通用 MiniMax CLI（文本 / 图像 / 视频 / 语音 / 转写） | `mmx-cli`（`~/.agents/skills/mmx-cli`） | 同上 |
| H3 视频（文生视频 / 首尾帧 / 多模态参考） | `mmx-h3-video`（`~/.agents/skills/mmx-cli/h3-video`） | 同上 |
| 短剧成本测算 | `workspace/duanju/cost_model.py`（**只读**） | 不是本工程能力；本工程只取其 4.5 字/秒假设 |

🔴 用外部 skill ＝ 付费调用 ＋ 可能下载媒体 ⇒ **先要用户当轮授权**；跑完把实际花费登记进台账（§8）。

---

## 8. 花费台账与产物约定

```
# 记一笔实际花费（金额与币种由人填；单价来源写进 note）
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 \
python3 -m tubeforge ledger add --run-id <run_id> --step tts --provider <服务名> \
  --amount <实际金额> --currency <币种> --note '单价来源：<URL>，核实日期 <YYYY-MM-DD>'

# 看台账
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 \
python3 -m tubeforge ledger show --limit 20
```

| 路径 | 内容 | 入库 |
|:--|:--|:--|
| `outputs/<run_id>/prompts/` | `script_expand.md` / `voiceover.txt` / `scene_sNN.txt` / `thumbnail.txt` | ❌ gitignore |
| `outputs/<run_id>/storyboard.md` `metadata.md` `thumbnail_brief.md` `publish_checklist.md` | 人读产物 | ❌ |
| `outputs/<run_id>/generation_plan.json` `package.json` `topic_score.json` | 机器可读产物 | ❌ |
| `outputs/ledger/spend.jsonl` | 花费台账（append-only） | ❌ |
| `outputs/registry/videos.jsonl` | 已发布登记（相似度检查用） | ❌ |
| `manu/memory/records/<YYYYMMDD>.md` | 逐次事实（选题理由 / 人工确认 / 实际花费 / 复盘读数与口径） | ✅ |

---

## 9. 常见坑

1. **run 目录已存在 ⇒ 退出码 3**，不覆盖；要重跑就换 `--run-id` 或 `--out`（删旧产物前先确认）。
2. **草稿脚本必然 blocked**：不给 `--script` 只出骨架。
3. **四个 `--signal` 不给 ＝ 未评估** ⇒ 保守披露 ＋ blocker；`unknown` 也算未评估。
4. **`--media-mode ai` / `--with-video` 会计划付费调用** ⇒ 预算未确认就 blocker。
5. **元数据超限不截断** ⇒ 直接 blocker（限额口径未核实，见 memory）。
6. **分镜时长是估算**（4.5 字/秒，未实测）；真实配音时长出来后应回写配置。
7. **产物全在 `outputs/`（gitignored）** ⇒ 不要贴进 memory；memory 只留结论与口径。
8. **不要 `pip install`**：核心零第三方依赖；测试用 `unittest`。
9. **python 命令一律带线程数环境变量**；本工程默认零重活。
10. **平台数字不许凭记忆写**：查 `manu/memory/platform_rules.md`，未核实项按未核实处理。

---

## 10. 自检与收工

```
# 单测
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 python3 -m unittest discover -s tests

# memory / skill / 零数据闸门
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 python3 manu/tools/check_memory.py

# skill 部署与 md5 校验
bash manu/skills/install_project_skills.sh
bash manu/skills/install_project_skills.sh --check

# 未 commit / 无数据入库
git status --porcelain | head -20
```

---

## 11. 边界

- 发现平台规则与 `manu/memory/platform_rules.md` 不一致 ⇒ **记分歧 ＋ 上报**，不擅自改 memory 数字。
- 缺能力（真实后端 / 上传 / 分析）⇒ **记录 ＋ 上报**，不自行实现、不自行授权。
- 频道定位 / 变现路径 / 预算 / 单价 ⇒ **用户决定**；Agent 不替用户编造。
- 详见 `references/prompt-templates.md`（提示词结构）与 `references/pitfalls.md`（失败模式）。
- 上传前的多 agent 审核闸门见 §6.1 与 `references/multi-agent-review.md`。
