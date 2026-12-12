#!/usr/bin/env python3
"""1108 W4 delay-1-day 2026 non-head months (paper only).

1103对照: head months 2026-03/08 remaining trades (ex top5) mean +0.0040/+0.0041.
Question: in the other 10 months of 2026 (72 trades), what is monthly delta
direction (n/sum/mean/sign), and how does it compare with head-month remaining?
Descriptive only, no rule change, no parameter search. Fully reuses 1103
definition/frozen口径: engine helper981, panel helper942 ext
2021-01-04..2026-12-11 (2026 partial; 12-09..11 isST placeholder, unverified).
Event-paired layer 1079/1083/1098/1103; portfolio en+1/en+2 recomputed only
for P2 table and asserted vs 1047/1103. Offline."""
import os, hashlib, warnings, importlib.util
from collections import Counter
warnings.filterwarnings('ignore')
import numpy as np
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_w4, w4_events = h.Panel, h.run_w4, h.w4_events
summarize, weekly_log, mdd = h.summarize, h.weekly_log, h.mdd
COSTS = [0.0025, 0.005, 0.01]
EXPECTED_PORT = {(1,0.0025):4.8644,(1,0.005):3.4146,(1,0.01):1.6782,
                 (2,0.0025):6.6627,(2,0.005):4.9594,(2,0.01):2.7422}
# 1098 MONTH1098/CONC1098/HEAD5AGG constants, 4dp
EXP1098 = dict(n26=93, delta_sum=0.6871, delta_mean=0.0074, top5_sum=0.5445,
               top5_share=0.7924, rest88_sum=0.1426, rest88_mean=0.0016,
               mar_n=6, mar_sum=0.2452, mar_mean=0.0409, mar_head_n=2,
               mar_head_sum=0.2291, mar_ex_n=4, mar_ex_sum=0.0161, mar_ex_mean=0.0040,
               aug_n=15, aug_sum=0.3645, aug_mean=0.0243, aug_head_n=3,
               aug_head_sum=0.3153, aug_ex_n=12, aug_ex_sum=0.0492, aug_ex_mean=0.0041,
               head_months_n=21, head_months_sum=0.6098)
# 1103 MONTH1103/OTHER72/REM16 constants, 4dp: non-head months (mo,n,sum,mean)
EXP1103_MONTHS=[("2026-01",1,0.0089,0.0089),("2026-02",2,-0.0024,-0.0012),
 ("2026-04",10,-0.0631,-0.0063),("2026-05",2,0.0178,0.0089),
 ("2026-06",9,-0.2161,-0.0240),("2026-07",20,-0.1858,-0.0093),
 ("2026-09",2,0.0931,0.0465),("2026-10",3,0.0934,0.0311),
 ("2026-11",16,0.3291,0.0206),("2026-12",7,0.0024,0.0003)]
EXP1103=dict(other72_n=72,other72_sum=0.0774,other72_mean=0.0011,other72_med=0.0019,
 other72_pos=36,rem16_n=16,rem16_sum=0.0653,rem16_mean=0.0041,rem16_med=0.0069,rem16_pos=9)

def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()

def w4_events_param(p,a,b,hold):
    # Copy of 1047/1083/1098, rp_cap=0.5, band[0.96,0.97] fixed.
    by={}
    for en in range(max(a,2),b):
        cnd=np.where(p.LU[en-1] & ~p.LU[en-2] & p.main & p.valid[en-1] & ~p.ISST[en-1]
                     & (p.Cf[en-1]>=3) & np.isfinite(p.rp60[en-1]) & (p.rp60[en-1]<=0.5))[0]
        lst=[]
        for i in cnd:
            if not np.isfinite(p.O[en,i]) or p.O[en,i]<=0: continue
            op=p.O[en,i]/p.Cf[en-1,i]
            if not (0.96<=op<=0.97): continue
            x=en+hold
            while x<p.T and (not np.isfinite(p.C[x,i]) or (p.valid[x,i] and p.R[x,i]<=-0.095)): x+=1
            if x>=p.T: continue
            lst.append((int(i),float(op),x))
        if lst: by[en]=lst
    return by

def desc(v):
    v=np.asarray(v,float)
    return (f"mean={v.mean():+.4f} med={np.median(v):+.4f} p10={np.percentile(v,10):+.4f} "
            f"p90={np.percentile(v,90):+.4f} min={v.min():+.4f} max={v.max():+.4f} "
            f"pos={(v>0).sum()}/{len(v)} pos_share={(v>0).mean():.4f} sum={v.sum():+.4f}")

def main():
    ext=os.path.expanduser('~/workspace/helper942')
    p=Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST1108 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a=p.di["2021-01-04"]; b=p.di["2026-12-11"]; dates=p.days[a:b+1]
    ret_yrs=np.array([int(x[:4]) for x in dates[1:]])
    print(f"WINDOW1108 {dates[0]}..{dates[-1]} ndays={b-a+1}")
    print("CONV1108 event paired (1079/1083/1098口径): 255 frozen W4 signals, delayed exit=first "
          "non-missing/non-limitdown day >=orig_exit+1, 2 tail capped 2026-12-11 delta=0; net=gross-cost "
          "no f, delta=delayed_net-orig_net cost-invariant (0.5% shown); capital occupation/blocking NOT "
          "accounted; 2026-entry subset n=93, head=top5 delta (2026-03 x2 + 2026-08 x3 per 1098); "
          "month=entry month; non-head months=2026 months except 03/08 (72 trades, no head trades); "
          "head-month remaining=03 ex4 + 08 ex12; descriptive only")
    ew=np.concatenate([[1.0],np.cumprod(1+p.mret[a+1:b+1])]); ew_w=weekly_log(ew,dates)
    print(f"EW1108 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)} yr2026={np.prod(1+p.mret[a+1:b+1][ret_yrs==2026]):.4f}")

    bys={1:w4_events(p,a,b),2:w4_events_param(p,a,b,2)}
    assert bys[1]==w4_events_param(p,a,b,1)
    for hold in (1,2):
        print(f"EVENTS1108 hold=en+{hold} signals={sum(len(v) for v in bys[hold].values())} signal_days={len(bys[hold])}")
        for cost in COSTS:
            eqs,ntr=[],[]
            for sd in range(30):
                eq,tr=run_w4(p,a,b,cost,sd,bys[hold]); eqs.append(eq); ntr.append(len(tr))
            tm=float(np.median([e[-1] for e in eqs]))
            assert abs(tm-EXPECTED_PORT[(hold,cost)])<5e-5,(hold,cost,tm)
            print(f"PORT1108 hold=en+{hold} cost={cost:.3%} ntr_med={np.median(ntr):.0f} term_med={tm:.4f} mdd_med={np.median([mdd(e) for e in eqs]):.4f} expected1047_1098={EXPECTED_PORT[(hold,cost)]:.4f}")
            if cost==0.005: summarize(f"w4_en{hold}_1108",eqs,dates,ret_yrs,ew_w)

    rows=[]
    for en,lst in sorted(bys[1].items()):
        for i,op,x in lst:
            px=p.O[en,i]; y=x+1
            while y<p.T and (not np.isfinite(p.C[y,i]) or (p.valid[y,i] and p.R[y,i]<=-0.095)): y+=1
            capped=y>=p.T; y=min(y,b)
            rows.append(dict(en=en,i=i,x=x,y=y,capped=capped,g0=p.Cf[x,i]/px-1,g1=p.Cf[y,i]/px-1,
                             yr=int(p.days[en][:4]),mo=p.days[en][:7]))
    assert len(rows)==255 and sum(r['capped'] for r in rows)==2
    n0=np.array([r['g0']-0.005 for r in rows]); n1=np.array([r['g1']-0.005 for r in rows]); d=n1-n0
    print(f"EVENT1108 cost=0.500% n=255 orig {desc(n0)}")
    print(f"EVENT1108 cost=0.500% n=255 delayed {desc(n1)}")
    print(f"EVENT1108 cost=0.500% delta {desc(d)}")

    idx26=np.array([k for k,r in enumerate(rows) if r['yr']==2026])
    order=idx26[np.argsort(-d[idx26])]; top5=order[:5]; top5set=set(top5.tolist())
    rest88=order[5:]
    print(f"Y2026_1108 n={len(idx26)} delta {desc(d[idx26])} top5_sum={d[top5].sum():+.4f} top5_share={d[top5].sum()/d[idx26].sum():.4f} rest88 {desc(d[rest88])}")
    for rank,k in enumerate(top5,1):
        r=rows[k]
        print(f"HEAD5_1108 rank={rank} entry={p.days[r['en']]} month={r['mo']} sym={p.syms[r['i']]} orig_net={n0[k]:+.4f} delayed_net={n1[k]:+.4f} delta={d[k]:+.4f}")
    assert Counter(rows[k]['mo'] for k in top5)==Counter({"2026-03":2,"2026-08":3})

    months=sorted(set(rows[k]['mo'] for k in idx26))
    mstat={}
    for mo in months:
        mk=np.array([k for k in idx26 if rows[k]['mo']==mo])
        hk=np.array([k for k in mk if k in top5set],dtype=int)
        ek=np.array([k for k in mk if k not in top5set],dtype=int)
        mstat[mo]=dict(mk=mk,hk=hk,ek=ek)
    # ranks among 12 months on ex-head basis (descending)
    rank_mean={mo:1+sum(d[mstat[m]['ek']].mean()>d[mstat[mo]['ek']].mean() for m in months) for mo in months}
    rank_sum={mo:1+sum(d[mstat[m]['ek']].sum()>d[mstat[mo]['ek']].sum() for m in months) for mo in months}
    rank_fullmean={mo:1+sum(d[mstat[m]['mk']].mean()>d[mstat[mo]['mk']].mean() for m in months) for mo in months}
    for mo in months:
        mk,hk,ek=mstat[mo]['mk'],mstat[mo]['hk'],mstat[mo]['ek']
        print(f"MONTH1108 month={mo} n={len(mk)} delta_sum={d[mk].sum():+.4f} delta_mean={d[mk].mean():+.4f} "
              f"delta_med={np.median(d[mk]):+.4f} delta_pos={(d[mk]>0).sum()}/{len(mk)} rank_full_mean={rank_fullmean[mo]}/12 "
              f"head_n={len(hk)} head_sum={(d[hk].sum() if len(hk) else 0.0):+.4f} "
              f"ex_n={len(ek)} ex_delta_sum={d[ek].sum():+.4f} ex_delta_mean={d[ek].mean():+.4f} "
              f"ex_delta_med={np.median(d[ek]):+.4f} ex_delta_pos={(d[ek]>0).sum()}/{len(ek)} "
              f"ex_pos_share={(d[ek]>0).mean():.4f} ex_direction={'positive' if d[ek].mean()>0 else 'non-positive'} "
              f"rank_ex_mean={rank_mean[mo]}/12 rank_ex_sum={rank_sum[mo]}/12 "
              f"ex_orig_mean={n0[ek].mean():+.4f} ex_delayed_mean={n1[ek].mean():+.4f}")
    pos_months=[mo for mo in months if d[mstat[mo]['ek']].mean()>0]
    neg_months=[mo for mo in months if d[mstat[mo]['ek']].mean()<=0]
    print(f"MONTHDIR1108 ex_head_positive_mean_months={len(pos_months)}/12 {','.join(pos_months)} "
          f"non_positive={len(neg_months)}/12 {','.join(neg_months)}")

    other72=np.array([k for k in idx26 if rows[k]['mo'] not in ("2026-03","2026-08")])
    assert len(other72)==72 and not (set(other72.tolist()) & top5set)
    for mo in ("2026-03","2026-08"):
        mk,hk,ek=mstat[mo]['mk'],mstat[mo]['hk'],mstat[mo]['ek']
        es=np.sort(d[ek])[::-1]
        print(f"CLUSTER1108 month={mo} full_n={len(mk)} full_delta {desc(d[mk])} "
              f"head_n={len(hk)} head_sum={d[hk].sum():+.4f} head_share_of_month={d[hk].sum()/d[mk].sum():.4f} "
              f"ex_n={len(ek)} ex_delta {desc(d[ek])} ex_orig {desc(n0[ek])} ex_delayed {desc(n1[ek])} "
              f"ex_mean_retained_vs_full_mean={d[ek].mean()/d[mk].mean():.4f} "
              f"ex_sum_share_of_rest88={d[ek].sum()/d[rest88].sum():.4f} "
              f"ex_mean_x_rest88mean={d[ek].mean()/d[rest88].mean():.4f} "
              f"ex_mean_x_other72mean={d[ek].mean()/d[other72].mean():.4f} "
              f"ex_mean_minus_other72mean={d[ek].mean()-d[other72].mean():+.4f} "
              f"rank_ex_mean={rank_mean[mo]}/12 rank_ex_sum={rank_sum[mo]}/12 rank_full_mean={rank_fullmean[mo]}/12 "
              f"ex_best1={es[0]:+.4f} ex_best1_share_of_ex_sum={es[0]/d[ek].sum():.4f} "
              f"ex_best2_sum={es[:2].sum():+.4f} ex_best2_share_of_ex_sum={es[:2].sum()/d[ek].sum():.4f} "
              f"ex_after_best1_mean={es[1:].mean():+.4f} ex_after_best1_sum={es[1:].sum():+.4f} "
              f"ex_after_best2_mean={es[2:].mean():+.4f} ex_after_best2_sum={es[2:].sum():+.4f}")
        for k in sorted(ek.tolist(),key=lambda k:rows[k]['en']):
            r=rows[k]
            print(f"REM1108 month={mo} entry={p.days[r['en']]} exit={p.days[r['x']]} delayed_exit={p.days[r['y']]} sym={p.syms[r['i']]} orig_net={n0[k]:+.4f} delayed_net={n1[k]:+.4f} delta={d[k]:+.4f}")
        for j,k in enumerate(sorted(ek.tolist(),key=lambda k:-d[k]),1):
            r=rows[k]
            print(f"REMSORT1108 month={mo} rank_in_remaining={j} entry={p.days[r['en']]} sym={p.syms[r['i']]} delta={d[k]:+.4f} cum_share_of_ex_sum={np.sort(d[ek])[::-1][:j].sum()/d[ek].sum():.4f}")

    rem16=np.concatenate([mstat["2026-03"]['ek'],mstat["2026-08"]['ek']])
    print(f"REM16_1108 mar_aug_remaining n={len(rem16)} delta {desc(d[rem16])} orig_mean={n0[rem16].mean():+.4f} delayed_mean={n1[rem16].mean():+.4f} "
          f"sum_share_of_rest88={d[rem16].sum()/d[rest88].sum():.4f} mean_x_rest88mean={d[rem16].mean()/d[rest88].mean():.4f} mean_x_other72mean={d[rem16].mean()/d[other72].mean():.4f}")
    print(f"OTHER72_1108 other10months n={len(other72)} delta {desc(d[other72])} orig_mean={n0[other72].mean():+.4f} delayed_mean={n1[other72].mean():+.4f}")
    print(f"REST88_1108 n={len(rest88)} delta {desc(d[rest88])} orig_mean={n0[rest88].mean():+.4f} delayed_mean={n1[rest88].mean():+.4f}")
    headmonths=np.array([k for k in idx26 if rows[k]['mo'] in ("2026-03","2026-08")])
    print(f"HEADMONTHS1108 n={len(headmonths)} delta {desc(d[headmonths])} top5_share={d[top5].sum()/d[headmonths].sum():.4f}")


    # ---- 1108 new cut: non-head months monthly direction vs head-month remaining ----
    non_months=[mo for mo in months if mo not in ("2026-03","2026-08")]
    assert len(non_months)==10 and sum(len(mstat[mo]['mk']) for mo in non_months)==72
    assert all(len(mstat[mo]['hk'])==0 for mo in non_months)
    for mo,exp_n,exp_sum,exp_mean in EXP1103_MONTHS:
        mk=mstat[mo]['mk']
        assert len(mk)==exp_n and abs(d[mk].sum()-exp_sum)<=5e-5 and abs(d[mk].mean()-exp_mean)<=5e-5,(mo,len(mk),d[mk].sum(),d[mk].mean())
    print("ASSERT1108 vs1103_nonhead_months "+" ".join(f"{mo}:n{len(mstat[mo]['mk'])}/sum{d[mstat[mo]['mk']].sum():+.4f}/mean{d[mstat[mo]['mk']].mean():+.4f}" for mo in non_months)+" ALL_MATCH_4DP")
    rem_mean=d[rem16].mean(); mar_mean=d[mstat["2026-03"]['ek']].mean(); aug_mean=d[mstat["2026-08"]['ek']].mean()
    for mo in non_months:
        mk=mstat[mo]['mk']; mm=d[mk].mean()
        print(f"NONHEAD1108 month={mo} n={len(mk)} delta_sum={d[mk].sum():+.4f} delta_mean={mm:+.4f} "
              f"sign={'positive' if mm>0 else 'non-positive'} delta_med={np.median(d[mk]):+.4f} "
              f"delta_pos={(d[mk]>0).sum()}/{len(mk)} pos_share={(d[mk]>0).mean():.4f} "
              f"share_of_other72_n={len(mk)/72:.4f} mean_minus_rem16mean={mm-rem_mean:+.4f} "
              f"mean_minus_mar_rem_mean={mm-mar_mean:+.4f} mean_minus_aug_rem_mean={mm-aug_mean:+.4f} "
              f"above_rem16mean={int(mm>rem_mean)} orig_mean={n0[mk].mean():+.4f} delayed_mean={n1[mk].mean():+.4f}")
    pos_m=[mo for mo in non_months if d[mstat[mo]['mk']].mean()>0]
    neg_m=[mo for mo in non_months if d[mstat[mo]['mk']].mean()<=0]
    pos_k=np.concatenate([mstat[mo]['mk'] for mo in pos_m]); neg_k=np.concatenate([mstat[mo]['mk'] for mo in neg_m])
    above=[mo for mo in non_months if d[mstat[mo]['mk']].mean()>rem_mean]
    below=[mo for mo in non_months if d[mstat[mo]['mk']].mean()<=rem_mean]
    month_means=np.array([d[mstat[mo]['mk']].mean() for mo in non_months])
    print(f"NONHEADSIGN1108 positive_mean_months={len(pos_m)}/10 {','.join(pos_m)} non_positive={len(neg_m)}/10 {','.join(neg_m)} "
          f"pos_months_n={len(pos_k)} pos_months_sum={d[pos_k].sum():+.4f} pos_months_mean={d[pos_k].mean():+.4f} "
          f"neg_months_n={len(neg_k)} neg_months_sum={d[neg_k].sum():+.4f} neg_months_mean={d[neg_k].mean():+.4f} "
          f"unweighted_month_mean={month_means.mean():+.4f} median_month_mean={np.median(month_means):+.4f} "
          f"trade_weighted_mean={d[other72].mean():+.4f}")
    print(f"NONHEADVSREM1108 rem16_n=16 rem16_sum={d[rem16].sum():+.4f} rem16_mean={rem_mean:+.4f} "
          f"mar_rem_n=4 mar_rem_mean={mar_mean:+.4f} aug_rem_n=12 aug_rem_mean={aug_mean:+.4f} "
          f"other72_n=72 other72_sum={d[other72].sum():+.4f} other72_mean={d[other72].mean():+.4f} "
          f"other72_mean_minus_rem16mean={d[other72].mean()-rem_mean:+.4f} "
          f"months_above_rem16mean={len(above)}/10 {','.join(above)} months_at_or_below={len(below)}/10 {','.join(below)} "
          f"above_months_n={sum(len(mstat[mo]['mk']) for mo in above)} below_months_n={sum(len(mstat[mo]['mk']) for mo in below)}")
    # concentration arithmetic within non-head 72 (descriptive, no rule)
    nov=mstat["2026-11"]['mk']; exnov=np.array([k for k in other72 if rows[k]['mo']!="2026-11"])
    son=np.array([k for k in other72 if rows[k]['mo'] in ("2026-09","2026-10","2026-11")])
    exson=np.array([k for k in other72 if rows[k]['mo'] not in ("2026-09","2026-10","2026-11")])
    print(f"NONHEADCONC1108 nov_n={len(nov)} nov_sum={d[nov].sum():+.4f} nov_mean={d[nov].mean():+.4f} "
          f"nov_share_of_pos_months_sum={d[nov].sum()/d[pos_k].sum():.4f} ex_nov_n={len(exnov)} ex_nov_sum={d[exnov].sum():+.4f} ex_nov_mean={d[exnov].mean():+.4f} "
          f"sep_oct_nov_n={len(son)} sep_oct_nov_sum={d[son].sum():+.4f} sep_oct_nov_mean={d[son].mean():+.4f} "
          f"ex_sep_oct_nov_n={len(exson)} ex_sep_oct_nov_sum={d[exson].sum():+.4f} ex_sep_oct_nov_mean={d[exson].mean():+.4f} "
          f"jun_jul_n={len(mstat['2026-06']['mk'])+len(mstat['2026-07']['mk'])} jun_jul_sum={d[mstat['2026-06']['mk']].sum()+d[mstat['2026-07']['mk']].sum():+.4f}")
    got1103=dict(other72_n=len(other72),other72_sum=d[other72].sum(),other72_mean=d[other72].mean(),
                 other72_med=float(np.median(d[other72])),other72_pos=int((d[other72]>0).sum()),
                 rem16_n=len(rem16),rem16_sum=d[rem16].sum(),rem16_mean=d[rem16].mean(),
                 rem16_med=float(np.median(d[rem16])),rem16_pos=int((d[rem16]>0).sum()))
    for key,exp in EXP1103.items():
        tol=0 if isinstance(exp,int) else 5e-5
        assert abs(got1103[key]-exp)<=tol,(key,got1103[key],exp)
    print("ASSERT1108 vs1103 "+" ".join(
        f"{k}={got1103[k]:+.4f}/exp{EXP1103[k]:+.4f}" if isinstance(EXP1103[k],float) else f"{k}={got1103[k]}/exp{EXP1103[k]}"
        for k in EXP1103)+" ALL_MATCH_4DP")

    mar,aug=mstat["2026-03"],mstat["2026-08"]
    got=dict(n26=len(idx26),delta_sum=d[idx26].sum(),delta_mean=d[idx26].mean(),
             top5_sum=d[top5].sum(),top5_share=d[top5].sum()/d[idx26].sum(),
             rest88_sum=d[rest88].sum(),rest88_mean=d[rest88].mean(),
             mar_n=len(mar['mk']),mar_sum=d[mar['mk']].sum(),mar_mean=d[mar['mk']].mean(),
             mar_head_n=len(mar['hk']),mar_head_sum=d[mar['hk']].sum(),
             mar_ex_n=len(mar['ek']),mar_ex_sum=d[mar['ek']].sum(),mar_ex_mean=d[mar['ek']].mean(),
             aug_n=len(aug['mk']),aug_sum=d[aug['mk']].sum(),aug_mean=d[aug['mk']].mean(),
             aug_head_n=len(aug['hk']),aug_head_sum=d[aug['hk']].sum(),
             aug_ex_n=len(aug['ek']),aug_ex_sum=d[aug['ek']].sum(),aug_ex_mean=d[aug['ek']].mean(),
             head_months_n=len(headmonths),head_months_sum=d[headmonths].sum())
    for key,exp in EXP1098.items():
        tol=0 if isinstance(exp,int) else 5e-5
        assert abs(got[key]-exp)<=tol,(key,got[key],exp)
    print("ASSERT1108 vs1098 "+" ".join(
        f"{k}={got[k]:+.4f}/exp{EXP1098[k]:+.4f}" if isinstance(EXP1098[k],float) else f"{k}={got[k]}/exp{EXP1098[k]}"
        for k in EXP1098)+" ALL_MATCH_4DP")
    print("TRIALS1108 trials=1; descriptive monthly direction in 2026 non-head months vs head-month remaining only, "
          "0 new parameters, 0 search, no month filter, no rule change; en+2 portfolio is 1033 post-hoc "
          "highest of 15 cells (inherited), historical ~15000 parameter sets; capital occupation not in event layer")
    print("NOTE1108 2026 partial to 2026-12-11; 2026-12-09..11 isST placeholder False/amount NaN unverified (942); "
          "1079 local file absent (1083/1098口径沿用); dividends/slippage beyond fixed cost/limit-down deferral fill/"
          "delisted tail unverified. Paper only, no orders.")
    print("DONE1108")

if __name__=="__main__":
    main()
