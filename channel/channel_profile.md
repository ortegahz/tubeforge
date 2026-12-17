# Channel profile — tubeforge（EP01 起）

> 状态：**候选方案，未定案**。频道名 / handle / 赛道细节由用户拍板；本文件只提供可直接复制的文案与模板。
> 平台数字与规则（handle 规则、分类 ID、quota）**离线未核实**，以 YouTube Studio / 官方文档为准。

---

## 1. 频道名候选（5 个）+ @handle 候选

| # | 频道名 | @handle 候选（备选） | 一句话理由 |
|:--|:--|:--|:--|
| 1 | **Math of Money** | @MathOfMoney（@MathOfMoneyLab / @MathOfMoneySim） | 直白点题「钱的数学」，不承诺收益；与旗舰播放列表同名 |
| 2 | **Quant Canvas** | @QuantCanvas（@QuantCanvasLab） | 量化 + 视觉呈现，贴合「代码渲染的数据可视化」 |
| 3 | **Curve & Cash** | @CurveAndCash（@CurveAndCashTV） | 曲线（收益路径）+ 现金（提款），短、押韵、易记 |
| 4 | **Paradox Ledger** | @ParadoxLedger（@TheParadoxLedger） | 反直觉 + 账本，对应「同一平均收益、相反结局」 |
| 5 | **Drawdown Lab** | @DrawdownLab（@DrawdownLabTV） | 回撤实验室，中性、无暴富暗示 |

- 候选全部只用字母数字，避开符号规则差异；**handle 是否可用必须在 Studio 现场查**（离线未核实）。
- 五个名字都不含夸大 / 暴富词汇（见 §8 自检表）。

---

## 2. 频道简介（About / Description，≤ 1000 字符，可直接复制）

```text
Visual simulations of the math behind money. Each episode rebuilds one counter-intuitive financial mechanism from first principles — sequence of returns, volatility drag, withdrawal rates, inflation — and renders it as a step-by-step animated model you can check line by line. No predictions, no stock picks, no hype: just arithmetic, historical data with cited sources, and the code that draws the curves. Episodes are in English. Educational content only — not financial advice. Past performance does not predict future results. Narration is AI-generated (synthetic voice); all visuals are rendered by code.
```

（机器可读版本见 `channel/channel_branding.json`；改动时两边同步。）

---

## 3. 频道关键词 / 默认国家与语言

- **关键词**（与 `channel_branding.json` 一致）：
  `data simulation, visual quant, personal finance math, sequence of returns risk, compound interest, retirement planning math, quantitative finance explained, animated math, financial literacy, counter-intuitive finance`
- **默认语言**：`en`（视频语言、频道语言、字幕语言都按 en）。
- **默认国家**：建议 `US`（英文受众 + S&P 500 / CPI-U 数据），**待用户确认**；改国家会影响受众与合规判断，Agent 不替用户决定。

---

## 4. 默认上传模板（EP02+ 复用）

| 字段 | 默认值 / 模板 |
|:--|:--|
| title | 「反直觉结论 + 机制名」，≤ 100 字符；A/B 备选写进 manifest，**不进上传字段** |
| description | ① 前两行高信息密度钩子 → ② `Chapters:`（首章 00:00、≥ 3 章、间隔 ≥ 10 s、末章 < 时长）→ ③ 数据来源（含「画面只画了什么」的如实标注）→ ④ BGM 归属 → ⑤ 免责 + AI 披露；UTF-8 ≤ 5000 字节 |
| tags | 去重、去 `#`、无逗号；含引号 / 逗号估算 ≤ 500 字符 |
| categoryId | `28`（Science & Technology，理由：代码渲染的数据可视化 / 量化模拟）；备选 `27`（Education）。**上传前用 videoCategories.list 核实**（离线未核实） |
| privacyStatus | `private`（只接受 private / unlisted，禁止默认 public） |
| 语言 / 儿童 | `defaultLanguage=en`、`defaultAudioLanguage=en`、`selfDeclaredMadeForKids=false` |
| 封面 | 1920×1080、16:9、< 2 MB；超限由脚本压成 `thumbnail_upload.jpg` |
| 字幕 | 默认**不**上传（`--upload-captions` 才传）；画面若已烧录字幕则一律不传 |
| 播放列表 | 按 §5 系列归属；不存在则创建 |
| 复用命令 | `python3 src/publish_youtube.py --episode <EP> --build-manifest --dry-run` |

---

## 5. 三个系列播放列表 + 前 5 期选题槽位

| 系列 | 播放列表标题 | 定位 |
|:--|:--|:--|
| A（旗舰） | **Math of Money: Visual Simulations** | 每期一个反直觉机制的可视化模拟（EP01 归属这里） |
| B | **Retirement Math, Decoded** | 退休提款 / 序列风险的纵深拆解 |
| C | **Market History, Replayed** | 带来源的历史回测复盘 |

| 槽位 | 选题（规划，未定案） | 系列 | 备注 |
|:--|:--|:--|:--|
| EP01 | Sequence of Returns Risk（同样的 7.5%，$2.53M vs $0） | A | 已渲染，待上传 |
| EP02 | Volatility Drag：复利的隐形税 | A | EP01 片尾已预告「Next: Volatility Drag」 |
| EP03 | 为什么 50% 的下跌需要 100% 的上涨 | A | EP01 第 4 幕讲过不对称性，可展开 |
| EP04 | 提款率敏感性 3% vs 4% vs 5%（纵深版） | B | EP01 第 5 幕的扩展；需重新跑模拟 |
| EP05 | 1966 vs 1982：60/40 组合复盘 | C | 需债券数据源（**数据源待定**，不得凭记忆填数） |

> 槽位只是规划，不是承诺；实际选题、顺序、是否做由用户确认。

---

## 6. 标准化免责声明 + AI 辅助说明模板（每期直接复制）

```text
This video is an educational mathematical simulation only — not financial advice. Past performance does not predict future results.
Narration: AI-generated voice (synthetic speech). Visuals: code-rendered (Python + Cairo); no AI-generated images or video.
```

---

## 7. 频道包装图（代码渲染，可重跑）

```bash
python3 src/generate_channel_art.py --name "CHANNEL NAME" --outdir ../cache/tubeforge/channel_art/final   # 选定名字后换成真名重渲（输出到 cache，不入库）
```

- 产物：`avatar_800x800.png`、`avatar_circle_preview.png`、`banner_2560x1440.png`、`banner_safe_area_preview.png`（**不入库**，输出到 `<workspace>/cache/tubeforge/channel_art/`，见 `channel/ASSETS.md`）。
- 头像内容全部落在圆形裁切安全半径内；横幅文字与主视觉都在 1546×423 安全区内（脚本自带自检，越界即非零退出）。
- **API 边界**：不改线上频道信息。`python3 src/publish_youtube.py --episode <EP> --apply-channel-branding`
  默认只打印 diff；真正写入要再加 `--confirm-channel-write`，且本机没有本地 discovery schema 时一律拒绝写（fail-closed）。

---

## 8. 合规自检（每期发布前过一遍）

- **禁用夸大词**：guaranteed / get rich / passive income / secret / risk-free / 100% / 稳赚 / 暴富 / 躺赚。
- **必须显式**：`privacyStatus`、原创声明、素材授权、AI 披露、数据来源 URL + 核实日期。
- **不替用户决定**：赛道、频道名、受众、变现路径、预算、单价。
- **未核实清单**：handle 规则、categoryId 映射、quota 单位、内嵌字幕轨是否会被 YouTube 自动导入、
  `status.containsSyntheticMedia` 是否可写（见 `channel/MANUAL_STUDIO_STEPS.md`）。
