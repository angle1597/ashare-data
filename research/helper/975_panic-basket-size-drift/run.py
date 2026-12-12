#!/usr/bin/env python3
"""975 panic basket-size (nb) time drift, descriptive only, trials=1.
Reuses helper970/965/942 basket-A exactly: dn=main&traded&~ISST&(R<=-0.095)
&~bad count>=50, t in [2021-01-04,2026-12-11); basket main&traded[t]&~ISST[t]
&Cf>=3&nhist>=120&traded[t+1]&finite O[t+1]&O[t+1]<Cf[t]*1.095, EW entry
t+1 open exit t+5 close; nb=basket size. Anchors asserted: 2026-01 nb mean
2928.5, 2026-11 nb mean 2818.4 (970 monthly table).
Adds: 2026 monthly nb vs 2021-25 same-calendar-month pooled and yearly;
sequential eligibility funnel in basket-definition order (main -> traded[t]
-> ~ISST[t] -> Cf>=3 -> nhist>=120 -> traded[t+1] -> finite O[t+1] ->
O[t+1]<Cf*1.095 = nb); all-trading-day eligibility count (same basket
criteria, panic or not, entry t+1 only) as sampling context. No loss-making
field exists in the panel npz and none is in the basket definition:
unverified / not applied. Drift cause: described arithmetically only,
underlying cause unverified. No filter/rule/search. Paper only, offline."""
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

FUNNEL = ["main", "traded_t", "nonST_t", "price_ge3", "nhist_ge120",
          "traded_t1", "open_finite_t1", "open_lt_1095"]
def funnel(t):
    """Sequential counts in basket-definition order; last = eligible nb."""
    en = t + 1
    m = main.copy(); out = [int(m.sum())]
    for cond in (traded[t], ~ISST[t], Cf[t] >= 3, nhist[t] >= 120,
                 traded[en], np.isfinite(O[en]), O[en] < Cf[t]*1.095):
        m = m & cond; out.append(int(m.sum()))
    return out

events = []
for t in range(S, e):
    if dn[t] < 50: continue
    en, x = t+1, t+5
    rec = dict(t=t, date=days[t], dn=int(dn[t]), nb=None, gross=None, fun=funnel(t))
    if x <= e:
        idx = np.where(main & traded[t] & ~ISST[t] & (Cf[t] >= 3) & (nhist[t] >= 120)
                       & traded[en] & np.isfinite(O[en]) & (O[en] < Cf[t]*1.095))[0]
        if len(idx) >= 50:
            rec["nb"] = int(len(idx)); rec["gross"] = float(np.nanmean(C[x, idx]/O[en, idx]-1))
            assert rec["fun"][-1] == rec["nb"], (rec["date"], rec["fun"], rec["nb"])
    events.append(rec)
free, exec_dates = S, []
for rec in events:
    en, x = rec["t"]+1, rec["t"]+5
    if en < free or x > e or rec["gross"] is None: continue
    exec_dates.append(rec["date"]); free = x+1
for rec in events: rec["exec"] = rec["date"] in exec_dates

ev26 = [r for r in events if r["date"][:4] == "2026"]
old = [r for r in events if r["date"][:4] <= "2025"]
def nbstats(recs):
    a = np.array([r["nb"] for r in recs if r["nb"] is not None], float)
    if len(a) == 0: return "n_nb=0 mean=NA med=NA min=NA max=NA"
    return (f"n_nb={len(a)} mean={a.mean():.1f} med={np.median(a):.1f} "
            f"min={a.min():.1f} max={a.max():.1f}")
def nbmean(recs):
    a = [r["nb"] for r in recs if r["nb"] is not None]
    return float(np.mean(a)) if a else float("nan")

jan = [r for r in ev26 if r["date"][5:7] == "01"]
nov = [r for r in ev26 if r["date"][5:7] == "11"]
assert len(events) == 79 and len(ev26) == 27 and len(jan) == 4 and len(nov) == 5
assert f"{nbmean(jan):.1f}" == "2928.5", nbmean(jan)
assert f"{nbmean(nov):.1f}" == "2818.4", nbmean(nov)
print(f"ASSERT975 ok events79 ev26=27 jan_n=4 jan_nb_mean={nbmean(jan):.1f} "
      f"nov_n=5 nov_nb_mean={nbmean(nov):.1f} diff={nbmean(nov)-nbmean(jan):.1f} "
      f"pct={(nbmean(nov)/nbmean(jan)-1)*100:.2f}%")
print(f"PANEL {days[0]}..{days[-1]} T={T} N={N} main={int(main.sum())} window={days[S]}..{days[e]}")
print(f"EVENTS total={len(events)} indep_iso_weeks="
      f"{len({dt.date.fromisoformat(r['date']).isocalendar()[:2] for r in events})} "
      f"with_nb={sum(r['nb'] is not None for r in events)} executed_seq={len(exec_dates)} "
      f"ev26={len(ev26)} exec26={sum(r['exec'] for r in ev26)}")
print("FIELDS panel=OHLCV+isST+amt loss_making_field=NA_unverified_not_in_basket_def "
      "suspension_vs_delisting_vs_newlisting_in_not_traded=NA_unverified")
print("FUNNEL_ORDER " + ">".join(FUNNEL) + " sequential_exclusions_order_dependent")

# 2026 monthly vs 2021-25 same calendar month (pooled)
for mo in range(1, 13):
    r26 = [r for r in ev26 if r["date"][5:7] == f"{mo:02d}"]
    ro = [r for r in old if r["date"][5:7] == f"{mo:02d}"]
    dmean = (f"{nbmean(r26)-nbmean(ro):.1f}"
             if r26 and any(r['nb'] is not None for r in ro) else "NA")
    print(f"MONTH 2026-{mo:02d} n_events={len(r26)} {nbstats(r26)} | "
          f"2021-25_same_month n_events={len(ro)} {nbstats(ro)} | diff_mean_2026_minus_old={dmean}")

# yearly + pooled old
for y in range(2021, 2027):
    recs = [r for r in events if r["date"][:4] == str(y)]
    print(f"YEAR {y} n_events={len(recs)} {nbstats(recs)}")
print(f"YEAR 2021-25_pooled n_events={len(old)} {nbstats(old)}")
print(f"YEAR all n_events={len(events)} {nbstats(events)}")
# 2026 drift slope (descriptive OLS nb vs calendar days from 2026-01-01)
x26 = np.array([(dt.date.fromisoformat(r["date"]) - dt.date(2026, 1, 1)).days
                for r in ev26], float)
y26 = np.array([r["nb"] for r in ev26], float)
sl, ic = np.polyfit(x26, y26, 1)
print(f"DRIFT2026 ols_slope_nb_per_day={sl:.4f} per_30d={sl*30:.1f} intercept={ic:.1f} "
      f"corr={np.corrcoef(x26, y26)[0,1]:.4f} jan_mean={nbmean(jan):.1f} nov_mean={nbmean(nov):.1f} "
      f"dec_n=1 dec_nb={[r['nb'] for r in ev26 if r['date'][5:7]=='12'][0]}")

# funnel means (nb-present events only; early-2021 nb-missing excluded, listed)
print("NB_MISSING " + " ".join(f"{r['date']}:fun_last={r['fun'][-1]}"
                               for r in events if r["nb"] is None))
def funline(label, recs):
    rr = [r for r in recs if r["nb"] is not None]
    if not rr:
        print(f"FUNNEL {label} n_nb=0 NA"); return None
    m = np.array([r["fun"] for r in rr], float).mean(0)
    excl = [m[0]-m[1]] + [m[i]-m[i+1] for i in range(1, len(m)-1)]
    print(f"FUNNEL {label} n_nb={len(rr)} counts_mean=" +
          " ".join(f"{k}={v:.1f}" for k, v in zip(FUNNEL, m)) +
          " excl_mean=" + " ".join(f"{FUNNEL[i+1]}={excl[i]:.1f}" for i in range(len(excl))))
    return m
for mo in range(1, 13):
    funline(f"2026-{mo:02d}", [r for r in ev26 if r["date"][5:7] == f"{mo:02d}"])
for mo in range(1, 13):
    funline(f"2021-25_same_month_{mo:02d}", [r for r in old if r["date"][5:7] == f"{mo:02d}"])
for y in range(2021, 2027):
    funline(f"year{y}", [r for r in events if r["date"][:4] == str(y)])
funline("2021-25_pooled", old); funline("2026_all", ev26)
mj = np.array([r["fun"] for r in jan], float).mean(0)
mn = np.array([r["fun"] for r in nov], float).mean(0)
print("FUNNEL_DIFF nov_minus_jan counts=" +
      " ".join(f"{k}={v:.1f}" for k, v in zip(FUNNEL, mn-mj)) +
      " excl_change=" + " ".join(
          f"{FUNNEL[i+1]}={(mn[i]-mn[i+1])-(mj[i]-mj[i+1]):.1f}" for i in range(len(FUNNEL)-1)))

# all-trading-day eligibility (same basket criteria, panic or not; t<e so t+1 exists)
alldays = []
for t in range(S, e):
    alldays.append((days[t], funnel(t)))
def alline(label, rows):
    if not rows:
        print(f"ALLDAYS {label} n_days=0 NA"); return
    m = np.array([f for _, f in rows], float).mean(0)
    nb = np.array([f[-1] for _, f in rows], float)
    print(f"ALLDAYS {label} n_days={len(rows)} nb_elig mean={nb.mean():.1f} med={np.median(nb):.1f} "
          f"min={nb.min():.1f} max={nb.max():.1f} counts_mean=" +
          " ".join(f"{k}={v:.1f}" for k, v in zip(FUNNEL, m)))
for mo in range(1, 13):
    alline(f"2026-{mo:02d}", [r for r in alldays if r[0][:7] == f"2026-{mo:02d}"])
for mo in range(1, 13):
    alline(f"2021-25_same_month_{mo:02d}",
           [r for r in alldays if r[0][:4] <= "2025" and r[0][5:7] == f"{mo:02d}"])
for y in range(2021, 2027):
    alline(f"year{y}", [r for r in alldays if r[0][:4] == str(y)])
alline("2021-25_pooled", [r for r in alldays if r[0][:4] <= "2025"])
aj = np.array([f for ds, f in alldays if ds[:7] == "2026-01"], float).mean(0)
an = np.array([f for ds, f in alldays if ds[:7] == "2026-11"], float).mean(0)
post21 = [(f[-1], ds) for ds, f in alldays if ds >= "2022-01-01"]
print(f"ALLDAYS_MIN_2022PLUS nb_elig={min(post21)[0]} date={min(post21)[1]} "
      f"(open_lt_1095 step can collapse eligibility on a broad gap-up entry day)")
print("ALLDAYS_DIFF 2026-11_minus_2026-01 counts=" +
      " ".join(f"{k}={v:.1f}" for k, v in zip(FUNNEL, an-aj)))

# P2 executed-layer reconciliation (970 verbatim)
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
print("YEAR_EVENTS " + " ".join(f"{y}={sum(r['date'][:4]==str(y) for r in events)}" for y in range(2021, 2027)))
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
print(f"WEEKLY n={len(keys)} t_self={stats.ttest_1samp(av, 0).statistic:.3f} "
      f"t_vs_bench={stats.ttest_1samp(df_, 0).statistic:.3f}")
print("TRIALS=1 descriptive drift/funnel only, no rule/filter/search; cause unverified")
print("DONE")
