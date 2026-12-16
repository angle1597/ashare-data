#!/usr/bin/env python3
"""HELPER 4921: W4 entry slippage 0/0.3/0.6/1.0%, h=1, base gap [-4%,-3%].
net=(exit/(entry*(1+slip)))*(1-cost)-1. Trials=4 slippage levels. formal_pass=0.
Auction fillability: no local historical 09:25 auction/unmatched volume -> HOLD, unverified.
Spec: ../SPEC_4920_4924.md
"""
import hashlib, math, os
import numpy as np, pandas as pd

PATH = "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
SLIPS = [0.0, 0.003, 0.006, 0.01]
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
    return float(eq.iloc[-1]), float((eq / eq.cummax() - 1).min()), len(daily)

def weekly_t(df, col):
    if len(df) == 0: return float("nan"), 0, float("nan")
    w = df.groupby("week")[col].mean(); n = len(w)
    if n < 2 or w.std(ddof=1) == 0: return float("nan"), n, float(w.mean()) if n else float("nan")
    return float(w.mean() / (w.std(ddof=1) / math.sqrt(n))), n, float(w.mean())

def fmt(x, p=4):
    return "nan" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.{p}f}"

def main():
    print(f"data={PATH}"); print(f"sha256={sha(PATH)}")
    df = pd.read_csv(PATH, usecols=["date","code","open","close","prev_close","isST"], dtype={"code": str})
    print(f"columns_daily={list(df.columns)}  # no auction_volume/unmatched fields")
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
    for k in (1, 2, 3): df[f"limit_m{k}"] = g["limit"].shift(k)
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
    df["exit_close"] = exit_close; df["defer"] = defer; df["exit_missing_or_ld"] = remaining
    df["ctrl_gross_i"] = closes[H] / df.open - 1

    print("FUNNEL")
    print(f"  all_rows={len(df)}")
    s1 = df[df.limit_m1 == True]; print(f"  t-1_limit_approx(>=9.8%)={len(s1)}")
    s2 = s1[(s1.limit_m2 == False) & (s1.limit_m3 == False)]; print(f"  +t-2_t-3_no_limit={len(s2)}")
    s3 = s2[s2.pos60_m1 <= 0.5]; print(f"  +pos60_m1<=0.5(NaN_dropped)={len(s3)}")
    s4 = s3[(s3.open_gap >= -0.04) & (s3.open_gap <= -0.03)]; print(f"  +open_gap_in_[-4%,-3%]={len(s4)}")
    s5 = s4[s4.isST == 0]; print(f"  +isST==0(fail_closed_missing)={len(s5)}")
    sig = s5[s5.open >= 3].copy(); print(f"  +open>=3_FINAL={len(sig)}")
    print(f"  ASSERT_FINAL_111: {len(sig)}"); assert len(sig) == 111

    elig = df[(df.isST == 0) & (df.open >= 3) & df.ctrl_gross_i.notna()]
    ctrl_by_date = elig.groupby("date")["ctrl_gross_i"].mean()

    tr = sig[sig.exit_close.notna()].copy()
    print(f"trades_with_exit={len(tr)} dropped_exit_ld_or_missing={int(sig.exit_missing_or_ld.sum())} "
          f"deferrals_gt0={int((tr.defer>0).sum())} max_defer={int(tr.defer.max())}")
    print(f"dates={tr.date.min().date()}..{tr.date.max().date()} signal_days={tr.date.nunique()} codes={tr.code.nunique()}")
    tr["week"] = tr.date.dt.strftime("%G-W%V")
    tr["ctrl"] = tr.date.map(ctrl_by_date)
    for slip in SLIPS:
        for c in COSTS:
            tr[f"net_s{slip}_c{c}"] = (tr.exit_close / (tr.open * (1 + slip))) * (1 - c) - 1

    print("\nAUCTION_FILLABILITY: HOLD/unverified - daily file has no 09:25 auction volume or unmatched volume; "
          "local helper-02-auction only 2026-12-11 13:29:15 test snapshot (unverified: auction_unmatched_volume, turnover_at_0930), "
          "not historical 09:25 panel. Open-price fill at any size NOT verified; slippage levels are scenarios, not measured fills.")

    for slip in SLIPS:
        col05 = f"net_s{slip}_c0.005"
        print(f"\nSLIP {slip*100:.1f}%")
        for c in COSTS:
            term, dd, nd = basket(tr, f"net_s{slip}_c{c}")
            print(f"  cost={c*100:.2f}% basket_terminal={fmt(term)} maxDD={fmt(dd)} basket_days={nd}")
        n05 = tr[col05]
        print(f"  per_trade_net(cost0.5%): mean={fmt(n05.mean())} median={fmt(n05.median())} "
              f"p10={fmt(n05.quantile(0.10))} p90={fmt(n05.quantile(0.90))} winrate={fmt((n05>0).mean())}")
        t, nw, wm = weekly_t(tr, col05)
        print(f"  weekly_t(cost0.5%): t={fmt(t,3)} n_weeks={nw} weekly_mean={fmt(wm)}")
        for label, sub in [("2024", tr[tr.date.dt.year == 2024]), ("2025-26", tr[tr.date.dt.year >= 2025]),
                           ("2025", tr[tr.date.dt.year == 2025]), ("2026", tr[tr.date.dt.year == 2026])]:
            term, dd, nd = basket(sub, col05)
            print(f"  seg_{label}: n={len(sub)} basket_term_cost0.5%={fmt(term)} maxDD={fmt(dd)} "
                  f"mean={fmt(sub[col05].mean()) if len(sub) else 'nan'} median={fmt(sub[col05].median()) if len(sub) else 'nan'}")
        tr["diff"] = tr[col05] - tr["ctrl"]
        dt_, dnw, dwm = weekly_t(tr, "diff")
        print(f"  control: eligible_mean_gross_open_t_to_close_t+1_no_defer_approx={fmt(tr['ctrl'].mean())} "
              f"mean_diff={fmt(tr['diff'].mean())} weekly_diff_t_approx={fmt(dt_,3)} n_weeks={dnw}")

    print("\nSUMMARY trials=4_slippage_levels h=1 formal_pass=0")
    print("slip | n | term_0.25% | term_0.5% | term_1% | maxDD_0.5% | mean0.5% | median0.5% | win | weekly_t | n_weeks | seg2024_term0.5% | seg2025-26_term0.5% | y2025_term | y2026_term")
    for slip in SLIPS:
        col05 = f"net_s{slip}_c0.005"
        terms = [basket(tr, f"net_s{slip}_c{c}")[0] for c in COSTS]
        dd = basket(tr, col05)[1]; t, nw, _ = weekly_t(tr, col05)
        seg = lambda sub: basket(sub, col05)[0]
        print(f"{slip*100:.1f}% | {len(tr)} | {fmt(terms[0])} | {fmt(terms[1])} | {fmt(terms[2])} | {fmt(dd)} | "
              f"{fmt(tr[col05].mean())} | {fmt(tr[col05].median())} | {fmt((tr[col05]>0).mean())} | {fmt(t,3)} | {nw} | "
              f"{fmt(seg(tr[tr.date.dt.year==2024]))} | {fmt(seg(tr[tr.date.dt.year>=2025]))} | "
              f"{fmt(seg(tr[tr.date.dt.year==2025]))} | {fmt(seg(tr[tr.date.dt.year==2026]))}")
    print("NOTE basket=per-entry-date equal-weight compound; overlapping holds => capital-reuse assumption, not single-stock sequential proof")
    print("NOTE true seal unverified (9.8% approx); delisted inclusion unverified; 2021-23 HOLD; rolling OOS HOLD; auction fillability HOLD")
    print("formal_pass=0")

if __name__ == "__main__":
    main()
