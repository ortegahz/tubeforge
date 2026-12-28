#!/usr/bin/env python3
"""sim.py - EP03 (Shannon's Demon / volatility harvesting) 数学核验 + 断言 + 导出 data/metrics.json。

唯一真值来源：**片中出现的每一个数字都必须来自本脚本导出的 metrics.json**；
渲染端（web/engine.js）只负责「画」，不负责「算」（铁律九：数字必须由脚本算出并被断言钉住）。

    python3 src/sim.py            # 打印核验表 + 跑全部断言 + 写 data/metrics.json
    python3 src/sim.py --check    # 只校验已导出的 metrics.json 与本次计算一致（忽略时间戳）

模型（全部为题面给定的简化教学模型，不含任何真实市场数据）：
  * 资产 A：涨 +100%（x2.0）/ 跌 -50%（x0.5）；现金：每轮 0%（x1.0）。
  * 组合：目标权重 w 放 A、其余放现金；每轮涨跌后按目标权重再平衡（rebal_every = 每 k 轮一次）。
  * 摩擦：fee = 单边成交额费率（按 |成交额| 收现金）；tax = 卖出已实现盈利税率（平均成本法）。
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT_JSON = os.path.join(ROOT, "data", "metrics.json")

# ------------------------------------------------------------------ 题面常量
START = 10_000.0
ROUNDS = 40
UPS = 20
DOWNS = 20
UP_2X = 2.0            # +100%
DOWN_HALF = 0.5        # -50%
CASH = 1.0             # 0%
SEED = 20261225
MC_PATHS = 1000
W_STEP = 0.01
FEE_GRID = (0.0, 0.001, 0.005, 0.01, 0.02, 0.03)
TAX_RATE = 0.15
REAL_UP = 1.2                 # +20%
REAL_DOWN = 1.0 / 1.2         # -16.6667%（x5/6）
TREND_UP = 1.25               # +25%
TREND_DOWN = 0.90             # -10%
REBAL_EVERY = (1, 4, 10)

ASSERTIONS: list[dict] = []


def check(name: str, actual: float, expected: float, tol: float = 1e-6) -> None:
    """记录一条断言（全部汇总进 metrics.json 的 assertions）。"""
    ok = abs(float(actual) - float(expected)) <= tol
    ASSERTIONS.append({"name": name, "actual": float(actual), "expected": float(expected),
                       "tol": tol, "passed": bool(ok)})
    flag = "PASS" if ok else "FAIL"
    print(f"  [{flag}] {name:<46} actual={actual!r:<24} expected={expected!r}")


def check_true(name: str, cond: bool, detail: str = "") -> None:
    ASSERTIONS.append({"name": name, "actual": bool(cond), "expected": True,
                       "tol": 0, "passed": bool(cond), "detail": detail})
    print(f"  [{'PASS' if cond else 'FAIL'}] {name:<46} {detail}")


# ------------------------------------------------------------------ 模拟器
def simulate(pattern: list[str], w: float, *, up: float = UP_2X, down: float = DOWN_HALF,
             fee: float = 0.0, tax: float = 0.0, rebal_every: int = 1) -> dict:
    """逐轮模拟 w 权重在 A、其余在现金的组合。

    返回 {"end", "series"[round 0..N], "trades"[{"round", "trade"}]}。
    trade > 0 = 买入 A；trade < 0 = 卖出 A（金额为美元）。
    """
    price = 1.0
    units = (w * START) / price
    cash = START - w * START
    basis = w * START          # 平均成本（用于已实现盈利税）
    series = [{"round": 0, "price": price, "a": units * price, "cash": cash,
               "total": START, "trade": 0.0, "a_before_trade": units * price}]
    trades: list[dict] = []
    total = START
    for i, step in enumerate(pattern, start=1):
        price *= up if step == "U" else down
        a_val = units * price
        total = a_val + cash
        a_before = a_val
        trade = 0.0
        if rebal_every > 0 and (i % rebal_every == 0):
            target = w * total
            trade = target - a_val
            if trade > 0:
                cost = trade * (1.0 + fee)
                if cost > cash:                      # 现金不足 ⇒ 按现金上限缩放
                    trade = cash / (1.0 + fee)
                    cost = cash
                units += trade / price
                basis += trade
                cash -= cost
            elif trade < 0:
                sell = -trade
                frac = (sell / a_val) if a_val > 0 else 0.0
                basis_sold = basis * frac
                realized = sell - basis_sold
                tax_due = tax * max(realized, 0.0)
                units -= units * frac
                basis -= basis_sold
                cash += sell * (1.0 - fee) - tax_due
            a_val = units * price
            total = a_val + cash
        series.append({"round": i, "price": price, "a": a_val, "cash": cash,
                       "total": total, "trade": trade, "a_before_trade": a_before})
        trades.append({"round": i, "trade": trade})
    return {"end": total, "series": series, "trades": trades}


def alternate(up_first: bool = True, rounds: int = ROUNDS) -> list[str]:
    pair = ["U", "D"] if up_first else ["D", "U"]
    return [pair[i % 2] for i in range(rounds)]


def pctile(sorted_vals: list[float], q: float) -> float:
    if not sorted_vals:
        return float("nan")
    pos = q * (len(sorted_vals) - 1)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return sorted_vals[lo]
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (pos - lo)


def quantiles(vals: list[float]) -> dict:
    s = sorted(vals)
    return {"p10": pctile(s, 0.10), "p25": pctile(s, 0.25), "p50": pctile(s, 0.50),
            "p75": pctile(s, 0.75), "p90": pctile(s, 0.90),
            "min": s[0], "max": s[-1], "mean": sum(s) / len(s)}


def finite(obj) -> bool:
    """递归确认没有 NaN / Inf。"""
    if isinstance(obj, float):
        return math.isfinite(obj)
    if isinstance(obj, dict):
        return all(finite(v) for v in obj.values())
    if isinstance(obj, (list, tuple)):
        return all(finite(v) for v in obj)
    return True


# ------------------------------------------------------------------ 主实验
def main_experiment() -> dict:
    up_first = alternate(True)
    down_first = alternate(False)
    solo_a = simulate(up_first, 1.0)
    solo_cash = simulate(up_first, 0.0)
    rebal = simulate(up_first, 0.5)
    rebal_rev = simulate(down_first, 0.5)

    r1 = rebal["series"][1]
    r2 = rebal["series"][2]
    r4 = rebal["series"][4]
    check("solo_A_end == 10000", solo_a["end"], 10000.0)
    check("solo_cash_end == 10000", solo_cash["end"], 10000.0)
    check("rebal_50_round1_sell_A == 2500", -r1["trade"], 2500.0)
    check("rebal_50_round2_buy_A == 1875", r2["trade"], 1875.0)
    check("rebal_50_round2_total == 11250", r2["total"], 11250.0)
    check("rebal_50_round4_total == 12656.25", r4["total"], 12656.25)
    check("rebal_50_end == 10000 * 1.125**20", rebal["end"], START * (1.125 ** 20), 1e-6)
    check("rebal_50_end ≈ 105450.94", rebal["end"], 105450.94, 0.01)
    check("order independence (down-first == up-first)", rebal_rev["end"], rebal["end"], 1e-6)
    geo = math.sqrt(1.125) - 1.0
    check("per-round geometric growth == sqrt(1.125)-1", geo, 0.0606601717798212, 1e-9)
    check("asset price ends at 1.0", solo_a["series"][-1]["price"], 1.0, 1e-9)
    check("pair multiplier 1.5 * 0.75 == 1.125", 1.5 * 0.75, 1.125, 1e-12)

    rounds_detail = []
    for i in range(1, 5):
        s = rebal["series"][i]
        rounds_detail.append({"round": i, "move": up_first[i - 1], "price": s["price"],
                              "a_before_trade": s["a_before_trade"], "trade": s["trade"],
                              "a_after": s["a"], "cash": s["cash"], "total": s["total"]})
    return {
        "start": START, "rounds": ROUNDS, "ups": UPS, "downs": DOWNS,
        "up_factor": UP_2X, "down_factor": DOWN_HALF, "cash_factor": CASH,
        # 单轮账户乘数（50/50 权重下）：涨一轮 x1.5、跌一轮 x0.75 —— 画面 S5 的等式由它们推出
        "up_round_multiplier": 1.0 + 0.5 * (UP_2X - 1.0),
        "down_round_multiplier": 1.0 + 0.5 * (DOWN_HALF - 1.0),
        "pattern_up_first": "".join(up_first), "pattern_down_first": "".join(down_first),
        "solo_a_end": solo_a["end"], "solo_cash_end": solo_cash["end"],
        "rebal_end": rebal["end"], "rebal_end_down_first": rebal_rev["end"],
        "rebal_end_rounded": round(rebal["end"]),
        "pair_multiplier": 1.125,
        "per_round_geo_growth": geo,
        "per_round_geo_growth_pct": geo * 100.0,
        "series": {
            "solo_a": [x["total"] for x in solo_a["series"]],
            "solo_cash": [x["total"] for x in solo_cash["series"]],
            "rebal": [x["total"] for x in rebal["series"]],
            "rebal_a": [x["a"] for x in rebal["series"]],
            "rebal_cash": [x["cash"] for x in rebal["series"]],
            "price": [x["price"] for x in solo_a["series"]],
        },
        "rounds_detail": rounds_detail,
    }


# ------------------------------------------------------------------ 权重扫描
def weight_sweep() -> dict:
    pattern = alternate(True)
    n = int(round(1.0 / W_STEP)) + 1
    ws = [round(i * W_STEP, 2) for i in range(n)]
    ends = [simulate(pattern, w)["end"] for w in ws]
    pairs = [(1.0 + w) * (1.0 - 0.5 * w) for w in ws]
    best_i = max(range(n), key=lambda i: ends[i])
    check_true("w=50% is the unique maximum of the sweep", best_i == 50 and
               ends[50] > ends[49] and ends[50] > ends[51],
               f"argmax w={ws[best_i]:.2f} end={ends[best_i]:.2f}")
    check("result(25%) == result(75%)", ends[25], ends[75], 1e-6)
    check("pair multiplier at w=50% == 1.125", pairs[50], 1.125, 1e-12)
    check("pair multiplier at w=0% == 1.0", pairs[0], 1.0, 1e-12)
    check("pair multiplier at w=100% == 1.0", pairs[100], 1.0, 1e-12)
    table = {f"{int(round(w * 100))}%": {"w": w, "end": ends[i], "pair_multiplier": pairs[i]}
             for i, w in enumerate(ws) if int(round(w * 100)) in (0, 25, 50, 75, 100)}
    return {"step": W_STEP, "w": ws, "end": ends, "pair_multiplier": pairs, "table": table,
            "argmax_w": ws[best_i], "argmax_end": ends[best_i],
            "formula": "end(w) = 10000 * ((1+w) * (1-0.5w)) ** 20"}


# ------------------------------------------------------------------ 蒙特卡洛
def monte_carlo() -> dict:
    rng = random.Random(SEED)
    patterns = [[("U" if rng.random() < 0.5 else "D") for _ in range(ROUNDS)]
                for _ in range(MC_PATHS)]
    ends_a, ends_reb = [], []
    bands_a = [[] for _ in range(ROUNDS + 1)]
    bands_r = [[] for _ in range(ROUNDS + 1)]
    samples_r = []
    for idx, pat in enumerate(patterns):
        ra = simulate(pat, 1.0)
        rr = simulate(pat, 0.5)
        ends_a.append(ra["end"])
        ends_reb.append(rr["end"])
        for i in range(ROUNDS + 1):
            bands_a[i].append(ra["series"][i]["total"])
            bands_r[i].append(rr["series"][i]["total"])
        if idx < 12:
            samples_r.append([x["total"] for x in rr["series"]])
    qa, qr = quantiles(ends_a), quantiles(ends_reb)
    win = sum(1 for a, r in zip(ends_a, ends_reb) if r > a) / MC_PATHS
    a_under = sum(1 for a in ends_a if a < START) / MC_PATHS
    r_under = sum(1 for r in ends_reb if r < START) / MC_PATHS
    r_beats_cash = sum(1 for r in ends_reb if r > START) / MC_PATHS
    check_true("MC paths == 1000", len(ends_a) == MC_PATHS, f"n={len(ends_a)}")
    check_true("MC: median 50/50 end > median 100% A end", qr["p50"] > qa["p50"],
               f"rebal p50={qr['p50']:.2f} vs solo-A p50={qa['p50']:.2f}")

    def band(bands):
        out = {"p10": [], "p25": [], "p50": [], "p75": [], "p90": []}
        for i in range(ROUNDS + 1):
            s = sorted(bands[i])
            for key, q in (("p10", 0.10), ("p25", 0.25), ("p50", 0.50),
                           ("p75", 0.75), ("p90", 0.90)):
                out[key].append(pctile(s, q))
        return out

    return {"seed": SEED, "paths": MC_PATHS, "rounds": ROUNDS,
            "solo_a": qa, "rebal": qr, "cash_end": START,
            "rebal_beats_solo_a_rate": win, "solo_a_below_start_rate": a_under,
            "rebal_below_start_rate": r_under, "rebal_beats_cash_rate": r_beats_cash,
            "bands_solo_a": band(bands_a), "bands_rebal": band(bands_r),
            "sample_paths_rebal": samples_r,
            "note": "each path = 40 independent fair coin flips (+100% / -50%)"}


# ------------------------------------------------------------------ 现实检验
def reality_check() -> dict:
    pattern = alternate(True)
    # 4a 零几何收益的「类股市」资产
    real_a = simulate(pattern, 1.0, up=REAL_UP, down=REAL_DOWN)
    real_r = simulate(pattern, 0.5, up=REAL_UP, down=REAL_DOWN)
    check("reality: 100% A end == 10000 (zero geometric growth)", real_a["end"], START, 1e-6)
    check("reality: 1.2 * (5/6) == 1", REAL_UP * REAL_DOWN, 1.0, 1e-12)

    # 4b 手续费 / 税扫描 + 盈亏平衡费率
    def fee_table(up, down):
        rows = []
        for c in FEE_GRID:
            r = simulate(pattern, 0.5, up=up, down=down, fee=c)
            rows.append({"fee_pct": c * 100.0, "rebal_end": r["end"],
                         "advantage_vs_solo_a": r["end"] - simulate(pattern, 1.0, up=up, down=down)["end"]})
        return rows

    def break_even(up, down):
        base = simulate(pattern, 1.0, up=up, down=down)["end"]
        lo, hi = 0.0, 0.5
        f_hi = simulate(pattern, 0.5, up=up, down=down, fee=hi)["end"] - base
        if f_hi > 0:
            return None, f_hi
        for _ in range(60):
            mid = (lo + hi) / 2.0
            f_mid = simulate(pattern, 0.5, up=up, down=down, fee=mid)["end"] - base
            if f_mid > 0:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2.0, 0.0

    real_fee = fee_table(REAL_UP, REAL_DOWN)
    main_fee = fee_table(UP_2X, DOWN_HALF)
    be_real, _ = break_even(REAL_UP, REAL_DOWN)
    be_main, _ = break_even(UP_2X, DOWN_HALF)
    real_tax = simulate(pattern, 0.5, up=REAL_UP, down=REAL_DOWN, tax=TAX_RATE)["end"]
    main_tax = simulate(pattern, 0.5, up=UP_2X, down=DOWN_HALF, tax=TAX_RATE)["end"]

    # 4c 单边牛市现金拖累
    trend_a = simulate(pattern, 1.0, up=TREND_UP, down=TREND_DOWN)
    trend_r = simulate(pattern, 0.5, up=TREND_UP, down=TREND_DOWN)
    lag = trend_a["end"] - trend_r["end"]
    check_true("trending market: 50/50 lags 100% A", lag > 0,
               f"lag={lag:.2f} ({lag / trend_a['end'] * 100:.2f}%)")

    # 4d 再平衡频率
    rng = random.Random(SEED)
    patterns = [[("U" if rng.random() < 0.5 else "D") for _ in range(ROUNDS)]
                for _ in range(MC_PATHS)]
    freq = {}
    for k in REBAL_EVERY:
        ends = [simulate(p, 0.5, rebal_every=k)["end"] for p in patterns]
        q = quantiles(ends)
        freq[f"every_{k}"] = {"p10": q["p10"], "p50": q["p50"], "p90": q["p90"],
                              "mean": q["mean"]}
    ends = [simulate(p, 0.5, rebal_every=0)["end"] for p in patterns]
    q = quantiles(ends)
    freq["never"] = {"p10": q["p10"], "p50": q["p50"], "p90": q["p90"], "mean": q["mean"]}
    ends_a = [simulate(p, 1.0)["end"] for p in patterns]
    qa = quantiles(ends_a)
    freq["solo_a"] = {"p10": qa["p10"], "p50": qa["p50"], "p90": qa["p90"], "mean": qa["mean"]}

    return {
        "real_asset": {"up_factor": REAL_UP, "down_factor": REAL_DOWN,
                       "down_pct": (REAL_DOWN - 1.0) * 100.0,
                       "solo_a_end": real_a["end"], "rebal_end": real_r["end"],
                       "solo_a_return_pct": (real_a["end"] / START - 1.0) * 100.0,
                       "rebal_return_pct": (real_r["end"] / START - 1.0) * 100.0,
                       "series_solo_a": [x["total"] for x in real_a["series"]],
                       "series_rebal": [x["total"] for x in real_r["series"]]},
        "fee_sweep_real": real_fee, "fee_sweep_main": main_fee,
        "break_even_fee_pct_real": None if be_real is None else be_real * 100.0,
        "break_even_fee_pct_main": None if be_main is None else be_main * 100.0,
        "tax_15pct_real_end": real_tax, "tax_15pct_main_end": main_tax,
        "tax_rate": TAX_RATE,
        "trending": {"up_factor": TREND_UP, "down_factor": TREND_DOWN,
                     "solo_a_end": trend_a["end"], "rebal_end": trend_r["end"],
                     "lag_amount": lag, "lag_pct": lag / trend_a["end"] * 100.0,
                     "series_solo_a": [x["total"] for x in trend_a["series"]],
                     "series_rebal": [x["total"] for x in trend_r["series"]]},
        "rebalance_frequency": freq,
        "fee_model": "fee = c * |one-side turnover| paid in cash; tax = 15% of realized gain on sells (average cost)",
    }


def ep02_reference() -> dict:
    """第 8 幕预告引用的 EP02 数字：直接读 EP02 已断言的 data/sim_data.json 交叉核验。"""
    path = os.path.join(ROOT, "..", "ep02_coin_paradox", "data", "sim_data.json")
    out = {"source": "ep02_coin_paradox/data/sim_data.json",
           "coin_up_pct": 50.0, "coin_down_pct": -40.0, "kelly_fraction_pct": 25.0,
           "verified": False}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
        up = float(d["meta"]["coin"]["win_gain"]) * 100.0
        down = -float(d["meta"]["coin"]["loss_frac"]) * 100.0
        kelly = float(d["kelly"]["f_star"]) * 100.0
        out.update({"coin_up_pct": up, "coin_down_pct": down, "kelly_fraction_pct": kelly,
                    "verified": True})
        check("EP02 cross-check: coin up == 50%", up, 50.0, 1e-9)
        check("EP02 cross-check: coin down == -40%", down, -40.0, 1e-9)
        check("EP02 cross-check: kelly f* == 25%", kelly, 25.0, 1e-9)
    else:
        check_true("EP02 sim_data.json present for cross-check", False, path)
    return out


# ------------------------------------------------------------------ 汇总
def build() -> dict:
    ASSERTIONS.clear()
    print("[1/4] 主对照实验（40 轮，20 涨 20 跌）")
    main = main_experiment()
    print("[2/4] 权重扫描（w 0.00..1.00，步长 0.01）")
    sweep = weight_sweep()
    print("[3/4] 蒙特卡洛（seed=%d，N=%d）" % (SEED, MC_PATHS))
    mc = monte_carlo()
    print("[4/4] 现实检验（费率 / 税 / 趋势市 / 调仓频率）")
    reality = reality_check()
    print("[5/5] EP02 交叉核验（第 8 幕预告引用的数字）")
    ep02 = ep02_reference()
    payload = {
        "schema_version": "1.0",
        "episode": "ep03_shannons_demon",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "generator": "src/sim.py",
        "constants": {"start": START, "rounds": ROUNDS, "ups": UPS, "downs": DOWNS,
                      "up_factor": UP_2X, "down_factor": DOWN_HALF, "cash_factor": CASH,
                      "seed": SEED, "mc_paths": MC_PATHS, "w_step": W_STEP,
                      "fee_grid": list(FEE_GRID), "tax_rate": TAX_RATE},
        "formulas": {
            "rebal_end": "10000 * ((1 + w) * (1 - 0.5 w)) ** 20  (w = 0.5 -> 1.125 ** 20)",
            "per_round_geo_growth": "sqrt(1.125) - 1",
            "solo_a_end": "10000 * 2**20 * 0.5**20 = 10000",
            "real_asset": "up = 1.2, down = 1/1.2 -> 1.2 * (5/6) = 1 (zero geometric growth)",
            "fee": "c * |one-side turnover| per rebalance, paid in cash",
            "tax": "15% of realized gain on sells, average-cost basis",
        },
        "main": main, "sweep": sweep, "mc": mc, "reality": reality, "ep02_reference": ep02,
        "assertions": ASSERTIONS,
        "assertion_count": len(ASSERTIONS),
        "assertions_passed": sum(1 for a in ASSERTIONS if a["passed"]),
    }
    return payload


def main() -> int:
    ap = argparse.ArgumentParser(description="EP03 数学核验 + 导出 metrics.json")
    ap.add_argument("--check", action="store_true", help="只校验已导出的 metrics.json")
    ap.add_argument("--out", default=OUT_JSON)
    args = ap.parse_args()

    payload = build()
    failed = [a for a in ASSERTIONS if not a["passed"]]
    print(f"[断言] {payload['assertions_passed']}/{payload['assertion_count']} 通过")
    if failed:
        for a in failed:
            print("   FAIL:", a)
        return 1
    if not finite(payload):
        print("[FAIL] metrics.json 含 NaN/Inf")
        return 1

    if args.check:
        with open(args.out, encoding="utf-8") as fh:
            old = json.load(fh)
        old.pop("generated_at", None)
        new = dict(payload)
        new.pop("generated_at", None)
        same = json.dumps(old, sort_keys=True) == json.dumps(new, sort_keys=True)
        print(f"[check] metrics.json 与本次计算{'一致' if same else '不一致'}")
        return 0 if same else 1

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1)
    print(f"[写出] {args.out}  ({os.path.getsize(args.out) / 1024:.1f} KB)")
    print(f"[关键值] rebal_end={payload['main']['rebal_end']:.2f}  "
          f"geo/round={payload['main']['per_round_geo_growth_pct']:.4f}%  "
          f"MC rebal median={payload['mc']['rebal']['p50']:.2f}  "
          f"MC win rate={payload['mc']['rebal_beats_solo_a_rate'] * 100:.1f}%")
    return 0


if __name__ == "__main__":
    sys.exit(main())
