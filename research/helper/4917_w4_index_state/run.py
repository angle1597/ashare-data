#!/usr/bin/env python3
"""HELPER 4917 W4 signal-day index state (diagnostic only, lookahead).

W4 frozen (4908/4913, assert FINAL=111): entry t open gap [-4%,-3%];
t-1 limit approx close/prev_close-1>=9.8% (true seal unverified);
t-2,t-3 no limit; pos60 at t-1 <=0.5 (60d, min_periods=60, NaN dropped);
entry isST==0 (missing fail-closed), open>=3.
Index day return (entry day t): equal-weight mean of close/prev_close-1
over eligible mainboard isST==0 that day. Bins: <-1%, [-1,0), [0,1), >=1%.
WARNING: entry-day index CLOSE return is unknown at entry open; bins are
lookahead diagnostic correlation only, NOT a tradable filter.
Return h=1: entry open t, exit close t+1 per code; if exit day limit-down
approx close/prev_close-1<=-9.8%, defer to next non-limit-down close,
max +5 trading days, count deferrals/drops.
Net=(exit/entry)*(1-cost)-1, costs 0.25/0.5/1%.
Basket: group by entry date, equal-weight mean net, compound chronologically.
Weekly t: ISO week of entry, weekly mean net(0.5%).
Control: per entry date, eligible (isST==0, open>=3) mean gross open t ->
close t+1 (no deferral, approx), weighted by signals that day.
Trials = 4 bins. formal_pass=0.
"""
import hashlib, pathlib
import numpy as np
import pandas as pd

SRC = pathlib.Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
print("src", SRC)
print("sha256", hashlib.sha256(SRC.read_bytes()).hexdigest())
df = pd.read_csv(SRC, dtype={"code": str}, parse_dates=["date"],
                 usecols=["date","code","open","high","low","close","volume","amount","prev_close","isST"])
print("rows", len(df), "codes", df.code.nunique(), "date", df.date.min().date(), df.date.max().date())
print("isST missing rows", int(df.isST.isna().sum()), "isST=1 rows", int((df.isST==1).sum()))
miss = df[df.isST.isna()]
if len(miss): print("isST missing date range", miss.date.min().date(), miss.date.max().date(), "dates", miss.date.nunique())

df = df.sort_values(["code","date"]).reset_index(drop=True)
g = df.groupby("code", sort=False)
df["ret_close"] = df.close/df.prev_close - 1
df["limit"] = df.ret_close >= 0.098
df["limit_down"] = df.ret_close <= -0.098
roll_max = g["close"].transform(lambda s: s.rolling(60, min_periods=60).max())
roll_min = g["close"].transform(lambda s: s.rolling(60, min_periods=60).min())
df["pos60"] = (df.close - roll_min) / (roll_max - roll_min)
for c, n in [("limit",1),("limit",2),("limit",3),("pos60",1)]:
    df[f"{c}_m{n}"] = g[c].shift(n)
df["open_gap"] = df.open/df.prev_close - 1

# exit fields h=1 with limit-down deferral up to +5: need close/ld at t+1..t+6
for k in range(1, 7):
    df[f"close_p{k}"] = g["close"].shift(-k)
    df[f"ld_p{k}"] = g["limit_down"].shift(-k)
    df[f"date_p{k}"] = g["date"].shift(-k)
# control gross open t -> close t+1
df["ctrl_ret"] = df["close_p1"]/df["open"] - 1

# --- index: entry-day equal-weight close return, isST==0 ---
elig_idx = df[(df.isST == 0) & df.ret_close.notna() & np.isfinite(df.ret_close)]
idx = elig_idx.groupby("date").ret_close.agg(["mean","count"]).rename(
    columns={"mean":"idx_ret","count":"idx_n"}).reset_index()
print("\nindex eligible rows", len(elig_idx), "index dates", len(idx),
      "idx_n min/med/max", int(idx.idx_n.min()), float(idx.idx_n.median()), int(idx.idx_n.max()))
print("index ret describe"); print(idx.idx_ret.describe().to_string())

# --- control per date: isST==0, open>=3, gross open->close t+1 ---
elig_ctrl = df[(df.isST == 0) & (df.open >= 3) & df.ctrl_ret.notna() & np.isfinite(df.ctrl_ret)]
ctrl = elig_ctrl.groupby("date").ctrl_ret.agg(["mean","count"]).rename(
    columns={"mean":"ctrl_ret_day","count":"ctrl_n"}).reset_index()
print("control eligible rows", len(elig_ctrl), "control dates", len(ctrl),
      "ctrl_n min/med/max", int(ctrl.ctrl_n.min()), float(ctrl.ctrl_n.median()), int(ctrl.ctrl_n.max()))

# --- W4 funnel ---
f = {}
f["entry_rows_total"] = len(df)
s1 = df[df.limit_m1 == True]; f["t-1_limit_approx"] = len(s1)
s2 = s1[(s1.limit_m2 == False) & (s1.limit_m3 == False)]; f["+t-2_t-3_no_limit"] = len(s2)
s3 = s2[s2.pos60_m1 <= 0.5]; f["+pos60_m1<=0.5 (NaN pos dropped)"] = len(s3)
f["  pos60_m1 NaN among s2"] = int(s2.pos60_m1.isna().sum())
s4 = s3[(s3.open_gap >= -0.04) & (s3.open_gap <= -0.03)]; f["+open_gap[-4%,-3%]"] = len(s4)
f["  isST missing among s4 (fail-closed drop)"] = int(s4.isST.isna().sum())
f["  isST==1 among s4 (drop)"] = int((s4.isST==1).sum())
s5 = s4[s4.isST == 0]; f["+isST==0"] = len(s5)
f["  open<3 among s5 (drop)"] = int((s5.open < 3).sum())
sig = s5[s5.open >= 3].copy(); f["FINAL_signals_open>=3"] = len(sig)
for k, v in f.items(): print("funnel", k, v)
print("ASSERT_FINAL_111", len(sig), "==", 111, len(sig) == 111)
assert len(sig) == 111, f"HOLD: FINAL={len(sig)} != 111 (4908/4913), do not fabricate"

# --- exit h=1 with deferral ---
def exit_price(r):
    # first k in 1..6 with close present and not limit-down; k=1 normal, k>1 deferred
    # max +5 deferral days beyond t+1 => k<=6
    for k in range(1, 7):
        c = r[f"close_p{k}"]; ld = r[f"ld_p{k}"]
        if pd.notna(c):
            if ld == True and k < 6:
                continue
            if ld == True and k == 6:
                return np.nan, k, "drop_still_limit_down_at_+5"
            return c, k, ("deferred" if k > 1 else "normal")
    return np.nan, 0, "drop_no_exit_row"

res = sig.apply(exit_price, axis=1, result_type="expand")
sig["exit_close"] = res[0].astype(float); sig["exit_k"] = res[1].astype(int); sig["exit_kind"] = res[2]
print("\nexit_kind counts"); print(sig.exit_kind.value_counts().to_string())
print("deferrals", int((sig.exit_kind == "deferred").sum()),
      "drops", int(sig.exit_kind.str.startswith("drop").sum()))
tr = sig[sig.exit_close.notna()].copy()
print("trades_with_exit", len(tr), "of signals", len(sig))
tr["gross"] = tr.exit_close/tr.open - 1
for c in (0.0025, 0.005, 0.01):
    tr[f"net_{c}"] = (tr.exit_close/tr.open)*(1-c) - 1
tr = tr.merge(idx, on="date", how="left").merge(ctrl, on="date", how="left")
print("trades missing idx_ret", int(tr.idx_ret.isna().sum()),
      "missing ctrl", int(tr.ctrl_ret_day.isna().sum()))
assert tr.idx_ret.notna().all(), "HOLD: signal day without index return"

def bin_label(x):
    if x < -0.01: return "A_<-1%"
    if x < 0: return "B_[-1,0)"
    if x < 0.01: return "C_[0,1)"
    return "D_>=1%"
tr["bin"] = tr.idx_ret.apply(bin_label)
tr["year"] = tr.date.dt.year
iso = tr.date.dt.isocalendar()
tr["week"] = iso.year.astype(str) + "-W" + iso.week.astype(str).str.zfill(2)
print("signal/trade date range", tr.date.min().date(), tr.date.max().date(),
      "signal_days", tr.date.nunique(), "weeks", tr.week.nunique())
print("idx_ret at signal days describe"); print(tr.drop_duplicates("date").idx_ret.describe().to_string())
print("corr idx_ret vs net_0.005 pearson", f"{tr.idx_ret.corr(tr['net_0.005']):.4f}",
      "spearman", f"{tr.idx_ret.corr(tr['net_0.005'], method='spearman'):.4f}",
      "n", len(tr), "(diagnostic, lookahead)")

def basket(sub, col):
    if len(sub) == 0: return np.nan, np.nan, 0
    daily = sub.groupby("date")[col].mean().sort_index()
    curve = (1+daily).cumprod()
    dd = (curve/curve.cummax() - 1).min()
    return float(curve.iloc[-1]), float(dd), len(daily)

def weekly_t(sub, col):
    if len(sub) == 0: return np.nan, 0, np.nan
    w = sub.groupby("week")[col].mean()
    if len(w) < 2 or w.std(ddof=1) == 0: return np.nan, len(w), float(w.mean()) if len(w) else np.nan
    return float(w.mean()/(w.std(ddof=1)/np.sqrt(len(w)))), len(w), float(w.mean())

def summarize(label, sub):
    n = len(sub)
    if n == 0:
        print(f"{label} n=0"); return
    net = sub["net_0.005"]
    terms = {c: basket(sub, f"net_{c}") for c in (0.0025, 0.005, 0.01)}
    t, nw, wm = weekly_t(sub, "net_0.005")
    # control: signal-weighted mean of ctrl_ret_day; weekly diff t
    ctrl_w = float(sub.ctrl_ret_day.mean()) if sub.ctrl_ret_day.notna().all() else np.nan
    sub2 = sub.assign(diff=sub["net_0.005"] - sub.ctrl_ret_day)
    dt, dnw, dwm = weekly_t(sub2, "diff")
    print(f"{label} n={n} share={n/len(tr):.4f} days={sub.date.nunique()} weeks={nw} "
          f"idx_ret_mean={sub.idx_ret.mean():.4%} idx_ret_med={sub.idx_ret.median():.4%} "
          f"net05_mean={net.mean():.4%} med={net.median():.4%} win={(net>0).mean():.4f} "
          f"p10={net.quantile(0.10):.4%} p90={net.quantile(0.90):.4%} "
          f"basket_025={terms[0.0025][0]:.4f} basket_05={terms[0.005][0]:.4f} basket_10={terms[0.01][0]:.4f} "
          f"maxDD_05={terms[0.005][1]:.4%} weekly_mean05={wm:.4%} weekly_t={t:.4f} "
          f"ctrl_gross_sigweighted={ctrl_w:.4%} diff_mean={sub2['diff'].mean():.4%} "
          f"weekly_diff_mean={dwm:.4%} weekly_diff_t={dt:.4f} deferrals={int((sub.exit_kind=='deferred').sum())}")

print("\n== overall ==")
summarize("ALL", tr)
print("\n== bins (trials=4, lookahead diagnostic) ==")
for b in ["A_<-1%", "B_[-1,0)", "C_[0,1)", "D_>=1%"]:
    summarize(b, tr[tr.bin == b])

print("\n== segments 2024 vs 2025-26 (2021-23 HOLD, data from 2023-12-12) ==")
for label, sub in [("2024", tr[tr.year == 2024]), ("2025-26", tr[tr.year >= 2025])]:
    summarize("SEG_"+label, sub)
    for b in ["A_<-1%", "B_[-1,0)", "C_[0,1)", "D_>=1%"]:
        summarize(f"SEG_{label}_{b}", sub[sub.bin == b])

print("\n== yearly ==")
for y in sorted(tr.year.unique()):
    summarize(f"YEAR_{y}", tr[tr.year == y])
    for b in ["A_<-1%", "B_[-1,0)", "C_[0,1)", "D_>=1%"]:
        summarize(f"YEAR_{y}_{b}", tr[(tr.year == y) & (tr.bin == b)])

print("\nbin_x_year counts")
print(pd.crosstab(tr.bin, tr.year, margins=True).to_string())
print("\nbin counts by signal day (distinct dates)")
print(tr.groupby("bin").date.nunique().to_string())
# same-day: bins are per-date, so all signals same day share bin; check
print("dates with >1 bin (must be 0)", int((tr.groupby('date').bin.nunique() > 1).sum()))

print("\ntrials=4 bins; formal_pass=0; lookahead: entry-day index close unknown at open, not tradable filter")
