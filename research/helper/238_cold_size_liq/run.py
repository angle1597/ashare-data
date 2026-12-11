#!/usr/bin/env python3
"""Item 238: cold pool (62 D+gate lag1) stratified by size & liquidity quintiles.
Question: is return concentrated in smallest market-cap / lowest-turnover names (capacity risk)?
Definitions (pre-registered, no search):
 - Cold mask, gate, entry/exit, costs: EXACTLY item 62 (8 slots, hold 10d, T signal,
   T+1 close buy if main-board EQW above 20d MA on entry day, main-board non-ST >=3,
   listed>=120, r20p>0.6 & amtp<=0.2 & offp<=0.2; sell entry+10 close, defer limit-down/suspended).
 - Liquidity: amt20_true = 20d mean of bs amt (yuan) up to signal day.
 - Size: NO market-cap field in cache/bs/meta. Proxy float mcap (labelled approx):
   daily float_mcap ~= amt / (turn/100), turn from turn_aligned_v2.npz (percent;
   median implied float mcap ~56yi, sane). Signal-day size = 20d median of daily proxy.
   This is FLOAT mcap approx, not total mcap; total mcap = 未核实.
 - Quintiles: WITHIN cold candidates on each signal day (rank pct -> Q1 smallest/lowest
   .. Q5 largest/highest). Note cold already requires amtp<=0.2 of eligible, so liquidity
   Q5 here is still low-turnover vs universe.
Two lenses:
 A) Event level: every gate-passing candidate (entry t+1 eligible/traded/not sealed LU),
    gross 10d return P[t+11]/P[t+1]-1 (fixed horizon, no defer; overlapping, t inflated).
 B) Portfolio level: mask restricted to one quintile, same 8-slot engine, 30 seeds.
    Thin quintile pools leave cash in slots -> terminal diluted; compare with A.
Trials: 1 baseline + 5 size + 5 liquidity = 11 configs, quintiles fixed a priori.
"""
import os, datetime as dt, json
import numpy as np, pandas as pd
from scipy import stats
W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O,C,H,L,V = [d[k].astype(float) for k in "OCHLV"]
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); AMT_BS=bs["amt"].astype(float)
tr=np.load(f"{W}/turn_aligned_v2.npz",allow_pickle=True)
assert list(tr["days"])==days and list(tr["syms"])==syms
TURN=tr["turn"].astype(float)
T,N=C.shape; print(f"PANEL T={T} N={N} {days[0]}..{days[-1]}")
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
def pct(x):
    P=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(elig[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P[t,idx]=(o+0.5)/len(idx)
    return P
r20p=pct(r20); amtp=pct(amt20); offp=pct(off60)
mask=elig&(r20p>0.6)&(amtp<=0.2)&(offp<=0.2)
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma

# --- size / liquidity on signal day ---
amt_true=np.where(np.isfinite(AMT_BS),AMT_BS,np.nan)
amt20_true=np.full_like(C,np.nan)
cs=np.nancumsum(np.where(np.isfinite(amt_true),amt_true,0),0)
cnt=np.cumsum(np.isfinite(amt_true),0)
for t in range(T):
    a=cs[t]-(cs[t-20] if t>=20 else 0); c=cnt[t]-(cnt[t-20] if t>=20 else 0)
    amt20_true[t]=np.where(c>0,a/np.maximum(c,1),np.nan)
with np.errstate(divide='ignore',invalid='ignore'):
    fmcap_daily=np.where((TURN>0)&np.isfinite(AMT_BS)&(AMT_BS>0), AMT_BS/(TURN/100.0), np.nan)
# 20d median via sliding window (nanmedian, chunked by time to bound memory)
fmcap20=np.full_like(C,np.nan)
for t in range(19,T):
    fmcap20[t]=np.nanmedian(fmcap_daily[t-19:t+1],axis=0)
print(f"fmcap proxy coverage on mask: {np.isfinite(fmcap20[mask]).mean():.4f} "
      f"median yi={np.nanmedian(fmcap20[mask])/1e8:.1f}; amt20_true median wan={np.nanmedian(amt20_true[mask])/1e4:.0f}")

def quintile_within(x):
    """Q 0..4 within mask candidates each day; -1 if not candidate or x nan."""
    Q=np.full((T,N),-1,dtype=int)
    for t in range(T):
        idx=np.where(mask[t]&np.isfinite(x[t]))[0]
        if len(idx)==0: continue
        o=np.argsort(np.argsort(x[t,idx])); pr=(o+0.5)/len(idx)
        Q[t,idx]=np.minimum((pr*5).astype(int),4)
    return Q
Qsize=quintile_within(fmcap20); Qliq=quintile_within(amt20_true)

# --- slot engine (item 62 verbatim logic) ---
def run(mask_,K=8,Hd=10,lag=1,costs=(0.0025,0.005,0.01),start="2021-01-04",end="2026-11-30",nsim=30,curve=False):
    s=days.index(next(x for x in days if x>=start)); e=max(i for i,x in enumerate(days) if x<=end)
    cands=[None]*T
    for t in range(s,e):
        if not above[t]: continue
        mm=mask_[t-lag]&traded[t]&~luS[t]&elig[t]
        idx=np.where(mm)[0]
        if len(idx): cands[t]=idx
    nc=len(costs); fin=np.zeros((nsim,nc)); mdd=np.zeros((nsim,nc)); ntr=np.zeros(nsim); curves=[]
    for k in range(nsim):
        rng=np.random.default_rng(k)
        cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq=np.zeros((e-s+1,nc)); ntl=0
        for t in range(s,e+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and (traded[t,i] and not dnS[t,i] or t==e):
                    r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-np.array(costs)); hold[j]=-1; ntl+=1
            if t<e and cands[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0)
                    cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            v=cap.copy()
            for j in range(K):
                i=hold[j]
                if i>=0: v[j]=cap[j]*P[t,i]/P[ent[j],i]
            eq[t-s]=v.sum(0)
        fin[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0); ntr[k]=ntl
        if curve: curves.append(eq)
    out=dict(fin=fin,mdd=mdd,ntr=ntr,yrs=(e-s)/243,s=s,e=e)
    if curve: out["curves"]=np.array(curves)
    return out
def summ(o,ci):
    f=o["fin"][:,ci]; md=o["mdd"][:,ci]; med=np.median(f)
    return dict(med=round(float(med),3),p10=round(float(np.percentile(f,10)),3),
        p90=round(float(np.percentile(f,90)),3),cagr=round(float(med**(1/o["yrs"])-1),3),
        mdd_med=round(float(np.median(md)),3),ntr=int(np.median(o["ntr"])))

o=run(mask,curve=True)
BASE={f"cost{c}":summ(o,ci) for ci,c in enumerate((0.0025,0.005,0.01))}
cur=o["curves"][:,:,1]; d=np.array(days[o["s"]:o["e"]+1]); yr={}
for y in range(2021,2027):
    idx=np.where([x[:4]==str(y) for x in d])[0]; i0=max(idx[0]-1,0); i1=idx[-1]
    rr=cur[:,i1]/cur[:,i0]-1 if y>2021 else cur[:,i1]-1
    yr[y]=(round(float(np.median(rr)),3),round(float(np.percentile(rr,10)),3))
BASE["yearly_0.5%"]=yr
for seg,kw in (("2021-23",dict(end="2023-12-29")),("2024-26",dict(start="2024-01-02"))):
    BASE[seg]=summ(run(mask,**kw),1)
lr=np.diff(np.log(np.median(cur,axis=0))); br=mret[o["s"]+1:o["e"]+1]; wk={}
for i,dd in enumerate(d[1:]):
    key=dt.date.fromisoformat(dd).isocalendar()[:2]; wk.setdefault(key,[0.0,0.0])
    wk[key][0]+=lr[i]; wk[key][1]+=br[i]
keys=sorted(wk); a=np.array([wk[k][0] for k in keys]); b=np.array([wk[k][1] for k in keys])
tt,pp=stats.ttest_rel(a,b)
BASE["weekly_ttest_0.5%"]=dict(n_weeks=len(keys),mean_wk_excess=round(float(np.mean(a-b)),4),t=round(float(tt),2),p=round(float(pp),4))
print(f"BASELINE replicate62: {BASE}",flush=True)
o_rc=run(elig); RC={f"cost{c}":summ(o_rc,ci) for ci,c in enumerate((0.0025,0.005,0.01))}
print(f"RANDOM-CONTROL gated: {RC}",flush=True)
print(f"SELECTION-CONTRIBUTION med0.5%: {BASE['cost0.005']['med']-RC['cost0.005']['med']:.3f}",flush=True)
# funnel
s,e=o["s"],o["e"]
print(f"FUNNEL window days={e-s+1} elig/day med={int(np.median(elig[s:e].sum(1)))} "
      f"cand/day med={int(np.median(mask[s:e].sum(1)))} mean={mask[s:e].sum(1).mean():.2f} "
      f"zero-cand days={int((mask[s:e].sum(1)==0).sum())} gate-open days={int(above[s:e].sum())}")

# --- A) event level ---
rows=[]
for t in range(s,e-11):  # signal t, entry t+1, exit t+11 within panel & <=e-ish
    if not above[t+1]: continue
    idx=np.where(mask[t]&traded[t+1]&~luS[t+1]&elig[t+1])[0]
    for i in idx:
        rows.append((t,i,Qsize[t,i],Qliq[t,i],fmcap20[t,i],amt20_true[t,i],P[t+11,i]/P[t+1,i]-1))
ev=pd.DataFrame(rows,columns=["t","i","qsize","qliq","fmcap","amt20","r10"])
ev["date"]=[days[t] for t in ev.t]; ev["yr"]=ev.date.str[:4].astype(int)
print(f"EVENTS gate-passing candidates n={len(ev)} days={ev.t.nunique()}")
def ev_table(col,label,scale,unit):
    print(f"\nEVENT {label} (gross 10d, net= gross-0.5%; share=sum(net_q)/sum(net_all))")
    tot=(ev.r10-0.005).sum()
    for q in range(5):
        g=ev[ev[col]==q]; net=g.r10-0.005
        seg1=g[g.yr<=2023].r10.mean(); seg2=g[g.yr>=2024].r10.mean()
        print(f" Q{q+1}: n={len(g)} med_{unit}={g[scale].median():.4g} mean_gross={g.r10.mean():.4f} "
              f"med_gross={g.r10.median():.4f} win={(g.r10>0).mean():.3f} p10={g.r10.quantile(.1):.4f} p90={g.r10.quantile(.9):.4f} "
              f"share_net={net.sum()/tot:.3f} seg21-23_mean={seg1:.4f} seg24-26_mean={seg2:.4f} "
              f"yr_mean="+" ".join(f"{y}:{(g[g.yr==y].r10.mean() if (g.yr==y).any() else float('nan')):.3f}" for y in range(2021,2027)))
    g=ev; print(f" ALL: n={len(g)} mean_gross={g.r10.mean():.4f} med={g.r10.median():.4f} win={(g.r10>0).mean():.3f}")
    # Q1 vs Q5 diff, naive t (overlapping -> inflated, labelled)
    x=ev[ev[col]==0].r10; y=ev[ev[col]==4].r10
    t_,p_=stats.ttest_ind(x,y,equal_var=False)
    print(f" Q1-Q5 mean diff={x.mean()-y.mean():.4f} Welch t={t_:.2f} p={p_:.4g} (overlapping events, t inflated)")
ev["fmcap_yi"]=ev.fmcap/1e8; ev["amt20_wan"]=ev.amt20/1e4
ev_table("qsize","SIZE float-mcap approx quintile (Q1 smallest)","fmcap_yi","fmcap_yi")
ev_table("qliq","LIQUIDITY amt20 quintile (Q1 lowest)","amt20_wan","amt20_wan")
# cross: smallest AND lowest
for name,sel in [("Q1size&Q1liq",(ev.qsize==0)&(ev.qliq==0)),("notQ1size",ev.qsize>0),
                 ("notQ1liq",ev.qliq>0),("Q4-5size",ev.qsize>=3),("Q4-5liq",ev.qliq>=3)]:
    g=ev[sel]; print(f"CROSS {name}: n={len(g)} ({len(g)/len(ev):.3f}) mean_gross={g.r10.mean():.4f} med={g.r10.median():.4f} share_net={(g.r10-0.005).sum()/(ev.r10-0.005).sum():.3f}")
print(f"CORR log fmcap vs log amt20 (events): {np.corrcoef(np.log(ev.fmcap),np.log(ev.amt20))[0,1]:.3f}")
# capacity: per-slot position vs amt20
for q in range(5):
    g=ev[ev.qliq==q]; med=g.amt20.median()
    print(f"CAPACITY liqQ{q+1}: med amt20={med/1e4:.0f}wan/day; 1slot of 10wan acct=1.25wan={1.25e4/med:.4%} of amt20; "
          f"100wan acct slot12.5wan={12.5e4/med:.2%}; 1000wan acct slot125wan={125e4/med:.2%}")

# --- B) portfolio level per quintile ---
for label,Q in [("SIZE",Qsize),("LIQ",Qliq)]:
    print(f"\nPORTFOLIO {label} quintile-only mask, 8 slots (cash drag if pool thin)")
    for q in range(5):
        mq=mask&(Q==q)
        oo=run(mq)
        print(f" {label}Q{q+1}: cand/day mean={mq[s:e].sum(1).mean():.2f} "
              + " ".join(f"cost{c}={summ(oo,ci)}" for ci,c in enumerate((0.0025,0.005,0.01))),flush=True)
        oo1=run(mq,end="2023-12-29"); oo2=run(mq,start="2024-01-02")
        print(f"   seg21-23 0.5%={summ(oo1,1)} seg24-26 0.5%={summ(oo2,1)}",flush=True)
# exclude-Q1 portfolios (capacity-robust version)
for label,Q in [("SIZE",Qsize),("LIQ",Qliq)]:
    mq=mask&(Q>=1); oo=run(mq)
    print(f"EXCLUDE-Q1 {label}: cand/day mean={mq[s:e].sum(1).mean():.2f} "
          +" ".join(f"cost{c}={summ(oo,ci)}" for ci,c in enumerate((0.0025,0.005,0.01))),flush=True)
ev.to_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)),"events.csv"),index=False)
print("SAVED events.csv; TRIALS=11 configs (1 base+5 size+5 liq) +2 exclude-Q1 diagnostics; no param search")
