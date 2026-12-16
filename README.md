# tubeforge —— AI YouTube 视频创作流水线

> **选题 → 脚本 → 分镜 → 配音 → 画面 → 合成 → 封面 → 元数据 → 发布 → 复盘**
> **默认 dry-run**：不联网、不调付费 API、不生成媒体、不上传。核心**纯标准库**，本机零安装可跑。

---

## 1. 它是什么 / 不是什么

| ✅ 做了什么 | ❌ 没做什么 |
|:--|:--|
| 配置加载、数据模型、CLI | 真实上传（`execute_upload` 恒抛异常） |
| 选题打分（红线否决 → 帕累托前沿 → 前沿内加权，含变现潜力维度） | LLM / TTS / 图像 / 视频生成（只有接口 ＋ stub） |
| 脚本 → 分镜、标题 / 描述 / 章节 / 标签、AI 披露判定 | 媒体合成 / ffmpeg 出片 / 下载素材 |
| 合规闸门、发布闸门、成本预算护栏、花费台账 | 数据分析 / 复盘取数 |
| 产物落盘（提示词、分镜、元数据、封面 brief、待审清单、package） | 替用户决定赛道 / 频道名 / 变现路径 / 收益 |

🔴 **付费生成、真实上传、任何下载默认关闭**，必须用户**当轮明确授权**；授权后走外部 skill（见 `manu/skills/yt-video-producer/SKILL.md` §7）。

---

## 2. 快速开始

```
cd tubeforge
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 python3 -m unittest discover -s tests
```

端到端 dry-run、选题打分、发布闸门重跑、台账、部署校验等**全部命令**见 [`CMDS.md`](CMDS.md)。

一条命令从选题走到「分镜 ＋ 元数据 ＋ 封面 brief ＋ 待审发布清单」：

```
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 \
python3 -m tubeforge plan \
  --topic '给独立开发者的 5 个 AI 编程习惯' \
  --script examples/sample_script.md --score-json examples/sample_scores.json \
  --media-mode manual --assets-json examples/sample_assets.json \
  --made-for-kids no --paid-placement no --sensitive-topic no \
  --signal realistic_person=no --signal altered_real_event=no \
  --signal realistic_scene=no --signal ai_music_focus=no \
  --confirm-ai-disclosure \
  --originality-statement '脚本与画面均为本人原创；未使用第三方成片；音乐为自录或已授权曲目。'
```

产物落 `outputs/<run_id>/`（**gitignored**）；**零媒体、零联网、零花费**。

---

## 3. 目录

```
tubeforge/
├── AGENTS.md            # 工程级规约（继承全局）
├── CMDS.md              # 全部可跑命令
├── README.md            # 本文件
├── pyproject.toml       # 零第三方依赖（dev extra 仅 ruff）
├── .gitignore  .env.example
├── configs/             # channel.toml / pipeline.toml / youtube.toml
├── tubeforge/           # 核心包（纯标准库）
├── tests/               # unittest 单测
├── examples/            # 示例输入
├── docs/                # pipeline.md / monetization-and-compliance.md
├── outputs/             # 产物 / 台账 / 登记（gitignored）
└── manu/
    ├── AGENTS.md        # 自研层规约
    ├── memory/          # 事实层（四层 + 专题档 + records/）
    ├── skills/          # 方法层（REGISTRY.md / install_project_skills.sh / yt-video-producer/）
    └── tools/           # check_memory.py
```

---

## 4. 护栏（写进代码、文档、skill）

| 护栏 | 落地 |
|:--|:--|
| 授权闸门 | 付费 / 上传 / 下载默认关闭；`providers.execute` / `publish.execute_upload` 未授权即抛异常 |
| 发布闸门 | 只有 `blocked` / `ready_for_review`；恒显式 `privacyStatus`（默认 `private`）/ 付费推广 / AI 披露字段 |
| 原创与合规 | 原创声明、素材授权、肖像同意、AI 披露、儿童内容、付费推广缺一即 blocker；敏感话题 ＋ AI 人格直接 blocker |
| 成本护栏 | 缺单价 ⇒ `unknown`；缺上限 ⇒ 有付费计划即 blocker；花费进 append-only 台账 |
| 数字纪律 | 平台事实带来源 URL ＋ 核实日期；未核实项显式标注（`manu/memory/platform_rules.md` §8） |
| 零数据 | 产物 / 媒体 / 台账 / 数据一律 gitignore；版本库只放源 |
| 密钥 | 只进 `.env`；`.env.example` 只有占位符 |

---

## 5. 文档索引

| 文档 | 内容 |
|:--|:--|
| [`AGENTS.md`](AGENTS.md) · [`manu/AGENTS.md`](manu/AGENTS.md) | 工程规约（memory 回写触发器、skill 同步、资源闸门、任务边界） |
| [`CMDS.md`](CMDS.md) | 全部可跑命令 |
| [`docs/pipeline.md`](docs/pipeline.md) | 流水线说明（十步、产物、闸门、退出码） |
| [`docs/monetization-and-compliance.md`](docs/monetization-and-compliance.md) | 变现与合规（**未核实项已标注**） |
| `manu/memory/` | 事实层：`memory_compact.md` 入门 → `rules.md` 铁律 → `memory.md` 主档 → 专题档 |
| `manu/skills/yt-video-producer/SKILL.md` | 方法层：怎么跑全流程 |

---

## 6. 当前未决（等用户确认）

频道赛道 / 频道名 / 受众 / 语言 / 变现路径 / 预算币种与上限 / 各服务单价 / 平台未核实项 / 真实后端。
**Agent 不替用户编造**（见 `manu/memory/channel_and_monetization.md`）。
