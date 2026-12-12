#!/usr/bin/env python3
"""980 panic nb price>=3 step exclusion composition, descriptive only, trials=1.
Reuses helper975/970/965/942 funnel exactly: dn=main&traded&~ISST&(R<=-0.095)
&~bad count>=50, t in [2021-01-04,2026-12-11); basket main&traded[t]&~ISST[t]
&Cf>=3&nhist>=120&traded[t+1]&finite O[t+1]&O[t+1]<Cf[t]*1.095, EW entry
t+1 open exit t+5 close; nb=basket size. Sequential funnel order main ->
traded_t -> nonST_t -> price_ge3 -> nhist_ge120 -> traded_t1 ->
open_finite_t1 -> open_lt_1095=nb. Price-step exclusion px = nonST_t -
price_ge3 (traded & non-ST at t with Cf[t]<3; order-dependent: ST&<3 counted
in ST step). Anchors asserted: 79 events, 2026-01 nb mean 2928.5, 2026-11
2818.4, px Jan 100.5 -> Nov 215.0 (+114.5).
Adds: 2026 monthly (event month) px mean/median vs 2021-25 same-calendar-
month pooled; monthly nb vs px alignment (corr / first differences /
descriptive OLS, no causal claim); all-trading-day same funnel as background.
Why prices fell below 3: unverified, not speculated. No rule/filter/search.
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
    rec["px"] = rec["fun"][2] - rec["fun"][3]  # price>=3 step exclusion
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
old = [r for r in events if r["date"][:4] <= "2025"]
def vals(recs, k): return np.array([r[k] for r in recs if r["nb"] is not None], float)
def st(a):
    return "n=0 mean=NA med=NA min=NA max=NA" if len(a)==0 else \
        f"n={len(a)} mean={a.mean():.1f} med={np.median(a):.1f} min={a.min():.1f} max={a.max():.1f}"
jan = [r for r in ev26 if r["date"][5:7]=="01"]; nov = [r for r in ev26 if r["date"][5:7]=="11"]
assert len(events)==79 and len(ev26)==27 and len(jan)==4 and len(nov)==5
assert f"{vals(jan,'nb').mean():.1f}"=="2928.5" and f"{vals(nov,'nb').mean():.1f}"=="2818.4"
assert f"{vals(jan,'px').mean():.1f}"=="100.5" and f"{vals(nov,'px').mean():.1f}"=="215.0"
assert f"{vals(nov,'px').mean()-vals(jan,'px').mean():.1f}"=="114.5"
print(f"ASSERT980 ok events79 ev26=27 jan_nb_mean={vals(jan,'nb').mean():.1f} nov_nb_mean={vals(nov,'nb').mean():.1f} "
      f"nb_diff={vals(nov,'nb').mean()-vals(jan,'nb').mean():.1f} jan_px_mean={vals(jan,'px').mean():.1f} "
      f"nov_px_mean={vals(nov,'px').mean():.1f} px_diff=+{vals(nov,'px').mean()-vals(jan,'px').mean():.1f}")
print(f"PANEL {days[0]}..{days[-1]} T={T} N={N} main={int(main.sum())} window={days[S]}..{days[e]}")
print(f"EVENTS total={len(events)} indep_iso_weeks={len({dt.date.fromisoformat(r['date']).isocalendar()[:2] for r in events})} "
      f"with_nb={sum(r['nb'] is not None for r in events)} executed_seq={len(exec_dates)} ev26={len(ev26)} exec26={sum(r['exec'] for r in ev26)}")
print("DEF px=nonST_t-price_ge3 sequential_order_dependent ST_and_lt3_counted_in_ST_step cause_unverified")
print("FUNNEL_ORDER " + ">".join(FUNNEL))

# monthly event layer: 2026 vs 2021-25 same month pooled
mrows = {}
for mo in range(1,13):
    r26 = [r for r in ev26 if r["date"][5:7]==f"{mo:02d}"]
    ro = [r for r in old if r["date"][5:7]==f"{mo:02d}"]
    p26, po, n26, no = vals(r26,'px'), vals(ro,'px'), vals(r26,'nb'), vals(ro,'nb')
    base26 = np.array([r["fun"][2] for r in r26 if r["nb"] is not None], float)
    share = f"{100*p26.mean()/base26.mean():.2f}%" if len(p26) else "NA"
    dpx = f"{p26.mean()-po.mean():+.1f}" if len(p26) and len(po) else "NA"
    dnb = f"{n26.mean()-no.mean():+.1f}" if len(n26) and len(no) else "NA"
    mrows[mo] = (p26, po, n26, no)
    print(f"MONTH 2026-{mo:02d} events={len(r26)} px[{st(p26)}] px_share_of_nonST={share} nb[{st(n26)}] | "
          f"2021-25_same_month events={len(ro)} px[{st(po)}] nb[{st(no)}] | diff_px_2026_minus_old={dpx} diff_nb={dnb}")
for y in range(2021,2027):
    recs=[r for r in events if r["date"][:4]==str(y)]
    print(f"YEAR {y} events={len(recs)} px[{st(vals(recs,'px'))}] nb[{st(vals(recs,'nb'))}]")
print(f"YEAR 2021-25_pooled events={len(old)} px[{st(vals(old,'px'))}] nb[{st(vals(old,'nb'))}]")
print(f"YEAR 2026_all events={len(ev26)} px[{st(vals(ev26,'px'))}] nb[{st(vals(ev26,'nb'))}]")
print("NB_MISSING " + " ".join(r['date'] for r in events if r['nb'] is None) + " (px excluded with nb-missing, funnel warmup)")

# alignment 2026: event level + monthly means + first differences (descriptive)
px26, nb26 = vals(ev26,'px'), vals(ev26,'nb')
sl, ic = np.polyfit(px26, nb26, 1)
print(f"ALIGN2026_EVENT n={len(px26)} corr_px_nb={np.corrcoef(px26,nb26)[0,1]:.4f} "
      f"spearman={stats.spearmanr(px26,nb26).statistic:.4f} ols_nb_on_px slope={sl:.4f} intercept={ic:.1f} "
      f"px_range={px26.min():.0f}..{px26.max():.0f} nb_range={nb26.min():.0f}..{nb26.max():.0f}")
mos = [mo for mo in range(1,13) if len(mrows[mo][0])]
mp = np.array([mrows[mo][0].mean() for mo in mos]); mn = np.array([mrows[mo][2].mean() for mo in mos])
slm, icm = np.polyfit(mp, mn, 1)
print(f"ALIGN2026_MONTHLY months={','.join(f'{m:02d}' for m in mos)} n_months={len(mos)} corr_pxmean_nbmean={np.corrcoef(mp,mn)[0,1]:.4f} "
      f"spearman={stats.spearmanr(mp,mn).statistic:.4f} ols slope={slm:.4f} intercept={icm:.1f}")
# consecutive available-month first differences (Apr missing: Mar->May spans 2mo, flagged)
for a,b in zip(mos[:-1], mos[1:]):
    print(f"DIFF 2026-{a:02d}->2026-{b:02d} span_mo={b-a} d_px={mrows[b][0].mean()-mrows[a][0].mean():+.1f} "
          f"d_nb={mrows[b][2].mean()-mrows[a][2].mean():+.1f} sum_dpx_plus_dnb={mrows[b][0].mean()-mrows[a][0].mean()+mrows[b][2].mean()-mrows[a][2].mean():+.1f}")
dp = np.diff(mp); dn_ = np.diff(mn)
print(f"DIFF_SUMMARY n_steps={len(dp)} corr_dpx_dnb={np.corrcoef(dp,dn_)[0,1]:.4f} "
      f"sign_opposite={int(np.sum(dp*dn_<0))}/{len(dp)} mean_abs_dpx={np.abs(dp).mean():.1f} mean_abs_dnb={np.abs(dn_).mean():.1f}")
print(f"JAN_NOV d_px={vals(nov,'px').mean()-vals(jan,'px').mean():+.1f} d_nb={vals(nov,'nb').mean()-vals(jan,'nb').mean():+.1f} "
      f"offset_other_steps={vals(nov,'nb').mean()-vals(jan,'nb').mean()+vals(nov,'px').mean()-vals(jan,'px').mean():+.1f} "
      f"(d_nb = -d_px + offset; offset from traded/ST/nhist/entry steps)")
# old-period alignment for context
pxo, nbo = vals(old,'px'), vals(old,'nb')
print(f"ALIGN_2021-25_EVENT n={len(pxo)} corr_px_nb={np.corrcoef(pxo,nbo)[0,1]:.4f} spearman={stats.spearmanr(pxo,nbo).statistic:.4f}")

# all-trading-day background (same funnel, panic or not, t<e)
alldays = [(days[t], funnel(t)) for t in range(S,e)]
def arow(label, rows):
    if not rows: print(f"ALLDAYS {label} n_days=0 NA"); return
    px = np.array([f[2]-f[3] for _,f in rows], float); nb = np.array([f[-1] for _,f in rows], float)
    base = np.array([f[2] for _,f in rows], float)
    print(f"ALLDAYS {label} n_days={len(rows)} px mean={px.mean():.1f} med={np.median(px):.1f} min={px.min():.0f} max={px.max():.0f} "
          f"px_share_of_nonST={100*px.mean()/base.mean():.2f}% nb_elig mean={nb.mean():.1f} med={np.median(nb):.1f}")
for mo in range(1,13):
    arow(f"2026-{mo:02d}", [r for r in alldays if r[0][:7]==f"2026-{mo:02d}"])
for mo in range(1,13):
    arow(f"2021-25_same_month_{mo:02d}", [r for r in alldays if r[0][:4]<='2025' and r[0][5:7]==f"{mo:02d}"])
for y in range(2021,2027):
    arow(f"year{y}", [r for r in alldays if r[0][:4]==str(y)])
aj=[r for r in alldays if r[0][:7]=="2026-01"]; an=[r for r in alldays if r[0][:7]=="2026-11"]
pxj=np.mean([f[2]-f[3] for _,f in aj]); pxn=np.mean([f[2]-f[3] for _,f in an])
nbj=np.mean([f[-1] for _,f in aj]); nbn=np.mean([f[-1] for _,f in an])
print(f"ALLDAYS_JAN_NOV px {pxj:.1f}->{pxn:.1f} d={pxn-pxj:+.1f} nb_elig {nbj:.1f}->{nbn:.1f} d={nbn-nbj:+.1f}")
a26=[r for r in alldays if r[0][:4]=="2026"]
apx=np.array([f[2]-f[3] for _,f in a26],float); anb=np.array([f[-1] for _,f in a26],float)
print(f"ALLDAYS2026_ALIGN n_days={len(a26)} corr_px_nb={np.corrcoef(apx,anb)[0,1]:.4f} spearman={stats.spearmanr(apx,anb).statistic:.4f}")

# P2 executed-layer reconciliation (975 verbatim)
ex=[r for r in events if r["exec"]]
for c in COSTS:
    eq, curve, ui = 1.0, np.ones(e-S+1), 0
    exits=[(r["t"]+5, r["gross"]) for r in ex]
    for t in range(S,e+1):
        while ui<len(exits) and exits[ui][0]==t: eq*=1+exits[ui][1]-c; ui+=1
        curve[t-S]=eq
    mdd=float((curve/np.maximum.accumulate(curve)-1).min())
    print(f"EXEC cost={c} term={curve[-1]:.4f} mdd={mdd:.4f} n={len(ex)}")
    if c==0.005: curve05=curve
dd=np.array(days[S:e+1])
seg1=curve05[[i for i,x in enumerate(dd) if x<="2023-12-31"][-1]]
print(f"SEG05 2021-23={seg1:.4f} 2024-26_ratio={curve05[-1]/seg1:.4f}")
yr={}
for y in range(2021,2027):
    idx=np.where([x[:4]==str(y) for x in dd])[0]
    yr[y]=round(float(curve05[idx[-1]]/(curve05[max(idx[0]-1,0)] if y>2021 else 1.0)),4)
print(f"YEARLY05_exec_curve={yr}")
print("YEAR_EVENTS "+" ".join(f"{y}={sum(r['date'][:4]==str(y) for r in events)}" for y in range(2021,2027)))
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
bl=np.concatenate([[1.0],np.cumprod(1+mret[S+1:e+1])])
print(f"BENCH term={bl[-1]:.4f} mdd={float((bl/np.maximum.accumulate(bl)-1).min()):.4f}")
def wk(v):
    lr=np.diff(np.log(np.maximum(v,1e-12))); out={}
    for i,ds in enumerate(dd[1:]):
        k=dt.date.fromisoformat(ds).isocalendar()[:2]; out[k]=out.get(k,0)+lr[i]
    return out
a,b=wk(curve05),wk(bl); keys=sorted(set(a)&set(b))
av=np.array([a[k] for k in keys]); df_=np.array([a[k]-b[k] for k in keys])
print(f"WEEKLY n={len(keys)} t_self={stats.ttest_1samp(av,0).statistic:.3f} t_vs_bench={stats.ttest_1samp(df_,0).statistic:.3f}")
print("TRIALS=1 descriptive px composition/alignment only, no rule/filter/search; cause unverified")
print("DONE")
