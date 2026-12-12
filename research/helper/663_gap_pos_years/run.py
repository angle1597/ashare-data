"""663 positive paired-diff years (2023/2026, 3 weeks each) weekly decomposition.
Descriptive only, no filter, no param scan, 0 new params. Reuses 643/648/653/658
caliber: 635 build_cold verbatim, gap=entry open/prior close-1, high>3%,
body=-3%..+3%, paired unit=ISO week: diff=weekly high net mean - same-week body
net mean (net@0.5%; same cost both sides, diff cost-invariant).
First reproduce 658 anchors: pooled paired t=-4.032, yearly neg 7/9,
2023 +3.149pp/3wk, 2026 +2.939pp/3wk. Then list the 6 weeks and judge
small-sample noise vs body reversal via counts, single-week contribution,
leave-one-week-out sign. Paper only."""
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

# component context: weekly high mean / body mean, pos-6wk vs other 57wk, and event-layer refs
pos6=pdf[pdf.iso_year.isin([2023,2026])]; rest=pdf[~pdf.iso_year.isin([2023,2026])]
for nm,s in [("pos6wk_2023+2026",pos6),("rest57wk",rest),("pooled63wk",pdf)]:
    print(f"COMPONENT {nm} weeks={len(s)} high_n={int(s.n_high.sum())} body_n={int(s.n_body.sum())} "
          f"wk_high_mean_avg={s.high_mean.mean()*100:+.3f}% wk_body_mean_avg={s.body_mean.mean()*100:+.3f}% "
          f"diff_mean={s['diff'].mean()*100:+.3f}pp diff_med={s['diff'].median()*100:+.3f}pp neg={int((s['diff']<0).sum())}/{len(s)}")
print(f"COMPONENT_REF event-layer all high88 net={high.net.mean()*100:+.3f}% all body7777 net={body.net.mean()*100:+.3f}% "
      f"(weekly-mean-of-means differs from event mean; descriptive)")

print("\n== SIX POSITIVE-YEAR WEEKS detail (net@0.5%) ==")
for y in (2023,2026):
    s=pdf[pdf.iso_year==y].reset_index(drop=True); x=s["diff"].values
    print(f"-- {y}: weeks={len(s)} high_n={int(s.n_high.sum())} body_n={int(s.n_body.sum())} "
          f"diff_mean={x.mean()*100:+.3f}pp diff_sum={x.sum()*100:+.3f}pp med={np.median(x)*100:+.3f}pp "
          f"sd={x.std(ddof=1)*100:.3f}pp se={x.std(ddof=1)/np.sqrt(len(x))*100:.3f}pp t={tstat(x):+.3f} "
          f"wk_high_avg={s.high_mean.mean()*100:+.3f}% wk_body_avg={s.body_mean.mean()*100:+.3f}% neg={int((x<0).sum())}/3")
    for i,r in s.iterrows():
        loo=np.delete(x,i)
        share=r["diff"]/x.sum()*100 if x.sum()!=0 else float("nan")
        print(f"WEEK {y}-W{int(r.week):02d} high_entry={r.high_dates} n_high={int(r.n_high)} n_body={int(r.n_body)} "
              f"high_net_mean={r.high_mean*100:+.3f}% body_net_mean={r.body_mean*100:+.3f}% diff={r['diff']*100:+.3f}pp "
              f"share_of_year_diff_sum={share:+.1f}% leave_this_week_out_year_mean={loo.mean()*100:+.3f}pp (2wk) sign={'pos' if loo.mean()>0 else 'neg'}")
    # dominance within year
    imax=int(np.argmax(x)); imin=int(np.argmin(x))
    print(f"DOMINANCE {y} max_week={y}-W{int(s.week.iloc[imax]):02d} diff={x[imax]*100:+.3f}pp share_of_year_sum={x[imax]/x.sum()*100:+.1f}% "
          f"min_week={y}-W{int(s.week.iloc[imin]):02d} diff={x[imin]*100:+.3f}pp; "
          f"drop_max_week_mean={np.delete(x,imax).mean()*100:+.3f}pp; pos_weeks={int((x>0).sum())}/3")
    # vs pooled weekly diff distribution: percentile rank of each week (descriptive)
    for i,r in s.iterrows():
        pct=(dmean<r["diff"]).mean()*100
        print(f"RANK {y}-W{int(r.week):02d} diff={r['diff']*100:+.3f}pp percentile_in_63wk={pct:.1f}%")

# combined 6wk leave-one-out + sign sensitivity
x6=pos6["diff"].values
print(f"\nPOS6 combined mean={x6.mean()*100:+.3f}pp med={np.median(x6)*100:+.3f}pp sd={x6.std(ddof=1)*100:.3f}pp "
      f"se={x6.std(ddof=1)/np.sqrt(6)*100:.3f}pp t={tstat(x6):+.3f} pos_weeks={int((x6>0).sum())}/6 neg={int((x6<0).sum())}/6")
for i,r in enumerate(pos6.itertuples()):
    loo=np.delete(x6,i)
    print(f"POS6_LOO drop {int(r.iso_year)}-W{int(r.week):02d} diff={r.diff*100:+.3f}pp -> 5wk_mean={loo.mean()*100:+.3f}pp sign={'pos' if loo.mean()>0 else 'neg'}")
# how many of 63 weeks are single-high weeks, and pos rate among them (noise context)
single=pdf[pdf.n_high==1]
print(f"SINGLE_HIGH_WEEKS {len(single)}/63 weeks have n_high=1; their diff mean={single['diff'].mean()*100:+.3f}pp "
      f"pos={int((single['diff']>0).sum())}/{len(single)} ({(single['diff']>0).mean()*100:.1f}%); "
      f"2023/2026 all 6 weeks n_high=1: {bool((pos6.n_high==1).all())}")
print(f"BODY_N_RANGE pos6 body_n per week min={int(pos6.n_body.min())} max={int(pos6.n_body.max())} "
      f"vs pooled63 median body_n={pdf.n_body.median():.0f} (body side is many-stock weekly mean, high side is 1 stock)")

# segments for P2 table
for lab2,mask in [("2018-20",pdf.iso_year<=2020),("2021-23",(pdf.iso_year>=2021)&(pdf.iso_year<=2023)),("2024-26",pdf.iso_year>=2024)]:
    x=pdf[mask]["diff"].values
    print(f"SEG_PAIRED {lab2} weeks={len(x)} mean={x.mean()*100:+.3f}pp med={np.median(x)*100:+.3f}pp neg={int((x<0).sum())}/{len(x)} t={tstat(x):+.3f}")
# leave-one-year-out for pos years (pooled sensitivity, from 658)
for y in (2023,2026):
    x=pdf[pdf.iso_year!=y]["diff"].values
    print(f"LOYO drop{y} weeks_left={len(x)} mean={x.mean()*100:+.3f}pp t={tstat(x):+.3f}")

print(f"\nENTRY_RANGE {df.entry_date.min()}..{df.entry_date.max()}")
print("TRIALS 1 descriptive weekly split of pre-existing 658 positive years (threshold +3% inherited), 0 new params, 0 filters derived, no param scan")
print("NOTE event layer, overlapping 10d holds, paired weeks not independent, t no HAC/multiple-testing correction; "
      "survivorship/delisted as inherited panel, unverified (未核实). Descriptive only, no filter, no candidate claimed, paper only.")
print(f"Elapsed {time.time()-T0:.0f}s"); print("DONE")
