#!/usr/bin/env python3
"""5194 62池滑点压力: 冻结3071口径(D 8槽/持10日/T+1收盘买/信号日候选>20爆发日不进槽,无大盘门)
成本0.25/0.5/1% 叠加额外入场(开盘)滑点0.3%/0.5%(单腿入场一次,总成本=基础+额外,加性 cap*=(1+r-cost)).
选股/进出时点与3071/5017逐字一致,成本不改变选股;30种子0-29终值中位/p10/p90/回撤中位.
依赖本地缓存 ~/workspace/18w-work/data/cache_full5_v2.npz + ~/workspace/18w-work/bs_aligned_v2.npz (62_cold_final同源).
原62_cold_final D+门2.535x已作废不用;本项基线对账3071/5017的2.7307@0.5%.
"""
import os, datetime as dt
import numpy as np, pandas as pd
W=os.path.expanduser("~/workspace/18w-work")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); T,N=C.shape
print(f"panel T={T} N={N} {days[0]}..{days[-1]} window 2021-01-04..2026-11-30")
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
    P=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(elig[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P[t,idx]=(o+0.5)/len(idx)
    return P
mask=elig&(pct(r20)>0.6)&(pct(amt20)<=0.2)&(pct(off60)<=0.2)
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
BASE=[0.0025,0.005,0.01]; EXTRA=[0.0,0.003,0.005]
COSTS=[b+e for e in EXTRA for b in BASE]  # 9档: extra-major
LABELS=[f"base{b*100:.2f}%+extra{e*100:.1f}%(total{(b+e)*100:.2f}%)" for e in EXTRA for b in BASE]
def run(start="2021-01-04",end="2026-11-30",nsim=30,curve=False):
    s=days.index(next(x for x in days if x>=start)); e=max(i for i,x in enumerate(days) if x<=end)
    cands=[None]*T; burst=0; sigdays=0
    for t in range(s,e):
        sigdays+=1
        if int(mask[t-1].sum())>20: burst+=1; continue  # 信号日t-1候选>20爆发日不进槽
        idx=np.where(mask[t-1]&traded[t]&~luS[t]&elig[t])[0]
        if len(idx): cands[t]=idx
    nc=len(COSTS); fin=np.zeros((nsim,nc)); mdd=np.zeros((nsim,nc)); ntr=np.zeros(nsim); curves=[]
    for k in range(nsim):
        rng=np.random.default_rng(k); cap=np.full((8,nc),1/8); hold=[-1]*8; ent=[0]*8; exd=[0]*8
        eq=np.zeros((e-s+1,nc)); ntl=0
        for t in range(s,e+1):
            for j in range(8):
                i=hold[j]
                if i>=0 and t>=exd[j] and (traded[t,i] and not dnS[t,i] or t==e):
                    r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-np.array(COSTS)); hold[j]=-1; ntl+=1
            if t<e and cands[t] is not None:
                free=[j for j in range(8) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0); cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+10
            v=cap.copy()
            for j in range(8):
                i=hold[j]
                if i>=0: v[j]=cap[j]*P[t,i]/P[ent[j],i]
            eq[t-s]=v.sum(0)
        fin[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0); ntr[k]=ntl
        if curve: curves.append(eq)
    return dict(fin=fin,mdd=mdd,ntr=ntr,burst=burst,sigdays=sigdays,s=s,e=e,
                curves=np.array(curves) if curve else None)
def show(tag,o):
    print(f"[{tag}] burst_days={o['burst']}/{o['sigdays']} trades_med={np.median(o['ntr']):.0f}")
    for ci,lab in enumerate(LABELS):
        f=o['fin'][:,ci]
        print(f"  {lab} med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} mdd_med={np.median(o['mdd'][:,ci]):.4f}")
o=run(curve=True); show("FULL 2021-01-04..2026-11-30",o)
base_med=float(np.median(o['fin'][:,1]))
print(f"REPLICA base0.50%+extra0 med={base_med:.4f} target3071/5017=2.7307 diff={base_med-2.7307:+.6f}")
assert abs(base_med-2.7307)<5e-4, "replica fail, stop"
for tag,kw in [("SEG 2021-23",dict(end="2023-12-29")),("SEG 2024-26",dict(start="2024-01-02"))]:
    show(tag,run(**kw))
for y in range(2021,2027):
    oo=run(start=f"{y}-01-01",end=min(f"{y}-12-31","2026-11-30"))
    print(f"[YEAR {y}] "+" ".join(f"{LABELS[ci]} med={np.median(oo['fin'][:,ci]):.4f}" for ci in (1,4,7)))
# weekly t for stressed main column base0.5+extra0.5 (ci=7) vs elig/main EQW mret, median curve
cur=np.median(o['curves'][:,:,7],axis=0); dd=days[o['s']:o['e']+1]
lr=np.diff(np.log(cur)); br=mret[o['s']+1:o['e']+1]; wk={}
for i,x in enumerate(dd[1:]):
    key=dt.date.fromisoformat(x).isocalendar()[:2]; wk.setdefault(key,[0.0,0.0])
    wk[key][0]+=lr[i]; wk[key][1]+=br[i]
a=np.array([wk[k][0] for k in sorted(wk)]); b=np.array([wk[k][1] for k in sorted(wk)])
ex=a-b; tstat=ex.mean()/(ex.std(ddof=1)/np.sqrt(len(ex)))
print(f"WEEKLY base0.50%+extra0.5% n={len(ex)} excess_mean={ex.mean():.6f} t={tstat:.4f} (vs mainboard EQW, median curve)")
print("formal_pass=0 (滑点压力审计;未对压力档做五线+奇偶分半,不报过线;3078单边0.2%双腿档奇半已4/5)")
