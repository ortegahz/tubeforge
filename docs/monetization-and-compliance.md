# docs/monetization-and-compliance.md —— 变现与合规

> **定位**：给创作者看的**清单式**说明。**事实与来源**在 `manu/memory/platform_rules.md`（每条带来源 URL ＋ 核实日期 ＋ 核实方式）。
> 🔴 **未核实项一律标「未核实，需用户确认」**；本文件**不产出任何收益预测**。
> 平台规则会变：**用前必须复核来源**。

---

## 1. 变现路径（**全部未确定，待用户确认**）

| 路径 | 状态 | 门槛 / 口径在哪查 |
|:--|:--|:--|
| 广告分成（YPP） | 未确定 | `platform_rules.md` §2（现行门槛与 2027-02-01 变更） |
| 粉丝赞助 / 会员 / 购物 | 未确定 | `platform_rules.md` §2.1（低档门槛） |
| 品牌合作 / 付费推广 | 未确定 | 需在元数据里显式声明（见 §3） |
| 收益预测（RPM / CPM / 预计收入） | 🔴 **本工程不写** | 没有用户授权的实测口径就不产出 |

渠道定位、频道名、受众、语言、预算币种与上限：**全部待用户确认**（`manu/memory/channel_and_monetization.md`）。

---

## 2. 发布前必过的人工清单

工具能拦的（blocker）见 `docs/pipeline.md` §3；下面是**工具拦不住、必须人判**的部分：

### 2.1 原创性与重复内容

- [ ] 这条视频有**实质原创角度**，不是只换了标题 / 封面 / 时长 / 节奏的模板化内容；
- [ ] 若二次利用第三方内容：加了**显著原创评论**或做了**实质修改**；
- [ ] 与本频道历史视频不是同一骨架批量生产（工具的 `template_similarity` 只给 warning）；
- [ ] 脚本里的事实、数字、引用**都已核实**，没有为了好看编数字。

### 2.2 版权与授权

- [ ] 画面 / 音乐 / 字体 / 音效：**授权与来源齐全**（素材清单里逐件写 `license` / `source`）；
- [ ] 真实人物出镜或声音：**肖像 / 声音同意证据**齐全（`consent_evidence`）；
- [ ] 画面里没有品牌标识、可识别的真实地点门牌等可能引发争议的元素；
- [ ] 封面没有真实人物肖像、未核实数字、夸大承诺式文案。

### 2.3 AI 披露（altered or synthetic content）

- [ ] 四个触发项逐条判过：`realistic_person` / `altered_real_event` / `realistic_scene` / `ai_music_focus`；
- [ ] **任一未评估 ⇒ 保守披露**（工具默认如此）并人工确认；
- [ ] Studio → Attributes → AI use 与请求体里的 `containsSyntheticMedia` **一致**；
- [ ] 记住：披露**不限制受众、不影响变现**；持续不披露才可能吃处罚（口径见 `platform_rules.md` §6）。

### 2.4 其它声明

- [ ] `selfDeclaredMadeForKids` 判对（判错影响合规与功能）；
- [ ] `hasPaidProductPlacement` 判对（该字段**不再默认 false**，必须显式写）；
- [ ] `privacyStatus` 显式写（默认取 `private`，先私享自查，人工确认后再改）。

---

## 3. 工具侧的硬约束（对应代码）

| 约束 | 代码位置 |
|:--|:--|
| 状态只有 `blocked` / `ready_for_review`，真实上传恒抛异常 | `tubeforge/publish.py` |
| 预览请求体恒显式 `privacyStatus` / `hasPaidProductPlacement` / `containsSyntheticMedia` | `tubeforge/publish.py` |
| 四个披露信号任一未评估 ⇒ 保守披露 ＋ blocker | `tubeforge/metadata.py` · `tubeforge/compliance.py` |
| 素材缺授权 / 肖像缺同意 ⇒ blocker | `tubeforge/compliance.py` |
| 敏感话题 ＋ AI 人格 ⇒ blocker | `tubeforge/compliance.py` |
| 元数据超限 ⇒ blocker，**不静默截断** | `tubeforge/compliance.py` |
| 缺单价 ⇒ `unknown`；缺上限 ⇒ 有付费计划即 blocker | `tubeforge/budget.py` |
| 付费调用未授权 / 无后端 ⇒ 抛异常 | `tubeforge/providers.py` |

---

## 4. 成本护栏

- 单条视频预算上限：**未设**（`per_video_cap = 0`）⇒ 只要计划里有付费调用就是 blocker；
- 单价：**一律留空**，填之前核实官方定价页并把来源写进 `platform_rules.md`；
- 累计花费：`outputs/ledger/spend.jsonl`（append-only，**gitignored**），每笔 note 写单价来源 URL ＋ 核实日期；
- 付费生成 / 下载 / 上传：**默认关闭**，须用户**当轮明确授权**。

---

## 5. 未核实清单（**需用户确认 / 现场实测**）

🔴 以下条目**本工程未核实**（详见 `platform_rules.md` §8），配置里按保守值取用，**超限即 blocker**：

1. 标题 ≤100 字符、描述 ≤5000 字节、标签合计 ≤500 字符；
2. 章节规则：首条 0:00、≥3 条、每条 ≥10 秒；
3. Shorts 时长上限；
4. hashtags 规则；
5. `paidProductPlacementDetails` 的 part 名与挂载位置；
6. OAuth 测试模式 refresh token 有效期；
7. 频道每日上传上限；
8. 任何 RPM / CPM / 收益预测数字 —— **一律不写**；
9. `videoCategories` 合法 ID（须用 `videoCategories.list` 核实）；
10. 缩略图尺寸 / 宽高比要求；
11. 上传文件大小上限。

另：YPP 门槛在 **2027-02-01** 有变更（已在 `platform_rules.md` §2.2 记录，**用前复核**）；
观看数口径也变过（公开观看 / engaged / qualified / co-views），**复盘读数必须写取数日 ＋ 口径**。
