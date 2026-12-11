#!/usr/bin/env python3
"""Item 321: strategy 62 performance by market state (above/below 20d MA).

HS300 DATA CHECK (frozen): no HS300/000300 series in local cache_full5_v2
(syms contain no 000300) nor research/data index file -> HS300 UNVERIFIED
(沪深300未核实). Proxy = main-board equal-weight level (same series as 62's
own gate in items 62/292/310), explicitly NOT HS300. State on entry day t:
EW level[t] > 20d MA[t] (includes day-t return; entry is t close, knowable).

62 = cold (r20 pct>0.6 & amt20 pct<=0.2 & off60 pct<=0.2, signal t-1) +
gate above, 8 slots, T+1 close buy, hold 10d close sell (sealed limit-down/
suspension defer), costs 0.25/0.5/1% round-trip, 30 seeds (seed=k as 292/310).
Universe: main board incl delisted, point-in-time isST excluded, >=120d,
close>=3, no |R|>25% prior 60d. Engine identical to helper-310.

Arms (frozen, 1 rule x 3 arms, no search):
 A_62_above_only : original 62 (entries only when above) - must reproduce 2.535@0.5%
 B_cold_ungated  : cold entries in both states
 C_cold_below_only: cold entries only when below (inverse gate)
Plus trade-level split of B (and A) by entry-day state, pooled 30 seeds
(overlapping, not independent), and EW benchmark return on above/below days.
Note B != A+C mechanically: slot occupancy/path dependence differs.
"""
import os, hashlib, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"):
    print(f"INPUT_SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()}")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape
print(f"HS300_CHECK syms_with_000300={[s for s in syms if '000300' in s]} -> HS300未核实, proxy=mainboard_EW")
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
print(f"DATA v2 T={T} N={N} days {days[0]}..{days[-1]}")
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
bad60=rsum(bad,61)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x,el):
    P=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(el[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P[t,idx]=(o+0.5)/len(idx)
    return P
mask=elig&(pct(r20,elig)>0.6)&(pct(amt20,elig)<=0.2)&(pct(off60,elig)<=0.2)
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
S=days.index(next(x for x in days if x>="2021-01-04"))
E=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days)")
print(f"STATE entry-days in [{days[S]},{days[E-1]}): above={int(above[S:E].sum())} below={int((~above[S:E]).sum())} above_share={above[S:E].mean():.4f}")
# funnel: cold candidates by state
for lab,cond in (("above",above),("below",~above)):
    n=sum(len(np.where(mask[t-1]&traded[t]&~luS[t]&elig[t])[0]) for t in range(S,E) if cond[t])
    nd=sum(1 for t in range(S,E) if cond[t])
    print(f"FUNNEL cold_candidates state={lab}: cand_days={n} entry_days={nd} per_day={n/max(nd,1):.2f}")
# benchmark by state (day return classified by same-day state; descriptive)
for lab,cond in (("above",above),("below",~above)):
    rr=mret[S+1:E+1][cond[S+1:E+1]]
    print(f"BENCH_EW state={lab}: days={len(rr)} mean_daily={rr.mean():.5f} cumprod_on_those_days={np.prod(1+rr):.4f}")

def run(mode,K=8,Hd=10,costs=(0.0025,0.005,0.01),nsim=30,start=S,end=E):
    cold=[None]*T
    for t in range(start,end):
        idx=np.where(mask[t-1]&traded[t]&~luS[t]&elig[t])[0]
        if len(idx): cold[t]=idx
    nc=len(costs); fin=np.zeros((nsim,nc)); mdd=np.zeros((nsim,nc)); ntr=np.zeros(nsim)
    curves=[]; occ=np.zeros((nsim,end-start+1)); trades=[]  # (entry,exit,gross,above_entry)
    for k in range(nsim):
        rng=np.random.default_rng(k)
        cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq=np.zeros((end-start+1,nc)); tl=0
        for t in range(start,end+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    r=P[t,i]/P[ent[j],i]-1
                    cap[j]*=(1+r-np.array(costs)); tl+=1
                    if start==S: trades.append((ent[j],t,r,bool(above[ent[j]])))
                    hold[j]=-1
            gate_ok = above[t] if mode=="above" else (~above[t] if mode=="below" else True)
            if t<end and gate_ok and cold[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0)
                    cl=[int(i) for i in cold[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                    for j,i in zip(free,pick):
                        hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-start]=v.sum(0); occ[k,t-start]=sum(1 for h in hold if h>=0)
        fin[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0); ntr[k]=tl
        curves.append(eq)
    return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves),occ=occ,trades=trades)

def summ(o,ci=1):
    f=o["fin"][:,ci]
    return dict(med=round(float(np.median(f)),3),p10=round(float(np.percentile(f,10)),3),
                p90=round(float(np.percentile(f,90)),3),mdd_med=round(float(np.median(o["mdd"][:,ci])),3),
                ntr_med=int(np.median(o["ntr"])))
ARMS=[("A_62_above_only","above"),("B_cold_ungated","any"),("C_cold_below_only","below")]
res={}
for tag,mode in ARMS:
    o=run(mode); res[tag]=o
    print(f"FULL {tag}: 0.25%={summ(o,0)} 0.5%={summ(o,1)} 1%={summ(o,2)} occ_mean={o['occ'].mean():.2f}",flush=True)
    for lab,cond in (("above",True),("below",False)):
        tr=[x for x in o["trades"] if x[3]==cond]
        if tr:
            g=np.array([x[2] for x in tr]); hd=np.array([x[1]-x[0] for x in tr])
            print(f" TRADES {tag} entry_state={lab}: n_pooled30={len(g)} gross_mean={g.mean():.4f} median={np.median(g):.4f} "
                  f"win={(g>0).mean():.4f} net0.5_mean={g.mean()-0.005:.4f} hold_med={np.median(hd):.0f} "
                  f"p10={np.percentile(g,10):.4f} p90={np.percentile(g,90):.4f}")
        else:
            print(f" TRADES {tag} entry_state={lab}: n_pooled30=0")
# paired B-A, C-A at 0.5%
for tag in ("B_cold_ungated","C_cold_below_only"):
    d=res[tag]["fin"][:,1]-res["A_62_above_only"]["fin"][:,1]
    print(f"PAIRED {tag}-A 0.5%: diff_med={np.median(d):.3f} ratio_med={np.median(res[tag]['fin'][:,1]/res['A_62_above_only']['fin'][:,1]):.3f} share_seeds_above_A={np.mean(d>0):.3f}")
dd=np.array(days[S:E+1])
for tag,_ in ARMS:
    cur=res[tag]["curves"][:,:,1]; yr={}
    for y in range(2021,2027):
        idx=np.where([x[:4]==str(y) for x in dd])[0]
        i0=max(idx[0]-1,0); rr=cur[:,idx[-1]]/cur[:,i0]-1 if y>2021 else cur[:,idx[-1]]-1
        yr[y]=(round(float(np.median(rr)),3),round(float(np.percentile(rr,10)),3))
    print(f"YEARLY {tag} 0.5% med/p10: {yr}")
for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
    s0=days.index(next(x for x in days if x>=a)); e0=max(i for i,x in enumerate(days) if x<=b)
    print(f"SEGMENT {seg} state_days above={int(above[s0:e0].sum())}/{e0-s0}")
    for tag,mode in ARMS:
        o=run(mode,start=s0,end=e0)
        print(f"SEGMENT {seg} {tag} standalone 0.5%: {summ(o,1)} occ={o['occ'].mean():.2f}",flush=True)
def weekly(o,ci=1):
    cur=o["curves"][:,:,ci]; out={}
    lr=np.diff(np.log(np.maximum(cur,1e-12)),axis=1)
    for i,x in enumerate(dd[1:]):
        key=dt.date.fromisoformat(x).isocalendar()[:2]
        out[key]=out.get(key,0)+lr[:,i]
    return np.array([out[k] for k in sorted(out)])
wk={}
for i,x in enumerate(dd[1:]):
    key=dt.date.fromisoformat(x).isocalendar()[:2]; wk[key]=wk.get(key,0)+mret[S+1+i]  # arithmetic, same as helper-310
br=np.array([wk[k] for k in sorted(wk)])
wa=weekly(res["A_62_above_only"])
for tag,_ in ARMS:
    w=weekly(res[tag])
    t1,p1=stats.ttest_1samp(w.mean(1)-br,0)
    line=f"WEEKLY {tag} vs EW: n={len(br)} mean_diff={np.mean(w.mean(1)-br):.5f} t={t1:.2f} p={p1:.4f}"
    if tag!="A_62_above_only":
        t2,p2=stats.ttest_1samp(w.mean(1)-wa.mean(1),0)
        line+=f" | vs A: mean_diff={np.mean(w.mean(1)-wa.mean(1)):.5f} t={t2:.2f} p={p2:.4f}"
    print(line)
lv=np.cumprod(1+mret[S+1:E+1]); pk=np.maximum.accumulate(lv)
print(f"BENCH main-board EW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")
print("TRIALS 1 rule x 3 arms, no search. NOTE HS300未核实 proxy=EW(=62 gate series itself, so A entries above by construction); "
      "B trade split pooled overlapping seeds not independent; close-fill slippage未核实; state uses entry-day close EW.")
