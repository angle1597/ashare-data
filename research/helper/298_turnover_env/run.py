#!/usr/bin/env python3
"""Item 298: 62 by market-turnover environment (panel daily amount percentile).

62 canonical: T signal, T+1 CLOSE buy, gate=entry-day main-board EQW above
20d MA, 8 slots, hold 10d, sell close (defer sealed limit-down/halt).
Env: panel total daily amount A[t]=sum_main(traded Cf*V) (relative units only;
V unit cancels in percentile). No-lookahead percentile at entry day t:
pct[t]=mean(A[t-250:t] < A[t])  -- prior 250 days only, A[t] known at close t
when the close buy executes. Sensitivity: lag1 env pct[t-1] (known pre-entry).
Bins low pct<1/3, mid <2/3, high >=2/3 (pre-fixed terciles, no search).
Reports per bin: gate-open rate, candidate count, event net return (all gated
candidates, exit t+10 deferring sealed-down/halt, 3 costs), restricted-entry
portfolio (only enter in bin; 30 seeds, 3 costs) terminal/mdd/trades, and
weekly log-return of median curve (full 62 and restricted) classified by
mean env pct of that ISO week vs main-board EQW same weeks.
Universe: main prefixes, point-in-time isST excl, incl delisted, listed>=120,
price>=3, no |R|>25% prior 60d; cold r20p>0.6, amtp<=0.2, offp<=0.2.
Trials: 3 bins x 3 costs pre-fixed + lag1 sensitivity; no parameter search.
"""
import os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
W=os.path.expanduser("~/workspace/18w-work")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]}")
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PREFIX main_board={int(main.sum())}/{N}")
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
S=days.index(next(x for x in days if x>="2021-01-04")); E=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days) gate_open={int(above[S:E].sum())}/{E-S}")

# --- turnover env, no lookahead ---
A=np.where(main[None,:]&traded,AMT,0.0).sum(1)  # panel main-board total amount/day
env=np.full(T,np.nan)
for t in range(250,T): env[t]=(A[t-250:t]<A[t]).mean()  # prior 250d only
env_lag=np.full(T,np.nan); env_lag[1:]=env[:-1]
print(f"ENV A median window={np.median(A[S:E+1]):.4g} (relative units) env_valid={int(np.isfinite(env[S:E+1]).sum())}/{E-S+1} "
      f"env_mean={np.nanmean(env[S:E+1]):.4f}")
BINS=[("low",0,1/3),("mid",1/3,2/3),("high",2/3,1.0001)]
def binof(e,t):
    if not np.isfinite(e[t]): return None
    return "low" if e[t]<1/3 else ("mid" if e[t]<2/3 else "high")
COSTS=(0.0025,0.005,0.01)

def cands(pool,start,end,envv=None,only=None):
    out={}
    for t in range(start,end):
        if not above[t]: continue
        if only and binof(envv,t)!=only: continue
        idx=np.where(pool[t-1]&traded[t]&elig[t]&~luS[t])[0]
        if len(idx): out[t]=[int(i) for i in idx]
    return out

def run(cand,start=S,end=E,nsim=30,K=8,Hd=10):
    nc=len(COSTS); cost_a=np.array(COSTS)
    fin=np.zeros((nsim,nc)); mdd=np.zeros_like(fin); ntr=np.zeros(nsim); curves=[]
    for k in range(nsim):
        rng=np.random.default_rng(k)
        cap=np.full((K,nc),1.0/K); hold=[-1]*K; entP=[1.0]*K; exd=[0]*K
        eq=np.zeros((end-start+1,nc)); ntl=0
        for t in range(start,end+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    cap[j]*=P[t,i]/entP[j]-cost_a; hold[j]=-1; ntl+=1
            if t<end and t in cand:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held={h for h in hold if h>=0}; cl=[i for i in cand[t] if i not in held]
                    pick=[cl[x] for x in rng.choice(len(cl),len(free),replace=False)] if len(cl)>len(free) else cl
                    for j,i in zip(free,pick): hold[j]=i; entP[j]=P[t,i]; exd[j]=t+Hd
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*(P[t,hold[j]]/entP[j])
            eq[t-start]=v.sum(0)
        fin[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0); ntr[k]=ntl; curves.append(eq)
    return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves))

def cell(o,ci):
    f=o["fin"][:,ci]
    return f"med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} mdd_med={np.median(o['mdd'][:,ci]):.4f}"

# gate / candidate funnel by bin (entry days S..E-1)
for name,envv in (("entry",env),("lag1",env_lag)):
    for bn,lo,hi in BINS:
        ts=[t for t in range(S,E) if binof(envv,t)==bn]
        gated=[t for t in ts if above[t]]
        cand=sum(int((mask[t-1]&traded[t]&elig[t]&~luS[t]).sum()) for t in gated)
        cold_ungated=sum(int((mask[t-1]&traded[t]&elig[t]&~luS[t]).sum()) for t in ts)
        print(f"FUNNEL env={name} bin={bn} days={len(ts)} gate_open={len(gated)} gate_rate={len(gated)/max(len(ts),1):.4f} "
              f"cand_gated={cand} cand_per_gated_day={cand/max(len(gated),1):.2f} cand_ungated={cold_ungated} "
              f"A_med={np.median(A[ts]):.4g} env_med={np.median(envv[ts]):.4f}")

# events: all gated candidates, exit t+10 defer sealed-down/halt (cap E)
def events(envv):
    ev={bn:[] for bn,_,_ in BINS}; allv=[]
    for t in range(S,E):
        if not above[t]: continue
        bn=binof(envv,t)
        idx=np.where(mask[t-1]&traded[t]&elig[t]&~luS[t])[0]
        for i in idx:
            x=t+10
            while x<E and not (traded[x,i] and not dnS[x,i]): x+=1
            r=P[x,i]/P[t,i]-1; allv.append(r)
            if bn: ev[bn].append(r)
    return ev,np.array(allv)
for name,envv in (("entry",env),("lag1",env_lag)):
    ev,allv=events(envv)
    for bn in ("low","mid","high"):
        r=np.array(ev[bn])
        nets=" ".join(f"net@{c:.2%}={r.mean()-c:+.4f}" for c in COSTS)
        print(f"EVENT env={name} bin={bn} n={len(r)} gross_mean={r.mean():+.4f} gross_med={np.median(r):+.4f} "
              f"win={(r>0).mean():.4f} {nets} hit50={(r>=0.5).mean():.4f}")
    r=allv; print(f"EVENT env={name} bin=ALL n={len(r)} gross_mean={r.mean():+.4f} gross_med={np.median(r):+.4f} win={(r>0).mean():.4f} "
                  + " ".join(f"net@{c:.2%}={r.mean()-c:+.4f}" for c in COSTS))
    # low vs high mean diff t-test (events overlap, indicative only)
    a,b=np.array(ev["low"]),np.array(ev["high"]); tt,pp=stats.ttest_ind(a,b,equal_var=False)
    print(f"EVENT_DIFF env={name} low_minus_high_mean={a.mean()-b.mean():+.4f} welch_t={tt:.2f} p={pp:.4f} (overlapping events, not independent)")

# portfolios: full + restricted per bin (entry env), lag1 restricted sensitivity at 0.5%
full=run(cands(mask,S,E))
print(f"\nPORTFOLIO bin=ALL cand_days={len(cands(mask,S,E))} ntr_med={int(np.median(full['ntr']))}")
for ci,c in enumerate(COSTS): print(f"PORTFOLIO bin=ALL cost={c:.2%} {cell(full,ci)}")
port={"ALL":full}
candv={t:v for t,v in cands(mask,S,E).items() if np.isfinite(env[t])}
ov=run(candv); port["ALLvalid"]=ov
print(f"PORTFOLIO bin=ALL_envvalid cand_days={len(candv)} cand_total={sum(len(v) for v in candv.values())} ntr_med={int(np.median(ov['ntr']))}")
for ci,c in enumerate(COSTS): print(f"PORTFOLIO bin=ALL_envvalid cost={c:.2%} {cell(ov,ci)}")
for bn,_,_ in BINS:
    cand=cands(mask,S,E,env,bn); o=run(cand); port[bn]=o
    print(f"PORTFOLIO bin={bn} cand_days={len(cand)} cand_total={sum(len(v) for v in cand.values())} ntr_med={int(np.median(o['ntr']))}")
    for ci,c in enumerate(COSTS): print(f"PORTFOLIO bin={bn} cost={c:.2%} {cell(o,ci)}")
for bn,_,_ in BINS:
    o=run(cands(mask,S,E,env_lag,bn))
    print(f"PORTFOLIO_LAG1 bin={bn} cost=0.50% {cell(o,1)} ntr_med={int(np.median(o['ntr']))}")
# segments restricted, 0.5%
for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
    s0=days.index(next(x for x in days if x>=a)); e0=max(i for i,x in enumerate(days) if x<=b)
    o=run(cands(mask,s0,e0),start=s0,end=e0)
    print(f"SEGMENT bin=ALL {seg} cost=0.50% {cell(o,1)} ntr_med={int(np.median(o['ntr']))}")
    for bn,_,_ in BINS:
        o=run(cands(mask,s0,e0,env,bn),start=s0,end=e0)
        print(f"SEGMENT bin={bn} {seg} cost=0.50% {cell(o,1)} ntr_med={int(np.median(o['ntr']))}")
# yearly full 0.5%
dd=np.array(days[S:E+1]); yr={}
for y in range(2021,2027):
    idx=np.where([x[:4]==str(y) for x in dd])[0]
    if len(idx)==0: continue
    i0=max(idx[0]-1,0); cur=full["curves"][:,:,1]
    rr=cur[:,idx[-1]]/cur[:,i0]-1 if y>2021 else cur[:,idx[-1]]-1
    yr[y]=(round(float(np.median(rr)),4),round(float(np.percentile(rr,10)),4))
print(f"YEARLY bin=ALL cost=0.50% med/p10 {yr}")

# weekly: median curve log-ret by ISO week, week bin = mean env that week; vs EQW
def weekly(o,label):
    med=np.median(o["curves"][:,:,1],axis=0)
    lr=np.diff(np.log(np.maximum(med,1e-12))); br=mret[S+1:E+1]
    wk={}
    for i,x in enumerate(days[S+1:E+1]):
        key=dt.date.fromisoformat(x).isocalendar()[:2]
        w=wk.setdefault(key,[0.0,0.0,[]]); w[0]+=lr[i]; w[1]+=br[i]; w[2].append(env[S+1+i])
    rows=[(np.nanmean(v[2]),v[0],v[1]) for v in (wk[k] for k in sorted(wk))]
    for bn,lo,hi in BINS+[("ALL",0,1.0001)]:
        sel=[r for r in rows if lo<=r[0]<hi]
        a=np.array([r[1] for r in sel]); b=np.array([r[2] for r in sel])
        tt,pp=stats.ttest_rel(a,b) if len(a)>2 else (np.nan,np.nan)
        print(f"WEEKLY {label} weekbin={bn} n={len(a)} mean_logret={a.mean():+.4f} eqw_mean={b.mean():+.4f} "
              f"mean_excess={np.mean(a-b):+.4f} t={tt:.2f} p={pp:.4f}")
weekly(full,"bin=ALL")
for bn,_,_ in BINS: weekly(port[bn],f"restricted={bn}")

lv=np.cumprod(1+mret[S+1:E+1]); pk=np.maximum.accumulate(lv)
print(f"\nBENCH main-board EQW fin={lv[-1]:.4f} mdd={(lv/pk-1).min():.4f}")
rand=run(cands(elig,S,E))
print(f"RANDOM cost=0.50% {cell(rand,1)} ntr_med={int(np.median(rand['ntr']))} "
      f"sel_minus_rand_med={np.median(full['fin'][:,1])-np.median(rand['fin'][:,1]):.4f}")
print("TRIALS pre-fixed 3 bins x 3 costs + lag1 sensitivity + segments/weekly/controls; no search, no selection")
