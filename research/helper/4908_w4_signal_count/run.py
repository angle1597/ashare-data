#!/usr/bin/env python3
"""HELPER 4908 W4 signal count only. No returns, no tuning.
W4: t-1 limit-up approx close/prev_close-1>=9.8% (true seal unverified),
t-2,t-3 no limit-up, 60d relative position at t-1 <=0.5
  pos=(close[t-1]-min(close[t-60..t-1]))/(max-min),
entry day t open/prev_close-1 in [-4%,-3%].
Exclude entry-day isST==1, isST missing fail-closed, entry open<3.
Executable proxy only: volume>0, amount>0, next trading row exists (T+1 exit possible).
"""
import hashlib, pathlib
import numpy as np, pandas as pd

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
# 60d rolling incl current row, per code
roll_max = g["close"].transform(lambda s: s.rolling(60, min_periods=60).max())
roll_min = g["close"].transform(lambda s: s.rolling(60, min_periods=60).min())
df["pos60"] = (df.close - roll_min) / (roll_max - roll_min)
# shift features to entry day t: t-1 is shift1 etc.
for c, n in [("limit",1),("limit",2),("limit",3),("pos60",1),("close",1)]:
    df[f"{c}_m{n}"] = g[c].shift(n)
df["open_gap"] = df.open/df.prev_close - 1
df["has_next"] = g["date"].shift(-1).notna()

# funnel (entry-day rows)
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

sig["year"] = sig.date.dt.year
print("\nby_year")
print(sig.groupby("year").size().to_string())
# two segments: split at midpoint calendar date of signal range; also recent segment 2026
if len(sig):
    mid = sig.date.min() + (sig.date.max()-sig.date.min())/2
    print("signal date range", sig.date.min().date(), sig.date.max().date(), "midpoint", mid.date())
    print("seg1 <=mid", int((sig.date<=mid).sum()), "seg2 >mid", int((sig.date>mid).sum()))
    print("2026 signals", int((sig.year==2026).sum()), "2025", int((sig.year==2025).sum()), "2024", int((sig.year==2024).sum()))
    print("last 20 signal dates counts")
    print(sig.groupby(sig.date.dt.date).size().tail(20).to_string())
    print("signals per month tail 18")
    print(sig.groupby(sig.date.dt.to_period("M")).size().tail(18).to_string())
    # executable proxy
    print("\nexecutable_proxy")
    print("volume>0", int((sig.volume>0).sum()), "/", len(sig))
    print("amount>0", int((sig.amount>0).sum()), "/", len(sig))
    print("has_next_row_T+1exit", int(sig.has_next.sum()), "/", len(sig))
    print("all_proxy_ok", int(((sig.volume>0)&(sig.amount>0)&sig.has_next).sum()), "/", len(sig))
    print("by_year_proxy_ok")
    sig["proxy_ok"] = (sig.volume>0)&(sig.amount>0)&sig.has_next
    print(sig.groupby("year").proxy_ok.agg(["sum","count"]).to_string())
    print("unique codes", sig.code.nunique(), "max signals one code", int(sig.groupby('code').size().max()))
    print("open_gap describe"); print(sig.open_gap.describe().to_string())
    print("pos60_m1 describe"); print(sig.pos60_m1.describe().to_string())
    # trading days denominator per year (distinct dates in df)
    td = df.groupby(df.date.dt.year).date.nunique()
    print("trading_days_by_year"); print(td.to_string())
    for y in sorted(sig.year.unique()):
        print(f"signals_per_trading_day {y} { (sig.year==y).sum()/td[y]:.3f}")
print("formal_pass=0 no_returns_tested")
