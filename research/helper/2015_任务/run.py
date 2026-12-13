#!/usr/bin/env python3
"""2015: cold 62 (D+gate lag1) code-last-digit parity split-half, each half 5-line judge.
Frozen def source: helper-run-20261211-1427/10-62/62_cold_final/run.py (reproduces 2.535)
 + frozen_rules.json cold_A. NOTE discrepancy: frozen json gate='signal day', 62 script gate=entry day;
 script is the one reproducing 2.535, so entry-day gate used. Mask: elig & r20p>0.6 & amtp<=0.2 & offp<=0.2
 (percentiles over full elig universe, unchanged by split; split only restricts candidate identity).
 elig: main,traded,nhist>=120,C>=3,~isST(PIT),bad60==0. K=8 slots, hold10, lag1 close entry,
 skip sealed limit-up entry, exit defer limit-down/suspended, seeds0-29 random pick, cost roundtrip.
 Split fixed: last digit of 6-digit code even vs odd. No re-split, no threshold scan.
 5 lines (0.5%): L1 median>=2, L2 p10>=1, L3 both segments>1, L4 mdd_med>=-0.30, L5 weekly t>=2 (vs main EW).
"""
import os, datetime as dt, json
import numpy as np, pandas as pd
from scipy import stats
W=os.path.expanduser("~/workspace/18w-work")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]; days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True); assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); T,N=C.shape
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]}")
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
parity=np.array([int(s[-1])%2 for s in syms])  # 0 even 1 odd
print(f"FUNNEL syms={N} main={main.sum()} even={int((parity==0).sum())} odd={int((parity==1).sum())} main_even={int((main&(parity==0)).sum())} main_odd={int((main&(parity==1)).sum())}")
traded=np.isfinite(C)&(np.nan_to_num(V)>0); Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<= -0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); o=cs.copy(); o[w:]=cs[w:]-cs[:-w]; return o
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2); off60=Cf/hi60-1
nhist=np.cumsum(traded,0)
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
lvl=np.cumprod(1+mret); above=lvl>pd.Series(lvl).rolling(20).mean().values
print(f"FUNNEL elig_stockdays={int(elig.sum())} mask_stockdays={int(mask.sum())} mask_even={int((mask&(parity==0)).sum())} mask_odd={int((mask&(parity==1)).sum())} gate_days={int(above.sum())}/{T}")

def run(mask_,start="2021-01-04",end="2026-11-30",K=8,Hd=10,lag=1,costs=(0.0025,0.005,0.01),nsim=30):
    s=days.index(next(x for x in days if x>=start)); e=max(i for i,x in enumerate(days) if x<=end)
    cands=[None]*T
    for t in range(s,e):
        if not above[t]: continue
        idx=np.where(mask_[t-lag]&traded[t]&~luS[t]&elig[t])[0]
        if len(idx): cands[t]=idx
    nc=len(costs); fin=np.zeros((nsim,nc)); mdd=np.zeros((nsim,nc)); ntr=np.zeros(nsim); curves=[]
    for k in range(nsim):
        rng=np.random.default_rng(k); cap=np.full((K,nc),1/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq=np.zeros((e-s+1,nc)); ntl=0
        for t in range(s,e+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and (traded[t,i] and not dnS[t,i] or t==e):
                    cap[j]*=(1+P[t,i]/P[ent[j],i]-1-np.array(costs)); hold[j]=-1; ntl+=1
            if t<e and cands[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0); cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-s]=v.sum(0)
        fin[k]=eq[-1]; mdd[k]=(eq/np.maximum.accumulate(eq,0)-1).min(0); ntr[k]=ntl; curves.append(eq)
    return dict(fin=fin,mdd=mdd,ntr=ntr,s=s,e=e,curves=np.array(curves),cand_days=sum(c is not None for c in cands[s:e]))

def summ(o,ci=1):
    f=o["fin"][:,ci]
    return dict(med=round(float(np.median(f)),4),p10=round(float(np.percentile(f,10)),4),p90=round(float(np.percentile(f,90)),4),
                mdd_med=round(float(np.median(o["mdd"][:,ci])),4),ntr_med=int(np.median(o["ntr"])),cand_days=o["cand_days"])
def weekly_t(o):
    cur=o["curves"][:,:,1]; dd=days[o["s"]:o["e"]+1]
    lr=np.diff(np.log(np.median(cur,axis=0))); br=mret[o["s"]+1:o["e"]+1]; wk={}
    for i,x in enumerate(dd[1:]):
        k=dt.date.fromisoformat(x).isocalendar()[:2]; wk.setdefault(k,[0.,0.]); wk[k][0]+=lr[i]; wk[k][1]+=br[i]
    a=np.array([wk[k][0] for k in sorted(wk)]); b=np.array([wk[k][1] for k in sorted(wk)])
    tt,pp=stats.ttest_rel(a,b); return dict(n_weeks=len(a),t=round(float(tt),3),p=round(float(pp),4),mean_wk_excess=round(float(np.mean(a-b)),5))
def yearly(o):
    cur=o["curves"][:,:,1]; dd=np.array(days[o["s"]:o["e"]+1]); out={}
    for y in range(2021,2027):
        idx=np.where([x[:4]==str(y) for x in dd])[0]; i0=max(idx[0]-1,0)
        rr=cur[:,idx[-1]]/cur[:,i0]-1 if y>2021 else cur[:,idx[-1]]-1
        out[y]=round(float(np.median(rr)),4)
    return out

res={}
for name,mk in [("FULL",mask),("EVEN",mask&(parity==0)),("ODD",mask&(parity==1))]:
    o=run(mk); seg1=summ(run(mk,end="2023-12-29")); seg2=summ(run(mk,start="2024-01-02"))
    wt=weekly_t(o); s05=summ(o)
    lines=dict(L1_med_ge2=s05["med"]>=2,L2_p10_ge1=s05["p10"]>=1,L3_seg_both_gt1=(seg1["med"]>1 and seg2["med"]>1),
               L4_mdd_ge_m30=s05["mdd_med"]>=-0.30,L5_wt_ge2=wt["t"]>=2)
    res[name]=dict(costs={str(c):summ(o,ci) for ci,c in enumerate((0.0025,0.005,0.01))},seg_2021_23=seg1,seg_2024_26=seg2,
                   weekly=wt,yearly_med=yearly(o),lines=lines,npass=int(sum(lines.values())))
    print(name,json.dumps(res[name],ensure_ascii=False))
# random control per half: elig restricted to half, same gate/slots
for name,par in [("EVEN",0),("ODD",1)]:
    rc=summ(run(elig&(parity==par)))
    res[name]["random_control_0.5"]=rc; print(name,"RANDOM",rc)
# benchmark EW terminal
s=days.index("2021-01-04"); e=max(i for i,x in enumerate(days) if x<="2026-11-30")
print("BENCH_EW_terminal",round(float(np.prod(1+mret[s+1:e+1])),4),"weeks",res["FULL"]["weekly"]["n_weeks"])
print("REPRO_CHECK full_med_0.5 vs 2.535:",res["FULL"]["costs"]["0.005"]["med"])
print("VERDICT even_pass",res["EVEN"]["npass"],"/5 odd_pass",res["ODD"]["npass"],"/5 both_all5=",res["EVEN"]["npass"]==5 and res["ODD"]["npass"]==5)
json.dump(res,open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"result.json"),"w"),ensure_ascii=False,indent=1)
