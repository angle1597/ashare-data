#!/usr/bin/env python3
"""5197 62池分年逐年表2016-2026: 冻结3071/5017爆发日版(T+1收盘买/8槽/持10日/候选>20不进槽),
扣0.5%主列(+0/0.25/1%对照),连续NAV逐年切分+逐年重启对账5194,主板等权/elig等权对照,亏损年归因.
本地面板2020-09-28起,2016-2020无数据写未核实不编.原2.535作废不用.
依赖 ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz"""
import os, datetime as dt
import numpy as np
W=os.path.expanduser("~/workspace/18w-work")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); T,N=C.shape
print(f"panel T={T} N={N} {days[0]}..{days[-1]} backtest 2021-01-04..2026-11-30")
print("2016-2020: panel starts 2020-09-28 (warmup only, no 120d history) -> unverified, not fabricated")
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
eret=np.array([Rc[t,elig[t]].mean() if elig[t].any() else 0 for t in range(T)])
COSTS=[0.0,0.0025,0.005,0.01]; CI=2  # main 0.5%
def run(start="2021-01-04",end="2026-11-30",nsim=30):
    s=days.index(next(x for x in days if x>=start)); e=max(i for i,x in enumerate(days) if x<=end)
    cands=[None]*T; burst_by_year={}; candcnt={}
    for t in range(s,e):
        y=int(days[t-1][:4]); candcnt.setdefault(y,[]).append(int(mask[t-1].sum()))
        if int(mask[t-1].sum())>20:
            burst_by_year[y]=burst_by_year.get(y,0)+1; continue
        idx=np.where(mask[t-1]&traded[t]&~luS[t]&elig[t])[0]
        if len(idx): cands[t]=idx
    nc=len(COSTS); fin=np.zeros((nsim,nc)); mdd=np.zeros((nsim,nc)); ntr=np.zeros(nsim)
    curves=[]; trades=[]  # (seed, exit_day_idx, gross_r, hold_days)
    occ=np.zeros(e-s+1)
    for k in range(nsim):
        rng=np.random.default_rng(k); cap=np.full((8,nc),1/8); hold=[-1]*8; ent=[0]*8; exd=[0]*8
        eq=np.zeros((e-s+1,nc)); ntl=0
        for t in range(s,e+1):
            for j in range(8):
                i=hold[j]
                if i>=0 and t>=exd[j] and (traded[t,i] and not dnS[t,i] or t==e):
                    r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-np.array(COSTS)); hold[j]=-1; ntl+=1
                    trades.append((k,t,float(r),t-ent[j]))
            if t<e and cands[t] is not None:
                free=[j for j in range(8) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0); cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+10
            if k==0: occ[t-s]=sum(1 for h in hold if h>=0)/8
            v=cap.copy()
            for j in range(8):
                i=hold[j]
                if i>=0: v[j]=cap[j]*P[t,i]/P[ent[j],i]
            eq[t-s]=v.sum(0)
        fin[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0); ntr[k]=ntl
        curves.append(eq)
    return dict(fin=fin,mdd=mdd,ntr=ntr,s=s,e=e,curves=np.array(curves),trades=trades,
                burst=burst_by_year,candcnt=candcnt,occ=occ)
o=run(); s,e=o['s'],o['e']; dd=days[s:e+1]
med=float(np.median(o['fin'][:,CI]))
print(f"REPLICA 0.5% terminal med={med:.4f} target3071/5017=2.7307 diff={med-2.7307:+.6f} trades_med={np.median(o['ntr']):.0f}")
assert abs(med-2.7307)<5e-4
for ci,c in enumerate(COSTS):
    f=o['fin'][:,ci]; print(f"COST {c*100:.2f}% med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} mdd_med={np.median(o['mdd'][:,ci]):.4f}")
# funnel
for y in range(2016,2027):
    if y<2021: print(f"YEAR {y} unverified (no local panel)"); continue
    cc=o['candcnt'].get(y,[])
    print(f"FUNNEL {y} sigdays={len(cc)} cand_med={np.median(cc):.1f} cand_mean={np.mean(cc):.2f} zero_days={sum(1 for x in cc if x==0)} burst_days={o['burst'].get(y,0)}")
# continuous yearly slicing per seed + controls + trade stats
print("YEARLY continuous NAV slice (per-seed year ratio, median across 30 seeds) vs controls")
prev_idx=None
for y in range(2021,2027):
    idx=[i for i,x in enumerate(dd) if int(x[:4])==y]
    last=idx[-1]
    ratios={}
    for ci,c in enumerate(COSTS):
        base=np.ones(30) if prev_idx is None else o['curves'][:,prev_idx,ci]
        ratios[c]=o['curves'][:,last,ci]/base
    # controls over same calendar span: daily rets for days in year (first day ret included vs prev close)
    gi=[s+i for i in idx]
    main_eqw=float(np.prod(1+mret[gi])); elig_eqw=float(np.prod(1+eret[gi]))
    # within-year max DD of median curve @0.5%
    cur=np.median(o['curves'][:,idx,CI],axis=0)
    base_med=1.0 if prev_idx is None else float(np.median(o['curves'][:,prev_idx,CI]))
    cur_n=np.concatenate([[1.0],cur/base_med]); pk=np.maximum.accumulate(cur_n); ydd=float((cur_n/pk-1).min())
    # monthly median-curve returns
    months={}
    for i in idx: months.setdefault(dd[i][:7],[]).append(i)
    mrets=[]; prev_m=base_med
    for mk in sorted(months):
        v=float(np.median(o['curves'][:,months[mk][-1],CI])); mrets.append((mk,v/prev_m-1)); prev_m=v
    neg=[f"{mk}:{r*100:+.2f}%" for mk,r in mrets if r<0]
    # trades exiting in year (all seeds pooled)
    tr=[r for (k,t,r,h) in o['trades'] if int(days[t][:4])==y]
    tr=np.array(tr); win=float((tr>0.005).mean()); 
    occ_y=float(np.mean(o['occ'][idx]))
    r05=ratios[0.005]
    print(f"YEAR {y} strat0.5% med={np.median(r05):.4f} p10={np.percentile(r05,10):.4f} p90={np.percentile(r05,90):.4f} "
          f"gross0%={np.median(ratios[0.0]):.4f} c0.25%={np.median(ratios[0.0025]):.4f} c1%={np.median(ratios[0.01]):.4f} "
          f"mainEQW={main_eqw:.4f} eligEQW={elig_eqw:.4f} excess_vs_main={np.median(r05)-main_eqw:+.4f} excess_vs_elig={np.median(r05)-elig_eqw:+.4f} "
          f"yearDD_medcurve={ydd:.4f} neg_months={len(neg)}/{len(mrets)} [{','.join(neg)}] "
          f"trades_pooled={len(tr)} per_seed={len(tr)/30:.1f} trade_gross_mean={tr.mean():+.4f} med={np.median(tr):+.4f} win_net0.5%={win:.3f} "
          f"trade_p10={np.percentile(tr,10):+.4f} p90={np.percentile(tr,90):+.4f} occ_seed0={occ_y:.3f}")
    prev_idx=last
# standalone yearly restart (5194 reconciliation)
for y in range(2021,2027):
    oo=run(start=f"{y}-01-01",end=min(f"{y}-12-31","2026-11-30"))
    print(f"YEAR_RESTART {y} 0.5% med={np.median(oo['fin'][:,CI]):.4f} trades_med={np.median(oo['ntr']):.0f}")
# segments continuous
for tag,y0,y1 in [("SEG 2021-23",2021,2023),("SEG 2024-26",2024,2026)]:
    idx=[i for i,x in enumerate(dd) if y0<=int(x[:4])<=y1]
    base=np.ones(30) if y0==2021 else o['curves'][:,idx[0]-1,CI]
    rr=o['curves'][:,idx[-1],CI]/base
    gi=[s+i for i in idx]
    print(f"{tag} strat0.5% med={np.median(rr):.4f} mainEQW={np.prod(1+mret[gi]):.4f} eligEQW={np.prod(1+eret[gi]):.4f}")
# weekly t vs main EQW, median curve
cur=np.median(o['curves'][:,:,CI],axis=0); lr=np.diff(np.log(cur)); br=mret[s+1:e+1]; wk={}
for i,x in enumerate(dd[1:]):
    key=dt.date.fromisoformat(x).isocalendar()[:2]; wk.setdefault(key,[0.0,0.0]); wk[key][0]+=lr[i]; wk[key][1]+=br[i]
a=np.array([wk[k][0] for k in sorted(wk)]); b=np.array([wk[k][1] for k in sorted(wk)]); ex=a-b
print(f"WEEKLY n={len(ex)} excess_mean={ex.mean():.6f} t={ex.mean()/(ex.std(ddof=1)/np.sqrt(len(ex))):.4f} mainEQW_term={np.prod(1+mret[s:e+1]):.4f} eligEQW_term={np.prod(1+eret[s:e+1]):.4f}")
print("formal_pass=0 (分年审计,无新候选;2016-2020未核实;62纸面HOLD 0/30不变)")
