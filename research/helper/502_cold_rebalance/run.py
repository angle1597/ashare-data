#!/usr/bin/env python3
"""502 cold pool: weekly/biweekly/monthly rebalance (5/10/20d cohort) vs rolling-entry hold10. Clean calibre = 478: signal s=t-1, gate above[s], t close buy, K8 slot equal, seeds0..29. Old 2.535 disabled."""

import os, hashlib, datetime as dt, time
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
ISST=bs["isST"].astype(bool)
print(f"DATA_KEYS cache={list(d.files)} bs={list(bs.files)} no shares_outstanding/mktcap field -> mktcap UNVERIFIED/missing")
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<= -0.095)&(Cf<=Lf*1.001)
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
G=[elig&(pr>0.6),elig&(pa<=0.2),elig&(po<=0.2)]
mask=G[0]&G[1]&G[2]
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
di={x:i for i,x in enumerate(days)}; S,E=di["2021-01-04"],di["2026-11-30"]
print(f"WINDOW {days[S]}..{days[E]} ndays={E-S+1} gate_above_s_days={int(above[S-1:E-1].sum())}")
base=int(elig[S-1:E-1].sum()); print(f"FUNNEL elig_signal_stockdays={base} per_day={base/(E-S-1):.1f}")
for i,nm in enumerate(["G1_r20>0.6","G2_amt20<=0.2","G3_off60<=0.2"]):
    pas=int(G[i][S-1:E-1].sum()); print(f"FUNNEL {nm} pass={pas} share={pas/base:.4f}")
print(f"FUNNEL mask={int(mask[S-1:E-1].sum())} per_day={mask[S-1:E-1].sum()/(E-S-1):.2f} zero_cand_signal_days={int((mask[S-1:E-1].sum(1)==0).sum())}/{E-S-1}")
last_tr=np.where(traded.any(0),T-1-np.argmax(traded[::-1],0),-1); gone=main&(last_tr<E-20)
print(f"DELIST_PROXY main_last_trade_before_{days[E-20]}={int(gone.sum())}/{int(main.sum())} (delisted vs long-suspension not distinguished, unverified)")
cand=[None]*T; gate=np.zeros(T,bool); gate[S:E]=above[S-1:E-1]; skip=0; denom=0
for t in range(S,E):
    if above[t-1]:
        b=mask[t-1]&traded[t]; denom+=int(b.sum())
        idx=np.where(b&~luS[t])[0]; skip+=int(b.sum()-len(idx))
        if len(idx): cand[t]=idx
tot=sum(len(c) for c in cand if c is not None)
print(f"FUNNEL CLEAN cand_total={tot} denom={denom} skip_lu_or_susp={skip} skip_rate={skip/max(denom,1):.4f} cand_from_gone={sum(int(gone[c].sum()) for c in cand if c is not None)} gate_days_in_window={int(gate[S:E].sum())} cand_days={sum(1 for c in cand[S:E] if c is not None)}")

def run_port(seeds,start=S,end=E,K=8,Hd=10,costs=(0.0,0.0025,0.005,0.01),weight="slot_equal",period=None,offset=0):
    # weight: slot_equal=478 original (each free slot own capital, 1/K init)
    #         pooled_equal / pooled_amt20: free capital pooled; invested=F*n_pick/n_free
    #         split among picks equal or prop. to amt20[s] (s=t-1, liquidity proxy, NOT mktcap);
    #         residual cash split equally among unfilled free slots.
    # period: if set, entries only when (t-start-offset)%period==0 and Hd should=period.
    costs=np.array(costs); nc=len(costs)
    fin=np.zeros((len(seeds),nc)); mdd=np.zeros((len(seeds),nc)); ntr=np.zeros(len(seeds))
    costpaid=np.zeros((len(seeds),nc)); turnover=np.zeros((len(seeds),nc))  # one-way entry notional sum / init
    curves=[]; occ=np.zeros((len(seeds),end-start+1)); entry_days=np.zeros(len(seeds))
    for si,seed in enumerate(seeds):
        rng=np.random.default_rng(seed)
        cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K; alloc=[None]*K
        eq=np.zeros((end-start+1,nc)); tl=0
        for t in range(start,end+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    gross=P[t,i]/P[ent[j],i]
                    cap[j]=alloc[j]*(gross-costs); costpaid[si]+=alloc[j]*costs; tl+=1; hold[j]=-1; alloc[j]=None
            can_enter = (t<end and gate[t] and cand[t] is not None and len(cand[t]) and (period is None or (t-start-offset)%period==0))
            if can_enter:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0)
                    cl=[int(i) for i in cand[t] if i not in held]
                    if cl:
                        pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                        entry_days[si]+=1
                        if weight=="slot_equal":
                            for j,i in zip(free,pick):
                                hold[j]=int(i); ent[j]=t; exd[j]=t+Hd; alloc[j]=cap[j].copy(); turnover[si]+=alloc[j]
                        else:
                            F=cap[free].sum(0); inv=F*len(pick)/len(free)
                            if weight=="pooled_amt20":
                                w=np.array([amt20[t-1,i] for i in pick],float); w=w/w.sum()
                            else:
                                w=np.full(len(pick),1.0/len(pick))
                            rest=free[len(pick):]
                            if rest:
                                for j in rest: cap[j]=(F-inv)/len(rest)
                            for jj,(j,i) in enumerate(zip(free,pick)):
                                hold[j]=int(i); ent[j]=t; exd[j]=t+Hd; alloc[j]=inv*w[jj]; turnover[si]+=alloc[j]
            occ[si,t-start]=sum(1 for h in hold if h>=0)
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=alloc[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-start]=v.sum(0)
        fin[si]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[si]=(eq/pk-1).min(0)
        curves.append(eq); ntr[si]=tl
    return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves),occ=occ,costpaid=costpaid,turnover=turnover,entry_days=entry_days)

COSTS=["0%","0.25%","0.5%","1%"]
def summ(o,ci):
    f=o["fin"][:,ci]
    return (f"med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.4f} ntr_med={int(np.median(o['ntr']))}")
# 472 baseline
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
    eq=base_curve(rate); pk=np.maximum.accumulate(eq); s1=eq[di["2023-12-29"]-S]
    print(f"BASE472 cost={lab} term={eq[-1]:.4f} mdd={(eq/pk-1).min():.4f} seg21-23={s1:.4f} seg24-26={eq[-1]/s1:.4f}")
def weekly_vals(dates,lr):
    out={}
    for x,v in zip(dates,lr):
        kk=dt.date.fromisoformat(x).isocalendar()[:2]; out[kk]=out.get(kk,0.0)+v
    return list(out.keys()),np.array(list(out.values()))
dd=days[S+1:E+1]
_,wb_gross=weekly_vals(dd,np.diff(np.log(base_curve(0.0))))
_,wb_cost=weekly_vals(dd,np.diff(np.log(base_curve(0.005))))
def weekly_report(label,o,ref_wk=None,ref_lab=""):
    curves=o["curves"][:,:,2]; lr=np.diff(np.log(np.maximum(curves,1e-12)),axis=1)
    wk=np.array([weekly_vals(dd,lr[i])[1] for i in range(lr.shape[0])]).mean(0)
    for wb,lab in ((wb_gross,"BASE472_gross"),(wb_cost,"BASE472_0.5%")):
        ex=wk-wb; tt,pp=stats.ttest_1samp(ex,0)
        print(f"WEEKLY {label}@0.5% vs {lab}: n={len(wk)} strat={wk.mean()*100:.4f}%/wk base={wb.mean()*100:.4f}%/wk excess={ex.mean()*100:.4f}%/wk t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")
    if ref_wk is not None:
        ex=wk-ref_wk; tt,pp=stats.ttest_1samp(ex,0)
        print(f"WEEKLY {label}@0.5% vs {ref_lab}: n={len(wk)} excess={ex.mean()*100:.4f}%/wk t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")
    return wk
def seg_year(label,**kw):
    for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
        s0=di[next(x for x in days if x>=a)]; e0=max(i for i,x in enumerate(days) if x<=b)
        o=run_port(range(30),start=s0,end=e0,**kw)
        print(f"SEGMENT {seg} {label} standalone: "+" | ".join(f"{c} {summ(o,ci)}" for ci,c in enumerate(COSTS)),flush=True)
    for y in range(2021,2027):
        s0=S if y==2021 else di[next(x for x in days if x>=f"{y}-01-01")]
        e0=E if y==2026 else max(i for i,x in enumerate(days) if x<=f"{y}-12-31")
        o=run_port(range(30),start=s0,end=e0,**kw)
        print(f"YEAR {y} {days[s0]}..{days[e0]} {label}: "+" | ".join(f"{c} {summ(o,ci)}" for ci,c in enumerate(COSTS))+f" occ={o['occ'].mean():.2f}",flush=True)

print("TRIALS 502: rebalance period {5,10,20} anchor0 + rolling-entry hold10 reference =4 cells x3 costs(+gross), plus anchor sensitivity offsets 0..period-1 (seeds0..9, 0.5% only, diagnostic); no search/selection; prior family ~15000 sets")
print("DEF rolling (current): entry any gate day t (signal s=t-1), each pick held 10d, slots refill as they free (staggered cohorts).")
print("DEF rebalance P: entry ONLY t=S+offset+k*P (anchor0 offset=0, S=2021-01-04), hold P trading days to next rebalance close, sell then buy same close; gate closed/no cand on rebalance day => cash until next rebalance; dnS/suspension exit deferral may miss cohort. K=8 slot_equal all cells (478 engine).")
ref=run_port(range(30),K=8,Hd=10,weight="slot_equal")
cells={"ROLLING_hold10":ref}
for ci,c in enumerate(COSTS):
    print(f"FULL ROLLING_hold10 cost={c}: {summ(ref,ci)} occ_mean={ref['occ'].mean():.2f} entry_days_med={np.median(ref['entry_days']):.0f} costpaid_med={np.median(ref['costpaid'][:,ci]):.4f} turnover_oneway_med={np.median(ref['turnover'][:,ci]):.4f} cost_drag_vs_gross_med={np.median(1-ref['fin'][:,ci]/ref['fin'][:,0]):.4f}")
ref_wk=weekly_report("ROLLING_hold10",ref)
for P_ in (5,10,20):
    lab=f"REBAL_{P_}d"; o=run_port(range(30),K=8,Hd=P_,weight="slot_equal",period=P_,offset=0); cells[lab]=o
    for ci,c in enumerate(COSTS):
        print(f"FULL {lab} cost={c}: {summ(o,ci)} occ_mean={o['occ'].mean():.2f} entry_days_med={np.median(o['entry_days']):.0f} costpaid_med={np.median(o['costpaid'][:,ci]):.4f} turnover_oneway_med={np.median(o['turnover'][:,ci]):.4f} cost_drag_vs_gross_med={np.median(1-o['fin'][:,ci]/o['fin'][:,0]):.4f} costpaid_per_year_med={np.median(o['costpaid'][:,ci])/((E-S+1)/252):.4f}",flush=True)
    weekly_report(lab,o,ref_wk,"ROLLING_hold10")
# anchor sensitivity
for P_ in (5,10,20):
    meds=[]
    for off in range(P_):
        o=run_port(range(10),K=8,Hd=P_,weight="slot_equal",period=P_,offset=off,costs=(0.005,))
        meds.append(np.median(o["fin"][:,0]))
    meds=np.array(meds)
    print(f"ANCHOR_SENS REBAL_{P_}d seeds0..9 cost=0.5% offsets={P_} med_of_offset_meds={np.median(meds):.4f} min={meds.min():.4f} max={meds.max():.4f} offset0_med10seeds={meds[0]:.4f} all="+" ".join(f"{x:.4f}" for x in meds),flush=True)
seg_year("ROLLING_hold10",K=8,Hd=10,weight="slot_equal")
for P_ in (5,10,20):
    seg_year(f"REBAL_{P_}d",K=8,Hd=P_,weight="slot_equal",period=P_,offset=0)
print(f"NOTE segment/year standalone resets re-anchor rebalance at segment/year start (offset0 from that start) = pseudo-OOS, anchor differs from full-window. Old 2.535 disabled. Slippage unverified; Cf dividend unverified. Elapsed {time.time()-t0:.0f}s. Paper only.")
print("DONE")
