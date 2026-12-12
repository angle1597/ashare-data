"""638 trim-best-k robustness, cold pool + W4 appendix (626 panel caliber). Paper only."""
import os, hashlib, time, datetime as _dt
import numpy as np, pandas as pd
t0=time.time()
W=os.path.expanduser("~/workspace/18w-work")
FILES=(f"{W}/data/cache_full5_9y.npz", f"{W}/bs_aligned_9y.npz")
for f in FILES:
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
d=np.load(FILES[0],allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape
bs=np.load(FILES[1],allow_pickle=False); assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL9Y T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan)
with np.errstate(all="ignore"):
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x,el):
    P_=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(el[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P_[t,idx]=(o+0.5)/len(idx)
    return P_
pr,pa,po=pct(r20,elig),pct(amt20,elig),pct(off60,elig)
mask=elig&(pr>0.6)&(po<=0.2)&(pa<=0.2)
P=np.cumprod(1+Rc,axis=0)
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
di={x:i for i,x in enumerate(days)}
exit_idx=np.full((T,N),T-1,dtype=int); ok_exit=traded&~dnS
for t in range(T-11,-1,-1):
    e=t+10; ex=np.full(N,e); bad_e=~ok_exit[e]
    for k in range(e+1,min(e+61,T)):
        fix=bad_e&ok_exit[k]; ex=np.where(fix,k,ex); bad_e=bad_e&~ok_exit[k]
        if not bad_e.any(): break
    exit_idx[t]=ex
cand_cold=np.zeros_like(mask)
cand_cold[1:]=mask[:-1]&traded[1:]&~luS[1:]
ev_cold=[np.array([]) for _ in range(T)]
for t in range(1,T-1):
    idx=np.where(cand_cold[t])[0]
    if len(idx): ev_cold[t]=P[exit_idx[t,idx],idx]/P[t,idx]-1.0
gate_open_entry=np.zeros(T,bool); gate_open_entry[1:]=above[:-1]

# ---- 638 appended: trim-best-k robustness (cold pool main, W4 appendix) ----
# Panel/elig/mask/gate/cand_cold/exit_idx verbatim from 626 (619 caliber).
# Trim = delete k highest gross-return events within the stated scope, recompute.
ev_t=[];ev_j=[];ev_g=[]
for t in range(1,T-1):
    if not gate_open_entry[t]: continue
    idx=np.where(cand_cold[t])[0]
    if len(idx):
        ev_t += [t]*len(idx); ev_j += list(idx)
        ev_g += list(P[exit_idx[t,idx],idx]/P[t,idx]-1.0)
ev_t=np.array(ev_t);ev_j=np.array(ev_j);ev_g=np.array(ev_g)
print(f"REPRO638 gate_open_cold_events={len(ev_g)} net_mean@0.5%={(ev_g.mean()-0.005)*100:+.3f}% net_med={(np.median(ev_g)-0.005)*100:+.3f}% win={(ev_g-0.005>0).mean()*100:.1f}% (626 ref n=7923 mean+0.104% med-0.230% win48.6%)")
assert len(ev_g)==7923 and abs((ev_g.mean()-0.005)*100-0.104)<0.0005
years=np.array([int(days[t][:4]) for t in ev_t])
weeks=np.array([f"{_dt.date.fromisoformat(days[t]).isocalendar()[0]}-{_dt.date.fromisoformat(days[t]).isocalendar()[1]:02d}" for t in ev_t])
def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>1 and x.std(ddof=1)>0 else float("nan")
def cluster_t(vals,keys):
    df=pd.DataFrame({"v":vals,"k":keys}); m=df.groupby("k").v.mean().values
    return tstat(m),len(m)
def trim_idx(g,k):
    if k==0: return np.arange(len(g))
    return np.argsort(g)[:len(g)-k]
order=np.argsort(ev_g)[::-1]
print("TOP638 "+" | ".join(f"#{i+1} {days[ev_t[o]]} {syms[ev_j[o]]} gross={ev_g[o]*100:+.2f}%" for i,o in enumerate(order[:10])))
net_all=ev_g-0.005
for k in [1,3,5,10,20]:
    print(f"SHARE638 top{k} sum_net={net_all[order[:k]].sum():+.3f} share_of_total_net_sum={net_all[order[:k]].sum()/net_all.sum()*100:.1f}% total_net_sum={net_all.sum():+.3f}")
for cost in [0.0025,0.005,0.01]:
    for k in [0,1,3,5]:
        sel=trim_idx(ev_g,k); net=ev_g[sel]-cost
        dt,nd=cluster_t(net,ev_t[sel]); wt,nw=cluster_t(net,weeks[sel])
        print(f"TRIM638 cold cost={cost*100:.2f}% del_best={k} n={len(sel)} net_mean={net.mean()*100:+.3f}% net_median={np.median(net)*100:+.3f}% "
              f"net_p10={np.quantile(net,.1)*100:+.2f}% net_p90={np.quantile(net,.9)*100:+.2f}% win={(net>0).mean()*100:.1f}% "
              f"t_event={tstat(net):+.3f} t_daily={dt:+.3f}(days={nd}) t_weekly={wt:+.3f}(weeks={nw}) worst={net.min()*100:+.2f}%")
for lab,ym in [("2018-20",years<=2020),("2021-23",(years>=2021)&(years<=2023)),("2024-26",(years>=2024)&(years<=2026))]:
    gi=np.where(ym)[0]
    for k in [0,1,3,5]:
        sel=gi[trim_idx(ev_g[gi],k)]; net=ev_g[sel]-0.005
        print(f"SEG638 {lab} del_best_in_seg={k} n={len(sel)} net_mean@0.5%={net.mean()*100:+.3f}% t_event={tstat(net):+.3f}")
for y in range(2018,2027):
    gi=np.where(years==y)[0]; parts=[]
    for k in [0,1,3,5]:
        sel=gi[trim_idx(ev_g[gi],k)]; net=ev_g[sel]-0.005
        parts.append(f"del{k} n={len(sel)} mean={net.mean()*100:+.3f}% t={tstat(net):+.2f}")
    top=gi[np.argsort(ev_g[gi])[::-1][:1]]
    print(f"YEAR638 {y} net@0.5% "+" | ".join(parts)+f" | best {days[ev_t[top[0]]]} {syms[ev_j[top[0]]]} gross={ev_g[top[0]]*100:+.2f}%")
# ---- W4 appendix: signal def verbatim from 44_w4_executability (round28), but on
# 9y panel full period (canonical W4 = v2 panel 2021-01..2026-11, 247 signals);
# event layer only: buy open t (open/prevclose in [0.96,0.97]), sell next close
# deferred past suspension/sealed limit-down (44 exit_defer), gross=C[exit]/O[t]-1.
valid=np.isfinite(C)&~bad; LU=valid&(R>=0.095)
# pandas rolling = nanmax/nanmin over trailing 60d incl current (44 caliber), memory-safe
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().values
L60=pd.DataFrame(L).rolling(60,min_periods=1).min().values
H60[:60]=np.nan; L60[:60]=np.nan
rp60=(Cf-L60)/(H60-L60)
w_t=[];w_j=[];w_g=[];w_drop=0
for t in range(61,T-1):
    cand=np.where(LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5))[0]
    if not len(cand): continue
    op=O[t,cand]/Cf[t-1,cand]
    keep=cand[(op>=0.96)&(op<=0.97)]
    for i in keep:
        x=t+1
        while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
        if x>=T or not np.isfinite(C[x,i]) or x<=t: w_drop+=1; continue
        w_t.append(t);w_j.append(int(i));w_g.append(C[x,i]/O[t,i]-1.0)
w_t=np.array(w_t);w_j=np.array(w_j);w_g=np.array(w_g)
w_years=np.array([int(days[t][:4]) for t in w_t])
w_weeks=np.array([f"{_dt.date.fromisoformat(days[t]).isocalendar()[0]}-{_dt.date.fromisoformat(days[t]).isocalendar()[1]:02d}" for t in w_t])
print(f"W4APP signals_filled={len(w_g)} dropped_no_exit={w_drop} period={days[w_t.min()]}..{days[w_t.max()]} (9y panel, not canonical 247-signal v2 window)")
wo=np.argsort(w_g)[::-1]
print("W4TOP "+" | ".join(f"#{i+1} {days[w_t[o]]} {syms[w_j[o]]} gross={w_g[o]*100:+.2f}%" for i,o in enumerate(wo[:5])))
for cost in [0.0025,0.005,0.01]:
    for k in [0,1,3,5]:
        sel=trim_idx(w_g,k); net=w_g[sel]-cost
        wt,nw=cluster_t(net,w_weeks[sel])
        print(f"TRIM638 W4 cost={cost*100:.2f}% del_best={k} n={len(sel)} net_mean={net.mean()*100:+.3f}% net_median={np.median(net)*100:+.3f}% "
              f"win={(net>0).mean()*100:.1f}% t_event={tstat(net):+.3f} t_weekly={wt:+.3f}(weeks={nw}) worst={net.min()*100:+.2f}%")
for y in sorted(set(w_years.tolist())):
    gi=np.where(w_years==y)[0]; parts=[]
    for k in [0,1,3,5]:
        if len(gi)<=k: parts.append(f"del{k} n/a"); continue
        sel=gi[trim_idx(w_g[gi],k)]; net=w_g[sel]-0.005
        parts.append(f"del{k} n={len(sel)} mean={net.mean()*100:+.3f}% t={tstat(net):+.2f}")
    print(f"W4YEAR638 {y} net@0.5% "+" | ".join(parts))
print("\nTRIALS 1 frozen cold rule + 1 frozen W4 rule x del_best in {0,1,3,5} (pre-defined, no k scan/selection) x 3 costs; 0 new filters")
print("NOTE trim deletes best events ex-post (robustness diagnostic, not a tradable rule); event t naive (overlapping holds/clustering) - daily/weekly cluster t also reported, no HAC/multiple-testing correction; "
      "W4 appendix on 9y panel differs from canonical v2-window portfolio (single-stock sequencing/lot filter not applied, event layer only); survivorship/delisted unverified; extra slippage/impact unverified. Paper only.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
