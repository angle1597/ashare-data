#!/usr/bin/env python3
"""504 冷门池滑点压力: 买入滑点0.3/0.5/1%叠加0.5%往返成本终值.
基准=478干净口径 (信号s=t-1 elig[s] r20>0.6/amt20<=0.2/off60<=0.2, 门above[s],
t收盘买, 持10日, 8槽, 种子0..29, 0.5%终值1.9264; 旧锚禁用).
滑点模型: 实际买入价=t收盘价x(1+slip), slip=0/0.3/0.5/1%只加买入侧;
0.5%往返成本按478口径在离场时从毛比值扣 (cap x (Pex/(Pent(1+slip)) - 0.005)).
另报等价总扣减近似与478三档成本对照. 卖出滑点未加(未核实), 滑点本身为压力假设未核实.
选股与478逐字同引擎, 滑点不改变选股. 纸面研究, 不下单."""

import os, hashlib, datetime as dt, time, math
import numpy as np, pandas as pd
from scipy import stats
t0=time.time()
W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]; T,N=C.shape
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=False)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); AMT_BS=bs["amt"].astype(float); CLOSE_BS=bs["close_bs"].astype(float)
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
    P_=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(el[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P_[t,idx]=(o+0.5)/len(idx)
    return P_
pr,pa,po=pct(r20,elig),pct(amt20,elig),pct(off60,elig)
mask=(elig&(pr>0.6))&(elig&(pa<=0.2))&(elig&(po<=0.2))
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
di={x:i for i,x in enumerate(days)}; S,E=di["2021-01-04"],di["2026-11-30"]
# yuan amount: bs amt primary, fallback Cf*V*100 (V in hands/lots of 100 shares)
AMTY=np.where(np.isfinite(AMT_BS)&(AMT_BS>0),AMT_BS,np.where(traded,Cf*np.nan_to_num(V)*100,0.0))
amt20y=rsum(AMTY,20)/20
# sigma20 ending at t (20 obs Rc[t-19..t])
mu20=rsum(Rc,20)/20; var20=np.maximum(rsum(Rc*Rc,20)/20-mu20**2,0); sig20=np.sqrt(var20*20/19)
cand=[None]*T; gate=np.zeros(T,bool); gate[S:E]=above[S-1:E-1]
denom=skip=0
for t in range(S,E):
    if above[t-1]:
        b=mask[t-1]&traded[t]; denom+=int(b.sum())
        idx=np.where(b&~luS[t])[0]; skip+=int(b.sum()-len(idx))
        if len(idx): cand[t]=idx
last_tr=np.where(traded.any(0),T-1-np.argmax(traded[::-1],0),-1); gone=main&(last_tr<E-20)
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} WINDOW {days[S]}..{days[E]} ndays={E-S+1}")
base=int(elig[S-1:E-1].sum())
print(f"FUNNEL elig_signal_stockdays={base} per_day={base/(E-S-1):.1f}")
for nm,g in [("G1_r20>0.6",elig&(pr>0.6)),("G2_amt20<=0.2",elig&(pa<=0.2)),("G3_off60<=0.2",elig&(po<=0.2))]:
    pas=int(g[S-1:E-1].sum()); print(f"FUNNEL {nm} pass={pas} share={pas/base:.4f}")
print(f"FUNNEL mask={int(mask[S-1:E-1].sum())} per_day={mask[S-1:E-1].sum()/(E-S-1):.2f} zero_cand_signal_days={int((mask[S-1:E-1].sum(1)==0).sum())}/{E-S-1} gate_open_entry_days={int(gate[S:E].sum())}")
tot=sum(len(c) for c in cand if c is not None)
print(f"FUNNEL CLEAN cand_total={tot} denom={denom} skip={skip} skip_rate={skip/max(denom,1):.4f} cand_from_gone_syms={sum(int(gone[c].sum()) for c in cand if c is not None)} gone_proxy_syms={int(gone.sum())}")

def select_trades(start,end,seed,K=8,Hd=10):
    rng=np.random.default_rng(seed); hold=[-1]*K; ent=[0]*K; exd=[0]*K
    trades=[[] for _ in range(K)]; occ=0
    for t in range(start,end+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                trades[j].append((ent[j],t,i,True)); hold[j]=-1
        if t<end and gate[t] and cand[t] is not None and len(cand[t]):
            free=[j for j in range(K) if hold[j]<0]
            if free:
                held=set(h for h in hold if h>=0)
                cl=[int(i) for i in cand[t] if i not in held]
                if cl:
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
        occ+=sum(1 for h in hold if h>=0)
    for j in range(K):
        if hold[j]>=0: trades[j].append((ent[j],end,hold[j],False))  # open at window end: MTM, no exit deduction (478 eq[-1] calibre)
    return trades,occ/(end-start+1)

WINDOWS=[("FULL",S,E),("SEG2021-23",di[next(x for x in days if x>="2021-01-04")],max(i for i,x in enumerate(days) if x<="2023-12-29")),
         ("SEG2024-26",di[next(x for x in days if x>="2024-01-02")],E)]
for y in range(2021,2027):
    WINDOWS.append((f"YEAR{y}",S if y==2021 else di[next(x for x in days if x>=f"{y}-01-01")],
                    E if y==2026 else max(i for i,x in enumerate(days) if x<=f"{y}-12-31")))
SEL={}
for nm,a,b in WINDOWS:
    SEL[nm]=[select_trades(a,b,seed) for seed in range(30)]
    ntr=[sum(1 for x in tr for trd in x if trd[3]) for tr,_ in SEL[nm]]
    print(f"SELECT {nm} {days[a]}..{days[b]} ntr_med={int(np.median(ntr))} occ_mean={np.mean([o for _,o in SEL[nm]]):.2f}")

def evaluate(win,scenario,collect=None):
    """scenario(ent,ex,i,cap_before)->(fill_frac,slip,deduction). Returns fin,mdd,curves."""
    a=dict((nm,(x,y)) for nm,x,y in WINDOWS)[win]; start,end=a
    fin=np.zeros(30); mdd=np.zeros(30); curves=np.zeros((30,end-start+1))
    for si,(trades,_) in enumerate(SEL[win]):
        eq=np.zeros(end-start+1)
        for slot in trades:
            cur=1.0/8; prev=start
            for ent,ex,i,closed in slot:
                f,slip,ded=scenario(ent,ex,i,cur,collect)
                gross=P[ex,i]/P[ent,i]/(1+slip)
                after=cur*((1-f)+f*(gross-ded)) if closed else cur*((1-f)+f*gross)
                if ent>prev: eq[prev-start:ent-start]+=cur
                if ex>ent: eq[ent-start:ex-start]+=cur*((1-f)+f*P[ent:ex,i]/P[ent,i]/(1+slip))
                cur=after; prev=ex
            eq[prev-start:]+=cur
        curves[si]=eq; fin[si]=eq[-1]
        mdd[si]=(eq/np.maximum.accumulate(eq)-1).min()
    return fin,mdd,curves

def fmt(fin,mdd):
    return (f"med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} "
            f"mdd_med={np.median(mdd):.4f} mdd_p10={np.percentile(mdd,10):.4f}")

# 472 canonical baseline, same data (478 in-script replica)
valid=np.isfinite(C)&(np.abs(R)<=0.25)
elig_b=np.zeros_like(valid); elig_b[1:]=main&valid[:-1]&~ISST[:-1]&(Cf[:-1]>=3)&valid[1:]
cnt=elig_b.sum(1); r_b=np.where(cnt>0,np.where(elig_b,R,0).sum(1)/np.maximum(cnt,1),0.0)
months={}
for t in range(S,E):
    idx=np.where(elig_b[t])[0]; nxt=np.where(elig_b[t+1])[0]
    w=np.zeros(N); w[idx]=(1.0/len(idx))*(1+R[t,idx])/(1+r_b[t])
    tgt=np.zeros(N); tgt[nxt]=1.0/len(nxt)
    months[days[t][:7]]=months.get(days[t][:7],0.0)+0.5*np.abs(w-tgt).sum()
def base_curve(rate):
    eq=np.ones(E-S+1); v=1.0
    for i,t in enumerate(range(S,E+1)):
        v*=(1+r_b[t])
        if t==E or days[t+1][:7]!=days[t][:7]: v*=(1-rate*months.get(days[t][:7],0.0))
        eq[i]=v
    return eq
for rate,lab in ((0.0,"gross"),(0.0025,"0.25%"),(0.005,"0.5%"),(0.01,"1%")):
    eq=base_curve(rate); s1=eq[di["2023-12-29"]-S]
    print(f"BASE472 cost={lab} term={eq[-1]:.4f} mdd={(eq/np.maximum.accumulate(eq)-1).min():.4f} seg21-23={s1:.4f} seg24-26={eq[-1]/s1:.4f}")
def weekly(curves):
    dd=days[S+1:E+1]
    lr=np.diff(np.log(np.maximum(curves,1e-12)),axis=1)
    keys=[dt.date.fromisoformat(x).isocalendar()[:2] for x in dd]
    uk=sorted(set(keys)); pos={k:j for j,k in enumerate(uk)}
    wk=np.zeros((curves.shape[0],len(uk)))
    for j,k in enumerate(keys): wk[:,pos[k]]+=lr[:,j]
    return uk,wk.mean(0)
def weekly_vs_base(label,curves):
    uk,wk=weekly(curves)
    for rate,lab in ((0.0,"BASE_gross"),(0.005,"BASE_0.5%")):
        _,wb=weekly(base_curve(rate)[None,:]); ex=wk-wb
        tt,pp=stats.ttest_1samp(ex,0)
        print(f"WEEKLY {label} vs {lab}: n_weeks={len(wk)} excess_mean={ex.mean()*100:.4f}% excess_std={ex.std(ddof=1)*100:.4f}% t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")
        for seg,yrs_ in (("2021-23",(2021,2022,2023)),("2024-26",(2024,2025,2026))):
            sel=np.array([k[0] in yrs_ for k in uk]); tt2,pp2=stats.ttest_1samp(ex[sel],0)
            print(f"WEEKLY_SEG {label} vs {lab} {seg}: n={int(sel.sum())} excess_mean={ex[sel].mean()*100:.4f}% t={tt2:.2f} p={pp2:.4f} win={int((ex[sel]>0).sum())}/{int(sel.sum())}")

print("TRIALS 4 buy-slippage levels (0/0.3/0.5/1.0%, stress assumptions unverified) on 0.5% cost + 478 cost refs; no search/selection")
def make_scenario(slip,cost=0.005):
    return lambda ent,ex,i,cur,coll=None:(1.0,slip,cost)
for c in (0.0,0.0025,0.005,0.01):
    fin,mdd,_=evaluate("FULL",make_scenario(0.0,c))
    print(f"FULL REF478 cost={c*100:.2f}% slip=0: {fmt(fin,mdd)}")
RESULTS={}
for slip in (0.0,0.003,0.005,0.01):
    lab=f"slip{slip*100:.1f}pct_plus_cost0.5pct"
    fin,mdd,curves=evaluate("FULL",make_scenario(slip)); RESULTS[lab]=curves
    print(f"FULL {lab}: {fmt(fin,mdd)} approx_total_deduction_pct={(0.005+slip)*100:.2f}",flush=True)
    for win in ("SEG2021-23","SEG2024-26"):
        fin,mdd,_=evaluate(win,make_scenario(slip)); print(f"{win} {lab}: {fmt(fin,mdd)}")
    for y in range(2021,2027):
        fin,mdd,_=evaluate(f"YEAR{y}",make_scenario(slip)); print(f"YEAR{y} {lab}: {fmt(fin,mdd)}")
    weekly_vs_base(lab,curves)
# breakeven slippage scan (diagnostic, fixed grid, median terminal =1 and =base472 0.5% term)
for slip in (0.015,0.02,0.025,0.03):
    fin,mdd,_=evaluate("FULL",make_scenario(slip))
    print(f"FULL BREAKEVEN_SCAN slip{slip*100:.1f}pct_plus_cost0.5pct: {fmt(fin,mdd)}")
print(f"NOTE buy-side slippage only, levels are stress assumptions unverified (no fill data); sell-side slippage not added; "
      f"entry at t close with markup, limit-up/suspension skip as 478. Segment/year standalone=pseudo-OOS. "
      f"Cf split-adjusted only, dividend unverified. Elapsed {time.time()-t0:.0f}s. Paper only, no orders.")
print("DONE")
