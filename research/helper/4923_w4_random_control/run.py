#!/usr/bin/env python3
"""HELPER 4923: W4 random control.
Control pool per W4 signal date: open_gap in [-4%,-3%], isST==0, open>=3,
but NOT W4 prerequisite (t-1 limit approx AND t-2/t-3 no limit AND pos60_m1<=0.5).
Each signal day sample without replacement k=#W4 signals that day
(take all if pool<k), 1000 seeds (0..999). Compare per-trade mean and
basket terminal (0.5% cost, h=1, same limit-down deferral) vs W4 actual.
Trials=1 control design (1000 draws = distribution only). formal_pass=0.
Spec: ../SPEC_4920_4924.md
"""
import hashlib, math
import numpy as np, pandas as pd

PATH = "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
COSTS = [0.0025, 0.005, 0.01]
H = 1
N_DRAW = 1000

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    return h.hexdigest()

def basket(df, col):
    if len(df) == 0: return float("nan"), float("nan"), 0
    daily = df.groupby("date")[col].mean().sort_index()
    eq = (1 + daily).cumprod()
    return float(eq.iloc[-1]), float((eq / eq.cummax() - 1).min()), len(daily)

def weekly_t(df, col):
    if len(df) == 0: return float("nan"), 0, float("nan")
    w = df.groupby("week")[col].mean(); n = len(w)
    if n < 2 or w.std(ddof=1) == 0:
        return float("nan"), n, float(w.mean()) if n else float("nan")
    return float(w.mean() / (w.std(ddof=1) / math.sqrt(n))), n, float(w.mean())

def fmt(x, p=4):
    return "nan" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.{p}f}"

def dist_stats(name, arr, actual):
    arr = np.asarray(arr, dtype=float)
    pct_le = float((arr <= actual).mean() * 100)
    pct_ge = float((arr >= actual).mean() * 100)
    print(f"{name}: actual={fmt(actual)} ctrl_mean={fmt(arr.mean())} ctrl_median={fmt(np.median(arr))} "
          f"ctrl_sd={fmt(arr.std(ddof=1))} p5={fmt(np.quantile(arr,0.05))} p25={fmt(np.quantile(arr,0.25))} "
          f"p75={fmt(np.quantile(arr,0.75))} p95={fmt(np.quantile(arr,0.95))} "
          f"min={fmt(arr.min())} max={fmt(arr.max())}")
    print(f"{name}_percentile_of_actual: pct_ctrl_le_actual={fmt(pct_le,2)}% "
          f"empirical_p_ctrl_ge_actual={fmt(pct_ge,2)}% n_draws={len(arr)}")
    return pct_le

def main():
    print(f"data={PATH}\nsha256={sha(PATH)}")
    df = pd.read_csv(PATH, usecols=["date","code","open","close","prev_close","isST"],
                     dtype={"code": str})
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values(["code","date"]).reset_index(drop=True)
    print(f"rows={len(df)} codes={df.code.nunique()} range={df.date.min().date()}..{df.date.max().date()}")
    print(f"isST_missing={int(df.isST.isna().sum())} isST1={int((df.isST==1).sum())}")
    g = df.groupby("code", sort=False)
    df["ret_close"] = df.close / df.prev_close - 1
    df["limit"] = df.ret_close >= 0.098
    df["limit_down"] = df.ret_close <= -0.098
    roll_max = g["close"].transform(lambda s: s.rolling(60, min_periods=60).max())
    roll_min = g["close"].transform(lambda s: s.rolling(60, min_periods=60).min())
    df["pos60"] = (df.close - roll_min) / (roll_max - roll_min)
    for k in (1, 2, 3):
        df[f"limit_m{k}"] = g["limit"].shift(k)
    df["pos60_m1"] = g["pos60"].shift(1)
    df["open_gap"] = df.open / df.prev_close - 1
    closes = {k: g["close"].shift(-k) for k in range(H, H + 6)}
    lds = {k: g["limit_down"].shift(-k) for k in range(H, H + 6)}
    exit_close = pd.Series(np.nan, index=df.index, dtype=float)
    defer = pd.Series(0, index=df.index, dtype=float)
    remaining = pd.Series(True, index=df.index)
    for k in range(H, H + 6):
        take = remaining & closes[k].notna() & (lds[k] == False)
        exit_close[take] = closes[k][take]; defer[take] = k - H; remaining &= ~take
    df["exit_close"] = exit_close; df["defer"] = defer
    df["exit_missing_or_ld"] = remaining
    df["gross"] = df.exit_close / df.open - 1
    df["net_0.005"] = (1 + df.gross) * (1 - 0.005) - 1
    df["ctrl_gross_i"] = closes[H] / df.open - 1

    # W4 prerequisite (NaN pos60/limit history => prerequisite False)
    df["w4_prereq"] = ((df.limit_m1 == True) & (df.limit_m2 == False)
                       & (df.limit_m3 == False) & (df.pos60_m1 <= 0.5))
    in_band = (df.open_gap >= -0.04) & (df.open_gap <= -0.03)
    elig_band = in_band & (df.isST == 0) & (df.open >= 3)

    print("FUNNEL_W4")
    print(f"  all_rows={len(df)}")
    s1 = df[df.limit_m1 == True]; print(f"  t-1_limit_approx(>=9.8%)={len(s1)}")
    s2 = s1[(s1.limit_m2 == False) & (s1.limit_m3 == False)]
    print(f"  +t-2_t-3_no_limit={len(s2)}")
    s3 = s2[s2.pos60_m1 <= 0.5]; print(f"  +pos60_m1<=0.5(NaN_dropped)={len(s3)}")
    s4 = s3[in_band.loc[s3.index]]; print(f"  +open_gap_in_[-4%,-3%]={len(s4)}")
    s5 = s4[s4.isST == 0]; print(f"  +isST==0(fail_closed_missing)={len(s5)}")
    sig = s5[s5.open >= 3].copy(); print(f"  +open>=3_FINAL={len(sig)}")
    print(f"  ASSERT_FINAL_111: signals={len(sig)}")
    assert len(sig) == 111, f"W4 signals {len(sig)} != 111"
    tr = sig[sig.gross.notna()].copy()
    print(f"  trades_with_exit={len(tr)} dropped_exit_ld_or_missing={int(sig.exit_missing_or_ld.sum())} "
          f"deferrals_gt0={int((tr.defer>0).sum())} max_defer={int(tr.defer.max()) if len(tr) else 0}")
    tr["week"] = tr.date.dt.strftime("%G-W%V")
    for c in COSTS:
        tr[f"net_{c}"] = (1 + tr.gross) * (1 - c) - 1
    elig = df[(df.isST == 0) & (df.open >= 3) & df.ctrl_gross_i.notna()]
    ctrl_by_date = elig.groupby("date")["ctrl_gross_i"].mean()
    tr["ctrl"] = tr.date.map(ctrl_by_date)
    tr["diff"] = tr["net_0.005"] - tr["ctrl"]

    print(f"\nW4 dates={tr.date.min().date()}..{tr.date.max().date()} signal_days={tr.date.nunique()} codes={tr.code.nunique()}")
    for c in COSTS:
        term, dd, nd = basket(tr, f"net_{c}")
        print(f"  cost={c*100:.2f}% basket_terminal={fmt(term)} maxDD={fmt(dd)} basket_days={nd}")
    n05 = tr["net_0.005"]
    print(f"  per_trade_net0.5%: mean={fmt(n05.mean())} median={fmt(n05.median())} "
          f"p10={fmt(n05.quantile(0.10))} p90={fmt(n05.quantile(0.90))} winrate={fmt((n05>0).mean())}")
    t, nw, wm = weekly_t(tr, "net_0.005")
    print(f"  weekly_t_net0.5%: t={fmt(t,3)} n_weeks={nw} weekly_mean={fmt(wm)}")
    for label, sub in [("2024", tr[tr.date.dt.year == 2024]),
                       ("2025-26", tr[tr.date.dt.year >= 2025]),
                       ("2025", tr[tr.date.dt.year == 2025]),
                       ("2026", tr[tr.date.dt.year == 2026])]:
        term, dd, nd = basket(sub, "net_0.005")
        print(f"  seg_{label}: n={len(sub)} basket_term_0.5%={fmt(term)} maxDD={fmt(dd)} "
              f"mean_net0.5%={fmt(sub['net_0.005'].mean()) if len(sub) else 'nan'} "
              f"median={fmt(sub['net_0.005'].median()) if len(sub) else 'nan'}")
    dt_, dnw, dwm = weekly_t(tr, "diff")
    print(f"  control_eligible: mean_gross_open_t_to_close_t+1_no_defer_approx={fmt(tr['ctrl'].mean())} "
          f"mean_diff={fmt(tr['diff'].mean())} weekly_diff_t_approx={fmt(dt_,3)} n_weeks={dnw} weekly_diff_mean={fmt(dwm)}")

    # ---- random control pool on signal dates ----
    sig_dates = sorted(tr.date.unique())
    k_by_date = tr.groupby("date").size()
    pool_all = df[elig_band & (~df.w4_prereq) & df.date.isin(sig_dates)].copy()
    pool = pool_all[pool_all.gross.notna()].copy()  # effective pool: usable exit
    print(f"\nRANDOM_CONTROL pool_raw_on_signal_days={len(pool_all)} "
          f"pool_exit_available={len(pool)} pool_no_exit_dropped={len(pool_all)-len(pool)} "
          f"pool_deferrals_gt0={int((pool.defer>0).sum())}")
    print(f"  pool_pos60_m1_NaN={int(pool.pos60_m1.isna().sum())} "
          f"pool_t-1_limit={int((pool.limit_m1==True).sum())} "
          f"(prereq fails on at least one leg; NaN pos60 counts as not-satisfying)")
    pool_by_date = {d: grp["net_0.005"].to_numpy(dtype=float)
                    for d, grp in pool.groupby("date")}
    sizes, ks, short_days, zero_days, short_slots = [], [], 0, 0, 0
    for d in sig_dates:
        k = int(k_by_date.loc[d]); sz = len(pool_by_date.get(d, []))
        sizes.append(sz); ks.append(k)
        if sz < k: short_days += 1; short_slots += k - sz
        if sz == 0: zero_days += 1
    sizes = np.array(sizes); ks = np.array(ks)
    print(f"  signal_days={len(sig_dates)} k_per_day: total={ks.sum()} min={ks.min()} "
          f"median={np.median(ks):.1f} mean={ks.mean():.4f} max={ks.max()}")
    print(f"  pool_per_day(exit_avail): min={sizes.min()} p25={np.quantile(sizes,0.25):.1f} "
          f"median={np.median(sizes):.1f} mean={sizes.mean():.4f} p75={np.quantile(sizes,0.75):.1f} max={sizes.max()}")
    print(f"  pool_lt_k_days(抽不满)={short_days} pool_zero_days={zero_days} shortfall_slots={short_slots}")
    # also raw-pool shortfall for transparency
    raw_sizes = pool_all.groupby("date").size()
    raw_short = sum(1 for d in sig_dates if int(raw_sizes.get(d, 0)) < int(k_by_date.loc[d]))
    print(f"  pool_raw_lt_k_days={raw_short}")
    print(f"  pool_all_trades_net0.5%: mean={fmt(pool['net_0.005'].mean())} "
          f"median={fmt(pool['net_0.005'].median())} winrate={fmt((pool['net_0.005']>0).mean())} n={len(pool)}")

    actual_mean = float(n05.mean())
    actual_term, actual_dd, _ = basket(tr, "net_0.005")
    draw_means, draw_terms, draw_ns = [], [], []
    date_list = list(sig_dates)
    for seed in range(N_DRAW):
        rng = np.random.default_rng(seed)
        day_means, all_vals = [], []
        for d in date_list:
            arr = pool_by_date.get(d, np.empty(0))
            k = int(k_by_date.loc[d])
            if len(arr) == 0:
                continue
            take = arr if len(arr) <= k else rng.choice(arr, size=k, replace=False)
            day_means.append(take.mean()); all_vals.append(take)
        vals = np.concatenate(all_vals) if all_vals else np.empty(0)
        draw_means.append(vals.mean() if len(vals) else np.nan)
        draw_terms.append(float(np.prod(1 + np.array(day_means))) if day_means else np.nan)
        draw_ns.append(len(vals))
    draw_means = np.array(draw_means); draw_terms = np.array(draw_terms); draw_ns = np.array(draw_ns)
    print(f"\nDRAWS n={N_DRAW} seeds=0..999 trades_per_draw: min={draw_ns.min()} max={draw_ns.max()} "
          f"(W4 trades={len(tr)}; shortfall from 抽不满 days)")
    dist_stats("per_trade_mean_net0.5%", draw_means, actual_mean)
    dist_stats("basket_terminal_net0.5%", draw_terms, actual_term)
    print(f"ctrl_basket_terminal_gt1_share={fmt(float((draw_terms>1).mean()*100),2)}% "
          f"ctrl_mean_gt0_share={fmt(float((draw_means>0).mean()*100),2)}%")
    print("\nNOTE basket=per-entry-date equal-weight compound; overlapping holds => capital-reuse assumption, not single-stock sequential proof")
    print("NOTE control matches entry date + low-open band + isST/open filters only; it does NOT match pos60/limit history beyond excluding full W4 prereq")
    print("NOTE true seal unverified (9.8% approx); delisted inclusion unverified; 2021-23 segment HOLD (data from 2023-12-12); rolling OOS HOLD")
    print("trials=1_control_design (1000 draws = distribution only)")
    print("formal_pass=0")

if __name__ == "__main__":
    main()
