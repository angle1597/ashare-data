"""648 cold extreme entry-gap bins yearly consistency (descriptive only, no filter).
Reuses 635 build_cold verbatim (extracted from ~/workspace/helper635_636/635_run.py).
Gap = entry-day open / prior close - 1 (adj panel O[t]/Cf[t-1]-1), bins <-3%/-3~0/0~3/>3% (643).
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
# reconstruct per-event stock idx in same order as build_cold ev_t/ev_gross
ev_i=[]; chk_t=[]
for t in range(1,T-1):
    if gate[t]:
        idx=np.where(cand[t])[0]
        if len(idx): ev_i.extend(idx.tolist()); chk_t.extend([t]*len(idx))
ev_i=np.array(ev_i); chk_t=np.array(chk_t)
assert len(ev_i)==len(ev_t) and (chk_t==ev_t).all(), (len(ev_i),len(ev_t))
gap=O[ev_t,ev_i]/Cf[ev_t-1,ev_i]-1.0
print(f"GAP finite={int(np.isfinite(gap).sum())}/{len(gap)} min={np.nanmin(gap)*100:+.3f}% p1={np.nanquantile(gap,.01)*100:+.3f}% med={np.nanmedian(gap)*100:+.3f}% p99={np.nanquantile(gap,.99)*100:+.3f}% max={np.nanmax(gap)*100:+.3f}%")
# bench lvl (635/577 caliber)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret)
bench=np.array([lvl[min(t+10,T-1)]/lvl[t]-1.0 for t in ev_t])  # approx, ignores deferral (635)
df=pd.DataFrame(dict(entry_date=[days[t] for t in ev_t],year=np.array([int(days[t][:4]) for t in ev_t]),
                     gross=ev_gross,net=net,bench=bench,excess=net-bench,gap=gap))
def lab(g):
    if not np.isfinite(g): return "gap_nan"
    return "gap<-3%" if g<-0.03 else ("gap-3~0%" if g<0 else ("gap0~3%" if g<=0.03 else "gap>3%"))
df["bin"]=df.gap.map(lab)
BINS=["gap<-3%","gap-3~0%","gap0~3%","gap>3%"]
def wk_t(sub,col="excess"):
    wk={}
    for dt,v in zip(sub.entry_date,sub[col]):
        y,w,_=_dt.date.fromisoformat(dt).isocalendar(); wk.setdefault((y,w),[]).append(v)
    m=np.array([np.mean(v) for _,v in sorted(wk.items())])
    if len(m)<3 or m.std(ddof=1)==0: return float("nan"),len(m)
    return float(m.mean()/(m.std(ddof=1)/np.sqrt(len(m)))),len(m)
def show(sub,name):
    if len(sub)==0: print(f"{name} n=0"); return
    t,nw=wk_t(sub)
    print(f"{name} n={len(sub)} share={len(sub)/len(df)*100:.2f}% net_mean={sub.net.mean()*100:+.3f}% net_med={sub.net.median()*100:+.3f}% "
          f"net_p10={sub.net.quantile(.1)*100:+.3f}% net_p90={sub.net.quantile(.9)*100:+.3f}% win={(sub.net>0).mean()*100:.1f}% "
          f"bench_mean={sub.bench.mean()*100:+.3f}% excess_mean={sub.excess.mean()*100:+.3f}% excess_med={sub.excess.median()*100:+.3f}% weekly_t_excess={t:+.3f} weeks={nw}")
    for c in (0.0025,0.005,0.01):
        print(f"  COST {name} cost={c*100:.2f}% net_mean={(sub.gross.mean()-c)*100:+.3f}% excess_mean={(sub.gross.mean()-c-sub.bench.mean())*100:+.3f}%")
print(f"\n== ALL entry {df.entry_date.min()}..{df.entry_date.max()} ==")
show(df,"ALL_7923")
for bname in BINS+["gap_nan"]:
    show(df[df.bin==bname],bname)
ext=df[df.bin.isin(["gap<-3%","gap>3%"])]
body=df[df.bin.isin(["gap-3~0%","gap0~3%"])]
show(ext,"EXTREME_COMBINED"); show(body,"BODY_COMBINED")
print(f"ANCHOR643 extreme_n={len(ext)} (ref 146) body_-3~0_net={df[df.bin=='gap-3~0%'].net.mean()*100:+.3f}% body_0~3_net={df[df.bin=='gap0~3%'].net.mean()*100:+.3f}% (ref +0.172%/+0.138% order per reproduction)")
# yearly x bin
print("\n== YEARLY x BIN n / net_mean@0.5% / excess_mean ==")
for y in sorted(df.year.unique()):
    parts=[]
    for bname in BINS:
        sub=df[(df.year==y)&(df.bin==bname)]
        parts.append(f"{bname}:n={len(sub)},net={sub.net.mean()*100:+.3f}%,exc={sub.excess.mean()*100:+.3f}%" if len(sub) else f"{bname}:n=0")
    sub=df[df.year==y]
    print(f"YEAR {y} ALL n={len(sub)} net={sub.net.mean()*100:+.3f}% exc={sub.excess.mean()*100:+.3f}% | "+" | ".join(parts))
print("\n== EXTREME_COMBINED YEARLY ==")
neg=pos=zero=0; neg_years=[];pos_years=[]
for y in sorted(df.year.unique()):
    sub=ext[ext.year==y]
    if len(sub)==0: print(f"EXT_YEAR {y} n=0"); continue
    s=np.sign(sub.net.mean())
    if s<0: neg+=1; neg_years.append(y)
    elif s>0: pos+=1; pos_years.append(y)
    else: zero+=1
    print(f"EXT_YEAR {y} n={len(sub)} (low={int((sub.bin=='gap<-3%').sum())} high={int((sub.bin=='gap>3%').sum())}) net_mean={sub.net.mean()*100:+.3f}% net_med={sub.net.median()*100:+.3f}% win={(sub.net>0).mean()*100:.1f}% excess_mean={sub.excess.mean()*100:+.3f}% contrib_to_ext_sum={sub.net.sum()/ext.net.sum()*100:+.1f}%")
print(f"EXT_SIGN years_with_events={neg+pos+zero} net_neg_years={neg} {neg_years} net_pos_years={pos} {pos_years}")
for bname in ["gap<-3%","gap>3%"]:
    sub0=df[df.bin==bname]; ys=[]
    for y in sorted(df.year.unique()):
        sub=sub0[sub0.year==y]
        if len(sub): ys.append((y,len(sub),sub.net.mean()*100))
    print(f"SIGN {bname} neg_years={sum(1 for _,_,v in ys if v<0)}/{len(ys)} "+" ".join(f"{y}:n={n},{v:+.3f}%" for y,n,v in ys))
# leave-one-year-out extreme
print("\n== EXTREME leave-one-year-out net_mean ==")
for y in sorted(ext.year.unique()):
    sub=ext[ext.year!=y]
    print(f"EXT_LOYO drop{y} n={len(sub)} net_mean={sub.net.mean()*100:+.3f}% excess_mean={sub.excess.mean()*100:+.3f}%")
# segments + rolling
for name,sub in [("ALL",df),("EXTREME",ext),("BODY",body)]:
    for lab2,m in [("2018-20",sub.year<=2020),("2021-23",(sub.year>=2021)&(sub.year<=2023)),("2024-26",sub.year>=2024)]:
        s=sub[m]
        if len(s): print(f"SEG {name} {lab2} n={len(s)} net_mean={s.net.mean()*100:+.3f}% excess_mean={s.excess.mean()*100:+.3f}% win={(s.net>0).mean()*100:.1f}%")
    for y0 in range(2018,2025):
        s=sub[(sub.year>=y0)&(sub.year<=y0+2)]
        if len(s)>=10: print(f"ROLL3Y {name} {y0}-{y0+2} n={len(s)} net_mean={s.net.mean()*100:+.3f}% excess_mean={s.excess.mean()*100:+.3f}%")
print("\nTRIALS 1 descriptive yearly split of pre-existing 643 four bins (thresholds -3/0/+3% inherited), 0 new params, 0 filters derived; costs deterministic shifts")
print("NOTE event layer, overlapping 10d holds, weekly t no HAC/multiple-testing correction; bench excess approx lvl t->t+10 ignoring deferral; gap uses adj open/prior adj close; survivorship/delisted as inherited panel, unverified (未核实). Descriptive only, no filter, no candidate claimed, paper only.")
print(f"Elapsed {time.time()-T0:.0f}s"); print("DONE")
