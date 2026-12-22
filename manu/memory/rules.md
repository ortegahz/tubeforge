# manu/memory/rules.md — 铁律正文（tubeforge）

> **定位**：**不可协商约束**。动手前必读；`memory.md` §0 是速览，本文件是正文。
> **版本**：2026-12-22 · **工程**：`workspace/tubeforge/`
> 🔴 本文件**不写操作步骤**（「怎么做」在 `manu/skills/yt-video-producer/SKILL.md`）。

---

## 一、授权闸门

**真实上传 / 付费生成 / 任何下载，默认关闭。** 必须由用户**当轮明确授权**才允许；历史授权不延续到下一轮。

- 落地：付费调用统一走 `providers.execute(plan, approve_paid=False)`；未授权 ⇒ 抛 `PaidCallNotAuthorized`。
- 落地：真实上传入口 `publish.execute_upload()` **恒抛 `PublishNotAuthorized`**（本工程未实现上传）。
- 落地：`TUBEFORGE_ENABLE_PAID_CALLS` 默认不设 = 关闭；即使打开，providers 仍无真实后端（`NoBackendImplemented`）。
- 落地：环境变量模板 `.env.example` 只有占位符，**绝无真 key**。

## 二、花钱闸门

**不凭记忆写价；缺单价就标 unknown，不许拍脑袋补一个。**

- 单价一律留空在 `configs/pipeline.toml` 的 `[budget.prices]`；填之前先核实官方定价页，来源写进 `platform_rules.md`。
- 缺单价 ⇒ 估算标 `unknown` + warning（不是 0，也不是瞎猜）。
- 单条预算上限未设（`per_video_cap = 0`）⇒ **只要计划里有付费调用就是 blocker**。
- 实际花费登记进 `outputs/ledger/spend.jsonl`（append-only，gitignored）；口径变了**不许改旧行**。

## 三、发布闸门

**只产出「待审清单 + dry-run 计划」。** 状态只有 `blocked` / `ready_for_review`，**没有「已发布」态**。

- 预览请求体**总是显式**写 `privacyStatus`（不依赖服务端默认值）、`hasPaidProductPlacement`、`containsSyntheticMedia`。
- `ready_for_review` ≠ 可以发布：它只表示 blocker 清零，**仍需人工逐条过清单**。
- 默认隐私取最保守的 `private`：先私享自查，人工确认后再改。
- 工具**不替人判断内容好不好**；闸门只拦「信息缺失 / 声明缺失 / 超限」。

## 四、原创与合规

**原创声明 / 素材授权 / 肖像同意 / AI 披露 / 儿童内容 / 付费推广，缺一即 blocker。**

- AI 披露：四个触发信号**任一未评估** ⇒ 保守披露（`default_when_unknown = disclose`），且必须人工确认后才放行。
- 素材：每件素材要带 `license` / `source`；涉及真实人物要带 `consent_evidence`，缺则 blocker。
- 「AI 人格 + 敏感话题」组合 ⇒ blocker（不是 warning）。
- 重复内容：与已登记视频的骨架相似度超阈值 ⇒ warning（模板化批量生产会被判 spam）。
- 平台政策以 `platform_rules.md` 为准；**未核实项不得当作已核实使用**。

## 五、数字纪律

**平台数字只许带来源 URL + 核实日期 + 核实方式；否则写「未核实，需用户确认」。**

- ⛔ 不许凭记忆写任何门槛 / 配额 / 限额 / 分成比例 / 收益 / 单价数字。
- ⛔ 不替用户编造赛道 / 频道名 / 受众 / 收益 / 币种 —— 未定就写「未确定，待用户确认」。
- ⛔ 收益预测（RPM / CPM / 预计收入）**一律不写**：没有用户授权的实测口径就不产出。
- 官方页与第三方转述冲突时**两条都记**，标「分歧」，不擅自取一条。

## 六、零数据

**版本库只放「源」。** 判定问句：「这文件丢了，明天能重跑出来吗？」——不能就 gitignore。

- `outputs/` `data/` `media/` `logs/` `tmp/` `cache/` 一律 gitignore；`*.mp4` `*.mp3` `*.srt` 等媒体成品不入库。
- 花费台账 / 已发布登记 / 产物包都在 `outputs/` 下 ⇒ 天然不入库。
- memory 只留结论与口径，**不贴产物全文、不贴媒体**。
- 🔴 **图片 / 视频 / 音频等二进制一律不入库**（2026-12-17 用户定规）：放 `cache/`（gitignored；本工程用 `<workspace>/cache/tubeforge/`），
  **git 只管 md / py / json / toml / sh 等文本源**。
- 图片内容**提炼成 md**（尺寸 / 用途 / 校验数值 / 现存路径）或**保留生成命令 / prompt**（本工程图片为代码渲染 ⇒ 记完整重渲命令，
  见 `channel/ASSETS.md`），**不保存图片本身**；视频同理（只留脚本 + 产物路径 + 校验数值）。

## 七、密钥

**密钥只进 `.env`（gitignored）。永不进 argv / 日志 / 仓库 / memory / 文档。**

- `.env.example` 只放占位符；真值写在 `.env` 或 shell 环境。
- 上传必须频道所有者 OAuth，**API key 不能上传**；OAuth 凭据不进版本库。

## 八、事实进 memory、方法进 skill（含回写触发器）

**「做过什么 / 当前是什么」进 `manu/memory/`；「怎么做」进 `manu/skills/`。** 两者严格分工：

- ⛔ 不在 skill 里写实验历史；⛔ 不在 memory 里写操作步骤 / 命令（本目录 `.md` 不得出现代码围栏）。
- 🔴 **当轮回写触发器**：结论 / 口径 / 缺陷定性 / 交付件 / 旧数字作废 / 交接 / 工程结构**任一变化** ⇒ 当轮回写四层
  （主档 → 速览卡 → 精简档 → 铁律），四层版本日期必须一致；**没变就别重写**（噪声稀释真值）。
- 闸门：`manu/tools/check_memory.py`（纯标准库；必需文件 / 导航表引用 / 四层日期 / 无代码围栏 / skill frontmatter）。

## 九、可复现

**每条结论带：脚本相对路径 + 可复制完整命令 + 执行机 + 产物路径。**

- GUI 成功 ≠ CLI 可复现；命令里每个路径都要能被对方直接执行、实测存在。
- **不确定就说不确定**，不用「应该 / 大概」掩盖未验证事实。
- 🔴 **交付物里的每个数字都要有一处脚本算出来、并且被断言钉住**（2026-12-21 定规）：
  数字的**唯一真值**在核验脚本里（如 EP02 的 `ep02_coin_paradox/math_verify.py`），
  渲染端只负责「画」不负责「算」；两边数字不一致 ⇒ 判定为缺陷，不是「差不多就行」。

## 十、资源闸门

**任何可能大量占用 CPU / 内存的任务，动手前必须先量资源；不量不许跑。**

- 量三件：`free -m`（看 available）、`uptime`（load）、`nproc`。
- 阈值（经验值）：available ≥ 4 GB 才允许单个重活；< 2 GB / load ≥ 核数 ⇒ 先降级或先问用户。
- 本工程默认**零重活**：不训练、不推理、不渲染、不 ffmpeg 出片、不下载数据集 / 模型。
- 需要重活时：**先问用户授权**，再考虑上服务器；禁止裸 `nohup cmd &`（用 `setsid nohup … < /dev/null &`，日志不落 `/tmp`）。
- python 进程一律钉线程数（`OMP_NUM_THREADS` / `MKL_NUM_THREADS` / `OPENBLAS_NUM_THREADS` ≤ 4）。

## 十一、非破坏

**只做用户交代的事；只改本工程。**

- `ultralytics/` `qlib/` `duanju/`、workspace 根、其它 skill、`~/.codex/config.toml`、`~/.codex/AGENTS.md` **一律只读**。
- 唯一允许的写：本工程目录 ＋ 本工程 skill 的部署副本（由 `manu/skills/install_project_skills.sh` 完成）。
- 不 commit / 不 push / 不建远端 / 不改 git 全局配置。
- 收工复核：只读工程 `git status --porcelain` 与只读工程的状态行数前后一致（证明没碰它们）。

## 十二、外部 skill 只引用

**`ai-video-gen` / `ai-image-edit` / `mmx-cli` / `mmx-h3-video` 只引用，不复制、不修改、不重部署。**

- 本工程 skill 只写「什么时候该用哪个」，并记录被引用文件的 md5（见 `project_structure.md`）。
- 若发现外部 skill 与本工程事实冲突 ⇒ **记录分歧 + 上报**，不擅自改外部 skill。

## 十三、画面闸门（长视频不许死静）

**每一幕都必须持续有可见变化；不许出现「死静尾段」（画面定格，观众以为卡住）。**

- 落地（EP02）：目标文档要求「每 2~4 秒画面必须变化一次」⇒ 渲染端每幕接入**由唯一时钟 t 驱动的确定性微动效**
  （呼吸 / 脉动 / 扫光 / 流动虚线）；⛔ 不许为做动效引入 `requestAnimationFrame` / `Date.now()`（会破坏确定性）。
- 落地（EP02）：自检脚本 `ep02_coin_paradox/scripts/check_motion.py` 按固定间隔抽帧，用 ffmpeg `psnr` 判相邻帧是否
  **完全相同**（PSNR = inf ⇒ 死静）；出现死静即非零退出。支持直接检查已渲染成片（`--mp4`）。
- 交付前必须跑成片级自检（`--mp4`），而不是只跑实时页面级。

## 十四、语速一致（旁白）

**全片旁白语速必须一致；不许逐幕自适应语速。**

- 口径：「语速一致」= **每分钟词数（wpm）全片一致**，不是 TTS 的 rate 参数一致。
  （rate 一致时，文本疏密不同 ⇒ 观众听到的快慢仍然不一致。）
- 落地（EP02）：旧版逐幕自适应 rate（+0% ~ +32%），实测各幕 **128.8 ~ 183.0 wpm**（极差 54.2）⇒
  「有的幕很拖、有的幕很赶」；新版统一到 **150 wpm**，实测 **149.4 ~ 150.3 wpm（极差 1.0）**。
- 落地（EP02）：**时间轴按旁白长度重排**（每幕窗口 = 该幕旁白实测时长 + 统一间隔）⇒
  台词多的幕自动长一点、台词少的幕自动紧一点；没有长段空白，也没有挤压。
- 🔴 **画面 / 音效 / 旁白必须共用同一份时间轴**（EP02：`audio/timeline.json`），
  改时长只改时间轴，不许手改其中一方的时间码。

## 十五、去模板感（不许场景标签）

**画面上不许出现「SCENE 04 · …」这类页眉式场景标签。**

- 依据（用户 2026-12-21 原话）：这种标签「一看就是 AI 生成的，好像 PPT，一点不自然」。
- 落地（EP02）：`web/engine.js` 11 幕的左上角场景眉标全部删除；
  保留内容型标签（如右上角 `FAIR COIN · 50 / 50`）与页脚品牌水印。
- 判据：交付前抽关键帧**肉眼复核**左上角无场景标签。

## 十六、投资包装口径（发前 1 秒检查）

**标题 / 封面 / 简介前两行，必须让普通投资者 1 秒内看出「这讲的是我的钱 / 收益 / 亏损风险」。**

- 依据（用户 2026-12-22 频道定位分析）：EP02 的数学内核（方差拖累 / 凯利仓位 / 亏损不对称 / 1x vs 3x ETF 压力测试）**不改**；
  要改的是「外包装」——它从**谜题包装**滑向了**概率谜题**，标签要拉回「钱 / 收益 / 风险 / 投资」垂类。
- 落地（EP02，2026-12-22）：标题改 `Why a +5% Edge Still Bankrupts Most Investors`（关键词落在 **Investors / +5% Edge**，
  不再突出 Coin Flip）；封面保留 `$10,000 → $52` 数字对比，底部加**投资语境腰线**
  （VOLATILITY DRAG · COMPOUND RETURNS · POSITION SIZING ＋「A WINNING STRATEGY STILL WIPES OUT YOUR CAPITAL」）；
  简介前两行不再从抛硬币讲起，先讲波动率损耗 / 组合 / 仓位 / 杠杆 ETF。
- **每期发前 10 秒检查**：① 标题里有没有「投资者 / 收益 / 回撤 / 波动」这类投资词；② 封面有没有金额或账户语境；
  ③ 简介第一行是不是先讲钱而不是先讲谜题。
- 🔴 改外包装**只改元数据 + 封面**，**不删不重传视频**（已上线的一期改包装走「只更新元数据」通道，且**不得改可见性**）。
- 展示 / 点击数据未取（**无 analytics 授权**）⇒ 不许拿「感觉没流量」当结论；按用户定的节奏隔 48~72 h 再看，
  必要时**在原视频上**继续微调外包装（备选标题预留在 publish_kit 的 A/B 列表里）。
