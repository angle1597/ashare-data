#!/usr/bin/env python3
"""HELPER 4922: W4 single-signal capacity estimate only (trials=0).
Frozen W4 per SPEC_4920_4924.md, assert FINAL=111, gap [-4%,-3%].
Capacity = 1%/2%/5% of amount at t-1 (known pre-entry) and t (full-day, ex-post).
No returns computed (P2 return cells HOLD). formal_pass=0.
Auction-volume share unverified: entry is at open, full-day amount overstates
auction capacity; no 09:25 auction panel in this dataset.
"""
import hashlib, numpy as np, pandas as pd
from pathlib import Path

DATA = Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
print("sha256", hashlib.sha256(DATA.read_bytes()).hexdigest())
df = pd.read_csv(DATA, dtype={"code": str}, parse_dates=["date"],
                 usecols=["date", "code", "open", "close", "amount", "prev_close", "isST"])
print(f"rows={len(df)} codes={df.code.nunique()} {df.date.min().date()}..{df.date.max().date()} isST_missing={df.isST.isna().sum()}")

# --- amount missing in whole dataset ---
miss = df.amount.isna()
print(f"amount_missing_total={int(miss.sum())} frac={miss.mean():.6f} amount_zero={int((df.amount==0).sum())} amount_negative={int((df.amount<0).sum())}")
if miss.any():
    md = df.loc[miss, "date"]
    print(f"amount_missing_date_range={md.min().date()}..{md.max().date()} missing_dates={md.nunique()}")
    by_date = df.groupby("date").amount.apply(lambda s: s.isna().sum())
    totals = df.groupby("date").size()
    full = by_date[by_date == totals]
    sporadic = by_date[(by_date > 0) & (by_date < totals)]
    print(f"amount_full_missing_dates={len(full)} rows={int(full.sum())} "
          f"range={full.index.min().date()}..{full.index.max().date() if len(full) else 'NA'}")
    for d, c in full.items():
        print(f"  full_missing {d.date()}: {int(c)}/{int(totals[d])}")
    print(f"amount_sporadic_missing_dates={len(sporadic)} rows={int(sporadic.sum())} "
          f"max_per_date={int(sporadic.max()) if len(sporadic) else 0}")
    print("amount_missing_by_year:")
    print(df.assign(y=df.date.dt.year).groupby("y").amount.apply(lambda s: f"missing={int(s.isna().sum())}/{len(s)}").to_string())

df = df.sort_values(["code", "date"]).reset_index(drop=True)
g = df.groupby("code", sort=False)
df["ret_c"] = df.close / df.prev_close - 1
df["limit"] = df.ret_c >= 0.098
roll = g["close"].rolling(60, min_periods=60)
mn = roll.min().reset_index(level=0, drop=True); mx = roll.max().reset_index(level=0, drop=True)
df["pos60"] = (df.close - mn) / (mx - mn)
for k in (1, 2, 3):
    df[f"limit_m{k}"] = g["limit"].shift(k)
df["pos60_m1"] = g["pos60"].shift(1)
df["amount_m1"] = g["amount"].shift(1)
df["date_m1"] = g["date"].shift(1)
df["gap"] = df.open / df.prev_close - 1

steps = [
    ("all_rows", pd.Series(True, index=df.index)),
    ("t-1_limit_approx>=9.8%", df.limit_m1 == True),
    ("t-2_no_limit", df.limit_m2 == False),
    ("t-3_no_limit", df.limit_m3 == False),
    ("pos60_t-1<=0.5(NaN dropped)", df.pos60_m1 <= 0.5),
    ("gap_in[-4%,-3%]", df.gap.between(-0.04, -0.03)),
    ("entry_isST==0(missing fail-closed)", df.isST == 0),
    ("entry_open>=3", df.open >= 3),
]
mask = pd.Series(True, index=df.index)
for name, cond in steps:
    mask &= cond.fillna(False)
    print(f"funnel {name}: {int(mask.sum())}")
sig = df[mask].copy()
sig["year"] = sig.date.dt.year
print(f"FINAL={len(sig)} signal_days={sig.date.nunique()} signals_per_day_max={sig.groupby('date').size().max()}")
print("signals_by_year:", sig.groupby("year").size().to_dict())
_iso = sig.date.dt.isocalendar()
print(f"independent_iso_weeks={(_iso.year.astype(str)+'-'+_iso.week.astype(str)).nunique()}")
assert len(sig) == 111, f"FINAL {len(sig)} != 111"

# --- signal amount missing ---
for col, lab in [("amount_m1", "t-1"), ("amount", "t")]:
    m = sig[col].isna()
    print(f"signal_amount_missing {lab}: {int(m.sum())}/{len(sig)} zero={int((sig[col]==0).sum())}")
    if m.any():
        print("  missing signals:", ", ".join(f"{d.date()}:{c}" for d, c in zip(sig.loc[m, 'date'], sig.loc[m, 'code'])))
print(f"signal_amount_missing_both={int((sig.amount_m1.isna() & sig.amount.isna()).sum())} either={int((sig.amount_m1.isna() | sig.amount.isna()).sum())}")

def stats(s):
    s = s.dropna()
    if len(s) == 0:
        return "n=0 NA"
    return (f"n={len(s)} median={s.median()/1e4:.2f} p10={s.quantile(0.10)/1e4:.2f} "
            f"p90={s.quantile(0.90)/1e4:.2f} min={s.min()/1e4:.2f} max={s.max()/1e4:.2f} (wan_yuan)")

for col, lab in [("amount_m1", "t-1 amount (known pre-entry)"), ("amount", "t amount (full-day ex-post, not known at open)")]:
    print(f"\n== {lab} ==")
    print(f" amount itself ALL: {stats(sig[col])}")
    for pct in (0.01, 0.02, 0.05):
        print(f" capacity {pct*100:g}% ALL: {stats(sig[col]*pct)}")
        # descriptive: share where capacity covers 1 wan paper account
        cap = (sig[col]*pct).dropna()
        print(f"   cap>=1wan: {int((cap>=10000).sum())}/{len(cap)} cap>=10wan: {int((cap>=100000).sum())}/{len(cap)} cap>=100wan: {int((cap>=1000000).sum())}/{len(cap)}")
    for y in sorted(sig.year.unique()):
        sub = sig[sig.year == y]
        print(f" year {y} signals={len(sub)} amount: {stats(sub[col])}")
        for pct in (0.01, 0.02, 0.05):
            print(f"  year {y} capacity {pct*100:g}%: {stats(sub[col]*pct)}")

# smallest-capacity signals (descriptive, t-1 basis)
small = sig.nsmallest(5, "amount_m1")[["date", "code", "open", "amount_m1", "amount"]]
print("\nsmallest t-1 amount signals:")
for r in small.itertuples():
    print(f"  {r.date.date()} {r.code} open={r.open} amount_m1={r.amount_m1/1e4:.2f}wan amount_t={r.amount/1e4:.2f}wan cap1%_m1={r.amount_m1*0.01/1e4:.2f}wan")

print("\nnotes: auction share of amount unverified (no 09:25 panel); t amount is full-day ex-post;")
print("1/2/5% are hypothetical participation caps, not measured slippage/impact.")
print("trials=0 (capacity estimate only, no return test)")
print("formal_pass=0")
