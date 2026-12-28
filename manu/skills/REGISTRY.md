# Skill Registry · tubeforge（AI YouTube 视频创作工程方法论）

> **定位**：本目录是**「怎么做」（SOP）**的唯一真值；`manu/memory/` 是**「做过什么 / 当前是什么」（事实）**。
> 二者严格分工：事实进 memory，方法进 skill。**不要在 skill 里写实验历史，也不要在 memory 里写操作步骤。**
> 单一真值：每个 Skill 的正文都在 `manu/skills/<name>/SKILL.md`，本文件只做**索引与触发入口**，不复制正文。

---

## 1. 当前 Skill 速查

| # | Skill | 一句话能力 | 典型触发语 |
|:--|:--|:--|:--|
| 1 | **`yt-video-producer`** | **AI YouTube 视频创作全流程**（选题打分 → 脚本 → 分镜 → 配音 / 画面 / 合成 / 封面 → 元数据 → 发布闸门 → **上传前多 agent 审核** → 复盘；每步可复制命令 ＋ 付费 / 上传硬闸门 ＋ 产物落点 ＋ 常见坑） | 做一条视频 · 选题怎么选 · 脚本写好了出分镜 · 生成发布清单 · 这条能不能发 · 预算怎么控 · dry-run 跑一遍 · 审一下成片 · 审核通过再上传 · 复盘上一条 |
| 2 | **`youtube-upload`** | **YouTube Data API v3 真实上传**（manifest 强校验 → `--dry-run` → OAuth → resumable 断点续传 → 封面 / 播放列表 / 字幕 → 幂等 ＋ 人工放行；代理 / 403 / AI 披露字段等坑） | 上传到 YouTube · 传视频 · 补封面 · 建播放列表 · OAuth 授权 · 为什么被 403 · 会不会重复上传 |

> **后续新增 Skill 时**，在本表登记：名称 / 一句话能力 / 典型触发语 / 正文路径。

---

## 2. 规划中的 Skill（**均未实现**，不得在用户授权前开工）

| 候选 | 能力 | 前置 |
|:--|:--|:--|
| `yt-thumbnail-lab` | 封面 A/B 与点击率复盘 | 频道定位已确认 ＋ 有真实数据 |
| `yt-analytics-review` | 发布后数据复盘（留存 / 观看时长 / 订阅转化） | 授权读取数据 ＋ 口径确认 |
| `yt-paid-generation` | 付费生成（TTS / 图像 / 视频）的预算与执行 | 用户当轮授权 ＋ 单价核实 ＋ 后端实现 |

---

## 3. 路由指南（典型任务 → 该调哪个）

| 任务形态 | 调用链 |
|:--|:--|
| 把一条视频从选题做到待审发布清单 | `yt-video-producer` §3（一条命令端到端 dry-run） |
| 把一期成片**真正**传上 YouTube | `youtube-upload` §3（先 `--dry-run`，用户放行再 `--upload`） |
| **上传前审成片**（三方独立审 ＋ 主 M4 裁定） | `yt-video-producer` §6.1 ＋ `references/multi-agent-review.md`（三方全 PASS 才放行） |
| 频道头像 / 横幅重渲 | `youtube-upload` §7（`src/generate_channel_art.py`） |
| 为什么是 blocked | `yt-video-producer` §5（blocker 对照表） |
| 改完配置重新判一次 | `yt-video-producer` §4（`publish-check`） |
| 登记花费 / 登记已发布视频 | `yt-video-producer` §8（`ledger` / `register`） |
| 真的要生成图片 / 视频 / 配音 | **先要用户当轮授权** → 再按 `yt-video-producer` §7 路由到外部 skill（`ai-image-edit` / `ai-video-gen` / `mmx-cli` / `mmx-h3-video`） |
| 平台规则 / 门槛 / 配额是多少 | **事实层** → `manu/memory/platform_rules.md`（不是 skill） |
| 频道做什么赛道 / 怎么变现 | **用户决定** → `manu/memory/channel_and_monetization.md`（Agent 不替用户定） |

---

## 4. 部署与同步

- 唯一编辑源：`manu/skills/<name>/`；部署副本：`tubeforge/.codex/skills/<name>/` ＋ `~/.codex/skills/<name>/`。
- 同步：`bash manu/skills/install_project_skills.sh`（`--check` 只比对不改）；**md5 双侧全绿才算改完**。
- 🔴 skill 只在**新会话启动**时载入；`AGENTS.md` / `SKILL.md` 同理。
