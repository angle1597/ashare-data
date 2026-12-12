#!/usr/bin/env python3
"""984 panic price-step exclusion 2026-12 single-event composition, descriptive
only, trials=1. Reuses helper980 (975 funnel) exactly: dn=main&traded&~ISST&
(R<=-0.095)&~bad count>=50, t in [2021-01-04,2026-12-11); basket main&
traded[t]&~ISST[t]&Cf>=3&nhist>=120&traded[t+1]&finite O[t+1]&
O[t+1]<Cf[t]*1.095, EW entry t+1 open exit t+5 close; nb=basket size.
Sequential funnel main>traded_t>nonST_t>price_ge3>nhist_ge120>traded_t1>
open_finite_t1>open_lt_1095=nb. px=nonST_t-price_ge3 (order-dependent:
ST&<3 counted in ST step). Asserts Dec-2026 single event px=237.
Adds: that event's date/dn/stepwise funnel/nb; all-trading-day 2026-12
(to 12-11) daily px distribution vs 2026-11 and 2021-25 Decembers.
2026-12-09..11 isST placeholder False (isST-true count 0) = unverified,
segmented separately; 12-11 has no t+1 so px is t-only, nb=NA.
Cause unverified, not speculated. No rule/filter/search. Paper only, offline."""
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
def px_tonly(t):  # px needs only t; equals funnel[2]-funnel[3] when t+1 exists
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
dec_old = [r for r in events if r["date"][:4] <= "2025" and r["date"][5:7] == "12"]
assert len(events) == 79 and len(ev26) == 27 and len(dec26) == 1 and len(nov26) == 5 and len(dec_old) == 3
ev = dec26[0]
assert ev["px"] == 237 and ev["date"] == "2026-12-04" and ev["dn"] == 79 and ev["nb"] == 2799, ev
assert f"{np.mean([r['px'] for r in nov26]):.1f}" == "215.0"
# isST placeholder evidence: true-count 0 on 12-09..11, >0 on 12-08 and event day
ist = {ds: int((main & ISST[days.index(ds)]).sum()) for ds in
       ("2026-12-04","2026-12-08","2026-12-09","2026-12-10","2026-12-11")}
assert ist["2026-12-09"] == ist["2026-12-10"] == ist["2026-12-11"] == 0 and ist["2026-12-08"] > 0
print(f"ASSERT984 ok events79 dec26_single={ev['date']} dn={ev['dn']} px={ev['px']} nb={ev['nb']} "
      f"nov26_px_mean={np.mean([r['px'] for r in nov26]):.1f} isST_true={ist}")
print(f"PANEL {days[0]}..{days[-1]} T={T} N={N} main={int(main.sum())} window={days[S]}..{days[e]}")
print(f"EVENTS total={len(events)} indep_iso_weeks={len({dt.date.fromisoformat(r['date']).isocalendar()[:2] for r in events})} "
      f"with_nb={sum(r['nb'] is not None for r in events)} executed_seq={len(exec_dates)} ev26={len(ev26)} exec26={sum(r['exec'] for r in ev26)}")
print("DEF px=nonST_t-price_ge3 sequential_order_dependent ST_and_lt3_counted_in_ST_step cause_unverified")
print("FUNNEL_ORDER " + ">".join(FUNNEL))

# --- the single Dec event, stepwise ---
print(f"DEC_EVENT date={ev['date']} dn={ev['dn']} px={ev['px']} px_share_of_nonST={100*ev['px']/ev['fun'][2]:.2f}% "
      f"nb={ev['nb']} exec={ev['exec']} gross_t1open_t5close={ev['gross']:.4f} isST_true_main={ist['2026-12-04']}")
for i, name in enumerate(FUNNEL):
    excl = "NA" if i == 0 else ev["fun"][i-1] - ev["fun"][i]
    print(f"DEC_FUNNEL step={name} remain={ev['fun'][i]} excluded_this_step={excl}")
print(f"DEC_FUNNEL_LIST {ev['fun']} total_excluded_main_to_nb={ev['fun'][0]-ev['fun'][-1]} "
      f"px_share_of_total_excluded={100*ev['px']/(ev['fun'][0]-ev['fun'][-1]):.2f}%")

def dist(label, px, nb=None):
    px = np.array(px, float)
    q = np.percentile(px, [10,25,50,75,90]) if len(px) else [np.nan]*5
    s = (f"DIST {label} n={len(px)} px mean={px.mean():.1f} med={np.median(px):.1f} sd={px.std(ddof=1) if len(px)>1 else 0:.1f} "
         f"min={px.min():.0f} p10={q[0]:.1f} p25={q[1]:.1f} p75={q[3]:.1f} p90={q[4]:.1f} max={px.max():.0f}")
    if nb is not None:
        nb = np.array(nb, float)
        s += f" | nb_elig mean={nb.mean():.1f} med={np.median(nb):.1f} min={nb.min():.0f} max={nb.max():.0f}"
    print(s); return px
def pctile(label, ref_px, v=237.0):
    a = np.array(ref_px, float)
    print(f"PCTILE px237_vs_{label} n={len(a)} share_below={100*(a<v).mean():.1f}% share_le={100*(a<=v).mean():.1f}% "
          f"diff_vs_mean={v-a.mean():+.1f} diff_vs_med={v-np.median(a):+.1f}")

# --- all trading days: 980口径 t in [S,e) funnel-complete, plus 12-11 px-only ---
alldays = [(days[t], t, funnel(t)) for t in range(S, e)]
def sel(pred): return [r for r in alldays if pred(r[0])]
dec_all = sel(lambda ds: ds[:7] == "2026-12")            # 12-01..12-10 (t<e)
dec_pre = sel(lambda ds: "2026-12-01" <= ds <= "2026-12-08")  # before isST placeholder
dec_ph  = sel(lambda ds: ds in ("2026-12-09","2026-12-10"))
nov_all = sel(lambda ds: ds[:7] == "2026-11")
dec_old_all = sel(lambda ds: ds[:4] <= "2025" and ds[5:7] == "12")
print("DEC_DAILY 2026-12 all trading days to 12-11 (12-09..11 isST placeholder False UNVERIFIED; 12-11 px t-only nb=NA)")
for ds, t, f in dec_all:
    flag = " isST_UNVERIFIED" if ds >= "2026-12-09" else ""
    mark = " <--DEC_EVENT" if ds == ev["date"] else ""
    print(f"DAY {ds} dn={int(dn[t])} px={f[2]-f[3]} px_share={100*(f[2]-f[3])/f[2]:.2f}% funnel={f} nb_elig={f[-1]} "
          f"isST_true_main={int((main & ISST[t]).sum())}{flag}{mark}")
t11 = e; nonst11, ge3_11 = px_tonly(t11)
print(f"DAY 2026-12-11 dn={int(dn[t11])} px={nonst11-ge3_11} px_share={100*(nonst11-ge3_11)/nonst11:.2f}% "
      f"funnel_partial main={int(main.sum())} traded_t={int((main&traded[t11]).sum())} nonST_t={nonst11} price_ge3={ge3_11} "
      f"nb_elig=NA(no_t+1) isST_true_main={ist['2026-12-11']} isST_UNVERIFIED")
dec_px_111 = [f[2]-f[3] for _,_,f in dec_all] + [nonst11-ge3_11]
dist("2026-12-01..08_pre_placeholder_funnel_complete", [f[2]-f[3] for _,_,f in dec_pre], [f[-1] for _,_,f in dec_pre])
dist("2026-12-01..10_980scope_incl_placeholder_09_10", [f[2]-f[3] for _,_,f in dec_all], [f[-1] for _,_,f in dec_all])
dist("2026-12-01..11_px_only_incl_placeholder_09_11", dec_px_111)
dist("2026-12-09..11_placeholder_segment_px_only", [f[2]-f[3] for _,_,f in dec_ph] + [nonst11-ge3_11])
dist("2026-11_alldays", [f[2]-f[3] for _,_,f in nov_all], [f[-1] for _,_,f in nov_all])
dist("2021-25_Dec_alldays_pooled", [f[2]-f[3] for _,_,f in dec_old_all], [f[-1] for _,_,f in dec_old_all])
for y in range(2021, 2026):
    rows = sel(lambda ds, y=y: ds[:4] == str(y) and ds[5:7] == "12")
    dist(f"{y}-12_alldays", [f[2]-f[3] for _,_,f in rows], [f[-1] for _,_,f in rows])
print("NOV_DAILY_PX " + " ".join(f"{ds[5:]}:{f[2]-f[3]}" for ds,_,f in nov_all))
pctile("2026-12-01..08_alldays", [f[2]-f[3] for _,_,f in dec_pre])
pctile("2026-11_alldays", [f[2]-f[3] for _,_,f in nov_all])
pctile("2021-25_Dec_alldays", [f[2]-f[3] for _,_,f in dec_old_all])
pctile("2026-11_events", [r["px"] for r in nov26])
pctile("2021-25_Dec_events", [r["px"] for r in dec_old])

# --- event-layer comparisons + mean funnel stepwise ---
for r in nov26 + dec_old:
    print(f"CMP_EVENT {r['date']} dn={r['dn']} px={r['px']} nb={r['nb']} funnel={r['fun']}")
def mean_funnel(label, funs):
    a = np.array(funs, float)
    print(f"MEAN_FUNNEL {label} n={len(a)} " + " ".join(f"{n}={a[:,i].mean():.1f}" for i,n in enumerate(FUNNEL)) +
          f" px_mean={a[:,2].mean()-a[:,3].mean():.1f}")
mean_funnel("dec26_single_event", [ev["fun"]])
mean_funnel("nov26_events", [r["fun"] for r in nov26])
mean_funnel("2021-25_Dec_events", [r["fun"] for r in dec_old])
mean_funnel("2026-12-01..08_alldays", [f for _,_,f in dec_pre])
mean_funnel("2026-11_alldays", [f for _,_,f in nov_all])
mean_funnel("2021-25_Dec_alldays", [f for _,_,f in dec_old_all])
print(f"DIFF dec_event_minus_nov26_event_mean px={ev['px']-np.mean([r['px'] for r in nov26]):+.1f} "
      f"nb={ev['nb']-np.mean([r['nb'] for r in nov26]):+.1f}")
print(f"DIFF dec_event_minus_oldDec_event_mean px={ev['px']-np.mean([r['px'] for r in dec_old]):+.1f} "
      f"nb={ev['nb']-np.mean([r['nb'] for r in dec_old]):+.1f}")
print(f"DIFF dec_event_minus_dec01_08_allday_mean px={ev['px']-np.mean([f[2]-f[3] for _,_,f in dec_pre]):+.1f} "
      f"nb={ev['nb']-np.mean([f[-1] for _,_,f in dec_pre]):+.1f}")
print("NOTE dec_event_2026-12-04 precedes isST placeholder segment; placeholder inflates 12-09..11 nonST base and px, unverified")
print("NOTE single event: no Dec-2026 event-layer mean/median beyond the event itself; cause unverified")

# P2 executed-layer reconciliation (980 verbatim)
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
print("TRIALS=1 descriptive Dec single-event px composition only, no rule/filter/search; cause unverified")
print("DONE")
