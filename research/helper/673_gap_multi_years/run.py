"""673 gap multi-high weeks (n_high>=2, 16wk) yearly composition.
Descriptive only, no filter, 0 new params. Reuses 668/663/658 caliber verbatim:
635 build_cold, gap=entry open/prior close-1, high>3%, body=-3%..+3%,
paired unit=ISO week, diff=weekly high net mean - same-week body net mean
(net@0.5%; same cost both sides, diff cost-invariant).
First reproduce 668 anchors (63 paired wk; single 47wk -3.438pp; multi 16wk -3.675pp),
then decompose the 16 multi weeks by ISO year: weeks/high_n/diff mean/sum share,
leave-one-year-out, concentration shares. Paper only."""

import os, time, datetime as _dt, gc, hashlib
import numpy as np, pandas as pd
T0=time.time()
for p in ["~/workspace/18w-work/data/cache_full5_9y.npz","~/workspace/18w-work/bs_aligned_9y.npz"]:
    fp=os.path.expanduser(p); h=hashlib.sha256()
    with open(fp,"rb") as f:
        for chunk in iter(lambda:f.read(1<<20),b""): h.update(chunk)
    print(f"MANIFEST {fp} sha256={h.hexdigest()} bytes={os.path.getsize(fp)}")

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
print(f"PANEL9Y T={T} N={N} {days[0]}..{days[-1]}")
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
def tstat(x):
    x=np.asarray(x,float)
    if len(x)<3 or x.std(ddof=1)==0: return float("nan")
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x))))
dmean=pdf["diff"].values
single=pdf[pdf.n_high==1]; multi=pdf[pdf.n_high>=2]
x1=single["diff"].values; x2=multi["diff"].values
print(f"ANCHOR668 paired63 mean={dmean.mean()*100:+.3f}pp med={np.median(dmean)*100:+.3f}pp t={tstat(dmean):+.3f} neg={int((dmean<0).sum())}/63 (ref -3.498pp/-4.701pp/t=-4.032/44neg)")
print(f"ANCHOR668 single47 mean={x1.mean()*100:+.3f}pp t={tstat(x1):+.3f} neg={int((x1<0).sum())}/47 (ref -3.438pp/t=-3.524/32neg)")
print(f"ANCHOR668 multi16 mean={x2.mean()*100:+.3f}pp med={np.median(x2)*100:+.3f}pp p10={np.quantile(x2,.1)*100:+.3f}pp p90={np.quantile(x2,.9)*100:+.3f}pp sd={x2.std(ddof=1)*100:.3f}pp t={tstat(x2):+.3f} neg={int((x2<0).sum())}/16 high_n={int(multi.n_high.sum())} body_n={int(multi.n_body.sum())} (ref -3.675pp/-4.016pp/t=-1.918/12neg/41high)")
assert len(pdf)==63 and len(single)==47 and len(multi)==16
assert abs(dmean.mean()*100-(-3.498))<0.001 and abs(x1.mean()*100-(-3.438))<0.001 and abs(x2.mean()*100-(-3.675))<0.001
assert abs(tstat(dmean)-(-4.032))<0.001 and abs(tstat(x2)-(-1.918))<0.001
vc=pdf.n_high.value_counts().sort_index()
print("N_HIGH_DIST "+" ".join(f"n_high={int(k)}:{int(v)}wk({int(v)*int(k)}high)" for k,v in vc.items())+f" total_wk={len(pdf)} total_high={int(pdf.n_high.sum())}")

# ---- 673: multi 16wk by ISO year ----
print("\n== 673 MULTI16 BY YEAR ==")
tot_sum=x2.sum(); tot_wk=len(multi); tot_high=int(multi.n_high.sum())
rows=[]
for y in sorted(pdf.iso_year.unique()):
    s=multi[multi.iso_year==y]; x=s["diff"].values
    if len(s)==0:
        print(f"MULTI_YEAR {y} weeks=0 (0.0% of 16) high_n=0 diff_sum=+0.000pp share_of_multi_sum=+0.0%")
        rows.append((y,0,0,0.0)); continue
    sd=x.std(ddof=1) if len(x)>1 else float("nan")
    nh=",".join(f"{int(k)}x{int(v)}wk" for k,v in s.n_high.value_counts().sort_index().items())
    print(f"MULTI_YEAR {y} weeks={len(s)} ({len(s)/tot_wk*100:.1f}% of 16) high_n={int(s.n_high.sum())} ({int(s.n_high.sum())/tot_high*100:.1f}% of 41) "
          f"body_n={int(s.n_body.sum())} n_high_mix={nh} diff_mean={x.mean()*100:+.3f}pp diff_sum={x.sum()*100:+.3f}pp "
          f"share_of_multi_sum={x.sum()/tot_sum*100:+.1f}% contrib_to_multi_mean={x.sum()/tot_wk*100:+.3f}pp "
          f"med={np.median(x)*100:+.3f}pp sd={sd*100:.3f}pp t={tstat(x):+.3f} neg={int((x<0).sum())}/{len(s)} "
          f"wk_high_avg={s.high_mean.mean()*100:+.3f}% wk_body_avg={s.body_mean.mean()*100:+.3f}%")
    rows.append((y,len(s),int(s.n_high.sum()),x.sum()))
present=[r for r in rows if r[1]>0]
print(f"MULTI_YEARS_PRESENT {len(present)}/9 {[r[0] for r in present]} absent={[r[0] for r in rows if r[1]==0]} "
      f"year_means_neg={sum(1 for r in present if r[3]<0)}/{len(present)}")
# concentration: top-year / top-2 shares, HHI of week shares and |sum| shares (descriptive)
wk_sh=np.array([r[1]/tot_wk for r in present]); sum_sh=np.array([r[3]/tot_sum for r in present])
order=np.argsort(-wk_sh)
print(f"CONC top_year_by_weeks={present[order[0]][0]} weeks={present[order[0]][1]}/16 ({wk_sh[order[0]]*100:.1f}%) "
      f"top2_weeks_share={wk_sh[order[:2]].sum()*100:.1f}% HHI_weeks={float((wk_sh**2).sum()):.3f} (uniform over 5 present yrs=0.200, over 9 yrs=0.111)")
o2=np.argsort(-sum_sh)
print(f"CONC top_year_by_diff_sum={present[o2[0]][0]} share={sum_sh[o2[0]]*100:+.1f}% top2_sum_share={sum_sh[o2[:2]].sum()*100:+.1f}% "
      f"HHI_diff_sum_shares={float((sum_sh**2).sum()):.3f}")
print("CONC ranked_by_diff_sum "+" ".join(f"{present[i][0]}:{sum_sh[i]*100:+.1f}%({present[i][1]}wk)" for i in o2))
# leave-one-year-out on multi
print("\n== LEAVE-ONE-YEAR-OUT (multi16) ==")
for y,_,_,_ in present:
    s=multi[multi.iso_year!=y]; x=s["diff"].values
    print(f"LOYO drop_{y} weeks_left={len(s)} mean={x.mean()*100:+.3f}pp med={np.median(x)*100:+.3f}pp sd={x.std(ddof=1)*100:.3f}pp t={tstat(x):+.3f} neg={int((x<0).sum())}/{len(s)}")
# drop top year + also segment view for multi only
top_y=present[o2[0]][0]
s=multi[multi.iso_year!=top_y]; x=s["diff"].values
print(f"DROP_TOP_YEAR drop_{top_y} weeks_left={len(s)} mean={x.mean()*100:+.3f}pp t={tstat(x):+.3f} neg={int((x<0).sum())}/{len(s)} sign_kept={bool(x.mean()<0)}")
for lab2,mask in [("2018-20",multi.iso_year<=2020),("2021-23",(multi.iso_year>=2021)&(multi.iso_year<=2023)),("2024-26",multi.iso_year>=2024)]:
    s=multi[mask]; x=s["diff"].values
    if len(x): print(f"MULTI_SEG {lab2} weeks={len(x)} ({len(x)/16*100:.1f}% of 16) high_n={int(s.n_high.sum())} mean={x.mean()*100:+.3f}pp diff_sum={x.sum()*100:+.3f}pp share={x.sum()/tot_sum*100:+.1f}% med={np.median(x)*100:+.3f}pp t={tstat(x):+.3f} neg={int((x<0).sum())}/{len(x)}")
    else: print(f"MULTI_SEG {lab2} weeks=0")
# per-week listing of the 16 (audit trail)
print("\n== MULTI16 WEEK LIST ==")
for _,r in multi.iterrows():
    print(f"MULTI_WK {int(r.iso_year)}-W{int(r.week):02d} dates={r.high_dates} n_high={int(r.n_high)} n_body={int(r.n_body)} "
          f"high_mean={r.high_mean*100:+.3f}% body_mean={r.body_mean*100:+.3f}% diff={r['diff']*100:+.3f}pp")
# extremes within multi and their years (668 link)
imin=int(np.argmin(x2)); imax=int(np.argmax(x2))
for nm,i in [("min",imin),("max",imax)]:
    r=multi.iloc[i]; xx=np.delete(x2,i)
    print(f"EXTREME multi {nm} {int(r.iso_year)}-W{int(r.week):02d} n_high={int(r.n_high)} diff={x2[i]*100:+.3f}pp drop_mean={xx.mean()*100:+.3f}pp drop_t={tstat(xx):+.3f}")
print(f"\nENTRY_RANGE {df.entry_date.min()}..{df.entry_date.max()}")
print("TRIALS 1 descriptive yearly decomposition of pre-existing 16 multi weeks (threshold +3% and n_high>=2 split inherited from 668), 0 new params, 0 filters derived, no param scan")
print("NOTE event layer, overlapping 10d holds, paired weeks not independent, t no HAC/multiple-testing correction; "
      "survivorship/delisted as inherited panel, unverified (未核实). Descriptive only, no filter, no candidate claimed, paper only.")
print(f"Elapsed {time.time()-T0:.0f}s"); print("DONE")
