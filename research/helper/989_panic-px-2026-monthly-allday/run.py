#!/usr/bin/env python3
"""989 panic price-step all-day 2026 monthly distribution, descriptive only,
trials=1. Reuses helper984 (980/975 funnel) exactly: dn=main&traded&~ISST&
(R<=-0.095)&~bad count>=50, t in [2021-01-04,2026-12-11); basket main&
traded[t]&~ISST[t]&Cf>=3&nhist>=120&traded[t+1]&finite O[t+1]&
O[t+1]<Cf[t]*1.095, EW entry t+1 open exit t+5 close; nb=basket size.
px=nonST_t-price_ge3 sequential (ST&<3 counted in ST step).
Adds: 2026 Jan-Nov + Dec01-08 all-trading-day px monthly mean/quantiles vs
that month's panic-event days; Dec09-11 isST placeholder False (true count 0)
= unverified segment listed separately, never pooled into verified Dec;
12-11 px t-only nb=NA. Cause unverified, not speculated. No rule/filter/search.
Paper only, offline."""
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
FUNNEL = ["main","traded_t","nonST_t","price_ge3","nhist_ge120","traded_t1","open_finite_t1","open_lt_1095"]
def funnel(t):
    en = t + 1; m = main.copy(); out = [int(m.sum())]
    for cond in (traded[t], ~ISST[t], Cf[t] >= 3, nhist[t] >= 120,
                 traded[en], np.isfinite(O[en]), O[en] < Cf[t]*1.095):
        m = m & cond; out.append(int(m.sum()))
    return out
def px_tonly(t):
    m = main & traded[t] & ~ISST[t]
    return int(m.sum()), int((m & (Cf[t] >= 3)).sum())

events = []
for t in range(S, e):
    if dn[t] < 50: continue
    en, x = t+1, t+5
    rec = dict(t=t, date=days[t], dn=int(dn[t]), nb=None, gross=None, fun=funnel(t))
    rec["px"] = rec["fun"][2] - rec["fun"][3]
    if x <= e:
        idx = np.where(main & traded[t] & ~ISST[t] & (Cf[t] >= 3) & (nhist[t] >= 120)
                       & traded[en] & np.isfinite(O[en]) & (O[en] < Cf[t]*1.095))[0]
        if len(idx) >= 50:
            rec["nb"] = int(len(idx)); rec["gross"] = float(np.nanmean(C[x, idx]/O[en, idx]-1))
            assert rec["fun"][-1] == rec["nb"]
    events.append(rec)
free, exec_dates = S, []
for rec in events:
    en, x = rec["t"]+1, rec["t"]+5
    if en < free or x > e or rec["gross"] is None: continue
    exec_dates.append(rec["date"]); free = x+1
for rec in events: rec["exec"] = rec["date"] in exec_dates
ev26 = [r for r in events if r["date"][:4] == "2026"]
dec26 = [r for r in ev26 if r["date"][5:7] == "12"]
nov26 = [r for r in ev26 if r["date"][5:7] == "11"]
assert len(events) == 79 and len(ev26) == 27 and len(dec26) == 1 and len(nov26) == 5
ev = dec26[0]
assert ev["px"] == 237 and ev["date"] == "2026-12-04" and ev["dn"] == 79 and ev["nb"] == 2799, ev
assert f"{np.mean([r['px'] for r in nov26]):.1f}" == "215.0"
ist = {ds: int((main & ISST[days.index(ds)]).sum()) for ds in
       ("2026-12-04","2026-12-08","2026-12-09","2026-12-10","2026-12-11")}
assert ist["2026-12-09"] == ist["2026-12-10"] == ist["2026-12-11"] == 0 and ist["2026-12-08"] > 0
print(f"ASSERT989 ok events79 ev26=27 dec26_single={ev['date']} dn={ev['dn']} px={ev['px']} nb={ev['nb']} "
      f"nov26_px_mean={np.mean([r['px'] for r in nov26]):.1f} isST_true={ist}")
print(f"PANEL {days[0]}..{days[-1]} T={T} N={N} main={int(main.sum())} window={days[S]}..{days[e]}")
print(f"EVENTS total={len(events)} indep_iso_weeks={len({dt.date.fromisoformat(r['date']).isocalendar()[:2] for r in events})} "
      f"with_nb={sum(r['nb'] is not None for r in events)} executed_seq={len(exec_dates)} ev26={len(ev26)} exec26={sum(r['exec'] for r in ev26)}")
print("DEF px=nonST_t-price_ge3 sequential_order_dependent ST_and_lt3_counted_in_ST_step cause_unverified")
print("FUNNEL_ORDER " + ">".join(FUNNEL))

# all trading days funnel-complete t in [S,e): 2026-01..2026-12-10; +12-11 px-only
alldays = [(days[t], t, funnel(t)) for t in range(S, e)]
def sel(pred): return [r for r in alldays if pred(r[0])]
def stats_px(px):
    px = np.array(px, float); q = np.percentile(px, [10,25,50,75,90])
    return dict(n=len(px), mean=px.mean(), med=np.median(px), sd=px.std(ddof=1) if len(px)>1 else 0.0,
                mn=px.min(), p10=q[0], p25=q[1], p75=q[3], p90=q[4], mx=px.max())
def dist(label, px, nb=None):
    s = stats_px(px)
    out = (f"DIST {label} n={s['n']} px mean={s['mean']:.1f} med={s['med']:.1f} sd={s['sd']:.1f} "
           f"min={s['mn']:.0f} p10={s['p10']:.1f} p25={s['p25']:.1f} p75={s['p75']:.1f} p90={s['p90']:.1f} max={s['mx']:.0f}")
    if nb is not None:
        nb = np.array(nb, float)
        out += f" | nb_elig mean={nb.mean():.1f} med={np.median(nb):.1f} min={nb.min():.0f} max={nb.max():.0f}"
    print(out); return s

print("MONTHLY_2026 all-trading-day px vs panic-event-day px (Dec verified=01..08 only; 09..11 unverified separate)")
month_rows = {}
for mo in range(1, 13):
    ym = f"2026-{mo:02d}"
    if mo < 12:
        rows = sel(lambda ds, ym=ym: ds[:7] == ym)
        label = ym
    else:
        rows = sel(lambda ds: "2026-12-01" <= ds <= "2026-12-08")
        label = "2026-12-01..08_verified"
    px = [f[2]-f[3] for _,_,f in rows]; nb = [f[-1] for _,_,f in rows]
    share = [100*(f[2]-f[3])/f[2] for _,_,f in rows]
    evs = [r for r in ev26 if r["date"][:7] == ym]
    s = dist(label+"_alldays", px, nb)
    print(f"MONTH {label} days={rows[0][0]}..{rows[-1][0]} n={len(rows)} px_mean={s['mean']:.1f} px_med={s['med']:.1f} "
          f"px_share_nonST_mean={np.mean(share):.2f}% nb_mean={np.mean(nb):.1f} dn_mean={np.mean([dn[t] for _,t,_ in rows]):.1f} "
          f"dn_max={max(int(dn[t]) for _,t,_ in rows)}")
    if evs:
        epx = np.array([r["px"] for r in evs], float)
        # event px percentile within month all-days: share of all-days below each event, averaged
        pcts = [100*(np.array(px) < v).mean() for v in epx]
        print(f"MONTH_EVENT {label} n_ev={len(evs)} dates={','.join(r['date'][5:] for r in evs)} "
              f"px={','.join(str(r['px']) for r in evs)} dn={','.join(str(r['dn']) for r in evs)} "
              f"px_mean={epx.mean():.1f} px_med={np.median(epx):.1f} px_min={epx.min():.0f} px_max={epx.max():.0f} "
              f"diff_mean_vs_allday_mean={epx.mean()-s['mean']:+.1f} diff_med_vs_allday_med={np.median(epx)-s['med']:+.1f} "
              f"ev_pctile_in_month_mean={np.mean(pcts):.1f}% ev_pctiles={','.join(f'{p:.1f}' for p in pcts)} "
              f"nb_mean={np.mean([r['nb'] for r in evs if r['nb'] is not None]):.1f}")
    else:
        print(f"MONTH_EVENT {label} n_ev=0 px_mean=NA diff=NA")
    # non-event days for contrast (descriptive)
    evdates = {r["date"] for r in evs}
    ne = [f[2]-f[3] for ds,_,f in rows if ds not in evdates]
    if ne and evs:
        print(f"MONTH_NONEVENT {label} n={len(ne)} px_mean={np.mean(ne):.1f} px_med={np.median(ne):.1f} "
              f"diff_ev_mean_minus_nonev_mean={np.mean([r['px'] for r in evs])-np.mean(ne):+.1f}")
    month_rows[ym] = (rows, px, evs)

# Dec unverified segment separate
dec_ph = sel(lambda ds: ds in ("2026-12-09","2026-12-10"))
t11 = e; nonst11, ge3_11 = px_tonly(t11); px11 = nonst11-ge3_11
print("DEC_UNVERIFIED_SEGMENT 2026-12-09..11 isST placeholder False UNVERIFIED (not pooled into verified Dec)")
for ds, t, f in dec_ph:
    print(f"DAY {ds} dn={int(dn[t])} px={f[2]-f[3]} px_share={100*(f[2]-f[3])/f[2]:.2f}% funnel={f} nb_elig={f[-1]} "
          f"isST_true_main={int((main & ISST[t]).sum())} isST_UNVERIFIED")
print(f"DAY 2026-12-11 dn={int(dn[t11])} px={px11} px_share={100*px11/nonst11:.2f}% "
      f"funnel_partial main={int(main.sum())} traded_t={int((main&traded[t11]).sum())} nonST_t={nonst11} price_ge3={ge3_11} "
      f"nb_elig=NA(no_t+1) isST_true_main={ist['2026-12-11']} isST_UNVERIFIED")
dist("2026-12-09..11_placeholder_segment_px_only_UNVERIFIED", [f[2]-f[3] for _,_,f in dec_ph]+[px11])
dist("2026-12-01..10_980scope_incl_placeholder_09_10_FLAGGED",
     [f[2]-f[3] for _,_,f in sel(lambda ds: ds[:7]=="2026-12")],
     [f[-1] for _,_,f in sel(lambda ds: ds[:7]=="2026-12")])
dist("2026-12-01..11_px_only_incl_placeholder_09_11_FLAGGED",
     [f[2]-f[3] for _,_,f in sel(lambda ds: ds[:7]=="2026-12")]+[px11])

# 2026 aggregates verified only
jan_nov = sel(lambda ds: "2026-01-01" <= ds <= "2026-11-30")
jan_dec08 = sel(lambda ds: "2026-01-01" <= ds <= "2026-12-08")
for label, rows in (("2026-01..11_alldays", jan_nov), ("2026-01..12-08_verified_alldays", jan_dec08)):
    dist(label, [f[2]-f[3] for _,_,f in rows], [f[-1] for _,_,f in rows])
ev_px26 = [r["px"] for r in ev26]
print(f"EV26_ALL n={len(ev_px26)} px_mean={np.mean(ev_px26):.1f} px_med={np.median(ev_px26):.1f} "
      f"px_min={min(ev_px26)} px_max={max(ev_px26)} sd={np.std(ev_px26,ddof=1):.1f}")
# monthly trend summary numbers for report: first vs last verified month, monotonic check
means = [(ym, float(np.mean(month_rows[ym][1]))) for ym in sorted(month_rows)]
print("MONTH_MEANS " + " ".join(f"{ym}={m:.1f}" for ym,m in means))
print(f"MONTH_MEAN_DIFF Dec08_minus_Jan={means[-1][1]-means[0][1]:+.1f} Nov_minus_Jan={means[10][1]-means[0][1]:+.1f} "
      f"max_month={max(means,key=lambda x:x[1])[0]}:{max(m for _,m in means):.1f} min_month={min(means,key=lambda x:x[1])[0]}:{min(m for _,m in means):.1f} "
      f"months_up_vs_prev={sum(1 for i in range(1,len(means)) if means[i][1]>means[i-1][1])}/{len(means)-1}")
ev_means = [(ym, float(np.mean([r['px'] for r in month_rows[ym][2]]))) for ym in sorted(month_rows) if month_rows[ym][2]]
print("MONTH_EVENT_MEANS " + " ".join(f"{ym}={m:.1f}(n={len(month_rows[ym][2])})" for ym,m in ev_means))
diffs = []
for ym in sorted(month_rows):
    rows, px, evs = month_rows[ym]
    if evs: diffs.append((ym, float(np.mean([r['px'] for r in evs])-np.mean(px))))
print("MONTH_EV_MINUS_ALL " + " ".join(f"{ym}={v:+.1f}" for ym,v in diffs) +
      f" | months_ev_above_all={sum(1 for _,v in diffs if v>0)}/{len(diffs)} mean_diff={np.mean([v for _,v in diffs]):+.1f}")
print("NOTE Dec verified segment is only 6 trading days 12-01..08, not a full month; Dec09-11 unverified listed separately")
print("NOTE monthly px level differences are panel bookkeeping only; cause unverified, no filter/rule")

# P2 executed-layer reconciliation (984/980 verbatim)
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
seg1 = curve05[[i for i,x in enumerate(dd) if x <= "2023-12-31"][-1]]
print(f"SEG05 2021-23={seg1:.4f} 2024-26_ratio={curve05[-1]/seg1:.4f}")
yr = {}
for y in range(2021, 2027):
    idx = np.where([x[:4] == str(y) for x in dd])[0]
    yr[y] = round(float(curve05[idx[-1]]/(curve05[max(idx[0]-1,0)] if y > 2021 else 1.0)), 4)
print(f"YEARLY05_exec_curve={yr}")
print("YEAR_EVENTS " + " ".join(f"{y}={sum(r['date'][:4]==str(y) for r in events)}" for y in range(2021,2027)))
m = main & traded & ~bad & (np.arange(T)[:,None] > 0)
mret = np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
bl = np.concatenate([[1.0], np.cumprod(1+mret[S+1:e+1])])
print(f"BENCH term={bl[-1]:.4f} mdd={float((bl/np.maximum.accumulate(bl)-1).min()):.4f}")
def wk(v):
    lr = np.diff(np.log(np.maximum(v,1e-12))); out = {}
    for i, ds in enumerate(dd[1:]):
        k = dt.date.fromisoformat(ds).isocalendar()[:2]; out[k] = out.get(k,0)+lr[i]
    return out
a, b = wk(curve05), wk(bl); keys = sorted(set(a) & set(b))
av = np.array([a[k] for k in keys]); df_ = np.array([a[k]-b[k] for k in keys])
print(f"WEEKLY n={len(keys)} t_self={stats.ttest_1samp(av,0).statistic:.3f} t_vs_bench={stats.ttest_1samp(df_,0).statistic:.3f}")
print("TRIALS=1 descriptive 2026 monthly all-day px vs event-day only, no rule/filter/search; cause unverified")
print("DONE")
