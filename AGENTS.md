# AGENTS.md — tubeforge（AI YouTube 视频创作工程）

> 本文件是**工程级**规约，**继承**全局 `~/.codex/AGENTS.md`（资源闸门 / 配额路由 / 委派策略）；**冲突时取更严一侧**。
> 自研层细则：`manu/AGENTS.md`；铁律正文：`manu/memory/rules.md`；可跑命令：`CMDS.md`。

---

## 0. 这是什么

`tubeforge` ＝ **AI 辅助的 YouTube 视频创作流水线**（独立 git 仓库；首个 commit `d44bd7c`；远端 `ortegahz` 由用户或其 IDE 添加）。
核心**纯标准库**；**默认 dry-run**：不联网、不调付费 API、不生成媒体、不上传。
外部能力（LLM / TTS / 图像 / 视频 / 上传 / 分析）**只有接口 ＋ stub**，调用即抛异常。

---

## 1. 铁律速览（正文 `manu/memory/rules.md`，动手前必读）

| # | 铁律 | 一句话 |
|:--|:--|:--|
| 一 | 授权闸门 | 真实上传 / 付费生成 / 任何下载**默认关闭**，须用户**当轮明确授权** |
| 二 | 花钱闸门 | 缺单价 ⇒ `unknown`；缺上限 ⇒ 有付费计划即 blocker；花费进 append-only 台账 |
| 三 | 发布闸门 | 只有 `blocked` / `ready_for_review`；恒显式 `privacyStatus` / 付费推广 / AI 披露字段 |
| 四 | 原创与合规 | 原创声明 / 素材授权 / 肖像同意 / AI 披露 / 儿童内容 / 付费推广缺一即 blocker |
| 五 | 数字纪律 | 平台数字带来源 URL ＋ 核实日期；否则标「未核实」；不替用户编造赛道 / 收益 / 单价 |
| 六 | 零数据 | 版本库只放源；产物 / 媒体 / 台账 / 数据一律 gitignore |
| 七 | 密钥 | 只进 `.env`（gitignored）；永不进 argv / 日志 / 仓库 / memory / 文档 |
| 八 | 事实进 memory、方法进 skill | 回写触发器见 §4 |
| 九 | 可复现 | 结论带脚本路径 ＋ 完整命令 ＋ 执行机 ＋ 产物路径 |
| 十 | 资源闸门 | 动手前量资源；本工程默认零重活；python 钉线程数 ≤ 4 |
| 十一 | 非破坏 | 只改本工程；其它工程 / skill / 全局配置只读；不 commit / push / 建远端 |
| 十二 | 外部 skill 只引用 | `ai-video-gen` / `ai-image-edit` / `mmx-cli` / `mmx-h3-video` 不复制、不修改、不重部署 |

---

## 2. 目录

```
tubeforge/
├── AGENTS.md  CMDS.md  README.md  pyproject.toml  .gitignore  .env.example
├── configs/      # 频道 / 流水线 / 发布默认值
├── tubeforge/    # 核心包（纯标准库）
├── tests/        # unittest 单测
├── examples/     # 示例输入
├── docs/         # 流水线说明 + 变现与合规
├── outputs/      # 产物 / 台账 / 登记（gitignored）
└── manu/
    ├── AGENTS.md
    ├── memory/   # 事实层：.slim_memory.md / memory_compact.md / memory.md / rules.md + 专题档 + records/
    ├── skills/   # 方法层：REGISTRY.md / install_project_skills.sh / yt-video-producer/
    └── tools/    # check_memory.py
```

---

## 3. 入口（按顺序读）

1. `manu/memory/memory_compact.md` —— 5 分钟卡
2. `manu/memory/rules.md` —— 铁律正文
3. `manu/memory/memory.md` —— 当前状态 ＋ 关键真值 ＋ 导航表
4. `manu/skills/REGISTRY.md` → `manu/skills/yt-video-producer/SKILL.md` —— 怎么跑
5. `CMDS.md` —— 全部可跑命令

---

## 4. memory 回写触发器（硬要求）

**结论 / 口径 / 缺陷定性 / 交付件 / 旧数字作废 / 交接 / 工程结构** 任一变化 ⇒ **当轮**回写四层
（主档 `memory.md` → 速览卡 `memory_compact.md` → 精简档 `.slim_memory.md` → 铁律 `rules.md`），
四层**版本日期必须一致**；**没变就别重写**（噪声稀释真值）。

- 闸门：`python3 manu/tools/check_memory.py`（必需文件 / 导航表引用 / 四层日期 / memory 无代码围栏 /
  skill frontmatter / 疑似密钥 / git 零数据）——**退出码 0 才算干净**。
- memory **不写**操作步骤 / 命令 / 代码围栏 / 密钥；**不凭记忆写平台数字**；**不替用户编造**赛道 / 频道名 / 收益 / 单价。
- 平台事实写 `manu/memory/platform_rules.md`：**来源 URL ＋ 核实日期 ＋ 核实方式**；未核实进 §8 清单。
- 逐次明细（选题理由 / 人工确认 / 实际花费 / 复盘读数与口径）写 `manu/memory/records/<YYYYMMDD>.md`。

---

## 5. skill 使用与同步

- **工程专属 skill**：`yt-video-producer`
  - 唯一编辑源：`manu/skills/yt-video-producer/`
  - 部署副本：`tubeforge/.codex/skills/yt-video-producer/` ＋ `~/.codex/skills/yt-video-producer/`
  - 同步：`bash manu/skills/install_project_skills.sh` → `bash manu/skills/install_project_skills.sh --check`
    ⇒ **双侧 md5 全绿才算改完**；**禁止直接编辑部署副本**。
- **外部 skill 只引用**（不复制、不修改、不重部署；md5 记在 `manu/memory/project_structure.md`）：

| 什么时候 | 用哪个 |
|:--|:--|
| 生成 / 改单张图（封面、配图） | `ai-image-edit` |
| 人物视频生成 / 换配乐 | `ai-video-gen` |
| 通用 MiniMax CLI（文本 / 图像 / 视频 / 语音 / 转写） | `mmx-cli` |
| H3 视频（文生 / 首尾帧 / 多模态参考） | `mmx-h3-video` |

  🔴 用它们 ＝ 付费调用 ＋ 可能下载媒体 ⇒ **先要用户当轮授权**，产物落 `outputs/`，花费登记台账。
- 🔴 `AGENTS.md` / `SKILL.md` 只在**新会话启动**时载入。

---

## 6. 资源闸门与任务边界

- **动手前量资源**：`free -m`（看 available）、`uptime`（load）、`nproc`；available < 2 GB 或 load ≥ 核数 ⇒ 先降级或先问用户。
- **本工程默认零重活**：不训练、不推理、不渲染、不 ffmpeg 出片、不下载数据集 / 模型；**不 `pip install`**。
- **付费生成 / 真实上传 / 任何下载**：默认关闭，须用户**当轮明确授权**。
- **python 一律钉线程数**：`OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4`。
- **只读**：`ultralytics/` `qlib/` `duanju/`、workspace 根、其它 skill、`~/.codex/config.toml`、`~/.codex/AGENTS.md`。
- **唯一允许的写**：本工程目录 ＋ 本工程 skill 的两个部署副本。
- **不做**：commit / push / 建远端 / 改 git 全局配置；替用户编造定位 / 收益 / 单价。
- **子代理**：沿用全局委派策略；本工程无可派的重活，派发前必须先量 host 并遵守闸门。

---

## 7. 收工自检

```
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 python3 -m unittest discover -s tests
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 python3 manu/tools/check_memory.py
bash manu/skills/install_project_skills.sh --check
git status --porcelain | head -20
```

外加：dry-run 产物路径确认（零媒体 / 零联网）；只读工程 `git status --porcelain` 行数前后一致。

---

## 8. 未决 / 待用户确认

频道赛道 / 频道名 / 受众 / 语言 / 变现路径 / 预算币种与上限 / 各服务单价 / 平台未核实项（`manu/memory/platform_rules.md` §8）/
真实后端（全部未实现）。**Agent 不替用户决定。**
