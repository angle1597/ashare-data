"""668 gap paired weeks: single-high (n_high=1) vs multi-high (n_high>=2) composition.
Descriptive only, no filter, 0 new params. Reuses 663/658 caliber verbatim:
635 build_cold, gap=entry open/prior close-1, high>3%, body=-3%..+3%,
paired unit=ISO week, diff=weekly high net mean - same-week body net mean
(net@0.5%; same cost both sides, diff cost-invariant).
First reproduce pooled 63wk t=-4.032, then split by n_high 1 vs >=2:
weeks/diff mean/t/neg share, and t after dropping single weeks (= >=2 group).
Paper only."""

import os, time, datetime as _dt, gc
import numpy as np, pandas as pd
T0=time.time()
src=open(os.path.expanduser("~/workspace/helper635_636/635_run.py")).read()
a=src.index("def build_cold():"); b=src.index("# ---- 635 appended")
ns={}; exec(src[a:b],ns)
days,P,cand,gate,exidx,ev_t,ev_gross=ns["build_cold"](); gc.collect()
assert len(ev_t)==7923, len(ev_t)
net=ev_gross-0.005
print(f"REPRO cold gate-open n={len(net)} net_mean@0.5%={net.mean()*100:+.3f}% (658 anchor 7923/+0.104%)")
assert abs(net.mean()*100-0.104)<0.0005

W=os.path.expanduser("~/workspace/18w-work")
d=np.load(f"{W}/data/cache_full5_9y.npz",allow_pickle=False)
O,C,V=(d[k].astype(float) for k in "OCV")
days2=[str(x)[:10] for x in d["days"]]
assert days2==list(days)
T,N=C.shape
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
ev_i=[]; chk_t=[]
for t in range(1,T-1):
    if gate[t]:
        idx=np.where(cand[t])[0]
        if len(idx): ev_i.extend(idx.tolist()); chk_t.extend([t]*len(idx))
ev_i=np.array(ev_i); chk_t=np.array(chk_t)
assert len(ev_i)==len(ev_t) and (chk_t==ev_t).all()
gap=O[ev_t,ev_i]/Cf[ev_t-1,ev_i]-1.0
df=pd.DataFrame(dict(entry_date=[days[t] for t in ev_t],
                     year=np.array([int(days[t][:4]) for t in ev_t]),
                     gross=ev_gross,net=net,gap=gap))
def lab(g):
    if not np.isfinite(g): return "gap_nan"
    return "gap<-3%" if g<-0.03 else ("gap-3~0%" if g<0 else ("gap0~3%" if g<=0.03 else "gap>3%"))
df["bin"]=df.gap.map(lab)
print(f"FUNNEL gate_open={len(df)} gap_finite={int(np.isfinite(gap).sum())} "
      f"low<-3%={int((df.bin=='gap<-3%').sum())} body-3~+3%={int(df.bin.isin(['gap-3~0%','gap0~3%']).sum())} "
      f"high>3%={int((df.bin=='gap>3%').sum())} nan={int((df.bin=='gap_nan').sum())}")
high=df[df.bin=="gap>3%"].copy()
body=df[df.bin.isin(["gap-3~0%","gap0~3%"])].copy()
assert len(high)==88 and len(body)==7777
print(f"ANCHOR653 high_n=88 net={high.net.mean()*100:+.3f}% (ref -2.035%) body_n=7777 net={body.net.mean()*100:+.3f}% (ref +0.152%)")
assert abs(high.net.mean()*100-(-2.035))<0.001 and abs(body.net.mean()*100-0.152)<0.001
for c in (0.0025,0.005,0.01):
    print(f"COST cost={c*100:.2f}% high_net={(high.gross.mean()-c)*100:+.3f}% body_net={(body.gross.mean()-c)*100:+.3f}% diff={(high.gross.mean()-body.gross.mean())*100:+.3f}pp (cost-invariant)")

def wk_key(dt):
    y,w,_=_dt.date.fromisoformat(dt).isocalendar(); return (y,w)
hw={}; bw={}; hdates={}
for dt,v in zip(high.entry_date,high.net):
    hw.setdefault(wk_key(dt),[]).append(v); hdates.setdefault(wk_key(dt),[]).append(dt)
for dt,v in zip(body.entry_date,body.net): bw.setdefault(wk_key(dt),[]).append(v)
paired=[dict(iso_year=k[0],week=k[1],high_dates=",".join(hdates[k]),
             high_mean=np.mean(hw[k]),body_mean=np.mean(bw[k]),
             diff=np.mean(hw[k])-np.mean(bw[k]),n_high=len(hw[k]),n_body=len(bw[k]))
        for k in sorted(hw) if k in bw]
pdf=pd.DataFrame(paired)
dmean=pdf["diff"].values
def tstat(x):
    x=np.asarray(x,float)
    if len(x)<3 or x.std(ddof=1)==0: return float("nan")
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x))))
t_paired=tstat(dmean)
print(f"\nWEEKLY_PAIRED_DIFF weeks_paired={len(pdf)} mean={dmean.mean()*100:+.3f}pp med={np.median(dmean)*100:+.3f}pp "
      f"sd={dmean.std(ddof=1)*100:.3f}pp neg_weeks={int((dmean<0).sum())}/{len(dmean)} t={t_paired:+.3f} (658 ref 63wk/-3.498pp/44neg/t=-4.032)")
assert len(pdf)==63 and abs(dmean.mean()*100-(-3.498))<0.001 and abs(t_paired-(-4.032))<0.001
assert int((dmean<0).sum())==44
print(f"PAIRED_DIST med={np.median(dmean)*100:+.3f}pp p10={np.quantile(dmean,.1)*100:+.3f}pp p90={np.quantile(dmean,.9)*100:+.3f}pp "
      f"pos_weeks={int((dmean>0).sum())}/{len(dmean)} ({(dmean>0).mean()*100:.1f}%)")

print("\n== YEARLY paired diff (658 reproduction) ==")
for y in sorted(pdf.iso_year.unique()):
    s=pdf[pdf.iso_year==y]; x=s["diff"].values
    print(f"YEAR {y} paired_weeks={len(s)} high_n={int(s.n_high.sum())} body_n={int(s.n_body.sum())} "
          f"diff_mean={x.mean()*100:+.3f}pp med={np.median(x)*100:+.3f}pp sd={x.std(ddof=1)*100:.3f}pp t={tstat(x):+.3f} neg={int((x<0).sum())}/{len(s)}")
yr=pdf.groupby("iso_year")["diff"].mean()
neg_y=[int(y) for y in yr.index if yr[y]<0]; pos_y=[int(y) for y in yr.index if yr[y]>0]
print(f"YEAR_SIGN neg={len(neg_y)}/9 {neg_y} pos={len(pos_y)}/9 {pos_y} (658 ref neg7/9, pos 2023/2026 each 3wk)")
assert len(neg_y)==7 and pos_y==[2023,2026]
for y,ref in [(2023,3.149),(2026,2.939)]:
    s=pdf[pdf.iso_year==y]
    assert len(s)==3 and abs(s["diff"].mean()*100-ref)<0.001, (y,len(s),s["diff"].mean()*100)
print("REPRO658_OK pooled t=-4.032, yearly neg 7/9, 2023 +3.149pp/3wk, 2026 +2.939pp/3wk")

# ---- 668 split by n_high ----
def summ(nm,s):
    x=s["diff"].values
    sd=x.std(ddof=1) if len(x)>1 else float("nan")
    se=sd/np.sqrt(len(x)) if len(x)>1 else float("nan")
    print(f"SPLIT {nm} weeks={len(s)} ({len(s)/63*100:.1f}% of 63) high_n={int(s.n_high.sum())} body_n={int(s.n_body.sum())} "
          f"diff_mean={x.mean()*100:+.3f}pp diff_sum={x.sum()*100:+.3f}pp med={np.median(x)*100:+.3f}pp "
          f"p10={np.quantile(x,.1)*100:+.3f}pp p90={np.quantile(x,.9)*100:+.3f}pp sd={sd*100:.3f}pp se={se*100:.3f}pp t={tstat(x):+.3f} "
          f"neg={int((x<0).sum())}/{len(s)} ({(x<0).mean()*100:.1f}%) pos={int((x>0).sum())}/{len(s)} ({(x>0).mean()*100:.1f}%) "
          f"wk_high_avg={s.high_mean.mean()*100:+.3f}% wk_body_avg={s.body_mean.mean()*100:+.3f}% "
          f"n_high_range={int(s.n_high.min())}..{int(s.n_high.max())} n_body_med={s.n_body.median():.0f}")
    return x
print("\n== 668 SPLIT n_high 1 vs >=2 ==")
# n_high distribution (funnel of the split)
vc=pdf.n_high.value_counts().sort_index()
print("N_HIGH_DIST "+" ".join(f"n_high={int(k)}:{int(v)}wk({int(v)*int(k)}high)" for k,v in vc.items())+f" total_wk={len(pdf)} total_high={int(pdf.n_high.sum())}")
assert int(pdf.n_high.sum())==88 and len(pdf)==63
single=pdf[pdf.n_high==1]; multi=pdf[pdf.n_high>=2]
assert len(single)+len(multi)==63
x_all=summ("pooled63",pdf)
x1=summ("single_n1",single)
x2=summ("multi_n>=2",multi)
# contribution to pooled diff sum / mean
for nm,x in [("single_n1",x1),("multi_n>=2",x2)]:
    print(f"CONTRIB {nm} share_of_pooled_diff_sum={x.sum()/x_all.sum()*100:+.1f}% (pooled sum {x_all.sum()*100:+.3f}pp) "
          f"contrib_to_pooled_mean={x.sum()/63*100:+.3f}pp of {x_all.mean()*100:+.3f}pp")
# dropping single weeks == multi group; state explicitly + also drop multi for symmetry
print(f"DROP_SINGLE weeks_left={len(multi)} mean={x2.mean()*100:+.3f}pp t={tstat(x2):+.3f} neg={int((x2<0).sum())}/{len(multi)} (identical to multi_n>=2 row)")
print(f"DROP_MULTI weeks_left={len(single)} mean={x1.mean()*100:+.3f}pp t={tstat(x1):+.3f} neg={int((x1<0).sum())}/{len(single)} (identical to single_n1 row)")
# Welch two-sample diff of weekly diffs (descriptive only)
from math import sqrt
se_w=sqrt(x1.var(ddof=1)/len(x1)+x2.var(ddof=1)/len(x2))
print(f"GROUP_DIFF single_minus_multi={(x1.mean()-x2.mean())*100:+.3f}pp welch_se={se_w*100:.3f}pp welch_t={(x1.mean()-x2.mean())/se_w:+.3f} (descriptive, weeks not independent)")
# yearly / segment composition of each group
print("\n== YEARLY by group ==")
for y in sorted(pdf.iso_year.unique()):
    for nm,s in [("n1",single),("n>=2",multi)]:
        ss=s[s.iso_year==y]; x=ss["diff"].values
        if len(ss): print(f"YEARGRP {y} {nm} weeks={len(ss)} high_n={int(ss.n_high.sum())} diff_mean={x.mean()*100:+.3f}pp neg={int((x<0).sum())}/{len(ss)} t={tstat(x):+.3f}" if len(ss)>=3 else f"YEARGRP {y} {nm} weeks={len(ss)} high_n={int(ss.n_high.sum())} diff_mean={x.mean()*100:+.3f}pp neg={int((x<0).sum())}/{len(ss)} t=nan(<3wk)")
        else: print(f"YEARGRP {y} {nm} weeks=0")
for lab2,mask in [("2018-20",pdf.iso_year<=2020),("2021-23",(pdf.iso_year>=2021)&(pdf.iso_year<=2023)),("2024-26",pdf.iso_year>=2024)]:
    for nm,s in [("pooled",pdf),("n1",single),("n>=2",multi)]:
        x=s[mask.loc[s.index]]["diff"].values if nm!="pooled" else pdf[mask]["diff"].values
        print(f"SEGGRP {lab2} {nm} weeks={len(x)} mean={x.mean()*100:+.3f}pp med={np.median(x)*100:+.3f}pp neg={int((x<0).sum())}/{len(x)} t={tstat(x):+.3f}" if len(x)>=3 else f"SEGGRP {lab2} {nm} weeks={len(x)} mean={x.mean()*100:+.3f}pp t=nan")
# pos-year 6wk location (663 link): all single
pos6=pdf[pdf.iso_year.isin([2023,2026])]
print(f"POS6_LINK pos6wk n_high all 1: {bool((pos6.n_high==1).all())} ({int((pos6.n_high==1).sum())}/6 single); "
      f"single-group pos weeks {int((x1>0).sum())}/{len(x1)}, multi-group pos weeks {int((x2>0).sum())}/{len(x2)}")
# extremes per group (does one week drive multi t?)
for nm,s,x in [("single_n1",single,x1),("multi_n>=2",multi,x2)]:
    imin=int(np.argmin(x)); imax=int(np.argmax(x))
    rmin=s.iloc[imin]; rmax=s.iloc[imax]
    print(f"EXTREME {nm} min {int(rmin.iso_year)}-W{int(rmin.week):02d} n_high={int(rmin.n_high)} diff={x[imin]*100:+.3f}pp "
          f"drop_min_mean={np.delete(x,imin).mean()*100:+.3f}pp drop_min_t={tstat(np.delete(x,imin)):+.3f}; "
          f"max {int(rmax.iso_year)}-W{int(rmax.week):02d} n_high={int(rmax.n_high)} diff={x[imax]*100:+.3f}pp "
          f"drop_max_mean={np.delete(x,imax).mean()*100:+.3f}pp drop_max_t={tstat(np.delete(x,imax)):+.3f}")
print(f"\nENTRY_RANGE {df.entry_date.min()}..{df.entry_date.max()}")
print("TRIALS 1 descriptive split of pre-existing 63 paired weeks by observed n_high (threshold +3% inherited), 0 new params, 0 filters derived, no param scan")
print("NOTE event layer, overlapping 10d holds, paired weeks not independent, t no HAC/multiple-testing correction; "
      "survivorship/delisted as inherited panel, unverified (未核实). Descriptive only, no filter, no candidate claimed, paper only.")
print(f"Elapsed {time.time()-T0:.0f}s"); print("DONE")
