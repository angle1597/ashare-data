"""653 cold high-gap (>3%) yearly vs same-year body (-3%..+3%) net-mean diff.
Descriptive only, no filter. Reuses 648 caliber / 635 build_cold verbatim.
Gap = entry-day open / prior close - 1 (adj panel O[t]/Cf[t-1]-1).
Body = gap-3~0% + gap0~3% (648 bins: -3% incl. to 0 excl., 0 incl. to +3% incl.).
Diff = high net mean - body net mean (same cost both sides, cost cancels).
Paper only."""
import os, time, datetime as _dt, gc
import numpy as np, pandas as pd
T0=time.time()
src=open(os.path.expanduser("~/workspace/helper635_636/635_run.py")).read()
a=src.index("def build_cold():"); b=src.index("# ---- 635 appended")
ns={}
exec(src[a:b],ns)
days,P,cand,gate,exidx,ev_t,ev_gross=ns["build_cold"](); gc.collect()
assert len(ev_t)==7923, len(ev_t)
net=ev_gross-0.005
print(f"REPRO cold gate-open n={len(net)} net_mean@0.5%={net.mean()*100:+.3f}% net_med={np.median(net)*100:+.3f}% win={(net>0).mean()*100:.1f}% (anchor 7923/+0.104%)")
assert abs(net.mean()*100-0.104)<0.0005

W=os.path.expanduser("~/workspace/18w-work")
d=np.load(f"{W}/data/cache_full5_9y.npz",allow_pickle=False)
O,C,V=(d[k].astype(float) for k in "OCV")
days2=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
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
assert len(ev_i)==len(ev_t) and (chk_t==ev_t).all(), (len(ev_i),len(ev_t))
gap=O[ev_t,ev_i]/Cf[ev_t-1,ev_i]-1.0
print(f"GAP finite={int(np.isfinite(gap).sum())}/{len(gap)} med={np.nanmedian(gap)*100:+.3f}% p99={np.nanquantile(gap,.99)*100:+.3f}% max={np.nanmax(gap)*100:+.3f}%")
# bench lvl (635/648 caliber, approx)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret)
bench=np.array([lvl[min(t+10,T-1)]/lvl[t]-1.0 for t in ev_t])
df=pd.DataFrame(dict(entry_date=[days[t] for t in ev_t],year=np.array([int(days[t][:4]) for t in ev_t]),
                     gross=ev_gross,net=net,bench=bench,excess=net-bench,gap=gap))
def lab(g):
    if not np.isfinite(g): return "gap_nan"
    return "gap<-3%" if g<-0.03 else ("gap-3~0%" if g<0 else ("gap0~3%" if g<=0.03 else "gap>3%"))
df["bin"]=df.gap.map(lab)
# funnel
print(f"FUNNEL gate_open={len(df)} gap_finite={int(np.isfinite(gap).sum())} "
      f"low<-3%={int((df.bin=='gap<-3%').sum())} body-3~+3%={int(df.bin.isin(['gap-3~0%','gap0~3%']).sum())} "
      f"high>3%={int((df.bin=='gap>3%').sum())} nan={int((df.bin=='gap_nan').sum())}")
high=df[df.bin=="gap>3%"].copy()
body=df[df.bin.isin(["gap-3~0%","gap0~3%"])].copy()
assert len(high)==88 and len(body)==7777, (len(high),len(body))
print(f"ANCHOR648 high_n=88 net={high.net.mean()*100:+.3f}% (ref -2.035%) body_n=7777 net={body.net.mean()*100:+.3f}% (ref +0.152%) "
      f"high_neg_years_ref=6/9")
assert abs(high.net.mean()*100-(-2.035))<0.001 and abs(body.net.mean()*100-0.152)<0.001

def wk_key(dt):
    y,w,_=_dt.date.fromisoformat(dt).isocalendar(); return (y,w)
def wk_t(sub,col="excess"):
    wk={}
    for dt,v in zip(sub.entry_date,sub[col]): wk.setdefault(wk_key(dt),[]).append(v)
    m=np.array([np.mean(v) for _,v in sorted(wk.items())])
    if len(m)<3 or m.std(ddof=1)==0: return float("nan"),len(m),float("nan")
    return float(m.mean()/(m.std(ddof=1)/np.sqrt(len(m)))),len(m),float(m.mean())
def show(sub,name):
    t,nw,wm=wk_t(sub); tn,nwn,wmn=wk_t(sub,"net")
    print(f"{name} n={len(sub)} net_mean={sub.net.mean()*100:+.3f}% net_med={sub.net.median()*100:+.3f}% "
          f"net_p10={sub.net.quantile(.1)*100:+.3f}% net_p90={sub.net.quantile(.9)*100:+.3f}% win={(sub.net>0).mean()*100:.1f}% "
          f"bench_mean={sub.bench.mean()*100:+.3f}% excess_mean={sub.excess.mean()*100:+.3f}% "
          f"weekly_t_excess={t:+.3f} weeks={nw} weekly_t_net={tn:+.3f}")
    for c in (0.0025,0.005,0.01):
        print(f"  COST {name} cost={c*100:.2f}% net_mean={(sub.gross.mean()-c)*100:+.3f}% excess_mean={(sub.gross.mean()-c-sub.bench.mean())*100:+.3f}%")
print(f"\n== ALL entry {df.entry_date.min()}..{df.entry_date.max()} ==")
show(df,"ALL_7923"); show(high,"HIGH_>3%"); show(body,"BODY_-3~+3%")
print(f"DIFF_ALL high-body net_diff={(high.net.mean()-body.net.mean())*100:+.3f}pp excess_diff={(high.excess.mean()-body.excess.mean())*100:+.3f}pp "
      f"(cost-invariant: same cost both sides)")

# weekly paired diff: ISO weeks containing >=1 high event; body mean same week
hw={}; bw={}
for dt,v in zip(high.entry_date,high.net): hw.setdefault(wk_key(dt),[]).append(v)
for dt,v in zip(body.entry_date,body.net): bw.setdefault(wk_key(dt),[]).append(v)
paired=[(k,np.mean(hw[k]),np.mean(bw[k]),len(hw[k]),len(bw[k])) for k in sorted(hw) if k in bw]
dmean=np.array([h-b for _,h,b,_,_ in paired])
t_paired=float(dmean.mean()/(dmean.std(ddof=1)/np.sqrt(len(dmean)))) if len(dmean)>=3 else float("nan")
print(f"WEEKLY_PAIRED_DIFF weeks_with_high={len(hw)} weeks_paired_with_body={len(paired)} "
      f"mean_weekly_diff={dmean.mean()*100:+.3f}pp med_weekly_diff={np.median(dmean)*100:+.3f}pp "
      f"neg_weeks={int((dmean<0).sum())}/{len(dmean)} t={t_paired:+.3f} (weekly high-mean minus same-week body-mean, no HAC)")

# yearly high vs body
print("\n== YEARLY high>3% vs same-year body -3~+3% (net@0.5%) ==")
rows=[]
for y in sorted(df.year.unique()):
    h=high[high.year==y]; b=body[body.year==y]
    if len(h)==0:
        print(f"YEAR {y} high n=0 body n={len(b)} net={b.net.mean()*100:+.3f}%"); continue
    diff=(h.net.mean()-b.net.mean())*100; ediff=(h.excess.mean()-b.excess.mean())*100
    rows.append((y,len(h),h.net.mean()*100,len(b),b.net.mean()*100,diff,ediff,(h.net>0).mean()*100))
    print(f"YEAR {y} high n={len(h)} net={h.net.mean()*100:+.3f}% med={h.net.median()*100:+.3f}% win={(h.net>0).mean()*100:.1f}% exc={h.excess.mean()*100:+.3f}% | "
          f"body n={len(b)} net={b.net.mean()*100:+.3f}% exc={b.excess.mean()*100:+.3f}% | net_diff={diff:+.3f}pp excess_diff={ediff:+.3f}pp")
neg=[r for r in rows if r[5]<0]; pos=[r for r in rows if r[5]>0]
print(f"DIFF_SIGN years={len(rows)} diff_neg={len(neg)}/{len(rows)} {[r[0] for r in neg]} diff_pos={len(pos)}/{len(rows)} {[r[0] for r in pos]}")
print(f"HIGH_ABS_SIGN net_neg_years={sum(1 for r in rows if r[2]<0)}/{len(rows)} {[r[0] for r in rows if r[2]<0]} (648 ref 6/9)")
# cross-tab abs vs relative
for r in rows:
    print(f"CROSSTAB {r[0]} high_net={'neg' if r[2]<0 else 'pos'} diff={'neg' if r[5]<0 else 'pos'}")
# yearly diff stats (unweighted across years) + t across years (descriptive)
dy=np.array([r[5] for r in rows])
print(f"YEARLY_DIFF unweighted_mean={dy.mean():+.3f}pp med={np.median(dy):+.3f}pp min={dy.min():+.3f}pp max={dy.max():+.3f}pp "
      f"t_across_years={dy.mean()/(dy.std(ddof=1)/np.sqrt(len(dy))):+.3f} (n_years={len(dy)}, descriptive only)")
# n-weighted check = overall diff already; contribution of each year to high sum
print("\n== HIGH yearly contribution / leave-one-year-out diff ==")
for y in sorted(high.year.unique()):
    h=high[high.year==y]; h2=high[high.year!=y]; b2=body[body.year!=y]
    print(f"LOYO drop{y} high_n_left={len(h2)} high_net={h2.net.mean()*100:+.3f}% body_net_same_years={b2.net.mean()*100:+.3f}% "
          f"diff={(h2.net.mean()-b2.net.mean())*100:+.3f}pp | dropped_year_high_sum_share={h.net.sum()/high.net.sum()*100:+.1f}%")
# segments + rolling 3y diff
for lab2,mask in [("2018-20",df.year<=2020),("2021-23",(df.year>=2021)&(df.year<=2023)),("2024-26",df.year>=2024)]:
    h=high[mask.loc[high.index]]; b=body[mask.loc[body.index]]
    print(f"SEG {lab2} high n={len(h)} net={h.net.mean()*100:+.3f}% exc={h.excess.mean()*100:+.3f}% | body n={len(b)} net={b.net.mean()*100:+.3f}% exc={b.excess.mean()*100:+.3f}% | "
          f"net_diff={(h.net.mean()-b.net.mean())*100:+.3f}pp excess_diff={(h.excess.mean()-b.excess.mean())*100:+.3f}pp")
for y0 in range(2018,2025):
    h=high[(high.year>=y0)&(high.year<=y0+2)]; b=body[(body.year>=y0)&(body.year<=y0+2)]
    if len(h)>=3:
        print(f"ROLL3Y {y0}-{y0+2} high n={len(h)} net={h.net.mean()*100:+.3f}% body n={len(b)} net={b.net.mean()*100:+.3f}% "
              f"net_diff={(h.net.mean()-b.net.mean())*100:+.3f}pp excess_diff={(h.excess.mean()-b.excess.mean())*100:+.3f}pp")
# large-n years only sensitivity (descriptive, threshold n>=9 shown, not a filter)
big=[r for r in rows if r[1]>=9]
print(f"BIG_YEARS high_n>=9: {[(r[0],r[1],round(r[5],3)) for r in big]} diff_neg={sum(1 for r in big if r[5]<0)}/{len(big)}")
small=[r for r in rows if r[1]<9]
print(f"SMALL_YEARS high_n<9: {[(r[0],r[1],round(r[5],3)) for r in small]} diff_neg={sum(1 for r in small if r[5]<0)}/{len(small)}")

print("\nTRIALS 1 descriptive yearly split of pre-existing 643/648 bins (thresholds -3/+3% inherited), 0 new params, 0 filters derived; costs deterministic shifts, diff cost-invariant")
print("NOTE event layer, overlapping 10d holds, weekly/yearly t no HAC/multiple-testing correction; bench excess approx lvl t->t+10 ignoring deferral; "
      "gap uses adj open/prior adj close; survivorship/delisted as inherited panel, unverified (未核实). Descriptive only, no filter, no candidate claimed, paper only.")
print(f"Elapsed {time.time()-T0:.0f}s"); print("DONE")
