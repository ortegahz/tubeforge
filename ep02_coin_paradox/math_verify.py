#!/usr/bin/env python3
"""math_verify.py - EP02 数学核验与数据导出（纯标准库 math/json/random）。

1) 把片中出现的每一个数字算一遍并断言；2) 打印可读审计表；
3) 导出 data/sim_data.json 供 web/engine.js 渲染（浏览器不重算数学）。

    python3 math_verify.py            # 审计表 + 断言 + 导出
    python3 math_verify.py --check    # 校验已导出的 sim_data.json 与本次计算一致
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys

P_WIN = 0.5
Q_LOSS = 1.0 - P_WIN
WIN_GAIN = 0.5          # 正面 +50%
LOSS_FRAC = 0.4         # 反面 -40%
WIN_MULT_BASE = 1.5
LOSS_MULT_BASE = 0.6
START_WEALTH = 10000.0
N_HORIZON = 100
N_LONG = 1000
SEED = 42
PLAYERS = 100

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(HERE, "data", "sim_data.json")


def bet_multipliers(f):
    """仓位 f 下赢/输一次之后的财富乘数。"""
    return 1.0 + f * WIN_GAIN, 1.0 - f * LOSS_FRAC


def kelly_fraction(p=P_WIN):
    """凯利最优仓位 f* = p/亏损比例 - q/盈利比例（由 d/df E[log(1+f*g)] = 0 推得）。

    赢一次乘 (1 + f*WIN_GAIN)，输一次乘 (1 - f*LOSS_FRAC)；
    令 p=0.5, WIN_GAIN=0.5, LOSS_FRAC=0.4 得 f* = 0.5/0.4 - 0.5/0.5 = 0.25。
    """
    return p / LOSS_FRAC - (1.0 - p) / WIN_GAIN


def wealth(f, n, wins):
    """仓位 f、n 局赢 wins 局后的财富（精确解析式）。"""
    wm, lm = bet_multipliers(f)
    return START_WEALTH * (wm ** wins) * (lm ** (n - wins))


def break_even_heads(f, n):
    """不亏本所需的最小正面数 k。"""
    wm, lm = bet_multipliers(f)
    return math.ceil(n * (-math.log(lm)) / (math.log(wm) - math.log(lm)))


def binom_cdf(k, n, p=P_WIN):
    """P(X <= k)，X ~ Binomial(n, p)。"""
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    return sum(math.comb(n, i) * (p ** i) * ((1.0 - p) ** (n - i)) for i in range(k + 1))


def binom_sf(k, n, p=P_WIN):
    """P(X >= k)。"""
    return 1.0 - binom_cdf(k - 1, n, p)


def money(x):
    return "$" + f"{x:,.2f}"


def pct(x, digits=2):
    return f"{x * 100.0:.{digits}f}%"


def compute():
    out = {}
    # 1) 矩与波动率税
    mu = P_WIN * WIN_GAIN + Q_LOSS * (-LOSS_FRAC)
    var = P_WIN * (WIN_GAIN - mu) ** 2 + Q_LOSS * (-LOSS_FRAC - mu) ** 2
    sigma = math.sqrt(var)
    out["moments"] = {
        "arithmetic_mean_per_flip": mu,
        "variance": var,
        "sigma": sigma,
        "variance_tax": var / 2.0,
        "approx_growth": mu - var / 2.0,
        "exact_geometric_growth": math.sqrt(WIN_MULT_BASE * LOSS_MULT_BASE) - 1.0,
        "pair_multiplier": WIN_MULT_BASE * LOSS_MULT_BASE,
        "pair_tax_per_pair": 1.0 - WIN_MULT_BASE * LOSS_MULT_BASE,
    }
    # 2) 集合平均
    ensemble_100 = START_WEALTH * ((1.0 + mu) ** N_HORIZON)
    out["ensemble"] = {"n": N_HORIZON, "wealth": ensemble_100,
                       "per_player_multiple": (1.0 + mu) ** N_HORIZON}
    # 3) 凯利
    f_star = kelly_fraction()
    wm_half, lm_half = bet_multipliers(f_star / 2.0)
    wm_full, lm_full = bet_multipliers(f_star)
    out["kelly"] = {
        "f_star": f_star,
        "half_kelly_f": f_star / 2.0,
        "half_kelly_log_growth_efficiency": (
            math.log(wm_half * lm_half) / math.log(wm_full * lm_full)),
        "win_mult_full_kelly": wm_full, "loss_mult_full_kelly": lm_full,
        "win_mult_half_kelly": wm_half, "loss_mult_half_kelly": lm_half,
    }
    # 4) 仓位表
    kelly_table = []
    for f in (1.0, 0.75, 0.5, 0.25, 0.125):
        wm, lm = bet_multipliers(f)
        k_be = break_even_heads(f, N_HORIZON)
        row = {
            "f": f, "win_mult": wm, "loss_mult": lm,
            "wealth_100_exact_split": wealth(f, N_HORIZON, N_HORIZON // 2),
            "wealth_1000_exact_split": wealth(f, N_LONG, N_LONG // 2),
            "break_even_heads": k_be,
            "p_lose_money_100": binom_cdf(k_be - 1, N_HORIZON),
        }
        if f == 1.0:
            k90 = None
            for k in range(N_HORIZON + 1):
                if wealth(1.0, N_HORIZON, k) < START_WEALTH * 0.10:
                    k90 = k
                else:
                    break
            row["heads_to_lose_over_90pct"] = k90
            row["p_lose_over_90pct_100"] = binom_cdf(k90, N_HORIZON)
            k_avg = None
            for k in range(N_HORIZON + 1):
                if wealth(1.0, N_HORIZON, k) >= ensemble_100:
                    k_avg = k
                    break
            row["heads_to_beat_ensemble_avg"] = k_avg
            row["p_beat_ensemble_avg_100"] = binom_sf(k_avg, N_HORIZON)
        kelly_table.append(row)
    out["kelly_table"] = kelly_table
    # 5) 三点误判陷阱（真实胜率 47%）
    p_true = 0.47
    out["misestimate"] = {
        "true_p_win": p_true,
        "true_arithmetic_mean": p_true * WIN_GAIN + (1.0 - p_true) * (-LOSS_FRAC),
        "true_kelly_f": kelly_fraction(p_true),
        "wins_1000": 470, "losses_1000": 530,
        "bet_full_kelly_25pct": wealth(0.25, N_LONG, 470),
        "bet_half_kelly_12_5pct": wealth(0.125, N_LONG, 470),
    }
    # 6) 回本阶梯
    ladder = [{"loss": loss, "gain_needed": 1.0 / (1.0 - loss) - 1.0}
              for loss in (0.10, 0.25, 0.50, 0.75, 0.90)]
    all_in_w = wealth(1.0, N_HORIZON, N_HORIZON // 2)
    loss_frac = 1.0 - all_in_w / START_WEALTH
    out["recovery"] = {
        "ladder": ladder, "all_in_final": all_in_w, "all_in_loss_frac": loss_frac,
        "all_in_gain_needed": 1.0 / (1.0 - loss_frac) - 1.0,
        "all_in_multiple_needed": 1.0 / (1.0 - loss_frac),
    }
    # 7) 杠杆 ETF 压力测试（假设情景）
    two_day_1x, two_day_3x = 1.2 * 0.8, 1.6 * 0.4
    storm_1x, storm_3x = (1.1 ** 50) * (0.9 ** 50), (1.3 ** 50) * (0.7 ** 50)
    out["etf"] = {
        "two_day": {
            "index_1x_mult": two_day_1x, "etf_3x_mult": two_day_3x,
            "index_1x_final": START_WEALTH * two_day_1x,
            "etf_3x_final": START_WEALTH * two_day_3x,
            "loss_ratio": abs(two_day_3x - 1.0) / abs(two_day_1x - 1.0),
        },
        "hundred_day_storm": {
            "up_days": 50, "down_days": 50,
            "index_1x_mult": storm_1x, "etf_3x_mult": storm_3x,
            "index_1x_final": START_WEALTH * storm_1x,
            "etf_3x_final": START_WEALTH * storm_3x,
        },
    }
    # 8) 100 名玩家确定性模拟（仅供画面，不与精确数学混用）
    rng = random.Random(SEED)
    paths, finals = [], []
    for _ in range(PLAYERS):
        w = START_WEALTH
        path = [w]
        for _ in range(N_HORIZON):
            w *= WIN_MULT_BASE if rng.random() < P_WIN else LOSS_MULT_BASE
            path.append(w)
        paths.append(path)
        finals.append(w)
    out["players"] = {"seed": SEED, "count": PLAYERS, "flips": N_HORIZON,
                      "paths": paths, "finals": finals}
    out["meta"] = {
        "episode": "EP02",
        "title": "Why a Winning Coin Flip Bankrupts Almost Everyone",
        "runtime_seconds": 550, "fps": 30, "width": 1920, "height": 1080,
        "start_wealth": START_WEALTH, "n_horizon": N_HORIZON, "n_long": N_LONG,
        "coin": {"p_win": P_WIN, "win_gain": WIN_GAIN, "loss_frac": LOSS_FRAC,
                 "win_mult_full": WIN_MULT_BASE, "loss_mult_full": LOSS_MULT_BASE},
    }
    return out


def assert_all(d):
    checks = []

    def chk(label, actual, expect, tol):
        checks.append((label, float(actual), float(expect), float(tol)))

    m = d["moments"]
    chk("算术均值/flip", m["arithmetic_mean_per_flip"], 0.05, 1e-12)
    chk("方差 sigma^2", m["variance"], 0.2025, 1e-12)
    chk("标准差 sigma", m["sigma"], 0.45, 1e-12)
    chk("波动率税 sigma^2/2", m["variance_tax"], 0.10125, 1e-12)
    chk("近似真实增速", m["approx_growth"], -0.05125, 1e-12)
    chk("精确几何增速", m["exact_geometric_growth"], math.sqrt(0.9) - 1.0, 1e-12)
    chk("每对乘数", m["pair_multiplier"], 0.9, 1e-12)
    chk("集合平均(100局)", d["ensemble"]["wealth"], 1315012.58, 0.05)
    k = d["kelly"]
    chk("凯利 f*", k["f_star"], 0.25, 1e-12)
    chk("半凯利 log 效率", k["half_kelly_log_growth_efficiency"], 0.751, 5e-4)
    tbl = {row["f"]: row for row in d["kelly_table"]}
    chk("f=1.00 100局", tbl[1.0]["wealth_100_exact_split"], 51.54, 0.01)
    chk("f=0.75 100局", tbl[0.75]["wealth_100_exact_split"], 1479.23, 0.02)
    chk("f=0.50 100局", tbl[0.5]["wealth_100_exact_split"], 10000.0, 1e-9)
    chk("f=0.25 100局", tbl[0.25]["wealth_100_exact_split"], 18610.23, 0.02)
    chk("f=0.125 100局", tbl[0.125]["wealth_100_exact_split"], 15945.10, 0.05)
    chk("f=1.00 1000局", tbl[1.0]["wealth_1000_exact_split"], 0.0, 1e-6)
    chk("f=0.50 1000局", tbl[0.5]["wealth_1000_exact_split"], 10000.0, 1e-9)
    chk("f=0.25 1000局", tbl[0.25]["wealth_1000_exact_split"], 4983286.0, 5.0)
    chk("f=0.125 1000局", tbl[0.125]["wealth_1000_exact_split"], 1062360.0, 5.0)
    chk("f=1.00 保本正面数", tbl[1.0]["break_even_heads"], 56, 0)
    chk("f=0.50 保本正面数", tbl[0.5]["break_even_heads"], 50, 0)
    chk("f=0.25 保本正面数", tbl[0.25]["break_even_heads"], 48, 0)
    chk("f=0.125 保本正面数", tbl[0.125]["break_even_heads"], 46, 0)
    chk("f=1.00 亏钱概率", tbl[1.0]["p_lose_money_100"], 0.864, 5e-4)
    chk("f=0.50 亏钱概率", tbl[0.5]["p_lose_money_100"], 0.460, 5e-4)
    chk("f=0.25 亏钱概率", tbl[0.25]["p_lose_money_100"], 0.309, 5e-4)
    chk("f=0.125 亏钱概率", tbl[0.125]["p_lose_money_100"], 0.184, 5e-4)
    chk("f=1.00 亏超90%正面上限", tbl[1.0]["heads_to_lose_over_90pct"], 53, 0)
    chk("f=1.00 亏超90%概率", tbl[1.0]["p_lose_over_90pct_100"], 0.758, 5e-4)
    chk("f=1.00 追平集合平均正面数", tbl[1.0]["heads_to_beat_ensemble_avg"], 62, 0)
    chk("f=1.00 追平集合平均概率", tbl[1.0]["p_beat_ensemble_avg_100"], 0.010489, 1e-5)
    mi = d["misestimate"]
    chk("误判真实均值", mi["true_arithmetic_mean"], 0.023, 1e-12)
    chk("误判真实凯利", mi["true_kelly_f"], 0.115, 1e-12)
    chk("误判 25% 仓 1000 局", mi["bet_full_kelly_25pct"], 6169.0, 1.0)
    chk("误判 12.5% 仓 1000 局", mi["bet_half_kelly_12_5pct"], 36992.0, 1.0)
    rc = d["recovery"]
    for row, want in zip(rc["ladder"], (0.1111, 0.3333, 1.0, 3.0, 9.0), strict=False):
        chk("回本阶梯 -{}%".format(int(round(row["loss"] * 100))), row["gain_needed"], want, 5e-4)
    chk("满仓终值", rc["all_in_final"], 51.54, 0.01)
    chk("满仓亏损比例", rc["all_in_loss_frac"], 0.9948, 5e-4)
    chk("满仓回本涨幅", rc["all_in_gain_needed"], 193.03, 0.05)
    chk("满仓回本倍数", rc["all_in_multiple_needed"], 194.04, 0.05)
    et = d["etf"]
    chk("ETF 2日 1x", et["two_day"]["index_1x_final"], 9600.0, 1e-6)
    chk("ETF 2日 3x", et["two_day"]["etf_3x_final"], 6400.0, 1e-6)
    chk("ETF 2日 亏损倍数", et["two_day"]["loss_ratio"], 9.0, 1e-9)
    chk("ETF 100日 1x", et["hundred_day_storm"]["index_1x_final"], 6050.0, 1.0)
    chk("ETF 100日 3x", et["hundred_day_storm"]["etf_3x_final"], 89.55, 0.05)
    lines, failed = [], 0
    for label, actual, expect, tol in checks:
        ok = abs(actual - expect) <= tol
        failed += 0 if ok else 1
        lines.append("  [{}] {:<24} actual={:>17,.6f} expect={:>15,.6f} tol={:g}".format(
            "PASS" if ok else "FAIL", label, actual, expect, tol))
    return lines, failed


def print_audit(d):
    m, k, e = d["moments"], d["kelly"], d["ensemble"]
    print("=" * 100)
    print("EP02 数学核验 - Why a Winning Coin Flip Bankrupts Almost Everyone")
    print("=" * 100)
    print("硬币: 正面 +50% (p=0.50) / 反面 -40% (q=0.50) · 初始 $10,000")
    print("-" * 100)
    print("[1] 矩与波动率税")
    print("      算术均值 mu        = {}".format(pct(m["arithmetic_mean_per_flip"])))
    print(f"      方差 sigma^2       = {m['variance']:.6f}  (sigma = {pct(m['sigma'], 1)})")
    print("      波动率税 sigma^2/2 = {}".format(pct(m["variance_tax"])))
    print("      近似真实增速       = {}".format(pct(m["approx_growth"])))
    print("      精确几何增速       = {}".format(pct(m["exact_geometric_growth"], 3)))
    print("      每对乘数 1.5x0.6   = {:.4f} (每对抽 {}) -> 50 对后 {}".format(
        m["pair_multiplier"], pct(m["pair_tax_per_pair"], 1),
        money(10000.0 * m["pair_multiplier"] ** 50)))
    print("-" * 100)
    print(f"[2] 100 局集合平均（算术平均路径）: $10,000 x 1.05^100 = {money(e['wealth'])} (每人)")
    print("-" * 100)
    print("[3] 凯利")
    print("      f* = p/a - q/b     = {:.4f} ({})   半凯利 = {}".format(
        k["f_star"], pct(k["f_star"], 1), pct(k["half_kelly_f"], 3)))
    print("      半凯利 log 增速效率 = {}".format(pct(k["half_kelly_log_growth_efficiency"], 1)))
    print("-" * 100)
    print("[4] 仓位表（精确数学，非模拟）")
    print("      {:>7} {:>8} {:>8} {:>16} {:>10} {:>9} {:>18}".format(
        "仓位", "赢乘数", "输乘数", "100局50W50L", "保本需正面", "亏钱概率", "1000局500W500L"))
    for row in d["kelly_table"]:
        w1000 = row["wealth_1000_exact_split"]
        s1000 = "$0.00" if w1000 < 0.01 else money(w1000)
        print("      {:>7} {:>8.4f} {:>8.4f} {:>16} {:>10} {:>9} {:>18}".format(
            pct(row["f"], 3), row["win_mult"], row["loss_mult"],
            money(row["wealth_100_exact_split"]), row["break_even_heads"],
            pct(row["p_lose_money_100"], 1), s1000))
    print("-" * 100)
    row1 = d["kelly_table"][0]
    print(f"[5] 满仓补充口径: 亏超 90% 需正面 <= {row1['heads_to_lose_over_90pct']} (概率 "
          f"{pct(row1['p_lose_over_90pct_100'], 1)}) · 追平集合平均需正面 >= "
          f"{row1['heads_to_beat_ensemble_avg']} (概率 {pct(row1['p_beat_ensemble_avg_100'], 1)})")
    mi = d["misestimate"]
    print("-" * 100)
    print("[6] 三点误判陷阱（真实胜率 47%）: 真实均值 {}（仍为正）· 真实凯利 {}".format(
        pct(mi["true_arithmetic_mean"]), pct(mi["true_kelly_f"], 1)))
    print("      1000 局 470W/530L: 25% 仓 -> {}   12.5% 仓 -> {}".format(
        money(mi["bet_full_kelly_25pct"]), money(mi["bet_half_kelly_12_5pct"])))
    rc = d["recovery"]
    print("-" * 100)
    print("[7] 回本阶梯")
    for row in rc["ladder"]:
        print(f"      -{row['loss'] * 100:>5.0f}%  ->  +{row['gain_needed'] * 100:>10.1f}%")
    print("      满仓终值 {} (-{:.2f}%) -> 回本需 +{:,.0f}% ({:.1f}x)".format(
        money(rc["all_in_final"]), rc["all_in_loss_frac"] * 100,
        rc["all_in_gain_needed"] * 100, rc["all_in_multiple_needed"]))
    et = d["etf"]
    print("-" * 100)
    print("[8] 杠杆 ETF 压力测试（假设情景）")
    print("      2 日 +-20%: 1x -> {} ({})   3x -> {} ({})   差 {:.1f} 倍".format(
        money(et["two_day"]["index_1x_final"]), pct(et["two_day"]["index_1x_mult"] - 1, 1),
        money(et["two_day"]["etf_3x_final"]), pct(et["two_day"]["etf_3x_mult"] - 1, 1),
        et["two_day"]["loss_ratio"]))
    print("      100 日 +-10% 交替: 1x -> {} ({})   3x -> {} ({})".format(
        money(et["hundred_day_storm"]["index_1x_final"]),
        pct(et["hundred_day_storm"]["index_1x_mult"] - 1, 1),
        money(et["hundred_day_storm"]["etf_3x_final"]),
        pct(et["hundred_day_storm"]["etf_3x_mult"] - 1, 1)))
    pl = d["players"]
    bust = sum(1 for x in pl["finals"] if x < 1000)
    rich = sum(1 for x in pl["finals"] if x > 100000)
    print("-" * 100)
    print(f"[9] 100 名玩家模拟 (seed={pl['seed']}, 仅供画面): 破产(<$1,000) {bust} 人 · "
          f"暴富(>$100,000) {rich} 人")
    print("=" * 100)


def main(argv=None):
    ap = argparse.ArgumentParser(description="EP02 数学核验 + sim_data.json 导出")
    ap.add_argument("--out", default=DEFAULT_OUT, help="导出的 sim_data.json 路径")
    ap.add_argument("--check", action="store_true", help="只校验已存在的 sim_data.json")
    args = ap.parse_args(argv)
    data = compute()
    print_audit(data)
    lines, failed = assert_all(data)
    print(f"[断言] {len(lines)} 项检查，失败 {failed} 项")
    for ln in lines:
        if "[FAIL]" in ln:
            print(ln)
    if failed:
        print("[FAIL] 数学核验未通过")
        return 1
    print("[PASS] 数学核验全部通过")
    if args.check:
        if not os.path.exists(args.out):
            print(f"[FAIL] --check 需要已存在的 {args.out}")
            return 1
        with open(args.out, encoding="utf-8") as fh:
            on_disk = json.load(fh)
        same = on_disk == json.loads(json.dumps(data))
        print(f"[导出] {args.out} 与本次计算一致: {same}")
        return 0 if same else 1
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1, sort_keys=True)
    print(f"[导出] {args.out} ({os.path.getsize(args.out) / 1024.0:.1f} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
