#!/usr/bin/env python3
"""410: realistic-fee recomputation, increment over 388 (flat slip 0/0.1/0.2).
Headline candidates ONLY executable calibres: W4 (396 orig: t-1 limit-up,
t-2 none, rp60<=0.5, open 96-97% prev close buy, en+1 close sell, single
stock sequential, 100-share lot) and cold-62 CLEAN (373/388: signal t-1,
gate above[t-1], entry t close, hold 10d, 8 slots, seeds 0..29).
62 legacy anchor (348 misalignment) NOT recomputed here.
Fees: commission wan2.5/side min 5 yuan/side (variant no-min), stamp
0.05% sell only (task rate; hist variant pre-2023-08-28 0.10%), transfer
0.001%/side assumed. Slippage TIERS (assumptions, not measured):
 flat per side 0 / 0.05 / 0.1 / 0.2 / 0.4% (W4 0.4 ~ delayed-entry stress;
 377 VWAP5 delay slip mean +0.74% buy-side only, 未核实 as per-side equiv)
 participation tier by order_yuan/amt20(signal day): <=0.1% amt ->0.05/side,
 0.1-0.5% ->0.10, 0.5-2% ->0.20, >2% ->0.40. Capital tiers change both
 min-commission bite and participation: cold total 1wan/8wan/80wan
 (slot 1250/1wan/10wan), W4 start 1wan/10wan/100wan.
Accounting as 388: factor=1+r_adj-fee_rt on buy notional,
r_adj=(1+r)(1-slip)/(1+slip)-1, sell fees scaled by sell/buy ratio.
Packaged 0.25/0.5/1% anchors on identical picks. Trials: scenarios are
re-reads of identical picks, no search; rules inherited (~15k prior sets).
PIT isST, incl delisted, T+1 executable. Paper only."""
import os, hashlib, math, time
import numpy as np, pandas as pd
t0=time.time(); W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"):
    print(f"INPUT_SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV"); days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape; bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); o=cs.copy(); o[w:]=cs[w:]-cs[:-w]; return o
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan)
with np.errstate(all="ignore"): hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x,el):
    P_=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(el[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P_[t,idx]=(o+0.5)/len(idx)
    return P_
r20p,amtp,offp=pct(r20,elig),pct(amt20,elig),pct(off60,elig)
mask=elig&(r20p>0.6)&(amtp<=0.2)&(offp<=0.2)
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); above=lvl>pd.Series(lvl).rolling(20).mean().values
S=days.index(next(x for x in days if x>="2021-01-04")); E=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} window {days[S]}..{days[E]}")
# scenarios: (name, kind, slip_flat or 'part', total0, miny, hist)
def scen_cold():
    sc=[("pack0.25","pack",0.0025,80000,5,False),("pack0.5","pack",0.005,80000,5,False),("pack1.0","pack",0.01,80000,5,False)]
    for s in (0,0.0005,0.001,0.002,0.004): sc.append((f"real_slip{s*100:g}","real",s,80000,5,False))
    sc+= [("real_part_cap8wan","real","part",80000,5,False),
          ("real_part_cap1wan","real","part",10000,5,False),
          ("real_part_cap80wan","real","part",800000,5,False),
          ("real_slip0.1_cap1wan","real",0.001,10000,5,False),
          ("real_slip0.1_cap80wan","real",0.001,800000,5,False),
          ("real_slip0.1_nomin","real",0.001,80000,0,False),
          ("real_slip0.1_histstamp","real",0.001,80000,5,True)]
    return sc
def scen_w4():
    sc=[("pack0.25","pack",0.0025,10000,5,False),("pack0.5","pack",0.005,10000,5,False),("pack1.0","pack",0.01,10000,5,False),("pack0.5_compoundlot","pack",0.005,10000,5,False)]
    for s in (0,0.0005,0.001,0.002,0.004): sc.append((f"real_slip{s*100:g}","real",s,10000,5,False))
    sc+= [("real_part_cap1wan","real","part",10000,5,False),
          ("real_part_cap10wan","real","part",100000,5,False),
          ("real_part_cap100wan","real","part",1000000,5,False),
          ("real_slip0.1_cap10wan","real",0.001,100000,5,False),
          ("real_slip0.1_nomin","real",0.001,10000,0,False),
          ("real_slip0.1_histstamp","real",0.001,10000,5,True)]
    return sc
def slip_of(slip_spec, order_yuan, amt):
    if slip_spec!="part": return np.full(np.shape(order_yuan),float(slip_spec)) if np.ndim(order_yuan) else float(slip_spec)
    part=np.asarray(order_yuan,float)/np.maximum(np.asarray(amt,float),1.0)
    return np.select([part<=0.001,part<=0.005,part<=0.02],[0.0005,0.001,0.002],default=0.004)
def factor(sc, r, buy_yuan, amt, sell_day):
    name,kind,slip_spec,total0,miny,hist=sc
    if kind=="pack": return 1.0+r-slip_spec
    slip=slip_of(slip_spec,buy_yuan,amt)
    r_adj=(1+r)*(1-slip)/(1+slip)-1; sr=1+r_adj
    by=np.maximum(np.asarray(buy_yuan,float),1e-9); sy=by*sr
    bc=np.maximum(0.00025*by,miny)/by; scomm=np.maximum(0.00025*sy,miny)/by
    stamp_rate=(0.001 if sell_day<"2023-08-28" else 0.0005) if hist else 0.0005
    fee=bc+scomm+stamp_rate*sr+0.00001*(1+sr)
    return np.maximum(1+r_adj-fee,0.0)
# analytic
for notion in (1250,10000,100000):
    bc=max(0.00025*notion,5)/notion
    print(f"ANALYTIC notional={notion} comm_side%={bc*100:.4f} explicit_RT%={(2*bc+0.0005+0.00002)*100:.4f}")
print("SLIP_TIERS flat_per_side=0/0.05/0.1/0.2/0.4% part: <=0.1%amt20->0.05, 0.1-0.5%->0.10, 0.5-2%->0.20, >2%->0.40 (assumptions,未核实)")
# ---------- cold62 clean ----------
cands=[None]*T
for t in range(S,E):
    if not above[t-1]: continue
    idx=np.where(mask[t-1]&traded[t]&~luS[t])[0]
    if len(idx): cands[t]=idx
print(f"FUNNEL62clean mask_stockdays={int(mask[S-1:E].sum())} gate_days={int(above[S-1:E-1].sum())}/{E-S} cand_days={sum(len(c) for c in cands if c is not None)}")
def run62(sc_list,start="2021-01-04",end="2026-11-30",nsim=30):
    s0=days.index(next(x for x in days if x>=start)); e0=max(i for i,x in enumerate(days) if x<=end)
    nc=len(sc_list); fin=np.zeros((nsim,nc)); mdd=np.zeros((nsim,nc)); ntr=np.zeros(nsim)
    slip_used={sc[0]:[] for sc in sc_list if sc[2]=="part"}
    for k in range(nsim):
        rng=np.random.default_rng(k); cap=np.full((8,nc),1/8); hold=[-1]*8; ent=[0]*8; exd=[0]*8
        buy=np.zeros((8,nc)); amt_e=np.zeros(8); eq=np.zeros((e0-s0+1,nc))
        for t in range(s0,e0+1):
            for j in range(8):
                i=hold[j]
                if i>=0 and t>=exd[j] and (t==e0 or (traded[t,i] and not dnS[t,i])):
                    r=P[t,i]/P[ent[j],i]-1
                    for c,sc in enumerate(sc_list):
                        if buy[j,c]>=300: cap[j,c]*=factor(sc,r,buy[j,c],amt_e[j],days[t])
                    hold[j]=-1; ntr[k]+=1
            if t<e0 and cands[t] is not None and t>=s0:
                free=[j for j in range(8) if hold[j]<0]
                if free:
                    held={h for h in hold if h>=0}; cl=[int(i) for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick):
                        hold[j]=i; ent[j]=t; exd[j]=t+10; amt_e[j]=amt20[t-1,i]
                        for c,sc in enumerate(sc_list):
                            buy[j,c]=cap[j,c]*sc[3]
                            if sc[2]=="part" and k==0: slip_used[sc[0]].append(float(slip_of("part",buy[j,c],amt_e[j])))
            v=cap.copy()
            for j in range(8):
                if hold[j]>=0: v[j]=cap[j]*(P[t,hold[j]]/P[ent[j],hold[j]])
            eq[t-s0]=v.sum(0)
        fin[k]=eq[-1]; mdd[k]=(eq/np.maximum.accumulate(eq,0)-1).min(0)
    return fin,mdd,ntr,slip_used
SC=scen_cold(); fin,mdd,ntr,su=run62(SC)
print(f"COLD62clean ntr_med={np.median(ntr):.0f} seeds=30")
for c,sc in enumerate(SC):
    f=fin[:,c]; print(f"COLD {sc[0]} term_med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} mdd_med={np.median(mdd[:,c]):.4f}")
for nm,v in su.items():
    v=np.array(v); print(f"COLD_SLIPDIST {nm} seed0 n={len(v)} mean_slip%={v.mean()*100:.4f} share_0.05={np.mean(v==0.0005):.3f} 0.1={np.mean(v==0.001):.3f} 0.2={np.mean(v==0.002):.3f} 0.4={np.mean(v==0.004):.3f}")
for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
    f2,m2,n2,_=run62(SC,a,b)
    print(f"COLD_SEG {seg} "+" ".join(f"{sc[0]}={np.median(f2[:,c]):.4f}" for c,sc in enumerate(SC) if sc[0] in ("pack0.5","real_slip0","real_slip0.1","real_slip0.2","real_part_cap8wan","real_part_cap1wan")))
# ---------- W4 ----------
valid=np.isfinite(C)&(np.abs(R)<=0.25); LU=valid&(R>=0.095)
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().to_numpy(); L60=pd.DataFrame(L).rolling(60,min_periods=1).min().to_numpy()
H60[:60]=np.nan; L60[:60]=np.nan
with np.errstate(invalid="ignore",divide="ignore"): rp60=(Cf-L60)/(H60-L60)
sig={}
stages=dict(lu=0,nolu2=0,elig=0,rp=0,band=0)
for t in range(S,E):
    a=LU[t-1]; stages['lu']+=int(a.sum()); a=a&~LU[t-2]; stages['nolu2']+=int(a.sum())
    a=a&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3); stages['elig']+=int(a.sum())
    a=a&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5); stages['rp']+=int(a.sum())
    cand=np.where(a)[0]
    if len(cand):
        op=O[t,cand]/Cf[t-1,cand]; keep=cand[(op>=0.96)&(op<=0.97)]
        stages['band']+=len(keep)
        if len(keep): sig[t]=keep.astype(int)
print(f"FUNNEL_W4 {stages} signal_days={len(sig)}")
# prep exits
prep={}
for en,idx in sig.items():
    x=np.full(len(idx),en+1,dtype=int)
    for _ in range(T):
        xc=np.minimum(x,T-1); badx=(x<T)&(~np.isfinite(C[xc,idx])|(valid[xc,idx]&(R[xc,idx]<=-0.095)))
        if not badx.any(): break
        x=np.where(badx,x+1,x)
    ok=(x<T)&np.isfinite(C[np.minimum(x,T-1),idx])&(x>en); xc=np.minimum(x,T-1)
    prep[en]=(x,np.where(ok,C[xc,idx]/O[en,idx]-1,0.0),O[en,idx],ok,amt20[en-1,idx])
SW=scen_w4(); NS=5000
def run_w4(sc_list,ys=None,ns=NS,seed=377002):
    rng=np.random.default_rng(seed); nc=len(sc_list)
    eq=np.ones((ns,nc)); peak=np.ones((ns,nc)); mdd=np.zeros((ns,nc)); free=np.full(ns,S); ntr=np.zeros(ns)
    slip_used={sc[0]:[] for sc in sc_list if sc[2]=="part"}
    for en in sorted(sig):
        if ys and int(days[en][:4]) not in ys: continue
        idx=sig[en]; x,r,price,ok,amt=prep[en]; j=rng.integers(len(idx),size=ns)
        active=(en>=free)&ok[j]
        if not active.any(): continue
        free=np.where(active,x[j]+1,free); ntr+=active
        for c,sc in enumerate(sc_list):
            capital=eq[:,c]*sc[3]
            # headline exposure = 396/388 fixed 1wan lot fraction f (comparable);
            # buy_yuan for fees/participation = f*capital. Diagnostic compoundlot
            # recomputes lot on compounding capital.
            sh1=np.floor(10000/(price[j]*100))*100; frac=sh1*price[j]/10000; shares=sh1
            buy=frac*capital
            if sc[0]=="pack0.5_compoundlot":
                shares=np.floor(capital/(price[j]*100))*100
                buy=shares*price[j]; frac=np.where(capital>0,buy/np.maximum(capital,1e-9),0)
            fac=np.ones(ns)
            act=active&(shares>0)
            if act.any():
                f=factor(sc,r[j][act],buy[act],amt[j][act],days[int(x[j][act][0])] if False else days[en+1])
                # hist stamp uses approx exit=en+1 (deferrals rare); note in report
                fac[act]=1+frac[act]*(f-1)
                if sc[2]=="part" and c==[i for i,s in enumerate(sc_list) if s[0]==sc[0]][0]:
                    pass
            eq[:,c]*=fac; peak[:,c]=np.maximum(peak[:,c],eq[:,c]); mdd[:,c]=np.minimum(mdd[:,c],eq[:,c]/peak[:,c]-1)
    return eq,mdd,ntr
eq,mddw,ntrw=run_w4(SW)
print(f"W4 draws={NS} ntr_med={np.median(ntrw):.0f}")
for c,sc in enumerate(SW):
    f=eq[:,c]; print(f"W4 {sc[0]} term_med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} mdd_med={np.median(mddw[:,c]):.4f} share_gt1={np.mean(f>1):.3f}")
for seg,ys in (("2021-23",{2021,2022,2023}),("2024-26",{2024,2025,2026})):
    e2,_,n2=run_w4(SW,ys)
    print(f"W4_SEG {seg} ntr_med={np.median(n2):.0f} "+" ".join(f"{sc[0]}={np.median(e2[:,c]):.4f}" for c,sc in enumerate(SW) if sc[0] in ("pack0.5","real_slip0","real_slip0.1","real_slip0.2","real_part_cap1wan","real_part_cap100wan")))
# W4 participation distribution at entry (all signals, order=capital)
allamt=np.concatenate([prep[en][4] for en in sorted(sig)])
for cap0 in (10000,100000,1000000):
    s=slip_of("part",np.full(len(allamt),float(cap0)),allamt)
    print(f"W4_SLIPDIST cap={cap0} signals={len(allamt)} amt20_med={np.median(allamt):.3g} mean_slip%={s.mean()*100:.4f} share_0.05={np.mean(s==0.0005):.3f} 0.1={np.mean(s==0.001):.3f} 0.2={np.mean(s==0.002):.3f} 0.4={np.mean(s==0.004):.3f}")
# bench EW
eligw=np.zeros_like(valid); eligw[1:]=main&valid[:-1]&~ISST[:-1]&(Cf[:-1]>=3)&valid[1:]
cnt=eligw.sum(1); ewr=np.where(cnt>0,np.where(eligw,R,0).sum(1)/np.maximum(cnt,1),0); ewr[0]=0
seg=np.cumprod(1+ewr[S:E+1]); print(f"BENCH_EW term={seg[-1]:.4f} mdd={(seg/np.maximum.accumulate(seg)-1).min():.4f} (no cost)")
print(f"TRIALS cold {len(SC)} scen x30 seeds +2 seg; W4 {len(SW)} scen x{NS} draws +2 seg; identical picks re-read, no search; inherited rules ~15k prior sets")
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE slip tiers are assumptions not measured fills (未核实); W4 auction fill at open price assumed in slip0; hist-stamp exit day approx en+1 for W4; cold no 100-share lot (W4 has); fees deducted on buy notional as 388. Paper only.")
