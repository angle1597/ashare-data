#!/usr/bin/env python3
"""HELPER 4918: W4 hold period h=1/2/3/5/10 grid. Trials=5. formal_pass=0.
Frozen W4 per SPEC_4915_4919.md; assert FINAL=111 for gap [-4%,-3%].
Exit close t+h; if limit-down approx (close/prev_close-1<=-9.8%) defer to next
non-limit-down close, max +5 trading days, count deferrals/drops.
Basket terminal: entry-date equal-weight mean net, compounded chronologically.
Overlapping holds => capital-reuse assumption, not single-stock sequential proof.
"""
import hashlib, math
import numpy as np, pandas as pd

DATA = "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
HS = [1, 2, 3, 5, 10]
COSTS = [0.0025, 0.005, 0.01]

h256 = hashlib.sha256(open(DATA, "rb").read()).hexdigest()
print(f"data={DATA}")
print(f"sha256={h256}")
df = pd.read_csv(DATA, usecols=["date","code","open","close","prev_close","isST"],
                 dtype={"code": str})
df["date"] = pd.to_datetime(df["date"])
df = df.sort_values(["code","date"]).reset_index(drop=True)
dup = int(df.duplicated(["code","date"]).sum())
print(f"rows={len(df)} codes={df.code.nunique()} range={df.date.min().date()}..{df.date.max().date()} dup_code_date={dup}")
print(f"isST_missing={int(df.isST.isna().sum())} isST_missing_range="
      f"{df.loc[df.isST.isna(),'date'].min()}..{df.loc[df.isST.isna(),'date'].max()}")

df["ret_c"] = df.close / df.prev_close - 1
df["is_lim"] = df.ret_c >= 0.098
df["is_limdown"] = df.ret_c <= -0.098
df["gap"] = df.open / df.prev_close - 1
g = df.groupby("code", sort=False)
roll_min = g["close"].transform(lambda s: s.rolling(60, min_periods=60).min())
roll_max = g["close"].transform(lambda s: s.rolling(60, min_periods=60).max())
df["pos60"] = (df.close - roll_min) / (roll_max - roll_min)
df["lim1"] = g["is_lim"].shift(1)
df["lim2"] = g["is_lim"].shift(2)
df["lim3"] = g["is_lim"].shift(3)
df["pos60_1"] = g["pos60"].shift(1)

# funnel (sequential)
m = pd.Series(True, index=df.index)
print(f"FUNNEL total_rows={len(df)}")
for name, cond in [
    ("t-1_limit_approx>=9.8%", df.lim1 == True),
    ("t-2_t-3_no_limit", (df.lim2 == False) & (df.lim3 == False)),
    ("pos60_t-1<=0.5", df.pos60_1 <= 0.5),
    ("gap_in_[-4%,-3%]", (df.gap >= -0.04) & (df.gap <= -0.03)),
    ("entry_isST==0_failclosed", df.isST == 0),
    ("entry_open>=3", df.open >= 3),
]:
    m = m & cond.fillna(False)
    print(f"FUNNEL after_{name}={int(m.sum())}")
sig = df[m].copy()
print(f"FINAL={len(sig)}")
assert len(sig) == 111, f"FINAL={len(sig)} != 111, frozen spec mismatch"
print(f"signal_dates={sig.date.nunique()} signal_range={sig.date.min().date()}..{sig.date.max().date()}")
print("signals_by_year=" + str(sig.date.dt.year.value_counts().sort_index().to_dict()))

# exit columns for all rows (needed for control too): close/limdown at t+k, k=1..15
g = df.groupby("code", sort=False)
for k in range(1, 16):
    df[f"close_p{k}"] = g["close"].shift(-k)
    df[f"ld_p{k}"] = g["is_limdown"].shift(-k)
sig = df.loc[sig.index].copy()

def basket(dates, rets):
    """entry-date equal-weight mean, compound; return terminal, maxDD, n_days"""
    s = pd.Series(rets, index=pd.DatetimeIndex(dates)).groupby(level=0).mean().sort_index()
    if len(s) == 0:
        return float("nan"), float("nan"), 0
    eq = (1 + s).cumprod()
    dd = eq / eq.cummax() - 1
    return float(eq.iloc[-1]), float(dd.min()), len(s)

def weekly_t(dates, rets):
    d = pd.DatetimeIndex(dates)
    wk = d.isocalendar().year.astype(str) + "-W" + d.isocalendar().week.astype(str).str.zfill(2)
    w = pd.Series(rets, index=wk).groupby(level=0).mean()
    n = len(w)
    if n < 2 or w.std(ddof=1) == 0 or pd.isna(w.std(ddof=1)):
        return float("nan"), n, float(w.mean()) if n else float("nan")
    return float(w.mean() / (w.std(ddof=1) / math.sqrt(n))), n, float(w.mean())

# control per entry date per h: eligible isST==0 & open>=3, gross open t -> close t+h
elig = (df.isST == 0) & (df.open >= 3)

print(f"\nTRIALS={len(HS)} (h grid pre-listed; neighborhood stability only, no best-pick) formal_pass=0")
for h in HS:
    # resolve exit with limit-down deferral, max +5
    exit_close, defer_days, dropped = [], [], 0
    for _, r in sig.iterrows():
        chosen, dd_ = None, 0
        for k in range(h, h + 6):
            c, ld = r[f"close_p{k}"], r[f"ld_p{k}"]
            if pd.isna(c):
                break
            if ld == True:
                dd_ += 1
                continue
            chosen = c
            break
        if chosen is None:
            dropped += 1
            exit_close.append(np.nan); defer_days.append(dd_)
        else:
            exit_close.append(chosen); defer_days.append(dd_)
    t = sig.copy()
    t["exit_close"] = exit_close; t["defer"] = defer_days
    t = t.dropna(subset=["exit_close"])
    n_deferred = int((t.defer > 0).sum()); tot_defer = int(t.defer.sum())
    gross = t.exit_close / t.open - 1
    print(f"\n=== h={h} n_trades={len(t)} dropped_no_exit_or_still_limdown={dropped} "
          f"deferred_trades={n_deferred} total_defer_days={tot_defer} max_defer={int(t.defer.max()) if len(t) else 0} ===")
    for cost in COSTS:
        net = (t.exit_close / t.open) * (1 - cost) - 1
        term, maxdd, ndays = basket(t.date, net.values)
        print(f"h={h} cost={cost:.4f} basket_terminal={term:.4f} maxDD={maxdd:.4f} entry_days={ndays} "
              f"pertrade_mean={net.mean():.4f} median={net.median():.4f} "
              f"p10={net.quantile(0.10):.4f} p90={net.quantile(0.90):.4f} winrate={(net>0).mean():.4f}")
    net5 = (t.exit_close / t.open) * (1 - 0.005) - 1
    wt, nwk, wmean = weekly_t(t.date, net5.values)
    print(f"h={h} cost=0.0050 weekly_t={wt:.3f} n_weeks={nwk} weekly_mean={wmean:.4f}")
    # segments + yearly (basket terminal @0.5%)
    for label, mask in [("2024", t.date.dt.year == 2024),
                        ("2025-26", t.date.dt.year >= 2025),
                        ("2024y", t.date.dt.year == 2024),
                        ("2025y", t.date.dt.year == 2025),
                        ("2026y", t.date.dt.year == 2026)]:
        sub = t[mask]; net_s = (sub.exit_close / sub.open) * 0.995 - 1
        term, maxdd, ndays = basket(sub.date, net_s.values)
        print(f"h={h} segment={label} n={len(sub)} basket_terminal_0.5%={term:.4f} maxDD={maxdd:.4f} "
              f"pertrade_mean_0.5%={net_s.mean() if len(sub) else float('nan'):.4f}")
    # control
    ctrl_ret = df[f"close_p{h}"] / df.open - 1
    ctrl_day = ctrl_ret[elig].groupby(df.date[elig]).mean()
    sig_counts = t.date.value_counts()
    common = sig_counts.index.intersection(ctrl_day.index)
    w_ctrl = float((ctrl_day[common] * sig_counts[common]).sum() / sig_counts[common].sum())
    # weekly diff approx: signal weekly mean net0.5 - control weekly (signal-weighted by day)
    d = pd.DatetimeIndex(t.date)
    wk = d.isocalendar().year.astype(str) + "-W" + d.isocalendar().week.astype(str).str.zfill(2)
    ctrl_for_trade = t.date.map(ctrl_day).values  # per-trade day control, weekly mean = signal-weighted
    diff = net5.values - ctrl_for_trade
    dt_, dnwk, dmean = weekly_t(t.date, diff)
    print(f"h={h} control_gross_mean_weighted={w_ctrl:.4f} signal_pertrade_mean_net0.5%={net5.mean():.4f} "
          f"diff_weekly_mean_approx={dmean:.4f} diff_weekly_t_approx={dt_:.3f} n_weeks={dnwk} "
          f"(control: eligible isST==0,open>=3 gross open->close t+h, no deferral, approx)")

print("\nNOTE overlapping holds => basket terminal assumes capital reuse across entry dates; "
      "not single-stock sequential proof. True seal unverified (limit approx by close). "
      "Delisted/survivorship unverified. 2021-23 segment impossible/HOLD (data from 2023-12-12); "
      "rolling OOS HOLD (params frozen earlier, ~3y, 2024 left-truncated by pos60). formal_pass=0.")
