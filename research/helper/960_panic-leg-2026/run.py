#!/usr/bin/env python3
"""960 panic-leg 2026 composition, descriptive only, trials=1, no filter.
Event def + basket return verbatim from helper942/run.py panic() (item12 basket-A
5d approx): dn = main&traded&~ISST&(R<=-0.095)&~bad count >=50, t in
[2021-01-04, 2026-12-11); basket = main&traded[t]&~ISST[t]&Cf[t]>=3&nhist>=120
&traded[t+1]&finite O[t+1]&O[t+1]<Cf[t]*1.095, EW, entry t+1 open, exit t+5
close (en+4). Event layer: return for EVERY event (overlap allowed, descriptive,
not a portfolio). Executed layer: 942 sequential non-overlap subset (free=x+1)
for P2 terminal/mdd/weekly reconciliation. Net = gross - cost (942 convention).
Panel: helper942 extended npz to 2026-12-11 (isST 12-09..11 placeholder False,
unverified). Note helper945 P1 panic leg is a different variant (LD>=50,
3 slots hold10 t+1 close, 78 days to 2026-11-30); 79 comes from 942.
Paper only, no orders, offline."""
import os, datetime as dt
import numpy as np
from scipy import stats
H = os.path.expanduser("~/workspace/helper942")
d = np.load(f"{H}/cache_full5_v3_ext.npz"); O, C, V = (d[k].astype(float) for k in "OCV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]; T, N = C.shape
ISST = np.load(f"{H}/bs_aligned_v3_ext.npz")["isST"].astype(bool)
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R); nhist = np.cumsum(traded, 0)
S = days.index("2021-01-04"); e = days.index("2026-12-11"); COSTS = (0.0025, 0.005, 0.01)
dn = np.sum(main & traded & ~ISST & (R <= -0.095) & ~bad, axis=1)
events = []
for t in range(S, e):
    if dn[t] < 50: continue
    en, x = t+1, t+5
    rec = dict(t=t, date=days[t], dn=int(dn[t]), en=days[en] if en < T else None,
               exit=days[x] if x <= e else None, nb=None, gross=None)
    if x <= e:
        idx = np.where(main & traded[t] & ~ISST[t] & (Cf[t] >= 3) & (nhist[t] >= 120)
                       & traded[en] & np.isfinite(O[en]) & (O[en] < Cf[t]*1.095))[0]
        if len(idx) >= 50:
            rec["nb"] = int(len(idx)); rec["gross"] = float(np.nanmean(C[x, idx]/O[en, idx]-1))
    events.append(rec)
# executed sequential subset (942 verbatim logic)
free, exec_dates = S, []
for rec in events:
    en, x = rec["t"]+1, rec["t"]+5
    if en < free or x > e or rec["gross"] is None: continue
    exec_dates.append(rec["date"]); free = x+1
for rec in events: rec["exec"] = rec["date"] in exec_dates

def summ(label, recs):
    g = np.array([r["gross"] for r in recs if r["gross"] is not None]); net = g - 0.005
    if len(g) == 0:
        print(f"STAT {label} n_events={len(recs)} n_ret=0"); return
    print(f"STAT {label} n_events={len(recs)} n_ret={len(g)} "
          f"gross_mean={g.mean():.4f} gross_med={np.median(g):.4f} gross_win={(g>0).mean():.4f} "
          f"net05_mean={net.mean():.4f} net05_med={np.median(net):.4f} net05_win={(net>0).mean():.4f} "
          f"min={g.min():.4f} max={g.max():.4f} prod_net05={np.prod(1+net):.4f}")
print(f"PANEL {days[0]}..{days[-1]} T={T} N={N} main={int(main.sum())} window={days[S]}..{days[e]}")
print(f"EVENTS total={len(events)} indep_iso_weeks={len({dt.date.fromisoformat(r['date']).isocalendar()[:2] for r in events})} "
      f"with_ret={sum(r['gross'] is not None for r in events)} executed_seq={len(exec_dates)}")
for y in range(2021, 2027):
    recs = [r for r in events if r["date"][:4] == str(y)]
    print(f"YEAR {y} n={len(recs)} share={len(recs)/len(events):.4f}")
    summ(f"year{y}", recs)
summ("2026", [r for r in events if r["date"][:4] == "2026"])
summ("2021-25", [r for r in events if r["date"][:4] <= "2025"])
summ("2021-23", [r for r in events if r["date"][:4] <= "2023"])
summ("2024-26", [r for r in events if r["date"][:4] >= "2024"])
summ("all79", events)
summ("executed_seq", [r for r in events if r["exec"]])
summ("executed_2026", [r for r in events if r["exec"] and r["date"][:4]=="2026"])
summ("executed_2021-25", [r for r in events if r["exec"] and r["date"][:4]<="2025"])
summ("skipped_overlap_or_incomplete", [r for r in events if not r["exec"]])
print("EVENTS2026 date dn basket_n entry exit gross net05 executed")
for r in events:
    if r["date"][:4] != "2026": continue
    g = f"{r['gross']:.4f}" if r["gross"] is not None else "NA"
    nt = f"{r['gross']-0.005:.4f}" if r["gross"] is not None else "NA"
    print(f"EV26 {r['date']} dn={r['dn']} nb={r['nb']} en={r['en']} exit={r['exit']} gross={g} net05={nt} exec={int(r['exec'])}")
print("EVENTS_ALL date dn gross exec")
for r in events:
    g = f"{r['gross']:.4f}" if r["gross"] is not None else "NA"
    print(f"EV {r['date']} dn={r['dn']} gross={g} exec={int(r['exec'])}")
# P2 executed-layer curve (942: step at exit days), bench, weekly t
ex = [r for r in events if r["exec"]]
for c in COSTS:
    eq, curve, ui = 1.0, np.ones(e-S+1), 0
    exits = [(r["t"]+5, r["gross"]) for r in ex]
    for t in range(S, e+1):
        while ui < len(exits) and exits[ui][0] == t: eq *= 1+exits[ui][1]-c; ui += 1
        curve[t-S] = eq
    mdd = float((curve/np.maximum.accumulate(curve)-1).min())
    print(f"EXEC cost={c} term={curve[-1]:.4f} mdd={mdd:.4f} n={len(ex)}")
    if c == 0.005: curve05 = curve
dd = np.array(days[S:e+1])
seg1 = curve05[[i for i, x in enumerate(dd) if x <= "2023-12-31"][-1]]
print(f"SEG05 2021-23={seg1:.4f} 2024-26_ratio={curve05[-1]/seg1:.4f}")
yr = {}
for y in range(2021, 2027):
    idx = np.where([x[:4] == str(y) for x in dd])[0]
    yr[y] = round(float(curve05[idx[-1]]/(curve05[max(idx[0]-1, 0)] if y > 2021 else 1.0)), 4)
print(f"YEARLY05_exec_curve={yr}")
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
bl = np.concatenate([[1.0], np.cumprod(1+mret[S+1:e+1])])
print(f"BENCH term={bl[-1]:.4f} mdd={float((bl/np.maximum.accumulate(bl)-1).min()):.4f}")
def wk(v):
    lr = np.diff(np.log(np.maximum(v, 1e-12))); out = {}
    for i, ds in enumerate(dd[1:]):
        k = dt.date.fromisoformat(ds).isocalendar()[:2]; out[k] = out.get(k, 0)+lr[i]
    return out
a, b = wk(curve05), wk(bl); keys = sorted(set(a) & set(b))
av = np.array([a[k] for k in keys]); df_ = np.array([a[k]-b[k] for k in keys])
print(f"WEEKLY n={len(keys)} t_self={stats.ttest_1samp(av,0).statistic:.3f} t_vs_bench={stats.ttest_1samp(df_,0).statistic:.3f}")
print("TRIALS=1 descriptive composition only, no filter/search; overlap event prod is not a portfolio")
print("DONE")
