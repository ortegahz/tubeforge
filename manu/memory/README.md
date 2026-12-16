# manu/memory/ · 记忆库（入口说明）

> **一句话**：`manu/memory/memory.md` 是**入口 + 活章**；**专题档**按主题分文件；**方法**去 `manu/skills/`，不写进 memory。
> 本文件回答四件事：**这库有什么 / 新条目写哪 / 怎么找 / 怎么验**。

---

## 1. 体系总览（四层 + 专题档 + records）

| 路径 | 是什么 | 写什么 |
|:--|:--|:--|
| `manu/memory/.slim_memory.md` | **精简档**（贴给别的模型 / 换模型接手的最小包） | 当前状态 / 口径 / 真值速查 / 铁律速览 / 导航 |
| `manu/memory/memory_compact.md` | **5 分钟速览卡** | 新会话第一眼读的摘要与关键事实 |
| `manu/memory/memory.md` | **主索引 + 活章** | §0 铁律速览 / §1 状态快照 / §2 关键真值 / §3 导航表 / §4 未决 / §5 活章 |
| `manu/memory/rules.md` | **铁律正文** | 十二条不可协商约束，动手前必读 |
| `manu/memory/project_structure.md` | 专题档 | 工程结构、目录约定、能力边界、外部依赖 md5 |
| `manu/memory/channel_and_monetization.md` | 专题档 | 频道定位与变现（**当前全部「未确定，待用户确认」**） |
| `manu/memory/decisions.md` | 专题档 | 决策日志（日期 / 决策 / 理由 / 备选 / 影响） |
| `manu/memory/platform_rules.md` | 专题档 | 外部平台规则与合规（来源 URL + 核实日期 + 核实方式；未核实项显式标注） |
| `manu/memory/records/` | 逐次事实记录 | 每条视频 / 每轮运行里**外部拿不回来**的事实 |

### 阅读顺序（新会话）

1. `memory_compact.md` —— 5 分钟
2. `rules.md` —— 铁律正文
3. `memory.md` —— 当前状态 + 导航表
4. 需要某主题 → 按 `memory.md` §3 导航表跳专题档
5. 需要「怎么做」→ `manu/skills/REGISTRY.md`

---

## 2. 新条目写哪里

| 你要写的东西 | 写到哪 |
|:--|:--|
| 今天做了什么 / 结论变了 | `memory.md` §5 活章（**追加**，不改历史条目） |
| 单一主题深挖 | `manu/memory/<主题>.md` 专题档 ＋ 在 `memory.md` §3 导航表登记 |
| 铁律 | `rules.md` 追加；同步 `memory.md` §0 速览补一行 |
| 平台规则 / 外部事实 | `platform_rules.md`，**必须带来源 URL + 核实日期 + 核实方式** |
| 决策 | `decisions.md` |
| SOP / 方法 / 命令 | `manu/skills/<name>/SKILL.md`（**不写进 memory**） |
| 逐次运行事实 | `manu/memory/records/<YYYYMMDD>.md` |

---

## 3. 回写触发器（与 `rules.md` 铁律八同源）

结论变 / 口径变 / 缺陷定性 / 交付件变 / 旧数字作废 / 要交接 / 工程结构变 ⇒ **当轮必须回写四层**
（主档 → 速览卡 → 精简档 → 铁律）；**没变就别重写**（memory 是事实源，噪声稀释真值）。

---

## 4. 硬禁止

- memory 里**不写操作步骤 / 命令**（那是 skill 的事）；本目录任何 `.md` **不得出现代码围栏**
  （`manu/tools/check_memory.py` 会拦）。
- **不凭记忆写外部数字**：平台门槛 / 配额 / 限额 / 收益 / 单价，要么带来源 URL + 核实日期，要么写「未核实，需用户确认」。
- **不替用户编造**赛道 / 频道名 / 受众 / 收益 / 单价 / 币种。
- **不写密钥**（任何 key / token / 授权码都不进 memory）。
- 事实与产物分离：运行产物在 `outputs/`（已 gitignore），memory 只留结论与口径。

---

## 5. 怎么验

`manu/tools/check_memory.py`（纯标准库）：必需文件存在 / 专题档被 `memory.md` 导航表引用 /
四层版本日期一致 / 本目录无代码围栏 / skill frontmatter 的 `name` 与目录名一致且有 `description`。
