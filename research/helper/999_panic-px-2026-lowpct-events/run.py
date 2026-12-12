#!/usr/bin/env python3
"""999 panic price-step 2026 low-percentile (<50) events: monthly composition and basket returns vs high-percentile
2021-26, descriptive only, trials=1. Reuses helper989 (984/980/975 funnel)
exactly: dn=main&traded&~ISST&(R<=-0.095)&~bad count>=50, t in
[2021-01-04,2026-12-11); basket main&traded[t]&~ISST[t]&Cf>=3&nhist>=120&
traded[t+1]&finite O[t+1]&O[t+1]<Cf[t]*1.095, EW entry t+1 open exit t+5
close; nb=basket size. px=nonST_t-price_ge3 sequential (ST&<3 in ST step).
989 defined event percentile = share of that month's all trading days with
px strictly below the event day's px (x100), Dec-2026 verified segment
12-01..08 only (12-09..11 isST placeholder False unverified, excluded).
994 extends that same percentile to all 79 events 2021-26 and tabulates its
distribution/composition by year. Jan-2021 all-days start 2021-01-04 (window
start S). Cause unverified, not speculated. No rule/filter/search.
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

# all trading days funnel-complete t in [S,e); px per day
alldays = [(days[t], t, funnel(t)) for t in range(S, e)]
px_by_day = {ds: f[2]-f[3] for ds, _, f in alldays}
def month_px(ym):
    """989 scope: full calendar month within [S,e), except 2026-12 verified
    segment 12-01..08 only (09..11 unverified excluded)."""
    if ym == "2026-12":
        return [px_by_day[ds] for ds, _, _ in alldays if "2026-12-01" <= ds <= "2026-12-08"]
    return [px_by_day[ds] for ds, _, _ in alldays if ds[:7] == ym]
def month_scope(ym):
    ds = [x for x, _, _ in alldays if x[:7] == ym and (ym != "2026-12" or x <= "2026-12-08")]
    return f"{ds[0]}..{ds[-1]} n={len(ds)}"

for r in events:
    mp = np.array(month_px(r["date"][:7]), float)
    r["month_n"] = len(mp)
    r["month_px_mean"] = float(mp.mean()); r["month_px_med"] = float(np.median(mp))
    r["pctile"] = 100.0*float((mp < r["px"]).mean())          # 989 definition, strict <
    r["pctile_le"] = 100.0*float((mp <= r["px"]).mean())      # tie-inclusive, for reference
    r["ties"] = int((mp == r["px"]).sum())
    r["diff_vs_month_mean"] = r["px"] - r["month_px_mean"]


# anchors from 994
ev26=[r for r in events if r["date"][:4]=="2026"]
low=[r for r in ev26 if r["pctile"]<50]
mid=[r for r in ev26 if 50<=r["pctile"]<75]
high=[r for r in ev26 if r["pctile"]>=75]
ge50=[r for r in ev26 if r["pctile"]>=50]
dec26=[r for r in ev26 if r["date"][5:7]=="12"]
assert len(events)==79 and len(ev26)==27 and len(low)==6 and len(mid)==9 and len(high)==12 and len(ge50)==21
ev=dec26[0]
assert ev["px"]==237 and ev["date"]=="2026-12-04" and ev["dn"]==79 and ev["nb"]==2799
assert f"{ev['pctile']:.1f}"=="66.7"
jul26=[r for r in ev26 if r["date"][5:7]=="07"]
assert len(jul26)==7 and f"{np.mean([r['pctile'] for r in jul26]):.1f}"=="50.9"
ist={ds:int((main & ISST[days.index(ds)]).sum()) for ds in ("2026-12-08","2026-12-09","2026-12-10","2026-12-11")}
assert ist["2026-12-09"]==ist["2026-12-10"]==ist["2026-12-11"]==0 and ist["2026-12-08"]>0
print(f"ASSERT999 ok events79 ev26=27 low_lt50={len(low)} mid50_75={len(mid)} high_ge75={len(high)} ge50={len(ge50)} dec26={ev['date']} dn={ev['dn']} px={ev['px']} nb={ev['nb']} pctile={ev['pctile']:.1f} jul26_pctile_mean={np.mean([r['pctile'] for r in jul26]):.1f} isST_true={ist}")
print(f"PANEL {days[0]}..{days[-1]} T={T} N={N} main={int(main.sum())} window={days[S]}..{days[e]}")
print(f"EVENTS total={len(events)} indep_iso_weeks={len({dt.date.fromisoformat(r['date']).isocalendar()[:2] for r in events})} with_nb={sum(r['nb'] is not None for r in events)} executed_seq={len(exec_dates)} ev26={len(ev26)} low26={len(low)} low_with_nb={sum(r['nb'] is not None for r in low)} low_exec={sum(r['exec'] for r in low)}")
print("DEF px=nonST_t-price_ge3 sequential; pctile=100*share month alldays px strictly below event px (989/994); 2026-12 verified 12-01..08 only")
print("DEF basket_gross=EW t+1 open to t+5 close (942 basket A); net05=gross-0.005; event layer overlaps, NOT portfolio terminal; cause unverified")

def grp(label,recs):
    g=np.array([r["gross"] for r in recs if r["gross"] is not None],float)
    p=np.array([r["pctile"] for r in recs],float)
    months=sorted({r["date"][:7] for r in recs})
    print(f"GROUP {label} n={len(recs)} with_nb={len(g)} months={months} pctile_mean={p.mean():.1f} pctile_med={np.median(p):.1f} "
          f"px_mean={np.mean([r['px'] for r in recs]):.1f} dn_mean={np.mean([r['dn'] for r in recs]):.1f} dn_med={np.median([r['dn'] for r in recs]):.1f} "
          f"nb_mean={np.mean([r['nb'] for r in recs if r['nb'] is not None]):.1f} exec={sum(r['exec'] for r in recs)} "
          f"gross_mean={g.mean():+.4f} gross_med={np.median(g):+.4f} gross_min={g.min():+.4f} gross_max={g.max():+.4f} gross_win={int((g>0).sum())}/{len(g)} "
          f"net05_mean={g.mean()-0.005:+.4f} net05_med={np.median(g)-0.005:+.4f} net05_win={int(((g-0.005)>0).sum())}/{len(g)}")
    return g
print("GROUPS 2026 by within-month px pctile")
g_low=grp("LOW_lt50",low); g_mid=grp("MID_50_75",mid); g_high=grp("HIGH_ge75",high); g_ge=grp("GE50",ge50); g_all=grp("ALL2026",ev26)
for lab,a,b in [("LOW-GE50",g_low,g_ge),("LOW-HIGH",g_low,g_high),("LOW-MID",g_low,g_mid)]:
    tt=stats.ttest_ind(a,b,equal_var=False)
    print(f"DIFF {lab} gross_mean_diff={a.mean()-b.mean():+.4f} gross_med_diff={np.median(a)-np.median(b):+.4f} welch_t={tt.statistic:.3f} p={tt.pvalue:.3f} (n small/overlap, descriptive only)")

print("MONTHLY2026 month n_ev low mid high pctile_mean gross_mean gross_med low_dates")
for m in range(1,13):
    ym=f"2026-{m:02d}"; recs=[r for r in ev26 if r["date"][:7]==ym]
    if not recs:
        print(f"MON {ym} n_ev=0"); continue
    g=np.array([r["gross"] for r in recs if r["gross"] is not None],float)
    print(f"MON {ym} n_ev={len(recs)} low={sum(r['pctile']<50 for r in recs)} mid={sum(50<=r['pctile']<75 for r in recs)} high={sum(r['pctile']>=75 for r in recs)} "
          f"pctile_mean={np.mean([r['pctile'] for r in recs]):.1f} gross_n={len(g)} gross_mean={g.mean():+.4f} gross_med={np.median(g):+.4f} "
          f"low_dates={[r['date'] for r in recs if r['pctile']<50]}")
# low concentration
from collections import Counter
lc=Counter(r["date"][:7] for r in low)
print(f"LOW_MONTH_CONC {dict(sorted(lc.items()))} months_with_low={len(lc)} max_month_share={max(lc.values())}/{len(low)}={100*max(lc.values())/len(low):.1f}%")
print("LOW_DETAIL date dn px month_n month_px_mean pctile nb gross net05 exec")
for r in low:
    print(f"LOW {r['date']} dn={r['dn']} px={r['px']} month_n={r['month_n']} month_px_mean={r['month_px_mean']:.1f} pctile={r['pctile']:.1f} nb={r['nb']} gross={r['gross']:+.4f} net05={r['gross']-0.005:+.4f} exec={int(r['exec'])}")
print("EV2026_DETAIL date group dn px pctile nb gross net05 exec")
for r in ev26:
    lab="LOW" if r["pctile"]<50 else ("MID" if r["pctile"]<75 else "HIGH")
    gs=f"{r['gross']:+.4f}" if r["gross"] is not None else "None"
    ns=f"{r['gross']-0.005:+.4f}" if r["gross"] is not None else "None"
    print(f"EV26 {r['date']} {lab} dn={r['dn']} px={r['px']} pctile={r['pctile']:.1f} nb={r['nb']} gross={gs} net05={ns} exec={int(r['exec'])}")
print("NOTE low n=6, same-month events share month distribution and overlapping 5d baskets are not independent; no filter/rule, cause unverified")

# P2 executed-layer reconciliation (994 verbatim)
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
bl = np.concatenate([[1.0], np.cumsum(np.log1p(mret[S+1:e+1]))]); bl = np.exp(bl)
# NOTE: 989 used cumprod form; recompute identically to avoid drift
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
print("TRIALS=1 descriptive 2026 low-pctile event composition only, no rule/filter/search; cause unverified")
print("DONE")
