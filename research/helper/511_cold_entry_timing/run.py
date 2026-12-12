#!/usr/bin/env python3
"""511 冷门池入场时点 + 一字/封涨停顺延处理.
基线=497/478干净口径(信号s=t-1,门above[s],8槽,持10日收盘卖,跌停/停牌顺延,30种子).
3价(次日开盘OPEN/次日VWAP代理VWAPp=(O+H+L+C)/4/次日收盘CLOSE) x 3顺延(放弃D0/顺延1日D1/顺延2日D2).
不可成交定义: OPEN=停牌或开盘>=前收*1.095(近似一字/开盘涨停); CLOSE/VWAPp=停牌或收盘封涨停luS.
顺延: 不可成交候选保留至t+D, 每日重试同价; 可成交但未被槽位选中即放弃(同新鲜候选);
      顺延日不重查门/elig; 同股多信号去重(保留最早); 持仓中股票不重复买.
VWAP无分钟/成交额数据, VWAPp仅日线代理, 未核实, 不得冒充真VWAP. 成本0.25/0.5/1%往返逐笔. 纸面only."""
import os, hashlib, datetime as dt, time
import numpy as np, pandas as pd
from scipy import stats
t0=time.time(); W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
print("TRIALS prices=3 defer=3 arms=9 costs=3 seeds=30 no_param_search; rule family from full-sample history (~15000 prior trials)")
print("VWAP_NOTE no minute/amount data; VWAPp=(O+H+L+C)/4 proxy ONLY, unverified, NOT true VWAP")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape; bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=False)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
di={x:i for i,x in enumerate(days)}; S,E=di["2021-01-04"],di["2026-11-30"]
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} WINDOW {days[S]}..{days[E]} ndays={E-S+1}")
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
oneword=traded&(R>=0.095)&np.isfinite(O)&(np.abs(O-Cf)<=0.001*Cf)&(Hf-Lf<=0.001*Cf)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan)
with np.errstate(invalid="ignore"): hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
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
mask=elig&(pr>0.6)&(pa<=0.2)&(po<=0.2)
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
VWAPp=(O+H+L+C)/4.0
PRICES={"OPEN":O,"VWAPp":VWAPp,"CLOSE":C}
def fillable(price,t,i):
    if not traded[t,i]: return False
    if price=="OPEN":
        return bool(np.isfinite(O[t,i]) and O[t,i]>0 and O[t,i]<Cf[t-1,i]*1.095)
    return bool(not luS[t,i] and np.isfinite(PRICES[price][t,i]) and PRICES[price][t,i]>0)
# signal candidates by intended entry day t (gate at s=t-1), incl unfillable
sig=[None]*T; cand_rand=[None]*T
for t in range(S,E):
    if above[t-1]:
        idx=np.where(mask[t-1])[0]
        if len(idx): sig[t]=idx
        rb=np.where(elig[t-1]&traded[t]&~luS[t])[0]
        if len(rb): cand_rand[t]=rb
tot_sig=sum(len(c) for c in sig if c is not None)
FRESH={p:([None]*T,[None]*T) for p in PRICES}
for p in PRICES:
    for t in range(S,E):
        if sig[t] is None: continue
        FRESH[p][0][t]=[int(i) for i in sig[t] if fillable(p,t,int(i))]
        FRESH[p][1][t]=[int(i) for i in sig[t] if not fillable(p,t,int(i))]
print(f"FUNNEL gate_days={int(above[S-1:E-1].sum())} signal_candidates={tot_sig} entry_days_with_cand={sum(c is not None for c in sig)}")
for price in PRICES:
    un=sealed=ow=susp=openlu=0
    for t in range(S,E):
        if sig[t] is None: continue
        for i in sig[t]:
            if not fillable(price,t,int(i)):
                un+=1
                if not traded[t,i]: susp+=1
                elif price=="OPEN": openlu+=1
                else: sealed+=1
                if oneword[t,i]: ow+=1
    print(f"FUNNEL {price} unfillable_at_t={un} share={un/tot_sig:.4f} suspended={susp} sealed_close={sealed} open_LU_approx={openlu} of_which_oneword={ow}")
# 472 EW baseline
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
yrs=np.array([int(x[:4]) for x in days])
for rate,lab in ((0.0,"gross"),(0.0025,"0.25%"),(0.005,"0.5%"),(0.01,"1%")):
    eq=base_curve(rate); pk=np.maximum.accumulate(eq); s1=eq[di["2023-12-29"]-S]
    yr=" ".join(f"y{y}={np.prod(1+r_b[(yrs==y)&(np.arange(T)>=S)&(np.arange(T)<=E)]):.4f}" for y in range(2021,2027)) if rate==0 else ""
    print(f"BASE472 cost={lab} term={eq[-1]:.4f} mdd={(eq/pk-1).min():.4f} seg21-23={s1:.4f} seg24-26={eq[-1]/s1:.4f} {yr}")
COSTS=np.array([0.0025,0.005,0.01]); CLAB=["0.25%","0.5%","1%"]
def q3(v): return f"med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f}"
def run_arm(price,defer,start=S,end=E,seeds=range(30),K=8,Hd=10,random_pool=False):
    px=PRICES[price]; seeds=list(seeds)
    fin=np.zeros((len(seeds),3)); mdd=np.zeros_like(fin); ntr=np.zeros(len(seeds))
    ndef=np.zeros(len(seeds)); occ=np.zeros((len(seeds),end-start+1)); curves=[]; entry_days=set()
    for si,seed in enumerate(seeds):
        rng=np.random.default_rng(seed); cap=np.full((K,3),1.0/K)
        hold=[-1]*K; ent=[0]*K; exd=[0]*K; efac=[1.0]*K
        pending=[]  # (sym, deadline, intended_t)
        eq=np.zeros((end-start+1,3)); tl=0; nd=0
        for t in range(start,end+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    cap[j]*=(P[t,i]/P[ent[j],i]*efac[j]-COSTS); tl+=1; hold[j]=-1
            if t<end:
                pool=[]; seen=set(); carry=[]
                for (i,dl,it) in pending:
                    if i in seen: continue
                    seen.add(i)
                    if fillable(price,t,i): pool.append((i,it))
                    elif t<dl: carry.append((i,dl,it))
                if random_pool:
                    src=cand_rand[t]
                    if src is not None:
                        held0=np.array([h for h in hold if h>=0],dtype=int)
                        pool=[(int(i),t) for i in (src[~np.isin(src,held0)] if len(held0) else src)]
                elif above[t-1]:
                    ff,fu=FRESH[price][0][t],FRESH[price][1][t]
                    if ff:
                        for i in ff:
                            if i in seen: continue
                            seen.add(i); pool.append((i,t))
                    if fu and defer>0:
                        for i in fu:
                            if i in seen: continue
                            seen.add(i); carry.append((i,t+defer,t))
                pending=carry
                free=[j for j in range(K) if hold[j]<0]
                if free and pool:
                    held=set(h for h in hold if h>=0)
                    cl=[(i,it) for (i,it) in pool if i not in held]
                    if cl:
                        pick=list(rng.choice(len(cl),len(free),replace=False)) if len(cl)>len(free) else list(range(len(cl)))
                        for j,pi in zip(free,pick):
                            i,it=cl[int(pi)]
                            hold[j]=i; ent[j]=t; exd[j]=t+Hd; efac[j]=Cf[t,i]/px[t,i]
                            entry_days.add(t)
                            if it<t: nd+=1
            occ[si,t-start]=sum(1 for h in hold if h>=0)
            vv=cap.copy()
            for j in range(K):
                if hold[j]>=0: vv[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]*efac[j]
            eq[t-start]=vv.sum(0)
        fin[si]=eq[-1]; mdd[si]=(eq/np.maximum.accumulate(eq,0)-1).min(0)
        curves.append(eq); ntr[si]=tl; ndef[si]=nd
    return dict(fin=fin,mdd=mdd,ntr=ntr,ndef=ndef,curves=np.array(curves),occ=occ,entry_weeks=len(set(dt.date.fromisoformat(days[t]).isocalendar()[:2] for t in entry_days)))
def weekly_log(dates,lr):
    out={}
    for x,vv in zip(dates,lr):
        k=dt.date.fromisoformat(x).isocalendar()[:2]; out[k]=out.get(k,0.0)+vv
    return out
ddates=days[S+1:E+1]
base_wk={lab:np.array(list(weekly_log(ddates,np.diff(np.log(base_curve(r)))).values())) for lab,r in (("gross",0.0),("0.5%",0.005))}
wk_keys=list(weekly_log(ddates,np.diff(np.log(base_curve(0.0)))).keys())
def wk_of(o):
    lr=np.diff(np.log(np.maximum(o["curves"][:,:,1],1e-12)),axis=1)
    return np.array([list(weekly_log(ddates,lr[i]).values()) for i in range(lr.shape[0])]).mean(0)
def tline(label,ex):
    tt,pp=stats.ttest_1samp(ex,0)
    print(f"{label}: n={len(ex)} mean={ex.mean()*100:+.4f}% t={tt:+.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")
arms={}
for price in PRICES:
    for defer in (0,1,2):
        o=run_arm(price,defer); arms[(price,defer)]=o; o["wk"]=wk_of(o)
        print(f"ARM {price} D{defer} ntr_med={np.median(o['ntr']):.0f} deferred_fills_med={np.median(o['ndef']):.0f} occ={o['occ'].mean():.2f} entry_weeks={o['entry_weeks']} "
              +" ".join(f"fin{c} {q3(o['fin'][:,i])}" for i,c in enumerate(CLAB))
              +f" MDDmed "+" ".join(f"{c}={np.median(o['mdd'][:,i]):.4f}" for i,c in enumerate(CLAB)),flush=True)
rand=run_arm("CLOSE",0,seeds=range(1000,1030),random_pool=True); rand["wk"]=wk_of(rand)
print(f"RANDOM CLOSE D0 ntr_med={np.median(rand['ntr']):.0f} occ={rand['occ'].mean():.2f} "+" ".join(f"fin{c} {q3(rand['fin'][:,i])}" for i,c in enumerate(CLAB))+f" MDDmed05={np.median(rand['mdd'][:,1]):.4f}")
for price in PRICES:
    for defer in (0,1,2):
        wk=arms[(price,defer)]["wk"]
        tline(f"WEEKLY {price} D{defer} @0.5% vs BASE_gross",wk-base_wk["gross"])
        tline(f"WEEKLY {price} D{defer} @0.5% vs RANDOM_0.5%",wk-rand["wk"])
for price in PRICES:
    for defer in (1,2):
        a,b=arms[(price,defer)],arms[(price,0)]
        ratio=a["fin"][:,1]/b["fin"][:,1]
        print(f"PAIRED {price} D{defer}_vs_D0 term_ratio05 {q3(ratio)} share_seeds_gt={np.mean(ratio>1):.3f} med_diff={np.median(a['fin'][:,1])-np.median(b['fin'][:,1]):+.4f}")
        tline(f"PAIRED_WEEKLY {price} D{defer}-D0",a["wk"]-b["wk"])
for defer in (0,1,2):
    for price in ("OPEN","VWAPp"):
        a,b=arms[(price,defer)],arms[("CLOSE",defer)]
        ratio=a["fin"][:,1]/b["fin"][:,1]
        print(f"PAIRED D{defer} {price}_vs_CLOSE term_ratio05 {q3(ratio)} share_seeds_gt={np.mean(ratio>1):.3f}")
        tline(f"PAIRED_WEEKLY D{defer} {price}-CLOSE",a["wk"]-b["wk"])
def seg_bounds(a,b):
    return di[next(x for x in days if x>=a)], max(i for i,x in enumerate(days) if x<=b)
for lab,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
    s0,e0=seg_bounds(a,b)
    for price in PRICES:
        for defer in (0,1,2):
            o=run_arm(price,defer,start=s0,end=e0)
            print(f"SEG {lab} {price} D{defer} fin05 {q3(o['fin'][:,1])} ntr_med={np.median(o['ntr']):.0f} deferred_med={np.median(o['ndef']):.0f} MDDmed05={np.median(o['mdd'][:,1]):.4f}")
    o=run_arm("CLOSE",0,start=s0,end=e0,seeds=range(1000,1030),random_pool=True)
    print(f"SEG {lab} RANDOM fin05 {q3(o['fin'][:,1])} ntr_med={np.median(o['ntr']):.0f}")
for y in range(2021,2027):
    s0,e0=seg_bounds(f"{y}-01-01",f"{y}-12-31"); s0=max(s0,S); e0=min(e0,E)
    parts=[]
    for price in PRICES:
        for defer in (0,1,2):
            o=run_arm(price,defer,start=s0,end=e0)
            parts.append(f"{price}D{defer}={np.median(o['fin'][:,1]):.4f}")
    print(f"YEAR {y} fin05med "+" ".join(parts),flush=True)
# event layer: unfillable-at-t cohort, deferred entry returns (hold10 close, exit approx t_entry+10 no dn defer)
for price in PRICES:
    px=PRICES[price]
    for defer in (1,2):
        rets=[]; filled=0; cohort=0; by_seg={0:[],1:[]}
        for t in range(S,E-12):
            if sig[t] is None: continue
            for i in sig[t]:
                i=int(i)
                if fillable(price,t,i): continue
                cohort+=1; en=None
                for tt in range(t+1,t+defer+1):
                    if fillable(price,tt,i): en=tt; break
                if en is None or en+10>=T: continue
                filled+=1
                gross=(P[en+10,i]/P[en,i])*(Cf[en,i]/px[en,i])
                rets.append(gross-1); by_seg[0 if yrs[t]<=2023 else 1].append(gross-1)
        r=np.array(rets)
        if len(r):
            tt,pp=stats.ttest_1samp(r-0.005,0)
            print(f"EVENT_UNFILLABLE {price} D{defer} cohort={cohort} filled={filled} fill_rate={filled/max(cohort,1):.4f} gross_mean={r.mean():+.4f} gross_med={np.median(r):+.4f} win={np.mean(r>0):.3f} net05_mean={r.mean()-0.005:+.4f} t_net05={tt:+.2f} p={pp:.4f} seg21-23_mean={np.mean(by_seg[0]) if by_seg[0] else float('nan'):+.4f}(n={len(by_seg[0])}) seg24-26_mean={np.mean(by_seg[1]) if by_seg[1] else float('nan'):+.4f}(n={len(by_seg[1])})")
# one-word subset detail (CLOSE cohort)
ow=[(t,int(i)) for t in range(S,E) if sig[t] is not None for i in sig[t] if oneword[t,int(i)]]
print(f"ONEWORD cohort={len(ow)} by_year={ {y:sum(1 for t,i in ow if yrs[t]==y) for y in range(2021,2027)} }")
for defer in (1,2):
    rets=[]; filled=0
    for t,i in ow:
        en=None
        for tt in range(t+1,min(t+defer+1,T-11)):
            if fillable("CLOSE",tt,i): en=tt; break
        if en is None: continue
        filled+=1; rets.append(P[en+10,i]/P[en,i]-1)
    r=np.array(rets)
    if len(r): print(f"EVENT_ONEWORD CLOSE D{defer} filled={filled}/{len(ow)} gross_mean={r.mean():+.4f} gross_med={np.median(r):+.4f} win={np.mean(r>0):.3f}")
print("NOTE standalone seg/year=pseudo-OOS (params full-sample, no rolling OOS); VWAPp proxy unverified; open-LU 1.095 approx (ST/new-stock limits not per-stock verified); sealed-close but intraday-opened names are fillable for OPEN arm and unfillable for CLOSE/VWAPp arms by construction (true intraday fill unverified); event exit approx no limit-down defer; slippage beyond cost unverified; Cf split-adjusted only, dividend unverified. Paper only, no orders.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
