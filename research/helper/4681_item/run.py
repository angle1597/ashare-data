"""4681 随机选股同数量对照1000次分布与分位（本地子样本）。

对象 W4 池同 4668：前一日涨停(close>=prev_close*1.098)、前2/3日无涨停、
gap=open/prev_close-1 in [-0.04,-0.03]、rp60<=0.5、open>=3、isST==0
（NaN fail-closed 剔除），开盘买、次日收盘卖(T+1)，扣0.5%。

随机对照：每笔 W4 交易，在其同入场日合格股池中随机抽 1 只（排除该笔自身代码），
同口径收益（开盘买次日收盘卖扣0.5%）；合格 = isST==0、open>=3、非封死代理
（open < prev_close*1.098，即开盘未封涨停价；真封板状态本地无数据，未核实）、
次日收盘存在。同日多笔各自独立有放回抽样。每轮抽 n 只取净均值，共1000轮，固定种子。
报随机净均值分布 p5/p25/p50/p75/p95，及 W4 均值所处分位与经验 p
（经验p = (随机均值>=W4均值次数+1)/(1000+1)，单侧）。
"""
import os

import numpy as np
import pandas as pd

DATA = os.environ.get(
    "ASHARE_DAILY",
    "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz",
)
SEED = 4681
REPS = 1000
COST = 0.005


def main():
    if not os.path.exists(DATA):
        print("HOLD data_missing=" + DATA + " formal_pass=0")
        raise SystemExit(0)
    df = pd.read_csv(
        DATA,
        usecols=["date", "code", "open", "close", "prev_close", "isST"],
        dtype={"code": str},
    )
    df = df.sort_values(["code", "date"]).reset_index(drop=True)
    g = df.groupby("code")
    df["lu"] = (df["close"] >= df["prev_close"] * 1.098).astype(int)
    df["lu1"] = g["lu"].shift(1)
    df["lu2"] = g["lu"].shift(2)
    df["lu3"] = g["lu"].shift(3)
    df["gap"] = df["open"] / df["prev_close"] - 1
    df["cmin60"] = g["close"].transform(lambda s: s.shift(1).rolling(60).min())
    df["cmax60"] = g["close"].transform(lambda s: s.shift(1).rolling(60).max())
    df["cprev"] = g["close"].shift(1)
    df["rp60"] = (df["cprev"] - df["cmin60"]) / (df["cmax60"] - df["cmin60"])
    df["exit1"] = g["close"].shift(-1)
    df["ret_net"] = df["exit1"] / df["open"] - 1 - COST
    is_st0 = df["isST"].astype(str).isin(["0", "0.0"])
    print(f"universe_codes={df.code.nunique()} dates={df.date.min()}..{df.date.max()} rows={len(df)}")
    print(f"isST_nan_rows={int(df['isST'].isna().sum())} fail_closed_excluded")
    print("note=local_subset_only_not_2021_full sealed_limitup_proxy_open_lt_prevclose_x1.098_unverified")

    # W4 池（同4668）
    m_w4 = (
        (df.lu1 == 1) & (df.lu2 == 0) & (df.lu3 == 0)
        & (df.gap >= -0.04) & (df.gap <= -0.03) & (df.rp60 <= 0.5)
        & (df.open >= 3) & is_st0
    )
    w4 = df[m_w4 & df.ret_net.notna()].copy()
    n = len(w4)
    w4_mean = w4.ret_net.mean()
    print(f"w4_n={n} w4_mean_net={w4_mean:.4%} w4_median_net={w4.ret_net.median():.4%} "
          f"w4_win={(w4.ret_net > 0).mean():.3f} entry_dates={w4.date.nunique()}")

    # 同日合格池：isST==0、open>=3、非封死代理、次日收盘存在
    m_pool = (
        is_st0 & (df.open >= 3) & (df.open < df.prev_close * 1.098)
        & df.ret_net.notna() & (df.prev_close > 0)
    )
    pool = df[m_pool]
    pools = {d: (sub.code.to_numpy(), sub.ret_net.to_numpy())
             for d, sub in pool.groupby("date")}
    pool_sizes = [len(pools[d][0]) for d in w4.date]
    print(f"pool_size_per_entry min={min(pool_sizes)} median={int(np.median(pool_sizes))} max={max(pool_sizes)}")

    # 1000 轮：每笔独立抽1只（排除自身代码；池中剔除后索引映射）
    rng = np.random.default_rng(SEED)
    draws = np.empty((REPS, n))
    for j, (d, code) in enumerate(zip(w4.date, w4.code)):
        codes, rets = pools[d]
        keep = codes != code
        rets_ex = rets[keep]
        idx = rng.integers(0, len(rets_ex), size=REPS)
        draws[:, j] = rets_ex[idx]
    rand_means = draws.mean(axis=1)

    qs = {q: float(np.quantile(rand_means, q / 100)) for q in (5, 25, 50, 75, 95)}
    for q, v in qs.items():
        print(f"rand_mean_p{q}={v:.4%}")
    print(f"rand_mean_of_means={rand_means.mean():.4%} rand_mean_sd={rand_means.std(ddof=1):.4%} "
          f"rand_mean_min={rand_means.min():.4%} rand_mean_max={rand_means.max():.4%}")
    pct = float((rand_means < w4_mean).mean() * 100)
    ge = int((rand_means >= w4_mean).sum())
    emp_p = (ge + 1) / (REPS + 1)
    print(f"w4_mean_percentile={pct:.1f} rand_ge_w4_count={ge}/{REPS} empirical_p_one_sided={emp_p:.4f}")
    print(f"diff_w4_minus_rand_median={w4_mean - qs[50]:.4%} diff_w4_minus_rand_mean={w4_mean - rand_means.mean():.4%}")
    # 逐年 W4 均值（附带，供报告逐年列）
    w4["year"] = w4.date.astype(str).str[:4]
    for y, sub in w4.groupby("year"):
        print(f"w4_year={y} n={len(sub)} mean_net={sub.ret_net.mean():.4%} median_net={sub.ret_net.median():.4%}")
    print(f"seed={SEED} reps={REPS} trial_cells_this_run=1 formal_pass=0 observation_only_W4_previously_failed_split_half")


if __name__ == "__main__":
    main()
