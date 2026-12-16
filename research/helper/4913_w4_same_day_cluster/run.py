#!/usr/bin/env python3
"""HELPER 4913 W4 same-day cluster count only (续4908信号111个).
No returns, no tuning, definition frozen = 4908.
W4: t-1 limit-up approx close/prev_close-1>=9.8% (true seal unverified),
t-2,t-3 no limit-up, 60d relative position at t-1 <=0.5,
entry t open/prev_close-1 in [-4%,-3%].
Exclude entry isST==1, isST missing fail-closed, entry open<3.
Assert FINAL == 111 else HOLD.
Cluster: group final signals by entry date; dist of signals/day (1/2/3+),
multi-signal days count/share, by year. Count only.
"""
import hashlib, pathlib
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
roll_max = g["close"].transform(lambda s: s.rolling(60, min_periods=60).max())
roll_min = g["close"].transform(lambda s: s.rolling(60, min_periods=60).min())
df["pos60"] = (df.close - roll_min) / (roll_max - roll_min)
for c, n in [("limit",1),("limit",2),("limit",3),("pos60",1),("close",1)]:
    df[f"{c}_m{n}"] = g[c].shift(n)
df["open_gap"] = df.open/df.prev_close - 1
df["has_next"] = g["date"].shift(-1).notna()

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
for k,v in f.items(): print("funnel", k, v)

print("ASSERT_FINAL_111", len(sig), "==", 111, len(sig)==111)
assert len(sig) == 111, f"HOLD: FINAL={len(sig)} != 111 (4908), do not fabricate"

sig["year"] = sig.date.dt.year
print("\nby_year_signals")
print(sig.groupby("year").size().to_string())
print("signal date range", sig.date.min().date(), sig.date.max().date())
mid = sig.date.min() + (sig.date.max()-sig.date.min())/2
print("midpoint", mid.date(), "seg1 <=mid", int((sig.date<=mid).sum()), "seg2 >mid", int((sig.date>mid).sum()))

# --- same-day cluster ---
per_day = sig.groupby("date").size().rename("n").reset_index()
per_day["year"] = per_day.date.dt.year
total_sig = len(sig); total_days = len(per_day)
print("\ncluster_total")
print("total_signals", total_sig)
print("signal_days_distinct_entry_dates", total_days)
print("mean_signals_per_signal_day", f"{total_sig/total_days:.4f}")
print("max_signals_one_day", int(per_day.n.max()))

# distribution exact n, and 1/2/3+
print("\ndist_exact_n_per_day (days, signals_in_them)")
for n, days in per_day.n.value_counts().sort_index().items():
    print(f"n={n} days={days} signals={n*days} day_share={days/total_days:.4f} signal_share={n*days/total_sig:.4f}")
for label, mask in [("1", per_day.n==1), ("2", per_day.n==2), ("3+", per_day.n>=3)]:
    d = int(mask.sum()); s = int(per_day.loc[mask,"n"].sum())
    print(f"bucket_{label} days={d} day_share={d/total_days:.4f} signals={s} signal_share={s/total_sig:.4f}")

multi = per_day[per_day.n>=2]
print("\nmulti_signal_days")
print("multi_days_n>=2", len(multi), "day_share", f"{len(multi)/total_days:.4f}")
print("signals_on_multi_days", int(multi.n.sum()), "signal_share", f"{multi.n.sum()/total_sig:.4f}")
print("single_days", int((per_day.n==1).sum()), "signals_on_single_days", int((per_day.n==1).sum()))

# excess / effective independent days if one pick per day
print("excess_signals_beyond_first_per_day", total_sig-total_days)
print("if_one_pick_per_signal_day_max_picks", total_days)

# by year cluster
print("\nby_year_cluster")
td = df.groupby(df.date.dt.year).date.nunique()
print("trading_days_by_year"); print(td.to_string())
for y in sorted(sig.year.unique()):
    pd_y = per_day[per_day.year==y]; sig_y = int((sig.year==y).sum()); days_y=len(pd_y)
    d1=int((pd_y.n==1).sum()); d2=int((pd_y.n==2).sum()); d3=int((pd_y.n>=3).sum())
    s_multi=int(pd_y.loc[pd_y.n>=2,"n"].sum()); multi_y=int((pd_y.n>=2).sum())
    print(f"year {y} signals={sig_y} signal_days={days_y} trading_days={int(td[y])} "
          f"signal_day_share_of_trading={days_y/int(td[y]):.4f} mean_per_signal_day={sig_y/days_y:.4f} max_n={int(pd_y.n.max())} "
          f"days_1={d1} days_2={d2} days_3plus={d3} multi_days={multi_y} multi_day_share={multi_y/days_y:.4f} "
          f"signals_on_multi={s_multi} multi_signal_share={s_multi/sig_y:.4f} excess={sig_y-days_y}")

# list multi days
print("\nmulti_day_list date n codes")
for _, r in multi.sort_values("date").iterrows():
    codes = sorted(sig[sig.date==r.date].code.tolist())
    print(r.date.date(), int(r.n), ",".join(codes))

# segments cluster
for label, mask_sig, mask_day in [
    ("seg1_le_mid", sig.date<=mid, per_day.date<=mid),
    ("seg2_gt_mid", sig.date>mid, per_day.date>mid)]:
    s=int(mask_sig.sum()); d=int(mask_day.sum()); m=int((per_day.loc[mask_day,"n"]>=2).sum())
    sm=int(per_day.loc[mask_day & (per_day.n>=2),"n"].sum()) if d else 0
    print(f"{label} signals={s} signal_days={d} mean={s/d:.4f} multi_days={m} multi_day_share={m/d:.4f} signals_on_multi={sm} share={sm/s:.4f}")

# consecutive / gap context (count only): signal days spacing in calendar days
per_day_sorted = per_day.sort_values("date")
gaps = per_day_sorted.date.diff().dt.days.dropna()
print("\ncalendar_gap_days_between_signal_days describe")
print(gaps.describe().to_string())
print("gap==1 (consecutive calendar)", int((gaps==1).sum()), "gap<=3", int((gaps<=3).sum()), "of", len(gaps))

print("unique codes", sig.code.nunique(), "max signals one code", int(sig.groupby('code').size().max()))
print("formal_pass=0 no_returns_tested count_only")
