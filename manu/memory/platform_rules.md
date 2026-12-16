# manu/memory/platform_rules.md — 外部平台规则与合规（事实）

> **版本**：2026-12-16 · 🔴 **本文件是事实层**：只写**带来源 URL + 核实日期 + 核实方式**的外部事实，
> 其余一律进 §8「未核实清单」。**不许凭记忆写数字**；用前必须复核（平台规则会变）。

---

## 1. 核实方式与纪律

| 项 | 口径 |
|:--|:--|
| 核实日期 | **2026-12-16** |
| 核实方式 | `web_search` 检索摘录（官方页与第三方页的搜索摘要）。本会话 `web_fetch` 直连抓取失败 ⇒ **未逐字比对页面全文** |
| 置信标记 | **官方页** / **第三方转述** / **未核实**（每条都标） |
| 分歧处理 | 官方与第三方冲突 ⇒ **两条都记**并标「分歧」，不擅自取一条 |
| 本轮复核 | 本轮（＝同一任务内）亲自检索的标「本轮核实」；同一任务前序会话检索的标「前序会话核实，本轮未复核」 |

🔴 本文件**不是永久真值**：写代码 / 填配置 / 做发布决策前，先按来源 URL 复核一遍。

---

## 2. YPP 门槛（YouTube 合作伙伴计划）

### 2.1 现行门槛（至 2027-01-31）

| 档 | 门槛 | 来源 / 置信 |
|:--|:--|:--|
| 广告 ＋ Premium 分成 | **1,000 订阅** ＋（**4,000 qualified watch hours / 365 天** 或 **1,000 万 qualified Shorts views / 90 天**） | 官方博客称新门槛为现行「翻倍」；具体现行数值由第三方（MBW、Tubefilter 经 storika 转述）给出；前序会话读官方帮助页同口径 ⇒ **官方 ＋ 第三方一致，本轮未逐字复核官方帮助页** |
| 粉丝赞助 / 购物 / Creator Partnerships（低档） | **500 订阅** ＋（**3,000 qualified watch hours / 1 年** 或 **300 万 qualified Shorts views / 90 天**） | **官方页** `support.google.com/youtube/answer/12843009`（**本轮核实**） |

⚠️ **分歧**：第三方（Music Business Worldwide）另写低档还需「90 天内 3 条公开上传」；本轮读到的官方页**未列该条** ⇒ 记分歧，
以 Studio 实际显示为准，需用户实测确认。

### 2.2 2027-02-01 起的变更

| 变更 | 内容 | 来源 / 置信 |
|:--|:--|:--|
| 新申请者门槛 | **1,000 订阅** ＋（**8,000 qualified watch hours / 365 天** 或 **2,000 万 qualified Shorts views / 90 天**）；**已在 YPP 的频道不受影响** | **官方博客** `blog.youtube/news-and-events/youtube-partner-program-updates-2027-new-opportunities-earn` ＋ 官方页 `answer/12843009` ＋ 官方社区帖 `thread/451804019`（**本轮核实**） |
| 粉丝赞助 / 购物门槛 | **不变**（仍是 500 订阅 ＋ 3,000 小时 / 300 万 Shorts views） | 同上（**本轮核实**） |
| Shorts 池维持门槛 | 每月从 Shorts Creator Pool 分成须**维持 90 天 1,000 万 qualified Shorts views**；低于门槛**不退出 YPP**、不影响长视频分成，重新达标自动恢复 | 官方博客 ＋ `answer/12843009`（**本轮核实**） |
| 术语 | 入口门槛改称 **qualified views / watch hours**（旧称 valid public Shorts views / watch hours） | 官方社区帖 `thread/451804019`（**本轮核实**） |
| 频道活跃判定 | 满足任一即算活跃：**1,000 qualified watch hours / 365 天** 或 **100 万 qualified Shorts views / 90 天** 或 **每 90 天 2 条长视频或 5 条 Shorts**；掉线有 **90 天恢复窗口**（只需满足前两项之一） | `answer/12843009`（**本轮核实**） |
| 条款接受 | **2027-01-31 前**须在 Studio 接受更新条款（Watch Page Monetization Module / Shorts Monetization Module / 适用时 Commerce Product Module）；未接受 ⇒ 2027-02-01 起停止相关变现。2023 年前启用粉丝赞助的创作者须接受 Commerce Product Module | `answer/12843009` ＋ `thread/451804019`（**本轮核实**） |
| 新增变现机会 | Shorts 激励计划（Shopping 奖金 / 品牌合作制作额度 / 趋势激活加成，**细则待公布**）；**定向 Shorts 广告**：广告主定向 ≤5 个频道的分组时，合资格创作者直接拿 **45%**（叠加在通用 Shorts 池之上） | `answer/12843009`（**本轮核实**） |

### 2.3 审核 / 申诉（前序会话核实，本轮未复核）

- 审核约 **1 个月**；首次被拒 **21 天**内申诉或 **30 天**后重申，非首次 **90 天**；**6 个月**无上传 / 无 Posts 可能被关变现。
- 来源：前序会话检索的官方页（`answer/72851` / `answer/12843009`）与第三方转述；**本轮未二次复核**，用前请自行核对。

---

## 3. 分成口径

| 项 | 口径 | 来源 / 置信 |
|:--|:--|:--|
| Premium 池 | Premium 净订阅收入的 **30%**、Premium Lite 的 **60%** 进各自创作者池（该分配已考虑运营 / 推广 / 音乐伙伴成本），按会员观看时长与观看数分配，分配后创作者 **55%（长视频）/ 45%（Shorts）** | **官方博客**（**本轮核实**） |
| 广告分成 | 长视频 **55%** / Shorts **45%** | **前序会话核实，本轮未复核**（来源：官方 earnings overview，经 `answer/12843009` 链路） |
| 粉丝赞助 | **70%** | **前序会话核实，本轮未复核** |

🔴 **本工程不产出任何收益预测**（RPM / CPM / 预计收入 / 回本周期）。没有用户授权的实测口径就不写。

---

## 4. 观看数口径（影响复盘取数）

| 生效 | 变更 | 来源 / 置信 |
|:--|:--|:--|
| 2025-03-31（2025-03-26 公告） | Shorts 观看从**开始播放 / 重播**起算 | **官方** Data API revision history（**本轮核实摘录**） |
| 2026-08-27 | 公开观看从**第一帧**起算；变现与核心分析仍以 **engaged view** 为准；术语改 qualified | 官方 revision history 摘录确认该条目存在（**本轮核实**）；**日期来自第三方转述** |
| 2026-11-16 | **co-views（一起看）计入所有形式的公开观看数**；收益与 YPP 资格不受影响；**engaged views 不含 co-views** | **官方** revision history（**本轮核实摘录**） |

⇒ 复盘取数必须写明**取数日 + 口径**（公开观看 / engaged / qualified），否则跨期数字不可比。

---

## 5. 变现政策：不实内容 / 二次利用

| 项 | 事实 | 来源 / 置信 |
|:--|:--|:--|
| 更名 | **2025-07-15**「重复性内容 repetitious content」更名为「**不实内容 inauthentic content**」，范围 ＝ 批量生产、重复、模板化的内容 | **官方页** `support.google.com/youtube/answer/1311392`（**本轮核实摘录**） |
| 二次利用（reused content） | 政策**不变** | 官方页（**本轮核实摘录**） |
| 可变现的示例 | 对已有内容做**实质性原创评论**；对第三方内容做**实质修改**（如批评性评论、模仿 / 戏仿）；游戏内容、反应视频、混剪 / 剪辑、编译——**前提是满足显著原创评论或实质修改** | 官方页（**本轮核实摘录**） |
| 审核看什么 | 频道主题、观看最多的视频、最新视频、占观看时长比例最大的视频、视频元数据（标题 / 缩略图 / 描述）、About 简介 | 官方页（**本轮核实摘录**） |
| 「不实内容」的三类细分 | 通用 / 重复型；敏感话题上的 AI 人格；令人不适（distressing）的内容 | **前序会话检索记录 ＋ 第三方转述**；本轮未在官方页逐字复核 ⇒ 用前请自行核对 |
| 广告适宜性审核 | 2025-03-10 起审核最长可达 **24 小时**，且可能包含私享视频，可能加入人工审核 | **第三方转述**，本轮未在官方页逐字复核 |

⇒ 对本工程的含义：模板化批量生产会被判 spam；`compliance` 的 `template_similarity` warning 就是冲这条来的。

---

## 6. AI 披露（altered or synthetic content）

**前序会话核实，本轮未复核** · 来源：官方中文页 `support.google.com/youtube/answer/14328491`、官方页 `answer/15447836`、官方博客。

| 项 | 事实 |
|:--|:--|
| 须披露（四类） | ① 真人看似说 / 做了并未发生的事；② 篡改真实事件或地点的实拍；③ 生成看似真实的场景；④ AI 音乐是主要焦点 |
| 不需披露 | 明显不真实 / 动画；美颜、调色、背景模糊；脚本 / 大纲 / 标题 / 缩略图 / 信息图 / 字幕等**辅助**用途；克隆**自己**的声音；游戏画面 |
| 位置 | Studio → Attributes → AI use；对应 Data API 的 `status.containsSyntheticMedia` |
| 影响 | 披露**不限制受众、不影响变现** |
| 持续不披露的后果 | 手动加标签 / 移除内容 / 暂停 YPP（该条由官方英文页被第三方与 UQAM 存档引用；本轮未逐字复核） |
| 自动标签 | YouTube 可能自动加标签（C2PA 元数据、自有工具、内部检测）；创作者可要求移除 resembling 自己的 AI 内容 |

🔴 **本工程默认动作**：四个披露信号**任一未评估** ⇒ 保守披露（`default_when_unknown = disclose`），且必须人工确认后才放行。

---

## 7. YouTube Data API（字段 / 配额）

来源：**官方** `developers.google.com/youtube/v3/revision_history`（**本轮核实摘录**）＋ 第三方对官方配额计算器的转述（**本轮**）。

| 日期 | 变更 |
|:--|:--|
| 2024-10-30 | `videos.insert` / `videos.update` 支持 `status.containsSyntheticMedia` |
| 2025-03-26（2025-03-31 生效） | Shorts 观看从开始播放 / 重播起算 |
| 2025-12-04 | 上传成本从约 **1600 units** 降到约 **100 units** |
| 2026-06-01 | `videos.insert` 与 `search.list` 各自**独立配额桶**（桶大小 100 次/天、1 unit/次为**第三方转述**，官方摘录未给具体数） |
| 2026-06-03 | `videos.batchGetStats` 独立桶，1 unit/次，默认 **10,000/天** |
| 2026-07-07 | 新增 `brandPartner` part（`videos.insert` / `update` / `list`） |
| 2026-08-27 | 公开观看从第一帧起算；变现与核心分析仍看 engaged（日期来自第三方） |
| 2026-09-14 | 缩略图大小上限 **2 MB → 50 MB** |
| 2026-10-15 | `videos.list` 的 madeForKids 相关字段**只在显式指定时**才更新 |
| 2026-11-02 | **未指定 `privacyStatus` 时默认 `public`**（不再强制私享） |
| 2026-11-03 | `thumbnails.set` 支持 Shorts（新增 `shortsAspectRatio`） |
| 2026-11-16 | `paidProductPlacementDetails.hasPaidProductPlacement` **不再默认 false**，须显式指定 |
| 2026-11-16 | co-views 计入公开观看数；收益与 YPP 资格不受影响；engaged views 不含 co-views |

⚠️ **分歧（privacyStatus）**：第三方称帮助中心「更改视频隐私设置」页仍写「未验证项目默认私享」；官方 revision history 写默认 public。
⇒ 以官方 revision history 为准，但**本工程上传前一律显式写 `privacyStatus`**（默认 `private`）。

**配额成本（第三方转述官方配额计算器，2026-10 核对；本轮未在官方页逐字复核）**

| 操作 | 成本 |
|:--|:--|
| 读（list / get） | 1 unit |
| 写（`videos.update` / `thumbnails.set` / `playlistItems.insert` / `comments.insert`） | 50 units |
| `captions.insert` / `update` / `list` / `download` | 400 / 450 / 50 / 200 units |
| `liveChatMessages.insert` / `liveChatBans.insert` | 20 / 200 units |
| 无效请求 | 至少 1 unit；分页**每页**计费 |

- 配额按 **Cloud 项目**计，**太平洋时间午夜**重置；超额需合规审计 ＋ Quota Extension Form。
- ⚠️ **分歧**：第三方（PostZen）称官方配额计算器摘要仍写 `videos.insert` 成本最高 1,600 points，与 2025-12-04 的「约 100 units」不一致 ⇒ 实际以自己项目的配额页为准。
- **上传授权**：`videos.insert` 必须**频道所有者 OAuth**（`youtube.upload` scope），**API key 不能上传**（第三方转述官方 overview，本轮未在官方页逐字复核）。

---

## 8. 未核实清单（需用户确认 / 需现场实测）

🔴 以下条目**本工程未核实**，`configs/pipeline.toml` 按保守值取用，**超限即 blocker，不静默截断**。

1. 标题 **≤100 字符**、描述 **≤5000 字节**、标签合计 **≤500 字符**。
2. 章节规则：首条须 **0:00**、**≥3 条**、每条 **≥10 秒**。
3. Shorts 时长上限（第三方称 ≤3 分钟）。
4. hashtags 规则（第三方称 >60 个被忽略、标题旁最多 3 个）。
5. `paidProductPlacementDetails` 的 **part 名与挂载位置**（revision history 只给了字段名）。
6. OAuth 测试模式 refresh token 有效期（第三方称 7 天）。
7. 频道**每日上传上限**。
8. 任何 **RPM / CPM / 收益预测**数字 —— 本工程**一律不写**。
9. `videoCategories` 的合法 ID 列表（须用 `videoCategories.list` 核实；示例值 28 未核实）。
10. 缩略图尺寸 / 宽高比要求。
11. 上传文件大小上限（第三方称 256 GB）。
