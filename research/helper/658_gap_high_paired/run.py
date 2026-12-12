"""658 cold high-gap (>3%) same-week paired diff by year.
Descriptive only, no filter, no new params. Reuses 643/648/653 caliber:
635 build_cold verbatim, gap=entry open/prior close-1, body=-3%..+3%,
paired unit=ISO week containing >=1 high event: diff = weekly high net mean
- same-week body net mean (net@0.5%; same cost both sides, diff cost-invariant).
Year of a paired week = its ISO year. Must first reproduce 653 anchors:
high 88 net -2.035%, body 7777 net +0.152%, paired 63wk mean -3.498pp t=-4.032.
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
print(f"REPRO cold gate-open n={len(net)} net_mean@0.5%={net.mean()*100:+.3f}% (anchor 7923/+0.104%)")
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
hw={}; bw={}
for dt,v in zip(high.entry_date,high.net): hw.setdefault(wk_key(dt),[]).append(v)
for dt,v in zip(body.entry_date,body.net): bw.setdefault(wk_key(dt),[]).append(v)
paired=[dict(iso_year=k[0],week=k[1],high_mean=np.mean(hw[k]),body_mean=np.mean(bw[k]),
             diff=np.mean(hw[k])-np.mean(bw[k]),n_high=len(hw[k]),n_body=len(bw[k]))
        for k in sorted(hw) if k in bw]
pdf=pd.DataFrame(paired)
dmean=pdf["diff"].values
def tstat(x):
    x=np.asarray(x,float)
    if len(x)<3 or x.std(ddof=1)==0: return float("nan")
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x))))
t_paired=tstat(dmean)
print(f"\nWEEKLY_PAIRED_DIFF weeks_with_high={len(hw)} weeks_paired_with_body={len(pdf)} "
      f"mean_weekly_diff={dmean.mean()*100:+.3f}pp med_weekly_diff={np.median(dmean)*100:+.3f}pp "
      f"sd={dmean.std(ddof=1)*100:.3f}pp neg_weeks={int((dmean<0).sum())}/{len(dmean)} t={t_paired:+.3f} (653 ref 63wk/-3.498pp/44neg/t=-4.032)")
assert len(pdf)==63 and abs(dmean.mean()*100-(-3.498))<0.001 and abs(t_paired-(-4.032))<0.001
assert int((dmean<0).sum())==44
print(f"PAIRED_DIST weekly_diff med={np.median(dmean)*100:+.3f}pp p10={np.quantile(dmean,.1)*100:+.3f}pp p90={np.quantile(dmean,.9)*100:+.3f}pp min={dmean.min()*100:+.3f}pp max={dmean.max()*100:+.3f}pp")
# ISO-year vs entry-year mismatch among high events (year assignment audit)
mism=sum(1 for dt in high.entry_date if wk_key(dt)[0]!=int(dt[:4]))
print(f"YEAR_ASSIGN paired week year=ISO year; high events entry_year!=ISO_year: {mism}/88")

print("\n== YEARLY same-week paired diff (ISO year; net@0.5%, diff cost-invariant) ==")
rows=[]
for y in sorted(pdf.iso_year.unique()):
    s=pdf[pdf.iso_year==y]; x=s["diff"].values
    rows.append((y,len(s),int(s.n_high.sum()),x.mean()*100,np.median(x)*100,
                 x.std(ddof=1)*100 if len(x)>1 else float("nan"),tstat(x),
                 int((x<0).sum()),x.sum()*100))
    print(f"YEAR {y} paired_weeks={len(s)} high_n_in_weeks={int(s.n_high.sum())} body_n_in_weeks={int(s.n_body.sum())} "
          f"paired_diff_mean={x.mean()*100:+.3f}pp med={np.median(x)*100:+.3f}pp sd={(x.std(ddof=1)*100 if len(x)>1 else float('nan')):.3f}pp "
          f"t_year={tstat(x):+.3f} neg_weeks={int((x<0).sum())}/{len(s)} diff_sum={x.sum()*100:+.3f}pp "
          f"share_of_pooled_weeks={len(s)/len(pdf)*100:.1f}% share_of_pooled_diff_sum={x.sum()/dmean.sum()*100:+.1f}%")
neg_y=[r for r in rows if r[3]<0]; pos_y=[r for r in rows if r[3]>0]
print(f"YEAR_SIGN years={len(rows)} paired_diff_neg={len(neg_y)}/{len(rows)} {[r[0] for r in neg_y]} pos={len(pos_y)}/{len(rows)} {[r[0] for r in pos_y]}")
dy=np.array([r[3] for r in rows])
print(f"YEARLY_PAIRED equal_year_mean={dy.mean():+.3f}pp med={np.median(dy):+.3f}pp t_across_years={tstat(dy):+.3f} (n_years={len(dy)}, descriptive)")
# dominance: largest week-count year(s), diff-sum shares, leave-one-year-out pooled
rows_by_wk=sorted(rows,key=lambda r:-r[1])
print(f"DOMINANCE weeks_by_year_desc={[(r[0],r[1],round(r[3],3)) for r in rows_by_wk]} "
      f"top1_week_share={rows_by_wk[0][1]/len(pdf)*100:.1f}% top2_week_share={sum(r[1] for r in rows_by_wk[:2])/len(pdf)*100:.1f}%")
neg_sum=dmean[dmean<0].sum()
for y in sorted(pdf.iso_year.unique()):
    x=pdf[pdf.iso_year==y]["diff"].values
    print(f"CONTRIB {y} neg_week_diff_sum_share_of_all_neg={x[x<0].sum()/neg_sum*100:.1f}% "
          f"(year neg sum {x[x<0].sum()*100:+.3f}pp / pooled neg sum {neg_sum*100:+.3f}pp)")
print("\n== LEAVE-ONE-YEAR-OUT pooled paired (drop that ISO year's weeks) ==")
for y in sorted(pdf.iso_year.unique()):
    x=pdf[pdf.iso_year!=y]["diff"].values
    print(f"LOYO drop{y} weeks_left={len(x)} mean={x.mean()*100:+.3f}pp med={np.median(x)*100:+.3f}pp "
          f"neg_weeks={int((x<0).sum())}/{len(x)} t={tstat(x):+.3f}")
top_years=[r[0] for r in rows_by_wk[:2]]
x=pdf[~pdf.iso_year.isin(top_years)]["diff"].values
print(f"DROP_TOP2_WEEK_YEARS drop{top_years} weeks_left={len(x)} mean={x.mean()*100:+.3f}pp neg={int((x<0).sum())}/{len(x)} t={tstat(x):+.3f}")
# segments paired
for lab2,mask in [("2018-20",pdf.iso_year<=2020),("2021-23",(pdf.iso_year>=2021)&(pdf.iso_year<=2023)),("2024-26",pdf.iso_year>=2024)]:
    x=pdf[mask]["diff"].values
    print(f"SEG_PAIRED {lab2} weeks={len(x)} high_n={int(pdf[mask].n_high.sum())} mean={x.mean()*100:+.3f}pp "
          f"med={np.median(x)*100:+.3f}pp neg={int((x<0).sum())}/{len(x)} t={tstat(x):+.3f}")
# event-weighted sensitivity (descriptive): weight weekly diff by n_high in week
w=pdf.n_high.values.astype(float)
print(f"WEIGHT_SENS week_equal_mean={dmean.mean()*100:+.3f}pp high_n_weighted_weekly_diff={np.average(dmean,weights=w)*100:+.3f}pp "
      f"(653 event-layer diff -2.187pp for reference; weighting changes estimand, descriptive only)")
print(f"\nENTRY_RANGE {df.entry_date.min()}..{df.entry_date.max()}")
print("TRIALS 1 descriptive yearly split of pre-existing 653 paired diff (threshold +3% inherited), 0 new params, 0 filters derived")
print("NOTE event layer, overlapping 10d holds, paired weeks not independent (holds overlap across weeks), "
      "t no HAC/multiple-testing correction; survivorship/delisted as inherited panel, unverified (未核实). "
      "Descriptive only, no filter, no candidate claimed, paper only.")
print(f"Elapsed {time.time()-T0:.0f}s"); print("DONE")
