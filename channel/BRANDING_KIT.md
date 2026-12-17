# 频道包装素材包（BRANDING KIT）

> 生成时间 2026-12-17 · 全部由 `src/generate_channel_art.py` 纯代码渲染（可重跑）
> ⚠️ **名称 / 标识名 14 天内各只能改 2 次** —— 先定名，再一次性在 Studio 点右上角「发布」。
> ⚠️ **图片不入库**（rules 六）：PNG 已移到 `<workspace>/cache/tubeforge/channel_art/`，原 `channel/candidates/...` 路径已失效；图片内容与重渲命令见 `channel/ASSETS.md`。

## 0. 推荐（一次改完）

| 字段 | 填这个 |
|---|---|
| 名称 | `Math of Money` |
| 标识名 | `@MathOfMoney`（被占用就 `@MathOfMoneyLab` → `@MathOfMoneySim`） |
| 照片（头像） | `<workspace>/cache/tubeforge/channel_art/candidates/01_math_of_money_logo/avatar_800x800.png`（**纯图形版**） |
| 横幅 | `<workspace>/cache/tubeforge/channel_art/candidates/01_math_of_money_logo/banner_2560x1440.png` |
| 说明 | 见 §3 变体 A 或 B |
| 关键词 | 见 §4 |

推荐理由：① 与 EP01 manifest 里已规划的旗舰播放列表 `Math of Money: Visual Simulations` 同名，频道名 = 系列名；② 无暴富 / 预测暗示，贴合「反直觉财务数学」定位；③ 短、好记、handle 干净。

⚠️ 头像**别用默认首字母版**：`Math of Money` 的首字母是 **MOM**（英文里是「妈妈」），所以另渲了一版**不印字**的纯图形头像（`01_math_of_money_logo/`）。

## 1. 五个候选（头像 + 横幅 + 两张验收预览都已渲好）

| # | 名称 | 标识名（备选） | 目录 |
|---|---|---|---|
| 1 | Math of Money | @MathOfMoney（@MathOfMoneyLab / @MathOfMoneySim） | `<workspace>/cache/tubeforge/channel_art/candidates/01_math_of_money/`（纯图形版 `<workspace>/cache/tubeforge/channel_art/candidates/01_math_of_money_logo/`） |
| 2 | Quant Canvas | @QuantCanvas（@QuantCanvasLab） | `<workspace>/cache/tubeforge/channel_art/candidates/02_quant_canvas/` |
| 3 | Curve & Cash | @CurveAndCash（@CurveAndCashTV） | `<workspace>/cache/tubeforge/channel_art/candidates/03_curve_and_cash/` |
| 4 | Paradox Ledger | @ParadoxLedger（@TheParadoxLedger） | `<workspace>/cache/tubeforge/channel_art/candidates/04_paradox_ledger/` |
| 5 | Drawdown Lab | @DrawdownLab（@DrawdownLabTV） | `<workspace>/cache/tubeforge/channel_art/candidates/05_drawdown_lab/` |

每个目录 4 个文件：`avatar_800x800.png`（上传用）、`avatar_circle_preview.png`（圆形裁切验收）、`banner_2560x1440.png`（上传用）、`banner_safe_area_preview.png`（红线安全区验收）。

标识名可用性**只能在 Studio 现场查**（API 查不到），被占用就按备选顺序换；也可以在末尾加 `lab` / `math` / `sim` / 下划线。

## 2. 上传规格自检（已逐个核对）

| 文件 | 实际 | Studio 要求 |
|---|---|---|
| 头像 | 800×800 PNG，26–39 KB | ≥ 98×98，≤ 4 MB，PNG / 静态 GIF |
| 横幅 | 2560×1440 PNG，130–140 KB | ≥ 2048×1152，≤ 6 MB |

渲染自检输出：头像内容最大半径 224–302 px（安全上限 340 / 裁切半径 400）；横幅内容 bbox 全部落在 1546×423 安全区 (507,508)-(2053,931) 内。已用 `view_image` 目视确认：圆形裁切不切主体、横幅文字全在红框内、无重叠。

## 3. 频道简介（说明）—— 直接复制

变体 A（609 字符，与 `channel/channel_branding.json` 一致）：

```
Visual simulations of the math behind money. Each episode rebuilds one counter-intuitive financial mechanism from first principles — sequence of returns, volatility drag, withdrawal rates, inflation — and renders it as a step-by-step animated model you can check line by line. No predictions, no stock picks, no hype: just arithmetic, historical data with cited sources, and the code that draws the curves. Episodes are in English. Educational content only — not financial advice. Past performance does not predict future results. Narration is AI-generated (synthetic voice); all visuals are rendered by code.
```

变体 B（639 字符，显式写了 Python）：

```
Visual simulations of the math behind money. Every episode rebuilds one counter-intuitive financial mechanism from first principles — sequence of returns, volatility drag, withdrawal rates, inflation — and renders it as a step-by-step animated chart in Python, so you can check every line. No predictions, no stock picks, no hype: just arithmetic, historical data with cited sources, and the code that draws the curves. Episodes are in English. Educational content only — not financial advice. Past performance does not predict future results. Narration is AI-generated (synthetic voice); all visuals are rendered by code (Python + Cairo).
```

- 「人称代词」留空即可。
- 「联系信息」没有工作邮箱就留空，**不要填个人邮箱**。

## 4. 频道关键词

```
data simulation, visual quant, personal finance math, sequence of returns risk, compound interest, retirement planning math, quantitative finance explained, animated math, financial literacy, counter-intuitive finance
```

（10 个，逗号分隔共 208 字符）

## 5. 换名字 / 改标语（随时重渲）

```bash
cd tubeforge
python3 src/generate_channel_art.py --name "Your Channel Name" --outdir ../cache/tubeforge/channel_art/final
python3 src/generate_channel_art.py --name "Your Channel Name" --initials "" --outdir ../cache/tubeforge/channel_art/final_logo   # 不印首字母
python3 src/generate_channel_art.py --name "Your Channel Name" --tagline "Your tagline" --outdir ../cache/tubeforge/channel_art/final
```

## 6. 收尾状态（2026-12-17 用户回报：已全部完成）

- **播放列表 `Math of Money: Visual Simulations`**：已建并设为**公开**，EP01 已加入（由用户在 Studio 手工完成；`playlist_id` 脚本侧未知，见 `cache/ep01_sequence_risk/upload_state.json` 的 `manual_studio` 注记）。
- **EP01 封面**：手机号验证完成后，已在 Studio 手工上传 `thumbnail_v2.jpg`（脚本 `thumbnails.set` 未再调用，避免重复写线上）。
- **EP01 可见性**：已切「公开」。
- **频道包装**：名称 `Math of Money` / 标识名 `@MathOfMoneySim` / 纯图形头像 + 横幅（`01_math_of_money_logo/`）/ 简介变体 A / 关键词已保存 / 联系信息留空 —— 均已发布。
- 仍**未核实**：MP4 内 1 条 `mov_text` 软字幕轨是否被 YouTube 自动导入；`categoryId=28` 的分区映射（未用 `videoCategories.list` 核实）；播放列表 id。
- 如需改线上简介：`--apply-channel-branding` 默认只打印 diff，不写线上；写线上需 `--confirm-channel-write` 且当轮授权。
