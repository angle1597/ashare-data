#!/usr/bin/env python3
"""1024 panic 2024-02-05 basket constituent distribution: 5-day constituent
return quantiles (p5/p25/p50/p75/p95) and pre-entry limit-down-ish vs
non-limit-down-ish group daily paths/shares. Extends 1019, descriptive
only, zero new parameters/threshold scan, trials=1, cause unverified.
Original 1019 docstring follows.
1019 panic 2024-02-05 single-event composition: dn/nb/funnel and basket
daily path (t..t+5, entry t+1 open) vs high-group rest39 (1014) daily path,
plus top5-other4 / high-excl-target as accounting对照. Extends 1014
(single net05=+0.1419 event, dn rank2 of top5), descriptive only, zero new
parameters, trials=1, cause unverified. Original 1014/1009/1004 docstring follows.
1014 panic high-group dn top-5 events vs remaining 39: dates/basket returns composition. Extends 1009 (dn=2436/1457/1160/886/801 top5 vs rest39), descriptive only, zero new parameters, trials=1, cause unverified. Original 1009/1004 docstring follows.
1009 panic price-step percentile high-group dn entanglement composition.
Extends 1004: why high-group dn mean 244.6 vs low/mid ~97 in event
composition terms (quantiles, top-k sum shares, leave-top-k means, yearly
composition, dn correlations). Descriptive only, zero new parameters,
trials=1, cause unverified. Original 1004 docstring follows.
1004 panic price-step percentile vs basket return, full period 2021-26.
79 events in three percentile groups (same buckets as 994/999: low<50,
mid 50-<75, high>=75 -- NOT sample terciles), basket net05, yearly signs.
Descriptive only, trials=1, cause unverified. Reuses helper994/999
(989/984/980/975 funnel) exactly: dn=main&traded&~ISST&(R<=-0.095)&~bad
count>=50, t in [2021-01-04,2026-12-11); basket main&traded[t]&~ISST[t]&
Cf>=3&nhist>=120&traded[t+1]&finite O[t+1]&O[t+1]<Cf[t]*1.095, EW entry
t+1 open exit t+5 close; nb=basket size. px=nonST_t-price_ge3 sequential
(ST&<3 in ST step). Event percentile = share of that month's all trading
days with px strictly below event-day px (x100), Dec-2026 verified segment
12-01..08 only (12-09..11 isST placeholder False unverified, excluded).
Paper only, offline."""
import os, datetime as dt
from collections import Counter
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
            rec["idx"] = idx
            assert rec["fun"][-1] == rec["nb"]
    events.append(rec)
free, exec_dates = S, []
for rec in events:
    en, x = rec["t"]+1, rec["t"]+5
    if en < free or x > e or rec["gross"] is None: continue
    exec_dates.append(rec["date"]); free = x+1
for rec in events: rec["exec"] = rec["date"] in exec_dates

alldays = [(days[t], t, funnel(t)) for t in range(S, e)]
px_by_day = {ds: f[2]-f[3] for ds, _, f in alldays}
def month_px(ym):
    if ym == "2026-12":
        return [px_by_day[ds] for ds, _, _ in alldays if "2026-12-01" <= ds <= "2026-12-08"]
    return [px_by_day[ds] for ds, _, _ in alldays if ds[:7] == ym]

for r in events:
    mp = np.array(month_px(r["date"][:7]), float)
    r["month_n"] = len(mp)
    r["month_px_mean"] = float(mp.mean())
    r["pctile"] = 100.0*float((mp < r["px"]).mean())
    r["group"] = "LOW" if r["pctile"] < 50 else ("MID" if r["pctile"] < 75 else "HIGH")
    r["net05"] = None if r["gross"] is None else r["gross"]-0.005

low=[r for r in events if r["group"]=="LOW"]
mid=[r for r in events if r["group"]=="MID"]
high=[r for r in events if r["group"]=="HIGH"]
ge50=[r for r in events if r["pctile"]>=50]
# anchors from 994/999
assert len(events)==79 and len(low)==13 and len(mid)==22 and len(high)==44 and len(ge50)==66
assert sum(r['nb'] is not None for r in events)==75
assert [sum(r['date'][:4]==str(y) for r in events) for y in range(2021,2027)]==[12,12,2,19,7,27]
ev26=[r for r in events if r["date"][:4]=="2026"]
assert len(ev26)==27 and sum(r["group"]=="LOW" for r in ev26)==6
dec=[r for r in ev26 if r["date"][5:7]=="12"][0]
assert dec["date"]=="2026-12-04" and dec["dn"]==79 and dec["px"]==237 and dec["nb"]==2799 and f"{dec['pctile']:.1f}"=="66.7"
ist={ds:int((main & ISST[days.index(ds)]).sum()) for ds in ("2026-12-08","2026-12-09","2026-12-10","2026-12-11")}
assert ist["2026-12-09"]==ist["2026-12-10"]==ist["2026-12-11"]==0 and ist["2026-12-08"]>0
print(f"ASSERT1009 ok (1004 anchors) events79 low13 mid22 high44 ge50=66 with_nb75 yearly12/12/2/19/7/27 ev26=27 low26=6 dec26={dec['date']} dn={dec['dn']} px={dec['px']} nb={dec['nb']} pctile={dec['pctile']:.1f} isST_true={ist}")
print(f"PANEL {days[0]}..{days[-1]} T={T} N={N} main={int(main.sum())} window={days[S]}..{days[e]}")
print(f"EVENTS total={len(events)} indep_iso_weeks={len({dt.date.fromisoformat(r['date']).isocalendar()[:2] for r in events})} with_nb={sum(r['nb'] is not None for r in events)} no_nb={[r['date'] for r in events if r['nb'] is None]} executed_seq={len(exec_dates)}")
print("DEF groups=LOW pctile<50 / MID 50-<75 / HIGH >=75 (994/999 buckets, not sample terciles); px=nonST_t-price_ge3 sequential; pctile=100*share month alldays px strictly below event px; 2026-12 verified 12-01..08 only")
print("DEF basket_gross=EW t+1 open to t+5 close (942 basket A); net05=gross-0.005; event layer overlaps, NOT portfolio terminal; cause unverified")

def grp(label,recs):
    g=np.array([r["gross"] for r in recs if r["gross"] is not None],float); net=g-0.005
    p=np.array([r["pctile"] for r in recs],float)
    years=Counter(r["date"][:4] for r in recs)
    tt=stats.ttest_1samp(net,0) if len(net)>1 else None
    print(f"GROUP {label} n={len(recs)} with_nb={len(g)} share={len(recs)/79:.4f} years={dict(sorted(years.items()))} pctile_mean={p.mean():.1f} pctile_med={np.median(p):.1f} pctile_min={p.min():.1f} pctile_max={p.max():.1f} "
          f"px_mean={np.mean([r['px'] for r in recs]):.1f} dn_mean={np.mean([r['dn'] for r in recs]):.1f} dn_med={np.median([r['dn'] for r in recs]):.1f} "
          f"nb_mean={np.mean([r['nb'] for r in recs if r['nb'] is not None]):.1f} exec={sum(r['exec'] for r in recs)} "
          f"gross_mean={g.mean():+.4f} gross_med={np.median(g):+.4f} gross_sd={g.std(ddof=1):.4f} gross_min={g.min():+.4f} gross_max={g.max():+.4f} gross_win={int((g>0).sum())}/{len(g)} "
          f"net05_mean={net.mean():+.4f} net05_med={np.median(net):+.4f} net05_win={int((net>0).sum())}/{len(net)} net05_t_vs0={tt.statistic:.3f} p={tt.pvalue:.3f}")
    return g
print("GROUPS_FULL 2021-26 by within-month px pctile")
g_low=grp("LOW_lt50",low); g_mid=grp("MID_50_75",mid); g_high=grp("HIGH_ge75",high); g_ge=grp("GE50",ge50); g_all=grp("ALL79",events)
for lab,a,b in [("HIGH-LOW",g_high,g_low),("MID-LOW",g_mid,g_low),("HIGH-MID",g_high,g_mid),("GE50-LOW",g_ge,g_low)]:
    tt=stats.ttest_ind(a,b,equal_var=False)
    print(f"DIFF {lab} net05_mean_diff={a.mean()-b.mean():+.4f} net05_med_diff={np.median(a)-np.median(b):+.4f} welch_t={tt.statistic:.3f} p={tt.pvalue:.3f} (overlap/same-month, descriptive only)")

# correlation pctile vs net05 (with_nb only)
wr=[r for r in events if r["gross"] is not None]
p=np.array([r["pctile"] for r in wr]); net=np.array([r["net05"] for r in wr])
sp=stats.spearmanr(p,net); pe=stats.pearsonr(p,net)
print(f"CORR_FULL n={len(wr)} spearman_rho={sp.statistic:+.4f} p={sp.pvalue:.3f} pearson_r={pe.statistic:+.4f} p={pe.pvalue:.3f} (overlap, descriptive)")
for lab,recs in [("2021-23",[r for r in wr if r["date"][:4] in ("2021","2022","2023")]),
                 ("2024-26",[r for r in wr if r["date"][:4] in ("2024","2025","2026")])]:
    pp=np.array([r["pctile"] for r in recs]); nn=np.array([r["net05"] for r in recs])
    s=stats.spearmanr(pp,nn)
    print(f"CORR_SEG {lab} n={len(recs)} spearman_rho={s.statistic:+.4f} p={s.pvalue:.3f} net05_mean={nn.mean():+.4f} net05_med={np.median(nn):+.4f}")

print("YEAR_GROUP year group n with_nb pctile_mean net05_mean net05_med net05_win sign_mean")
year_signs={}
for y in range(2021,2027):
    yr=[r for r in events if r["date"][:4]==str(y)]
    means={}
    for lab in ("LOW","MID","HIGH","ALL"):
        recs=yr if lab=="ALL" else [r for r in yr if r["group"]==lab]
        nn=np.array([r["net05"] for r in recs if r["net05"] is not None],float)
        if len(recs)==0:
            print(f"YG {y} {lab} n=0 with_nb=0"); means[lab]=None; continue
        if len(nn)==0:
            print(f"YG {y} {lab} n={len(recs)} with_nb=0 pctile_mean={np.mean([r['pctile'] for r in recs]):.1f} net05=NA"); means[lab]=None; continue
        means[lab]=float(nn.mean())
        sign="+" if nn.mean()>0 else ("-" if nn.mean()<0 else "0")
        print(f"YG {y} {lab} n={len(recs)} with_nb={len(nn)} pctile_mean={np.mean([r['pctile'] for r in recs]):.1f} net05_mean={nn.mean():+.4f} net05_med={np.median(nn):+.4f} net05_win={int((nn>0).sum())}/{len(nn)} sign={sign}")
    # yearly spearman + high-low
    wr_y=[r for r in yr if r["net05"] is not None]
    if len(wr_y)>=3 and len({r['pctile'] for r in wr_y})>1:
        s=stats.spearmanr([r["pctile"] for r in wr_y],[r["net05"] for r in wr_y])
        rho=f"{s.statistic:+.4f} p={s.pvalue:.3f}"
    else:
        rho="NA"
    hl=None if (means.get("HIGH") is None or means.get("LOW") is None) else means["HIGH"]-means["LOW"]
    mono=None
    if all(means.get(k) is not None for k in ("LOW","MID","HIGH")):
        mono=bool(means["LOW"]<means["MID"]<means["HIGH"])
    year_signs[y]=dict(means=means,hl=hl,mono=mono)
    print(f"YEAR_SIGN {y} n={len(yr)} with_nb={len(wr_y)} spearman={rho} high_minus_low={('%+.4f'%hl) if hl is not None else 'NA'} hl_sign={('+' if hl>0 else '-') if hl is not None else 'NA'} mono_low_mid_high={mono}")
hl_years=[y for y,v in year_signs.items() if v["hl"] is not None]
print(f"SIGN_SUMMARY high_gt_low_years={[y for y in hl_years if year_signs[y]['hl']>0]} high_lt_low_years={[y for y in hl_years if year_signs[y]['hl']<0]} of={len(hl_years)} mono_years={[y for y,v in year_signs.items() if v['mono']]} mono_of={sum(v['mono'] is not None for v in year_signs.values())}")
for lab in ("LOW","MID","HIGH"):
    pos=[y for y,v in year_signs.items() if v["means"].get(lab) is not None and v["means"][lab]>0]
    neg=[y for y,v in year_signs.items() if v["means"].get(lab) is not None and v["means"][lab]<0]
    print(f"GROUP_YEAR_SIGNS {lab} pos_years={pos} neg_years={neg}")


# ---- 1009 extension: dn composition by percentile group (descriptive) ----
# No new thresholds/bins/rules: quantiles, ranked top-k sum shares and
# leave-top-k means are accounting identities on the same 79 events.
assert f"{np.mean([r['dn'] for r in high]):.1f}"=="244.6"
assert f"{np.mean([r['dn'] for r in low]):.1f}"=="97.3"
assert f"{np.mean([r['dn'] for r in mid]):.1f}"=="96.8"
print("DN_COMP_DEF dn=limit-down-ish count (R<=-0.095) on event day; groups as 1004; quantiles linear interpolation; topk_share=sum(top k dn)/sum(group dn); leave_topk_mean=mean of remaining dn; accounting only, no threshold/rule, cause unverified")
def dnstats(label, recs):
    a=np.array(sorted((r["dn"] for r in recs), reverse=True), float)
    q=np.quantile(a,[0,0.25,0.5,0.75,0.9,1.0])
    tops=" ".join(f"top{k}_share={a[:k].sum()/a.sum():.4f}" for k in (1,2,3,5,10) if k<=len(a))
    leaves=" ".join(f"leave_top{k}_mean={a[k:].mean():.1f}(n={len(a)-k})" for k in (1,2,3,5,10) if k<len(a))
    print(f"DNSTAT {label} n={len(a)} sum={int(a.sum())} mean={a.mean():.1f} sd={a.std(ddof=1):.1f} min={q[0]:.0f} p25={q[1]:.1f} med={q[2]:.1f} p75={q[3]:.1f} p90={q[4]:.1f} max={q[5]:.0f} {tops} {leaves}")
    return a
dn_low=dnstats("LOW_lt50",low); dn_mid=dnstats("MID_50_75",mid); dn_high=dnstats("HIGH_ge75",high)
dnstats("HIGH_with_nb",[r for r in high if r["nb"] is not None])
dnstats("HIGH_exec",[r for r in high if r["exec"]])
dnstats("HIGH_nonexec",[r for r in high if not r["exec"]])
dnstats("ALL79",events)
# mean gaps and how much of high sum sits above low/mid means (accounting)
for lab,base in (("LOW",dn_low),("MID",dn_mid)):
    print(f"DN_GAP HIGH-{lab} mean_diff={dn_high.mean()-base.mean():+.1f} med_diff={np.median(dn_high)-np.median(base):+.1f} p75_diff={np.quantile(dn_high,0.75)-np.quantile(base,0.75):+.1f} p90_diff={np.quantile(dn_high,0.9)-np.quantile(base,0.9):+.1f} high_sum={int(dn_high.sum())} high_sum_at_{lab}_mean_x44={base.mean()*44:.1f} excess={dn_high.sum()-base.mean()*44:.1f}")
print("DN_YEAR year group n dn_sum dn_mean dn_med dn_max share_of_group_dn_sum")
for y in range(2021,2027):
    for lab,recs in (("LOW",low),("MID",mid),("HIGH",high)):
        yr=[r for r in recs if r["date"][:4]==str(y)]
        if not yr:
            print(f"DNY {y} {lab} n=0"); continue
        a=np.array([r["dn"] for r in yr],float); tot=sum(r["dn"] for r in recs)
        print(f"DNY {y} {lab} n={len(yr)} dn_sum={int(a.sum())} dn_mean={a.mean():.1f} dn_med={np.median(a):.1f} dn_max={int(a.max())} share_of_group_dn_sum={a.sum()/tot:.4f}")
for lab,recs in (("HIGH",high),("LOW",low),("MID",mid),("ALL",events)):
    top=sorted(recs,key=lambda r:-r["dn"])[:12 if lab in ("HIGH","ALL") else 5]
    tot=sum(r["dn"] for r in recs); cum=0
    for i,r in enumerate(top,1):
        cum+=r["dn"]
        ns=f"{r['net05']:+.4f}" if r["net05"] is not None else "None"
        print(f"DN_TOP {lab} rank={i} {r['date']} group={r['group']} dn={r['dn']} share={r['dn']/tot:.4f} cum_share={cum/tot:.4f} px={r['px']} pctile={r['pctile']:.1f} net05={ns} exec={int(r['exec'])}")
# overlap of distributions (rank accounting, no cut chosen)
print(f"DN_OVERLAP high_dn_le_low_med({np.median(dn_low):.0f})={int((dn_high<=np.median(dn_low)).sum())}/44 high_dn_le_mid_med({np.median(dn_mid):.0f})={int((dn_high<=np.median(dn_mid)).sum())}/44 high_dn_le_low_max({int(dn_low.max())})={int((dn_high<=dn_low.max()).sum())}/44 high_dn_le_mid_max({int(dn_mid.max())})={int((dn_high<=dn_mid.max()).sum())}/44 low_dn_ge_high_med({np.median(dn_high):.0f})={int((dn_low>=np.median(dn_high)).sum())}/13 mid_dn_ge_high_med={int((dn_mid>=np.median(dn_high)).sum())}/22")
wr=[r for r in events if r["gross"] is not None]
for lab,recs in (("ALL79",events),("ALL_with_nb",wr),("HIGH_with_nb",[r for r in high if r["gross"] is not None]),("LOWMID_with_nb",[r for r in low+mid if r["gross"] is not None])):
    sp=stats.spearmanr([r["pctile"] for r in recs],[r["dn"] for r in recs])
    line=f"DN_CORR {lab} n={len(recs)} spearman_pctile_dn={sp.statistic:+.4f} p={sp.pvalue:.3f}"
    sub=[r for r in recs if r["net05"] is not None]
    if len(sub)>=3:
        s2=stats.spearmanr([r["dn"] for r in sub],[r["net05"] for r in sub])
        line+=f" spearman_dn_net05={s2.statistic:+.4f} p={s2.pvalue:.3f} (n={len(sub)})"
    print(line+" (overlap/same-month, descriptive only)")
print("DN_NOTE mean gap is composition accounting only; whether pctile, dn, px, month or something else drives basket returns is unverified; no decomposition/attribution, no filter")


# ---- 1014 extension: high-group dn top-5 vs remaining 39 (descriptive) ----
# Top-5 defined solely by 1009 dn ranking (no new threshold/search).
high_sorted=sorted(high,key=lambda r:-r["dn"])
top5=high_sorted[:5]; rest39=high_sorted[5:]
assert [r["dn"] for r in top5]==[2436,1457,1160,886,801], [r["dn"] for r in top5]
assert len(top5)==5 and len(rest39)==39 and len(high)==44
assert sum(r["dn"] for r in top5)==6740 and sum(r["dn"] for r in rest39)==4023
assert all(r["gross"] is not None for r in top5)
assert sum(r["gross"] is not None for r in rest39)==37
print(f"ASSERT1014 ok top5_dn={[r['dn'] for r in top5]} top5_dates={[r['date'] for r in top5]} rest39_n={len(rest39)} top5_dn_sum={sum(r['dn'] for r in top5)} rest39_dn_sum={sum(r['dn'] for r in rest39)} high_dn_sum={sum(r['dn'] for r in high)} top5_share={sum(r['dn'] for r in top5)/sum(r['dn'] for r in high):.4f}")
print("TOP5_DEF top5=high group (pctile>=75, n=44) ranked by dn desc first5 (1009 ranking, fixed); rest39=remaining high events; basket gross/net05 as 1009; event layer overlaps, sums/means are accounting only NOT portfolio terminal; cause unverified")
for i,r in enumerate(top5,1):
    print(f"TOP5_EV rank={i} {r['date']} entry={days[r['t']+1]} exit={days[r['t']+5]} dn={r['dn']} share_high_dn={r['dn']/sum(x['dn'] for x in high):.4f} px={r['px']} pctile={r['pctile']:.1f} month_n={r['month_n']} nb={r['nb']} gross={r['gross']:+.4f} net05={r['net05']:+.4f} exec={int(r['exec'])}")
def cmpstats(label,recs):
    wr=[r for r in recs if r["gross"] is not None]
    dn=np.array([r["dn"] for r in recs],float); px=np.array([r["px"] for r in recs],float)
    pc=np.array([r["pctile"] for r in recs],float); nb=np.array([r["nb"] for r in wr],float)
    g=np.array([r["gross"] for r in wr],float); net=g-0.005
    yrs=Counter(r["date"][:4] for r in recs)
    print(f"CMP {label} n={len(recs)} with_nb={len(wr)} years={dict(sorted(yrs.items()))} exec={sum(r['exec'] for r in recs)}/{len(recs)} "
          f"dn_sum={int(dn.sum())} dn_mean={dn.mean():.1f} dn_med={np.median(dn):.1f} dn_min={int(dn.min())} dn_max={int(dn.max())} "
          f"px_mean={px.mean():.1f} px_med={np.median(px):.1f} px_min={int(px.min())} px_max={int(px.max())} "
          f"pctile_mean={pc.mean():.1f} pctile_med={np.median(pc):.1f} pctile_min={pc.min():.1f} pctile_max={pc.max():.1f} "
          f"nb_mean={nb.mean():.1f} nb_med={np.median(nb):.1f} nb_min={int(nb.min())} nb_max={int(nb.max())} "
          f"gross_mean={g.mean():+.4f} gross_med={np.median(g):+.4f} gross_sd={g.std(ddof=1):.4f} gross_min={g.min():+.4f} gross_max={g.max():+.4f} gross_sum={g.sum():+.4f} gross_win={int((g>0).sum())}/{len(g)} "
          f"net05_mean={net.mean():+.4f} net05_med={np.median(net):+.4f} net05_sd={net.std(ddof=1):.4f} net05_min={net.min():+.4f} net05_max={net.max():+.4f} net05_sum={net.sum():+.4f} net05_win={int((net>0).sum())}/{len(net)}")
    return wr,g,net
w_top,g_top,net_top=cmpstats("TOP5",top5)
w_rest,g_rest,net_rest=cmpstats("REST39",rest39)
w_high,g_high,net_high=cmpstats("HIGH44",high)
for lab,a,b in [("TOP5-REST39_gross",g_top,g_rest),("TOP5-REST39_net05",net_top,net_rest)]:
    tt=stats.ttest_ind(a,b,equal_var=False)
    print(f"CMP_DIFF {lab} mean_diff={a.mean()-b.mean():+.4f} med_diff={np.median(a)-np.median(b):+.4f} welch_t={tt.statistic:.3f} p={tt.pvalue:.3f} (n=5 vs 37, overlap, descriptive only)")
print(f"CMP_SHARE top5_dn_share_high={sum(r['dn'] for r in top5)/sum(r['dn'] for r in high):.4f} top5_net05_sum={net_top.sum():+.4f} rest39_net05_sum={net_rest.sum():+.4f} high_net05_sum={net_high.sum():+.4f} top5_share_high_net05_sum={net_top.sum()/net_high.sum():.4f} top5_gross_sum={g_top.sum():+.4f} high_gross_sum={g_high.sum():+.4f} top5_share_high_gross_sum={g_top.sum()/g_high.sum():.4f} (accounting sums over overlapping events, NOT portfolio)")
for lab,recs in [("TOP5",top5),("REST39",rest39)]:
    for seg,years in [("2021-23",("2021","2022","2023")),("2024-26",("2024","2025","2026"))]:
        sub=[r for r in recs if r["date"][:4] in years and r["net05"] is not None]
        if sub:
            nn=np.array([r["net05"] for r in sub])
            print(f"CMP_SEG {lab} {seg} n={len([r for r in recs if r['date'][:4] in years])} with_nb={len(sub)} net05_mean={nn.mean():+.4f} net05_med={np.median(nn):+.4f} net05_sum={nn.sum():+.4f} net05_win={int((nn>0).sum())}/{len(nn)} dn_mean={np.mean([r['dn'] for r in recs if r['date'][:4] in years]):.1f}")
        else:
            print(f"CMP_SEG {lab} {seg} n=0 with_nb=0")
    for y in range(2021,2027):
        sub=[r for r in recs if r["date"][:4]==str(y)]
        if not sub: print(f"CMP_YEAR {lab} {y} n=0"); continue
        nn=np.array([r["net05"] for r in sub if r["net05"] is not None],float)
        ns=f"net05_mean={nn.mean():+.4f} net05_sum={nn.sum():+.4f} win={int((nn>0).sum())}/{len(nn)}" if len(nn) else "net05=NA"
        print(f"CMP_YEAR {lab} {y} n={len(sub)} with_nb={len(nn)} dn_sum={sum(r['dn'] for r in sub)} dn_mean={np.mean([r['dn'] for r in sub]):.1f} {ns} dates={[r['date'] for r in sub]}")
# rest39 detail sorted by dn desc (for audit)
print("REST39_DETAIL rank_in_high date dn px pctile nb gross net05 exec")
for i,r in enumerate(rest39,6):
    gs=f"{r['gross']:+.4f}" if r["gross"] is not None else "None"
    ns=f"{r['net05']:+.4f}" if r["net05"] is not None else "None"
    print(f"REST39 rank={i} {r['date']} dn={r['dn']} px={r['px']} pctile={r['pctile']:.1f} nb={r['nb']} gross={gs} net05={ns} exec={int(r['exec'])}")
# within top5 / rest39 dn-net05 rank (descriptive, tiny n)
for lab,recs in [("TOP5",top5),("REST39_with_nb",w_rest),("HIGH_with_nb",w_high)]:
    sp=stats.spearmanr([r["dn"] for r in recs],[r["net05"] for r in recs])
    print(f"CMP_CORR {lab} n={len(recs)} spearman_dn_net05={sp.statistic:+.4f} p={sp.pvalue:.3f} (descriptive only)")
print("TOP5_NOTE composition only; why these 5 dates / basket returns differ or not is unverified; no attribution, no filter/rule")

# ---- 1019 extension: 2024-02-05 single event dn/nb/basket daily path ----
# Target fixed by 1014 (top5 rank2, net05=+0.1419);对照 rest39 (37 with nb)
# primary, top5-other4 and high44-excl-target accounting only. No new
# threshold/bin/rule: dn split inside basket reuses dn definition R<=-0.095.
tgt=[r for r in events if r["date"]=="2024-02-05"]
assert len(tgt)==1; tgt=tgt[0]
assert tgt in top5 and top5[1] is tgt
assert tgt["dn"]==1457 and tgt["nb"]==2718 and tgt["px"]==359
assert f"{tgt['pctile']:.1f}"=="80.0" and f"{tgt['net05']:+.4f}"=="+0.1419" and f"{tgt['gross']:+.4f}"=="+0.1469"
assert [r["dn"] for r in top5]==[2436,1457,1160,886,801]
assert f"{net_rest.mean():+.4f}"=="+0.0259" and len(w_rest)==37 and len(rest39)==39
assert tgt["exec"]==1 and days[tgt["t"]+1]=="2024-02-06" and days[tgt["t"]+5]=="2024-02-20"
print(f"ASSERT1019 ok target=2024-02-05 dn={tgt['dn']} nb={tgt['nb']} px={tgt['px']} pctile={tgt['pctile']:.1f} gross={tgt['gross']:+.4f} net05={tgt['net05']:+.4f} entry={days[tgt['t']+1]} exit={days[tgt['t']+5]} exec={int(tgt['exec'])} top5_dn={[r['dn'] for r in top5]} rest39_n={len(rest39)} rest39_with_nb={len(w_rest)} rest39_net05_mean={net_rest.mean():+.4f}")
print("EV1019_DEF target=2024-02-05 (1014 top5 rank2); basket fixed at t (nb names), cum_k=mean(C[t+k]/O[t+1]-1) k=1..5 buy-hold EW as gross def (k=5 equals gross); incr_k=cum_k-cum_{k-1} (cum_0=0 at entry open); dn_k/px_k are market counts on t+k (px sequential funnel step); rest39 path = mean/median across 37 rest39 events with nb of same cum_k; overlap/same-month, descriptive only, cause unverified")

def basket_cum(rec):
    idx=rec["idx"]; en=rec["t"]+1; out=[]
    for k in range(1,6):
        v=C[rec["t"]+k,idx]/O[en,idx]-1
        out.append(v)
    return out  # list of constituent arrays k=1..5

def path_means(recs):
    # returns per-k array across events of cum_k mean, and win share
    per_k=[[] for _ in range(5)]
    for r in recs:
        for k,v in enumerate(basket_cum(r)):
            per_k[k].append(float(np.nanmean(v)))
    return [np.array(x,float) for x in per_k]

rest_path=path_means(w_rest)
top4=[r for r in top5 if r is not tgt]
top4_path=path_means(top4)
high_excl=[r for r in w_high if r is not tgt]
high_excl_path=path_means(high_excl)
assert len(top4)==4 and len(high_excl)==41
# funnel / nb composition
fun_labels=["main","traded_t","nonST_t","price_ge3","nhist_ge120","traded_entry","finite_open_entry","open_lt_1.095Cf_t(=nb)"]
print(f"FUN1019 target_funnel={tgt['fun']} labels={fun_labels}")
for i,lab in enumerate(fun_labels):
    rv=np.array([r["fun"][i] for r in w_rest],float)  # 37 with nb; 2 no-nb early events excluded from funnel means
    hv=np.array([r["fun"][i] for r in w_high],float)
    print(f"FUN1019_STEP {i} {lab} target={tgt['fun'][i]} rest39withnb37_mean={rv.mean():.1f} rest39withnb37_med={np.median(rv):.1f} rest39withnb37_min={int(rv.min())} rest39withnb37_max={int(rv.max())} highwithnb42_mean={hv.mean():.1f} highwithnb42_med={np.median(hv):.1f}")
nb_high_sorted=sorted([r["nb"] for r in w_high])
print(f"NB1019 target_nb={tgt['nb']} rank_asc_in_high42={nb_high_sorted.index(tgt['nb'])+1}/42 share_below={sum(x<tgt['nb'] for x in nb_high_sorted)/42:.4f} rest39_nb_mean={np.mean([r['nb'] for r in w_rest]):.1f} rest39_nb_med={np.median([r['nb'] for r in w_rest]):.1f} top5_nb={[r['nb'] for r in top5]}")
print(f"DN1019 target_dn={tgt['dn']} share_high_dn={tgt['dn']/sum(r['dn'] for r in high):.4f} share_top5_dn={tgt['dn']/sum(r['dn'] for r in top5):.4f} share_all79_dn={tgt['dn']/sum(r['dn'] for r in events):.4f} rest39_dn_mean={np.mean([r['dn'] for r in rest39]):.1f} rest39_dn_med={np.median([r['dn'] for r in rest39]):.1f} rest39_dn_max={max(r['dn'] for r in rest39)} ratio_to_rest39_mean={tgt['dn']/np.mean([r['dn'] for r in rest39]):.2f}")
print(f"NET1019 target_net05={tgt['net05']:+.4f} rest39_net05_mean={net_rest.mean():+.4f} rest39_net05_med={np.median(net_rest):+.4f} diff_vs_rest39_mean={tgt['net05']-net_rest.mean():+.4f} top5_other4_net05_mean={np.mean([r['net05'] for r in top4]):+.4f} top5_other4_net05={[round(r['net05'],4) for r in top4]} high_excl41_net05_mean={np.mean([r['net05'] for r in high_excl]):+.4f} target_share_top5_net05_sum={tgt['net05']/net_top.sum():.4f} target_share_high_net05_sum={tgt['net05']/net_high.sum():.4f} rank_net05_desc_high42={sorted([r['net05'] for r in w_high],reverse=True).index(tgt['net05'])+1}/42")
# event-day basket state + entry gap
idx=tgt["idx"]; t0=tgt["t"]; en=t0+1
r_t=R[t0,idx]; gap=O[en,idx]/Cf[t0,idx]-1
print(f"DAY0 {tgt['date']} dn={tgt['dn']} px={tgt['px']} pctile={tgt['pctile']:.1f} month_n={tgt['month_n']} basket_R_t_mean={np.nanmean(r_t):+.4f} basket_R_t_med={np.nanmedian(r_t):+.4f} basket_dn_share_t={np.mean(r_t<=-0.095):.4f} basket_dn_n_t={int((r_t<=-0.095).sum())}/{len(idx)} entry_gap_mean={np.nanmean(gap):+.4f} entry_gap_med={np.nanmedian(gap):+.4f} entry_gap_p10={np.nanquantile(gap,0.1):+.4f} entry_gap_p90={np.nanquantile(gap,0.9):+.4f}")
# relative dn/px for rest39 (t+k market counts)
def rel_counts(recs,k,arr):
    return np.array([arr[r["t"]+k] for r in recs if r["t"]+k<=e],float)
px_arr=np.array([px_by_day.get(ds,np.nan) for ds in days],float)
tgt_cums=basket_cum(tgt); prev=0.0
for k in range(0,6):
    ds=days[t0+k]
    dn_rest=rel_counts(rest39,k,dn); px_rest=rel_counts(rest39,k,px_arr)
    if k==0:
        print(f"PATH k=0 {ds} dn={int(dn[t0])} px={int(px_arr[t0])} rest39_dn_mean={dn_rest.mean():.1f} rest39_dn_med={np.median(dn_rest):.1f} rest39_px_mean={px_rest.mean():.1f} rest39_px_med={np.median(px_rest):.1f} cum=NA(entry_next_open)")
    else:
        v=tgt_cums[k-1]; cum=float(np.nanmean(v)); incr=cum-prev; prev=cum
        rp=rest_path[k-1]; tp=top4_path[k-1]; hp=high_excl_path[k-1]
        print(f"PATH k={k} {ds} dn={int(dn[t0+k])} px={int(px_arr[t0+k])} rest39_dn_mean={dn_rest.mean():.1f} rest39_dn_med={np.median(dn_rest):.1f} rest39_px_mean={px_rest.mean():.1f} "
              f"cum={cum:+.4f} incr={incr:+.4f} const_med={np.nanmedian(v):+.4f} const_p10={np.nanquantile(v,0.1):+.4f} const_p90={np.nanquantile(v,0.9):+.4f} const_win={np.nanmean(v>0):.4f} finite_n={int(np.isfinite(v).sum())}/{len(idx)} "
              f"rest39_cum_mean={rp.mean():+.4f} rest39_cum_med={np.median(rp):+.4f} rest39_cum_p25={np.quantile(rp,0.25):+.4f} rest39_cum_p75={np.quantile(rp,0.75):+.4f} rest39_win={np.mean(rp>0):.4f} diff_vs_rest39_mean={cum-rp.mean():+.4f} "
              f"top4_cum_mean={tp.mean():+.4f} high_excl41_cum_mean={hp.mean():+.4f}")
assert abs(float(np.nanmean(tgt_cums[4]))-tgt["gross"])<1e-12
# rest39 increments + target share of final cum by day
rest_cum_means=np.array([x.mean() for x in rest_path])
tgt_cum_means=np.array([float(np.nanmean(v)) for v in tgt_cums])
print(f"PATH_SUM target_cum={[f'{x:+.4f}' for x in tgt_cum_means]} target_incr={[f'{x:+.4f}' for x in np.diff(np.concatenate([[0.0],tgt_cum_means]))]} rest39_cum_mean={[f'{x:+.4f}' for x in rest_cum_means]} rest39_incr_mean={[f'{x:+.4f}' for x in np.diff(np.concatenate([[0.0],rest_cum_means]))]} diff_cum={[f'{x:+.4f}' for x in tgt_cum_means-rest_cum_means]}")
# constituent exit distribution + dn-at-t split (existing dn def only)
v_exit=tgt_cums[4]; is_dn_t=(R[t0,idx]<=-0.095)
for lab,mask in [("ALL",np.ones(len(idx),bool)),("DN_AT_T",is_dn_t),("NONDN_AT_T",~is_dn_t)]:
    vv=v_exit[mask]
    print(f"EXIT1019 {lab} n={int(mask.sum())} share={mask.mean():.4f} gross_mean={np.nanmean(vv):+.4f} gross_med={np.nanmedian(vv):+.4f} gross_p10={np.nanquantile(vv,0.1):+.4f} gross_p90={np.nanquantile(vv,0.9):+.4f} win={np.nanmean(vv>0):.4f} contrib_to_gross={np.nansum(vv)/np.isfinite(v_exit).sum():+.4f} finite_n={int(np.isfinite(vv).sum())}")
# same dn-at-t split averaged over rest39 events (event-level means, accounting)
for lab,sel in [("DN_AT_T",True),("NONDN_AT_T",False)]:
    shares=[]; means=[]; contribs=[]
    for r in w_rest:
        ii=r["idx"]; m=(R[r["t"],ii]<=-0.095) if sel else ~(R[r["t"],ii]<=-0.095)
        vv=C[r["t"]+5,ii]/O[r["t"]+1,ii]-1
        shares.append(m.mean()); means.append(np.nanmean(vv[m]) if m.any() else np.nan)
        contribs.append(np.nansum(vv[m])/np.isfinite(vv).sum())
    print(f"EXIT1019_REST39 {lab} events={len(w_rest)} share_mean={np.mean(shares):.4f} share_med={np.median(shares):.4f} gross_mean_of_event_means={np.nanmean(means):+.4f} gross_med_of_event_means={np.nanmedian(means):+.4f} contrib_mean={np.mean(contribs):+.4f}")
# neighbouring high events in same window (overlap accounting, dates from EV list)
neigh=[r for r in high if r is not tgt and abs(r["t"]-t0)<=5]
for r in sorted(neigh,key=lambda r:r["t"]):
    print(f"NEIGH1019 {r['date']} dn={r['dn']} px={r['px']} pctile={r['pctile']:.1f} nb={r['nb']} net05={r['net05']:+.4f} exec={int(r['exec'])} dt_days={r['t']-t0:+d}")
print("EV1019_NOTE single event n=1 vs overlapping rest39/top4/high-excl accounting only; holiday gap inside holding window is calendar fact of dates above, why dn/basket moved is unverified; no attribution/filter/rule")

# ---- 1024 extension: basket constituent 5d distribution + pre-entry groups ----
# DEFINITION (written here, existing fields only, zero new threshold scan):
#   "pre-entry" = event day t=2024-02-05, the trading day immediately before
#   entry at t+1 open. Group DN_PRE (limit-down-ish before entry) = basket
#   constituents (idx fixed at t, nb names) with existing field R[t,idx]<=-0.095,
#   exactly the R<=-0.095 cut already used for the dn count and for 1019's
#   DN_AT_T split inside the basket (no other cut is tried). Group NONDN_PRE
#   = the complement within the basket, R[t,idx]>-0.095. Groups partition the
#   basket, so n_DN+n_NONDN=nb and shares sum to 1.
#   Constituent 5-day return = C[t+5,idx]/O[t+1,idx]-1 (same as basket gross
#   constituents, v_exit); quantiles p5/p25/p50/p75/p95 by linear
#   interpolation (np.nanquantile). Daily group path cum_k(group)=
#   mean(C[t+k]/O[t+1]-1) over group, k=1..5; incr_k=cum_k-cum_{k-1}
#   (cum_0=0 at entry open); contrib_k(group)=share(group)*cum_k(group),
#   an accounting identity: contrib_k(DN)+contrib_k(NONDN)=basket cum_k.
assert tgt["dn"]==1457 and tgt["nb"]==2718 and f"{tgt['net05']:+.4f}"=="+0.1419"
dn_pre=is_dn_t; nondn_pre=~is_dn_t
assert int(dn_pre.sum())+int(nondn_pre.sum())==tgt["nb"]==len(idx)
assert int(dn_pre.sum())==1233 and int(nondn_pre.sum())==1485  # 1019 EXIT1019 anchors
print(f"ASSERT1024 ok target=2024-02-05 dn={tgt['dn']} nb={tgt['nb']} net05={tgt['net05']:+.4f} gross={tgt['gross']:+.4f} dn_pre_n={int(dn_pre.sum())} nondn_pre_n={int(nondn_pre.sum())} dn_pre_share={dn_pre.mean():.4f} nondn_pre_share={nondn_pre.mean():.4f}")
print("DEF1024 pre_entry=event day t (2024-02-05, day before t+1 open entry); DN_PRE=basket constituents with existing R[t]<=-0.095 (same cut as dn count / 1019 DN_AT_T, zero new threshold scan); NONDN_PRE=complement R[t]>-0.095 within basket; constituent_5d=C[t+5]/O[t+1]-1; quantiles linear interpolation; cum_k(group)=mean(C[t+k]/O[t+1]-1) k=1..5; contrib_k=share*cum_k (sums to basket cum_k); descriptive only, cause unverified")
for lab,mask in [("ALL",np.ones(len(idx),bool)),("DN_PRE",dn_pre),("NONDN_PRE",nondn_pre)]:
    vv=v_exit[mask]; qs=np.nanquantile(vv,[0.05,0.25,0.5,0.75,0.95])
    print(f"DIST1024 {lab} n={int(mask.sum())} share={mask.mean():.4f} finite_n={int(np.isfinite(vv).sum())} mean={np.nanmean(vv):+.4f} sd={np.nanstd(vv,ddof=1):.4f} min={np.nanmin(vv):+.4f} p5={qs[0]:+.4f} p25={qs[1]:+.4f} p50={qs[2]:+.4f} p75={qs[3]:+.4f} p95={qs[4]:+.4f} max={np.nanmax(vv):+.4f} iqr={qs[3]-qs[1]:.4f} p95_p5={qs[4]-qs[0]:.4f} win={np.nanmean(vv>0):.4f} contrib_to_gross={np.nansum(vv)/np.isfinite(v_exit).sum():+.4f} share_of_gross={(np.nansum(vv)/np.isfinite(v_exit).sum())/tgt['gross']:.4f}")
prev_g={"DN_PRE":0.0,"NONDN_PRE":0.0}
for k in range(1,6):
    v=tgt_cums[k-1]; basket_cum_k=float(np.nanmean(v)); parts={}
    for lab,mask in [("DN_PRE",dn_pre),("NONDN_PRE",nondn_pre)]:
        vv=v[mask]; cum=float(np.nanmean(vv)); incr=cum-prev_g[lab]; prev_g[lab]=cum
        contrib=float(mask.mean()*cum); parts[lab]=(cum,incr,contrib)
        print(f"PATH1024 k={k} {days[t0+k]} {lab} n={int(mask.sum())} share={mask.mean():.4f} cum={cum:+.4f} incr={incr:+.4f} contrib={contrib:+.4f} const_med={np.nanmedian(vv):+.4f} const_p25={np.nanquantile(vv,0.25):+.4f} const_p75={np.nanquantile(vv,0.75):+.4f} win={np.nanmean(vv>0):.4f} finite_n={int(np.isfinite(vv).sum())}/{int(mask.sum())}")
    assert abs(parts["DN_PRE"][2]+parts["NONDN_PRE"][2]-basket_cum_k)<1e-12
    print(f"PATH1024_SUM k={k} {days[t0+k]} basket_cum={basket_cum_k:+.4f} dn_cum={parts['DN_PRE'][0]:+.4f} nondn_cum={parts['NONDN_PRE'][0]:+.4f} diff_nondn_minus_dn={parts['NONDN_PRE'][0]-parts['DN_PRE'][0]:+.4f} dn_incr={parts['DN_PRE'][1]:+.4f} nondn_incr={parts['NONDN_PRE'][1]:+.4f} dn_contrib={parts['DN_PRE'][2]:+.4f} nondn_contrib={parts['NONDN_PRE'][2]:+.4f} contrib_sum={parts['DN_PRE'][2]+parts['NONDN_PRE'][2]:+.4f}")
print("NOTE1024 single basket n=2718 constituents of one event (n=1 event); group split reuses existing R[t]<=-0.095 only, no threshold scan/filter/rule; why constituents/groups moved is unverified")

print("EV_DETAIL date group dn px pctile nb gross net05 exec")
for r in events:
    gs=f"{r['gross']:+.4f}" if r["gross"] is not None else "None"
    ns=f"{r['net05']:+.4f}" if r["net05"] is not None else "None"
    print(f"EV {r['date']} {r['group']} dn={r['dn']} px={r['px']} pctile={r['pctile']:.1f} nb={r['nb']} gross={gs} net05={ns} exec={int(r['exec'])}")
print("NOTE same-month events share month distribution and overlapping 5d baskets are not independent; yearly cells small (2023 n=2, no LOW/MID); no filter/rule, cause unverified")

# P2 executed-layer reconciliation (994/999 verbatim)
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
print("TRIALS=1 descriptive 2024-02-05 basket constituent 5d quantiles + pre-entry DN_PRE/NONDN_PRE daily paths/shares (extends 1019), zero new parameters/threshold scan, no rule/filter/search; cause unverified")
print("DONE")
