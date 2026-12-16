#!/usr/bin/env python3
"""HELPER 4920: W4 pos60 threshold neighbourhood 0.3/0.4/0.5(base)/0.6/0.7, h=1.
Nested samples (each threshold includes all lower). Gap fixed [-4%,-3%] incl.
Trials=5 thresholds. No picking best threshold to revive. formal_pass=0.
Spec: ../SPEC_4920_4924.md
"""
import hashlib, math
import numpy as np, pandas as pd

PATH = "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
THRESHOLDS = [0.3, 0.4, 0.5, 0.6, 0.7]
COSTS = [0.0025, 0.005, 0.01]
H = 1

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    return h.hexdigest()

def basket(df, col):
    if len(df) == 0: return float("nan"), float("nan"), 0
    daily = df.groupby("date")[col].mean().sort_index()
    eq = (1 + daily).cumprod()
    dd = (eq / eq.cummax() - 1).min()
    return float(eq.iloc[-1]), float(dd), len(daily)

def weekly_t(df, col):
    if len(df) == 0: return float("nan"), 0, float("nan")
    w = df.groupby("week")[col].mean()
    n = len(w)
    if n < 2 or w.std(ddof=1) == 0: return float("nan"), n, float(w.mean()) if n else float("nan")
    return float(w.mean() / (w.std(ddof=1) / math.sqrt(n))), n, float(w.mean())

def fmt(x, p=4):
    return "nan" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.{p}f}"

def main():
    print(f"data={PATH}")
    print(f"sha256={sha(PATH)}")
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
        exit_close[take] = closes[k][take]
        defer[take] = k - H
        remaining &= ~take
    df["exit_close"] = exit_close
    df["defer"] = defer
    df["exit_missing_or_ld"] = remaining
    df["gross"] = df.exit_close / df.open - 1
    df["ctrl_gross_i"] = closes[H] / df.open - 1

    print("FUNNEL (pre-pos stages, then per-threshold)")
    print(f"  all_rows={len(df)}")
    s1 = df[df.limit_m1 == True]; print(f"  t-1_limit_approx(>=9.8%)={len(s1)}")
    s2 = s1[(s1.limit_m2 == False) & (s1.limit_m3 == False)]
    print(f"  +t-2_t-3_no_limit={len(s2)}")
    s_gap = s2[(s2.open_gap >= -0.04) & (s2.open_gap <= -0.03)]
    print(f"  +open_gap_in_[-4%,-3%]_incl={len(s_gap)}")
    s_is = s_gap[s_gap.isST == 0]
    print(f"  +isST==0(fail_closed_missing)={len(s_is)}")
    s_pre = s_is[s_is.open >= 3]
    print(f"  +open>=3={len(s_pre)}")
    print(f"  pos60_m1_nan_in_pre={int(s_pre.pos60_m1.isna().sum())} (dropped at every threshold)")
    for th in THRESHOLDS:
        print(f"  pos60_m1<={th}: n={int((s_pre.pos60_m1 <= th).sum())}")

    elig = df[(df.isST == 0) & (df.open >= 3) & df.ctrl_gross_i.notna()]
    ctrl_by_date = elig.groupby("date")["ctrl_gross_i"].mean()

    results = {}
    for th in THRESHOLDS:
        name = f"pos<={th}" + ("_BASE" if th == 0.5 else "")
        sig = s_pre[s_pre.pos60_m1 <= th].copy()
        n_sig = len(sig)
        dropped_exit = int(sig.exit_missing_or_ld.sum())
        tr = sig[sig.gross.notna()].copy()
        tr["week"] = tr.date.dt.strftime("%G-W%V")
        for c in COSTS:
            tr[f"net_{c}"] = (1 + tr.gross) * (1 - c) - 1
        tr["ctrl"] = tr.date.map(ctrl_by_date)
        tr["diff"] = tr["net_0.005"] - tr["ctrl"]
        tr.attrs["n_signals"] = n_sig
        results[th] = tr
        print(f"\nTHRESHOLD {name} signals={n_sig} trades_with_exit={len(tr)} "
              f"dropped_exit_ld_or_missing={dropped_exit} deferrals_gt0={int((tr.defer>0).sum())} "
              f"max_defer={int(tr.defer.max()) if len(tr) else 0}")
        if th == 0.5:
            print(f"  ASSERT_BASE_111: signals={n_sig}")
            assert n_sig == 111, f"BASE signals {n_sig} != 111"
        if len(tr) == 0:
            print("  EMPTY"); continue
        print(f"  dates={tr.date.min().date()}..{tr.date.max().date()} signal_days={tr.date.nunique()} codes={tr.code.nunique()}")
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
        ctrl_w = float(tr["ctrl"].mean())
        dt_, dnw, dwm = weekly_t(tr, "diff")
        print(f"  control: eligible_mean_gross_open_t_to_close_t+1_no_defer_approx={fmt(ctrl_w)} "
              f"signal_mean_net0.5%={fmt(n05.mean())} mean_diff={fmt(tr['diff'].mean())} "
              f"weekly_diff_t_approx={fmt(dt_,3)} n_weeks={dnw} weekly_diff_mean={fmt(dwm)}")

    # nested monotonicity check (descriptive, no best-picking)
    print("\nMONOTONICITY (nested thresholds, descriptive only)")
    means = [results[th]["net_0.005"].mean() if len(results[th]) else float("nan") for th in THRESHOLDS]
    terms05 = [basket(results[th], "net_0.005")[0] for th in THRESHOLDS]
    ns = [len(results[th]) for th in THRESHOLDS]
    print(f"  n_by_threshold={ns} strictly_increasing={all(ns[i]<ns[i+1] for i in range(len(ns)-1))}")
    print(f"  mean_net0.5%_by_threshold={[fmt(m) for m in means]}")
    print(f"  mean_monotone_nonincreasing={all(means[i]>=means[i+1] for i in range(len(means)-1))} "
          f"mean_monotone_nondecreasing={all(means[i]<=means[i+1] for i in range(len(means)-1))}")
    print(f"  basket_term0.5%_by_threshold={[fmt(t) for t in terms05]}")
    print(f"  term_monotone_nonincreasing={all(terms05[i]>=terms05[i+1] for i in range(len(terms05)-1))} "
          f"term_monotone_nondecreasing={all(terms05[i]<=terms05[i+1] for i in range(len(terms05)-1))}")
    # incremental slices decomposition (not extra trials; explains nested moves)
    print("INCREMENTAL_SLICES (decomposition of nested samples, not extra trials, not for picking)")
    prev = None
    wide = results[0.7]
    bounds = [(None,0.3),(0.3,0.4),(0.4,0.5),(0.5,0.6),(0.6,0.7)]
    for lo, hi in bounds:
        if lo is None:
            sub = wide[wide.pos60_m1 <= hi]; label = f"pos<={hi}"
        else:
            sub = wide[(wide.pos60_m1 > lo) & (wide.pos60_m1 <= hi)]; label = f"({lo},{hi}]"
        if len(sub):
            print(f"  slice {label}: n={len(sub)} mean_net0.5%={fmt(sub['net_0.005'].mean())} "
                  f"median={fmt(sub['net_0.005'].median())} winrate={fmt((sub['net_0.005']>0).mean())}")
        else:
            print(f"  slice {label}: n=0")

    print("\nSUMMARY trials=5_thresholds h=1 formal_pass=0")
    print("threshold | n_signals | n_trades | term_0.25% | term_0.5% | term_1% | maxDD_0.5% | mean0.5% | median0.5% | win | weekly_t | n_weeks | seg2024_term | seg2025-26_term | ctrl | mean_diff")
    for th in THRESHOLDS:
        tr = results[th]
        label = f"pos<={th}" + ("_BASE" if th == 0.5 else "")
        if len(tr) == 0:
            print(f"{label} | 0 | 0 | nan"); continue
        terms = [basket(tr, f"net_{c}")[0] for c in COSTS]
        dd = basket(tr, "net_0.005")[1]
        t, nw, _ = weekly_t(tr, "net_0.005")
        t24 = basket(tr[tr.date.dt.year == 2024], "net_0.005")[0]
        t2526 = basket(tr[tr.date.dt.year >= 2025], "net_0.005")[0]
        print(f"{label} | {tr.attrs.get('n_signals', len(tr))} | {len(tr)} | {fmt(terms[0])} | {fmt(terms[1])} | {fmt(terms[2])} | {fmt(dd)} | "
              f"{fmt(tr['net_0.005'].mean())} | {fmt(tr['net_0.005'].median())} | {fmt((tr['net_0.005']>0).mean())} | "
              f"{fmt(t,3)} | {nw} | {fmt(t24)} | {fmt(t2526)} | {fmt(tr['ctrl'].mean())} | {fmt(tr['diff'].mean())}")
    print("NOTE basket=per-entry-date equal-weight compound; overlapping holds => capital-reuse assumption, not single-stock sequential proof")
    print("NOTE nested thresholds share trades; cross-threshold comparisons are not independent; no best threshold selected")
    print("NOTE true seal unverified (9.8% approx); delisted inclusion unverified; 2021-23 segment HOLD (data from 2023-12-12); rolling OOS HOLD")
    print("formal_pass=0")

if __name__ == "__main__":
    main()
