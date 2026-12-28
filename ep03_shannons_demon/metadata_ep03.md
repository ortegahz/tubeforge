# EP03 · 发布文案（metadata_ep03.md）

> 由 `scripts/build_metadata.py` 生成；章节时间戳来自 `audio/timeline.json`（**实测旁白时长**，不是手写）。
> 总长 458.65 s（07:38）· 8 幕 · 1113 词

## 标题

**主标题**：How Two 0% Return Investments Turn $10,000 Into $105,451（56 字符）

A/B 备选（≤65 字符，无生僻术语）：
1. Why 50/50 Rebalancing Turns Two 0% Assets Into $105,451（55 字符）
2. Two 0% Investments Combined Somehow Return 10x（46 字符）

## 简介（前两行 = 钩子；章节自动生成）

Two investments that both return 0% can still turn $10,000 into $105,451 - if you split them 50/50 and rebalance after every move. No predictions, no leverage, no stock picking: the same coin, the same odds, pure arithmetic.

Chapters:
00:00 Cold Open
00:26 The Control Test
01:14 The First Four Rounds
02:30 The Allocation Curve
03:18 Why It Works
04:20 One Thousand Random Paths
05:14 Reality Check
06:43 Three Rules, One Question, Next Time

Sources: every number in this video is produced by a deterministic simulation computed and asserted in this project's own code (25 assertions). Asset A pays x2.0 or x0.5 per round with 50/50 odds and cash pays 0%; the 50/50 rebalanced portfolio ends at $10,000 x 1.125^20 = $105,450.94 after 40 rounds (20 doubles, 20 halves). The Monte Carlo section uses 1,000 seeded random paths (seed 20261225). The reality-check section uses stated hypothetical assets (+20% / -16.67% per round with zero geometric growth, and +25% / -10% for the trending case), a stated one-side fee model and a stated 15% tax on realized gains - none of it is historical market data, and no third-party market data is used anywhere in this video.

Chart note: the 40-round paths in the main experiment use an alternating double/halve order; the Monte Carlo section re-runs the same model on 1,000 seeded random orders (seed 20261225), and the reality-check charts use stated hypothetical assets rather than historical market data.

Music: "Ambient music test, Yamaha CK61" by Wilfredo Rodriguez (Wilfredor) - CC0 1.0 Universal Public Domain Dedication (https://creativecommons.org/publicdomain/zero/1.0/deed.en). Source: https://commons.wikimedia.org/wiki/File:Ambient_music_test,_Yamaha_CK61.flac

This video is an educational mathematical simulation only - not financial advice. Past performance does not predict future results. Narration: AI-generated voice (synthetic speech). Visuals: code-rendered (HTML/CSS/Canvas 2D); no AI-generated images or video.

## 置顶评论草稿（发布后立刻发 + 置顶）

Quick poll for the comments: do you rebalance on a calendar (same date every quarter) or on a threshold (only when a sleeve drifts too far)? I'm genuinely curious which one more people use - and which one you'd trust with your own money. The full math, plus the fee and tax stress test, is in the video.

## Short 文案（上传后在 Studio 把 Related video 指向本期长视频）

- Short 标题：Two 0% Investments -> $105,451
- Short 简介：Two investments that both return 0%... split them 50/50, rebalance after every move, and $10,000 becomes $105,451. The full breakdown - fees, taxes, and when it stops working - is in the related video. Educational simulation, not financial advice. Narration: AI-generated voice.
- 关联视频：YouTube Studio → Shorts → 本条 → Related video → 选 EP03 长视频

## 标签

rebalancing, portfolio rebalancing, volatility harvesting, shannon's demon, asset allocation, compound returns, volatility drag, position sizing, risk management, portfolio theory, quant finance, index investing, 50/50 portfolio, investment strategy, diversification, math of money

（16 个，字符总和 251 ≤ 500）
