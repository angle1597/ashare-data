"""575 冷门池入场时点对照（引擎复用567/558）
原567说明：单票成本交叉点敏感: 563的0.61%交叉点在种子数/成本口径(单边vs往返)下稳健性, 只描述.
口径完全复用563/558: BASE冷门候选, 门above, s=t-1信号t收盘买(跳封涨停/停牌), 持10交易日收盘卖
(封跌停/停牌顺延,窗末强制); 单票K=1全仓一槽. 引擎成本: 每笔往返 net=gross-C (C一次扣除, 加性往返).
本项: 嵌套种子数50/100/200/400 + 独立种子块 + 种子bootstrap的交叉点(中位=2/P(>=2)=0.5)分散;
成本口径换算: 加性往返/乘性往返/单边乘性双边/单边加性四定义下交叉点与等价换算. 不扫参数/不选最优/不推荐.
纸面研究, 不下单."""
import os, hashlib, datetime as dt, time
import numpy as np, pandas as pd
from scipy import stats
t0=time.time()
W=os.path.expanduser("~/workspace/18w-work")
def manifest(f):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
panel_f,bs_f=f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"
for f in (panel_f,bs_f): manifest(f)
d=np.load(panel_f,allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape
bs=np.load(bs_f,allow_pickle=False)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999)
dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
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
BASE=elig&(pr>0.6)&(po<=0.2)&(pa<=0.2)
P=np.cumprod(1+Rc,axis=0)
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
di={x:i for i,x in enumerate(days)}
S=di["2021-01-04"]; E=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ndays={E-S+1} gate_above_signal_days={int(above[S-1:E-1].sum())}")
sig=slice(S-1,E-1)
print(f"FUNNEL elig_signal_stockdays={int(elig[sig].sum())} BASE_mask={int(BASE[sig].sum())} per_day={BASE[sig].sum()/(E-S-1):.3f} zero_days={int((BASE[sig].sum(1)==0).sum())}/{E-S-1}")
last_tr=np.where(traded.any(0),T-1-np.argmax(traded[::-1],0),-1)
gone=main&(last_tr<E-20)
print(f"DELIST_PROXY main_last_trade_before_{days[E-20]}={int(gone.sum())} of {int(main.sum())} (unverified)")

def make_cand(mask):
    cand=[None]*T; skip=0; denom=0
    for t in range(max(S,1),E):
        if above[t-1]:
            bb=mask[t-1]&traded[t]; denom+=int(bb.sum())
            idx=np.where(bb&~luS[t])[0]; skip+=int(bb.sum()-len(idx))
            if len(idx): cand[t]=idx
    return cand,denom,skip
cand,denom,skip=make_cand(BASE)
tot=sum(len(c) for c in cand if c is not None)
cand_days=sum(1 for c in cand[S:E] if c is not None)
print(f"CELL BASE clean_cand={tot} denom={denom} skip={skip} skip_rate={skip/denom:.4f} cand_days={cand_days} cand_per_candday={tot/cand_days:.3f} cand_from_gone={sum(int(gone[c].sum()) for c in cand if c is not None)}",flush=True)


COSTS=[0.0,0.0025,0.005,0.0075,0.01,0.015,0.02]
CLAB=["0%","0.25%","0.5%","0.75%","1%","1.5%","2%"]
def run_port(cand_,seeds,start=S,end=E,K=8,Hd=10,costs=COSTS):
    costs=np.array(costs); nc=len(costs); seeds=list(seeds)
    fin=np.zeros((len(seeds),nc)); mdd=np.zeros((len(seeds),nc)); ntr=np.zeros(len(seeds))
    occ=np.zeros((len(seeds),end-start+1)); alltrades=[]
    for si,seed in enumerate(seeds):
        rng=np.random.default_rng(seed)
        cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq=np.zeros((end-start+1,nc)); tl=0; trades=[]
        for t in range(start,end+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    gross=P[t,i]/P[ent[j],i]
                    trades.append((j,ent[j],t,int(i),float(gross)))
                    cap[j]*=(gross-costs); tl+=1; hold[j]=-1
            if t<end and t>=1 and above[t-1] and cand_[t] is not None and len(cand_[t]):
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0)
                    cl=[int(i) for i in cand_[t] if i not in held]
                    if cl:
                        pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                        for j,i in zip(free,pick):
                            hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            occ[si,t-start]=sum(1 for h in hold if h>=0)
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-start]=v.sum(0)
        fin[si]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[si]=(eq/pk-1).min(0)
        ntr[si]=tl; alltrades.append(trades)
    return dict(fin=fin,mdd=mdd,ntr=ntr,occ=occ,trades=alltrades,K=K)


# ===== 575: entry timing next-open vs next-close (descriptive, no selection) =====
# Signal s=t-1 (BASE+gate). CLOSE: buy C[t] (558/567 baseline). OPEN: buy O[t] same day,
# skip if open sealed near limit-up (O/Cf[t-1]>=1.095 approx, exact limit unverified) or O invalid.
# Same exit: close at t+10 (dnS/suspension defer, window-end force). K=8, seeds 0..199, costs additive roundtrip.
def make_cand_open(mask):
    cand=[None]*T; skip=0; denom=0
    for t in range(max(S,1),E):
        if above[t-1]:
            bb=mask[t-1]&traded[t]; denom+=int(bb.sum())
            ok=bb&np.isfinite(O[t])&(O[t]>0)&((O[t]/Cf[t-1])<1.095)
            idx=np.where(ok)[0]; skip+=int(bb.sum()-len(idx))
            if len(idx): cand[t]=idx
    return cand,denom,skip
cand_o,den_o,skip_o=make_cand_open(BASE)
print(f"CELL OPEN clean_cand={sum(len(c) for c in cand_o if c is not None)} denom={den_o} skip={skip_o} skip_rate={skip_o/den_o:.4f} cand_days={sum(1 for c in cand_o[S:E] if c is not None)}")
print(f"CELL CLOSE clean_cand={tot} denom={denom} skip={skip} skip_rate={skip/denom:.4f} cand_days={cand_days}")

def run_entry(cand_,mode,seeds,start=S,end=E,K=8,Hd=10,costs=(0.0025,0.005,0.01)):
    costs=np.array(costs); nc=len(costs); seeds=list(seeds)
    fin=np.zeros((len(seeds),nc)); mdd=np.zeros((len(seeds),nc)); ntr=np.zeros(len(seeds))
    eqs=np.zeros((len(seeds),end-start+1,nc))
    for si,seed in enumerate(seeds):
        rng=np.random.default_rng(seed)
        cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K; efac=[1.0]*K
        eq=np.zeros((end-start+1,nc)); tl=0
        for t in range(start,end+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    gross=P[t,i]/P[ent[j],i]*efac[j]
                    cap[j]*=(gross-costs); tl+=1; hold[j]=-1
            if t<end and t>=1 and above[t-1] and cand_[t] is not None and len(cand_[t]):
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0)
                    cl=[int(i) for i in cand_[t] if i not in held]
                    if cl:
                        pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                        for j,i in zip(free,pick):
                            hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
                            efac[j]=(Cf[t,i]/O[t,i]) if mode=="open" else 1.0
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]*efac[j]
            eq[t-start]=v.sum(0)
        fin[si]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[si]=(eq/pk-1).min(0); ntr[si]=tl; eqs[si]=eq
    return dict(fin=fin,mdd=mdd,ntr=ntr,eqs=eqs)

def weekly_t(eqs,start,ci=1):
    # mean-across-seeds equity, ISO-week log returns, t over weeks
    eq=eqs[:,:,ci].mean(0); wk={}
    for k in range(1,len(eq)):
        d=dt.date.fromisoformat(days[start+k]); key=d.isocalendar()[:2]
        wk[key]=eq[k]  # last day of week wins (ordered)
    vals=np.array(list(wk.values())); r=np.diff(np.log(vals))
    return float(r.mean()/(r.std(ddof=1)/np.sqrt(len(r)))),len(r),float(vals[-1]/vals[0]) if len(vals)>1 else float('nan')

def summ(lab,o,start=S):
    for ci,cl in enumerate(["0.25%","0.5%","1%"]):
        f=o['fin'][:,ci]
        print(f"{lab} cost={cl} med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} P_ge2={(f>=2).mean():.4f} mdd_med={np.median(o['mdd'][:,ci]):.4f} ntr_med={np.median(o['ntr']):.0f}")
    t,nw,_=weekly_t(o['eqs'],start)
    print(f"{lab} weekly_t(0.5%,mean-seed eq,ISO weeks)={t:.4f} nweeks={nw}")

oc=run_entry(cand,"close",range(200)); oo=run_entry(cand_o,"open",range(200))
summ("CLOSE_K8",oc); summ("OPEN_K8",oo)
for ci,cl in enumerate(["0.25%","0.5%","1%"]):
    d=oo['fin'][:,ci]-oc['fin'][:,ci]; ratio=oo['fin'][:,ci]/oc['fin'][:,ci]
    print(f"PAIRED_SAMESEED cost={cl} open-minus-close med={np.median(d):.4f} p10={np.percentile(d,10):.4f} p90={np.percentile(d,90):.4f} open_win_rate={(d>0).mean():.4f} ratio_med={np.median(ratio):.4f} (same seed label, draw consumption differs by candidate set)")
# intraday entry-day move of candidates (why open vs close differs)
moves=[]
for t in range(S,E):
    if cand[t] is not None:
        for i in cand[t]:
            if np.isfinite(O[t,i]) and O[t,i]>0: moves.append(Cf[t,i]/O[t,i]-1)
moves=np.array(moves)
print(f"ENTRYDAY close/open-1 over CLOSE cand n={len(moves)} mean={moves.mean():.4f} med={np.median(moves):.4f} p10={np.percentile(moves,10):.4f} p90={np.percentile(moves,90):.4f} share_pos={(moves>0).mean():.4f}")
# segments 0.5%
for lab,a,b in (("2021-2023",S,max(i for i,x in enumerate(days) if x<="2023-12-31")),
                ("2024-2026",min(i for i,x in enumerate(days) if x>="2024-01-01"),E)):
    for mode,cd in (("close",cand),("open",cand_o)):
        o=run_entry(cd,mode,range(200),start=a,end=b); f=o['fin'][:,1]
        print(f"SEGMENT {lab} {mode} {days[a]}..{days[b]} cost0.5% med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} P_ge2={(f>=2).mean():.4f} mdd_med={np.median(o['mdd'][:,1]):.4f} ntr_med={np.median(o['ntr']):.0f}")
# yearly event net (all candidates, hold10, 0.5%)
for mode,cd in (("close",cand),("open",cand_o)):
    by={}
    for t in range(S,E-10):
        if cd[t] is None: continue
        for i in cd[t]:
            g=P[t+10,i]/P[t,i]*((Cf[t,i]/O[t,i]) if mode=="open" else 1.0)
            by.setdefault(days[t][:4],[]).append(g-1-0.005)
    print(f"YEARLY_EVENT {mode} "+" ".join(f"{y}:n={len(v)},netmean={np.mean(v):.4f}" for y,v in sorted(by.items())))
# equal-weight control
print(f"CONTROL main_equal_weight {days[S]}..{days[E]} final={lvl[E]/lvl[S-1]:.4f} (no cost, daily rebal approx)")
print("TRIALS 1 descriptive contrast x2 entry timings x3 costs x200 seeds; no parameter scan/selection; rule family ~15000 sets unverified")
print("NOTE open sealed-limit approx O/Cf[t-1]>=1.095 (exact limit price unverified); open auction fill/slippage unverified (real 9:25 snapshot pending 12-14); same exit date t+10 so open holds ~half day longer; Cf dividend/delist proxy unverified. Paper only, no orders, no recommendation.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
