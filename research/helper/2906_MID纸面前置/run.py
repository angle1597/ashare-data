"""2906 2899 paper pre-launch TO daily-source verification checklist (measure only).

No paper queue started, no returns computed. Measures local panel turnover:
coverage by year/source, missing segments (dates with zero finite TO),
recent-day detail, unit magnitude, zero/negative/>100 counts, and implied
float shares = volume/(TO/100) day-to-day jump share as a caliber-consistency
proxy. 14:30 availability of any future daily source is NOT measured here
(no live source probed) -> reported as unverified in report.md.
formal_pass=0.
"""
import os
import numpy as np
import pandas as pd

PANEL = os.path.expanduser(
    "~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
df = pd.read_csv(PANEL, usecols=["date", "symbol", "volume", "turnover", "source"])
df["fin"] = np.isfinite(df["turnover"])
print(f"PANEL rows={len(df)} dates={df.date.min()}..{df.date.max()} "
      f"ndates={df.date.nunique()} symbols={df.symbol.nunique()}")
print(f"TO finite={int(df.fin.sum())} blank={int((~df.fin).sum())} "
      f"finite_rate={df.fin.mean():.4%}")
fin_dates = df.loc[df.fin, "date"]
print(f"TO finite date range {fin_dates.min()}..{fin_dates.max()} "
      f"ndates_with_finite={fin_dates.nunique()}")

print("\nBY_YEAR")
for y, g in df.groupby(df.date.str[:4]):
    print(f"  {y} rows={len(g)} finite={int(g.fin.sum())} rate={g.fin.mean():.4%} "
          f"dates={g.date.nunique()}")

print("\nBY_SOURCE")
for s, g in df.groupby("source", dropna=False):
    fd = g.loc[g.fin, "date"]
    print(f"  {s} rows={len(g)} finite={int(g.fin.sum())} rate={g.fin.mean():.4%} "
          f"dates={g.date.min()}..{g.date.max()} "
          f"finite_dates={(fd.min()+'..'+fd.max()) if len(fd) else 'NONE'}")

print("\nMISSING_SEGMENTS (dates with zero finite TO)")
per_day = df.groupby("date").agg(rows=("fin", "size"), finite=("fin", "sum"))
zero_days = per_day[per_day.finite == 0]
print(f"  zero_finite_days={len(zero_days)}")
for d, r in zero_days.iterrows():
    print(f"  {d} rows={int(r.rows)} finite=0")
low = per_day[(per_day.finite > 0) & (per_day.finite / per_day.rows < 0.95)]
print(f"  low_coverage_days(<95%, excl zero)={len(low)}")
for d, r in low.iterrows():
    print(f"  {d} rows={int(r.rows)} finite={int(r.finite)} rate={r.finite/r.rows:.2%}")

print("\nRECENT_15_DATES")
for d, r in per_day.tail(15).iterrows():
    src = ",".join(sorted(df.loc[df.date == d, "source"].dropna().unique()))
    print(f"  {d} rows={int(r.rows)} finite={int(r.finite)} "
          f"rate={r.finite/r.rows:.2%} source={src}")

to = df.loc[df.fin, "turnover"]
print("\nUNIT_MAGNITUDE (finite TO)")
qs = [0, .01, .1, .25, .5, .75, .9, .99, .999, 1.0]
print("  " + " ".join(f"p{int(q*1000)/10:g}={to.quantile(q):.4f}" for q in qs))
print(f"  zero={int((to == 0).sum())} negative={int((to < 0).sum())} "
      f"gt20={int((to > 20).sum())} gt100={int((to > 100).sum())} "
      f"share_in_(0,20]={((to > 0) & (to <= 20)).mean():.4%}")

traded = df[df.volume > 0]
print(f"\nTRADED_ROWS volume>0: rows={len(traded)} TO finite rate={traded.fin.mean():.4%}")
zero_vol = df[~(df.volume > 0)]
print(f"NON_TRADED_ROWS volume<=0/NaN: rows={len(zero_vol)} TO finite={int(zero_vol.fin.sum())}")

# implied float shares consistency proxy: float = volume / (TO/100)
d2 = df[df.fin & (df.turnover > 0) & (df.volume > 0)].copy()
d2["implied_float"] = d2.volume / (d2.turnover / 100.0)
d2 = d2.sort_values(["symbol", "date"])
prev = d2.groupby("symbol")["implied_float"].shift(1)
prev_date_gap = d2.groupby("symbol")["date"].shift(1)
chg = (d2.implied_float / prev - 1).abs()
chg = chg[np.isfinite(chg)]
print(f"\nIMPLIED_FLOAT jumps: pairs={len(chg)} median_abs_chg={chg.median():.4%} "
      f"p90={chg.quantile(.9):.4%} p99={chg.quantile(.99):.4%}")
for th in (0.01, 0.05, 0.20, 0.50):
    print(f"  abs_chg>{th:.0%}: {int((chg > th).sum())} ({(chg > th).mean():.4%})")
# recent-year only
d2["chg"] = (d2.implied_float / prev - 1).abs()
for y in ("2024", "2025", "2026"):
    c = d2.loc[d2.date.str.startswith(y), "chg"].dropna()
    print(f"  {y} pairs={len(c)} median={c.median():.4%} gt20%={(c > .2).mean():.4%}")

print("\nVERDICT checklist inputs only; paper NOT started; formal_pass=0")
print("DONE")
