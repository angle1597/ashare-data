"""657 W4 same-day equal-weight body decomposition. Reuse 635 build_w4 (220 events, adj caliber)
exactly as 647/652. Anchor: day-EW net@0.5% must reproduce +0.883% (652 exact +0.882558%).
Decompose day-EW (entry-date group mean, then mean over days) by year / two segments /
delete-best-5-days (global and within-segment). Descriptive only, no param scan, no 442 change.
Paper only."""
import os, gc, datetime as dt
import numpy as np, pandas as pd

src = open(os.path.expanduser("~/workspace/helper635_636/635_run.py")).read()
exec(src.split("# ---- 635 appended")[0])  # defines build_w4/build_cold only
df, O_, C_, days = build_w4(); gc.collect()
assert len(df) == 220, len(df)
df["net"] = df.gross - 0.005
df["year"] = df.entry_date.str[:4].astype(int)
day = df.groupby("entry_date").agg(n=("net","size"), m=("net","mean"), g=("gross","mean")).reset_index()
day["year"] = day.entry_date.str[:4].astype(int)
dew = day.m.mean()
print(f"ANCHOR n_events={len(df)} entry_days={len(day)} event_net005_mean={df.net.mean()*100:+.6f}% dayEW_net005={dew*100:+.6f}% rounds={dew*100:+.3f}% ref652=+0.882558% diff_pp={(dew-0.00882558)*100:+.6f}")
assert abs(dew*100 - 0.883) < 0.0005, "dayEW anchor mismatch -> 未核实"
print(f"RANGE entry {df.entry_date.min()}..{df.entry_date.max()} signal {df.signal_date.min()}..{df.signal_date.max()} defer_gt0={int((df.defer>0).sum())}")
print(f"DAY_N_DIST " + " ".join(f"n={k}:{v}d" for k,v in day.n.value_counts().sort_index().items()))

def wk_t(dates, vals):
    wk = {}
    for dte, v in zip(dates, vals):
        y, w, _ = dt.date.fromisoformat(dte).isocalendar(); wk.setdefault((y, w), []).append(v)
    m = np.array([np.mean(v) for _, v in sorted(wk.items())])
    if len(m) < 2 or m.std(ddof=1) == 0: return float("nan"), len(m)
    return float(m.mean()/(m.std(ddof=1)/np.sqrt(len(m)))), len(m)

def summ(lab, dsub, esub):
    if len(dsub) == 0:
        print(f"{lab} days=0 events=0"); return
    t, nw = wk_t(dsub.entry_date, dsub.m.values)
    print(f"{lab} days={len(dsub)} events={len(esub)} dayEW={dsub.m.mean()*100:+.4f}% day_med={dsub.m.median()*100:+.4f}% "
          f"pos_days={(dsub.m>0).mean()*100:.1f}% event_mean={esub.net.mean()*100:+.4f}% win={(esub.net>0).mean()*100:.1f}% "
          f"weekly_t_dayEW={t:+.3f} weeks={nw} sum_daymeans_pp={dsub.m.sum()*100:+.4f}")

print("== SEGMENTS dayEW (net@0.5%) ==")
summ("ALL", day, df)
summ("SEG 2021-23", day[day.year<=2023], df[df.year<=2023])
summ("SEG 2024-26", day[day.year>=2024], df[df.year>=2024])
print("== YEARLY ==")
for y in sorted(day.year.unique()):
    summ(f"YEAR {y}", day[day.year==y], df[df.year==y])

print("== DELETE BEST 5 DAYS (global, by day mean) ==")
best5 = day.nlargest(5, "m")
for _, r in best5.iterrows():
    print(f"BESTDAY {r.entry_date} n={int(r.n)} daymean={r.m*100:+.4f}%")
print(f"BEST5 sum_pp={best5.m.sum()*100:+.4f} share_of_total_sum={best5.m.sum()/day.m.sum()*100:.2f}%")
keep = day[~day.entry_date.isin(best5.entry_date)]
summ("ALL_ex_best5days", keep, df[~df.entry_date.isin(best5.entry_date)])
summ("SEG2021-23_ex_globalbest5", keep[keep.year<=2023], df[(df.year<=2023)&(~df.entry_date.isin(best5.entry_date))])
summ("SEG2024-26_ex_globalbest5", keep[keep.year>=2024], df[(df.year>=2024)&(~df.entry_date.isin(best5.entry_date))])
for y in sorted(day.year.unique()):
    summ(f"YEAR{y}_ex_globalbest5", keep[keep.year==y], df[(df.year==y)&(~df.entry_date.isin(best5.entry_date))])
print("== DELETE BEST 5 DAYS WITHIN SEGMENT ==")
for lab, m in [("2021-23", day.year<=2023), ("2024-26", day.year>=2024)]:
    sub = day[m]; b = sub.nlargest(5, "m"); k = sub[~sub.entry_date.isin(b.entry_date)]
    print(f"WITHIN {lab} best5_dates={list(b.entry_date)} best5_sum_pp={b.m.sum()*100:+.4f} share={b.m.sum()/sub.m.sum()*100:.2f}% " if sub.m.sum()!=0 else f"WITHIN {lab}")
    summ(f"SEG{lab}_ex_ownbest5", k, df[df.entry_date.isin(k.entry_date)])
# delete best5 within each year (descriptive)
for y in sorted(day.year.unique()):
    sub = day[day.year==y]; b = sub.nlargest(min(5,len(sub)), "m"); k = sub[~sub.entry_date.isin(b.entry_date)]
    if len(k): print(f"YEAR{y}_ex_ownbest5 days={len(k)} dayEW={k.m.mean()*100:+.4f}% (best5_sum_pp={b.m.sum()*100:+.4f})")

print("== COSTS three columns ==")
for c in (0.0025, 0.005, 0.01):
    print(f"COST {c*100:.2f}% event_mean={(df.gross.mean()-c)*100:+.4f}% dayEW={(day.g.mean()-c)*100:+.4f}% "
          f"dayEW_2021-23={(day[day.year<=2023].g.mean()-c)*100:+.4f}% dayEW_2024-26={(day[day.year>=2024].g.mean()-c)*100:+.4f}%")
print(f"EVENT_NET005 med={df.net.median()*100:+.4f}% p10={df.net.quantile(.1)*100:+.4f}% p90={df.net.quantile(.9)*100:+.4f}% win={(df.net>0).mean()*100:.1f}%")
print(f"DAYMEAN_NET005 med={day.m.median()*100:+.4f}% p10={day.m.quantile(.1)*100:+.4f}% p90={day.m.quantile(.9)*100:+.4f}% sd={day.m.std()*100:.4f}pp SE={day.m.std()/np.sqrt(len(day))*100:.4f}pp")
# compounded day-EW curve (full allocation each signal day; descriptive, not a portfolio claim)
for lab, dsub in [("ALL",day),("2021-23",day[day.year<=2023]),("2024-26",day[day.year>=2024]),("ALL_ex_best5",keep)]:
    curve = np.cumprod(1+dsub.m.values); peak = np.maximum.accumulate(curve)
    print(f"CURVE {lab} terminal={curve[-1]:.4f}x MDD={(curve/peak-1).min()*100:.2f}% days={len(dsub)}")
t,nw = wk_t(day.entry_date, day.m.values); print(f"WEEKLY_T dayEW t={t:+.3f} weeks={nw}")
t,nw = wk_t(df.entry_date, df.net.values); print(f"WEEKLY_T event t={t:+.3f} weeks={nw}")

# bench excess (652 caliber: main-board EW approx from cache_full5_9y)
W = os.path.expanduser("~/workspace/18w-work")
d9 = np.load(f"{W}/data/cache_full5_9y.npz", allow_pickle=False)
C9 = d9["C"].astype(float); V9 = d9["V"].astype(float)
days9 = [str(x)[:10] for x in d9["days"]]; syms9 = [str(s) for s in d9["syms"]]
main9 = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms9])
traded9 = np.isfinite(C9) & (np.nan_to_num(V9) > 0)
Cf9 = C9.copy()
for tt in range(1, len(days9)): Cf9[tt] = np.where(np.isfinite(Cf9[tt]), Cf9[tt], Cf9[tt-1])
R9 = np.zeros_like(C9); R9[1:] = Cf9[1:]/Cf9[:-1]-1; R9[~np.isfinite(R9)] = 0; R9[0] = 0
bad9 = np.abs(R9) > 0.25; Rc9 = np.where(bad9, 0.0, R9)
m9 = main9 & traded9 & ~bad9 & (np.arange(len(days9))[:, None] > 0)
mret = np.array([Rc9[tt, m9[tt]].mean() if m9[tt].any() else 0 for tt in range(len(days9))])
lvl = np.cumprod(1+mret); di9 = {d: i for i, d in enumerate(days9)}
df["bench"] = [lvl[di9[e]]/lvl[di9[s]]-1 for s, e in zip(df.signal_date, df.exit_date)]
df["excess"] = df.net - df.bench
dex = df.groupby("entry_date").excess.mean()
day = day.set_index("entry_date"); day["excess"] = dex; day = day.reset_index()
for lab, m in [("ALL", np.ones(len(day),bool)), ("2021-23", (day.year<=2023).values), ("2024-26", (day.year>=2024).values)]:
    sub = day[m]; t,nw = wk_t(sub.entry_date, sub.excess.values)
    print(f"BENCH_DAYEW {lab} excess_dayEW={sub.excess.mean()*100:+.4f}% weekly_t={t:+.3f} weeks={nw}")
print(f"BENCH event excess_mean={df.excess.mean()*100:+.4f}% bench_mean={df.bench.mean()*100:+.4f}%")
for y0 in range(2021, 2025):
    sub = day[(day.year>=y0)&(day.year<=y0+2)]
    print(f"ROLL3Y {y0}-{y0+2} days={len(sub)} dayEW={sub.m.mean()*100:+.4f}% excess_dayEW={sub.excess.mean()*100:+.4f}%")
print("TRIALS 1 fixed caliber decomposition (year/segment/delete-best5); 0 parameter scan, 0 rules derived")
print("NOTE survivorship/delisted & bench approx inherited from 635/652, 未核实; weekly t no HAC. Paper only.")
print("DONE")
