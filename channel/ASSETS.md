# channel/ASSETS.md —— 频道包装图的 md 提炼（图片本身不入库）

> 🔴 依据 `manu/memory/rules.md` 六（2026-12-17 用户定规）：**图片 / 视频 / 音频等二进制一律不入库**，放 `cache/`；
> git 只管 md / py / json / toml / sh 等文本源。本文件是图片内容的**提炼**（规格 / 校验数值 / 现存路径 / 重渲命令），**不保存图片本身**。

## 1. 现存路径（仓库外，gitignored）

`<workspace>/cache/tubeforge/channel_art/`

| 套 | 目录 | 说明 |
|:--|:--|:--|
| 占位套 | `placeholder/` | 默认 `--name 'CHANNEL NAME'`（未选定名字时的占位，**勿上线**） |
| 候选 1 | `candidates/01_math_of_money/` | Math of Money（首字母 MOM） |
| 候选 1 纯图形 | `candidates/01_math_of_money_logo/` | Math of Money，`--initials ''`（**已上线**） |
| 候选 2 | `candidates/02_quant_canvas/` | Quant Canvas |
| 候选 3 | `candidates/03_curve_and_cash/` | Curve & Cash |
| 候选 4 | `candidates/04_paradox_ledger/` | Paradox Ledger |
| 候选 5 | `candidates/05_drawdown_lab/` | Drawdown Lab |

每套 4 个文件：`avatar_800x800.png`（上传用）、`avatar_circle_preview.png`（圆形裁切验收）、`banner_2560x1440.png`（上传用）、`banner_safe_area_preview.png`（红线安全区验收）。

## 2. 规格（全部实测）

| 项 | 值 | Studio 要求 |
|:--|:--|:--|
| 头像 | 800×800 PNG，26–39 KB | ≥ 98×98，≤ 4 MB，PNG / 静态 GIF |
| 横幅 | 2560×1440 PNG，130–147 KB | ≥ 2048×1152，≤ 6 MB |

校验口径：圆形裁切半径 400 px / 安全半径 340 px；横幅安全区 1546×423 = (507, 508)–(2053, 931)。

| 套 | 头像内容最大半径 | 横幅内容 bbox | 结论 |
|:--|:--|:--|:--|
| placeholder | 292.1 px | (544, 567, 2009, 873) | 在安全区内 |
| 01_math_of_money | 298.7 px | (544, 567, 2011, 873) | 在安全区内 |
| 01_math_of_money_logo | 224.2 px | (544, 567, 2011, 873) | 在安全区内（已上线） |
| 02_quant_canvas | 293.8 px | (544, 567, 1996, 873) | 在安全区内 |
| 03_curve_and_cash | 301.6 px | (544, 567, 1996, 873) | 在安全区内 |
| 04_paradox_ledger | 290.8 px | (544, 567, 2014, 873) | 在安全区内 |
| 05_drawdown_lab | 292.3 px | (544, 567, 2006, 873) | 在安全区内 |

## 3. 重渲命令（在仓库根 `cd tubeforge` 执行；输出到 cache，不入库）

```bash
python3 src/generate_channel_art.py --name 'Math of Money' --outdir ../cache/tubeforge/channel_art/candidates/01_math_of_money
python3 src/generate_channel_art.py --name 'Math of Money' --initials '' --outdir ../cache/tubeforge/channel_art/candidates/01_math_of_money_logo
python3 src/generate_channel_art.py --name 'Quant Canvas'  --outdir ../cache/tubeforge/channel_art/candidates/02_quant_canvas
python3 src/generate_channel_art.py --name 'Curve & Cash'  --outdir ../cache/tubeforge/channel_art/candidates/03_curve_and_cash
python3 src/generate_channel_art.py --name 'Paradox Ledger' --outdir ../cache/tubeforge/channel_art/candidates/04_paradox_ledger
python3 src/generate_channel_art.py --name 'Drawdown Lab'  --outdir ../cache/tubeforge/channel_art/candidates/05_drawdown_lab
python3 src/generate_channel_art.py --outdir ../cache/tubeforge/channel_art/placeholder
```

默认 `--outdir` 已改为 `../cache/tubeforge/channel_art`（不再往仓库里写 PNG）。

## 4. 画面内容（提炼，代替存图）

- 背景 `#0F1117` ＋ 网格 `#1E222D`；主绿 `#00E676`、警示红 `#FF5252`、辅助青蓝 `#38BDF8`、亮白 `#F8FAFC`、金 `#FFD54F`。
- 头像：圆角方块内一条绿线上行 ＋ 一条红线下行的发散曲线徽标；下方为频道名首字母（纯图形版不印字）。
- 横幅：居中 1546×423 安全区内 ＝ 徽标 ＋ 频道名（白色粗体）＋ 金色下划线 ＋ 标语 `Data simulations · visual quant · counter-intuitive money math`。
- 字体 Noto Sans Bold；全部由 `src/generate_channel_art.py` 代码绘制，**不下载素材**。

## 5. 上线用图

`candidates/01_math_of_money_logo/`（纯图形版）—— 2026-12-17 用户已在 Studio 发布；改名 / 换标语后按 §3 重渲到 cache 再传。
