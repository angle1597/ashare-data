"""563 冷门单票翻倍概率诚实边界: 558的P(>=2)=0.58在成本/滑点/右尾剔除下衰减表, 与八槽同表对照, 只描述.
口径完全复用558/553/546干净口径(见558 report): BASE冷门候选, 门above, s=t-1信号t收盘买(跳封涨停/停牌),
持10交易日收盘卖(封跌停/停牌顺延,窗末强制); 单票K=1全仓一槽(持仓期信号忽略,现金乘数1),
八槽K=8等权槽; 各200种子0..199. 本项不扫新参数/不选最优/不推荐:
(1)成本/滑点衰减轴: 总往返成本0/0.25/0.5/0.75/1/1.5/2%七点(0.25/0.5/1为既定三档,
0.75/1.5/2为滑点情景插值点, 仅描衰减曲线与交叉点, 非参数选择);
(2)右尾剔除: 每种子成交笔按毛收益排序, 最好k笔(k=1,2,3,5)及最好1%/5%笔现金化(乘数1,事后描述,同558去最好1笔法),
与成本三档交叉成矩阵; 八槽同法(按槽重构终值, 先验算重构=引擎终值).
纸面研究, 不下单, 不推荐单票."""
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

def stats(f):
    return dict(med=float(np.median(f)),p10=float(np.percentile(f,10)),p90=float(np.percentile(f,90)),
                pge2=float((f>=2).mean()),pge1=float((f>=1).mean()),plt1=float((f<1).mean()))

k8=run_port(cand,range(200),K=8); k1=run_port(cand,range(200),K=1)
print(f"REPRO K8 seeds0-29 0.5% med={np.median(k8['fin'][:30,2]):.4f} (558/553 target 1.9264)")
print(f"REPRO K1 200 0.5% med={np.median(k1['fin'][:,2]):.4f} P_ge2={(k1['fin'][:,2]>=2).mean():.4f} p10={np.percentile(k1['fin'][:,2],10):.4f} mdd_med={np.median(k1['mdd'][:,2]):.4f} (558 target 2.2118/0.5800/1.1780/-0.3890)")
print(f"NTR K1 med={np.median(k1['ntr']):.0f} K8 med={np.median(k8['ntr']):.0f} occ K1={k1['occ'].mean():.4f} K8expo={k8['occ'].mean()/8:.4f}")

# (1) cost/slippage decay axis
for lab,o in (("K1_SINGLE",k1),("K8",k8)):
    for ci,c in enumerate(CLAB):
        s=stats(o['fin'][:,ci])
        print(f"DECAY {lab} cost={c} med={s['med']:.4f} p10={s['p10']:.4f} p90={s['p90']:.4f} P_ge2={s['pge2']:.4f} P_ge1={s['pge1']:.4f} P_lt1={s['plt1']:.4f} mdd_med={np.median(o['mdd'][:,ci]):.4f}")
# crossing points by linear interp on computed grid (descriptive)
def crossing(o,vals,target):
    xs=np.array(COSTS)*100; ys=np.array(vals)
    for i in range(len(xs)-1):
        if (ys[i]-target)*(ys[i+1]-target)<=0 and ys[i]!=ys[i+1]:
            return xs[i]+(target-ys[i])*(xs[i+1]-xs[i])/(ys[i+1]-ys[i])
    return float('nan')
for lab,o in (("K1_SINGLE",k1),("K8",k8)):
    meds=[np.median(o['fin'][:,ci]) for ci in range(len(COSTS))]
    p2=[(o['fin'][:,ci]>=2).mean() for ci in range(len(COSTS))]
    p1=[(o['fin'][:,ci]>=1).mean() for ci in range(len(COSTS))]
    print(f"CROSS {lab} cost_at_med=2: {crossing(o,meds,2):.4f}% cost_at_P_ge2=0.5: {crossing(o,p2,0.5):.4f}% cost_at_med=1: {crossing(o,meds,1):.4f}% cost_at_P_ge1=0.5: {crossing(o,p1,0.5):.4f}% (linear interp on grid, descriptive)")
    # decay per +0.25% around base 0.5
    print(f"SLOPE {lab} P_ge2 0.25->0.5%: {p2[2]-p2[1]:+.4f} 0.5->0.75%: {p2[3]-p2[2]:+.4f} 0.75->1%: {p2[4]-p2[3]:+.4f}; med ratio 1%/0.5%={meds[4]/meds[2]:.4f}")

# (2) right-tail trimming reconstruction
def trimmed_fin(o,cost,mode):
    K=o['K']; out=[]
    for trs in o['trades']:
        gs=np.array([g for *_,g in trs]); slots=np.array([j for j,*_ in trs])
        n=len(gs)
        if mode=="none": k=0
        elif mode.startswith("best"): k=int(mode[4:])
        elif mode=="top1pct": k=max(1,int(round(0.01*n)))
        elif mode=="top5pct": k=max(1,int(round(0.05*n)))
        mult=gs-cost
        if k>0:
            idx=np.argsort(gs)[::-1][:k]; mult=mult.copy(); mult[idx]=1.0
        tot=0.0
        for j in range(K):
            m=mult[slots==j]; tot+=(1.0/K)*(np.prod(m) if len(m) else 1.0)
        out.append(tot)
    return np.array(out)
# verify reconstruction == engine at 0.5% no trim
for lab,o in (("K1_SINGLE",k1),("K8",k8)):
    rec=trimmed_fin(o,0.005,"none")
    print(f"RECON {lab} max_abs_diff_vs_engine_0.5%={np.abs(rec-o['fin'][:,2]).max():.2e}")
MODES=["none","best1","best2","best3","best5","top1pct","top5pct"]
for lab,o in (("K1_SINGLE",k1),("K8",k8)):
    for mode in MODES:
        for cost,cl in ((0.0025,"0.25%"),(0.005,"0.5%"),(0.01,"1%")):
            f=trimmed_fin(o,cost,mode); s=stats(f)
            print(f"TRIM {lab} mode={mode} cost={cl} med={s['med']:.4f} p10={s['p10']:.4f} p90={s['p90']:.4f} P_ge2={s['pge2']:.4f} P_ge1={s['pge1']:.4f}")
# how many trades trimmed per mode (median)
for lab,o in (("K1_SINGLE",k1),("K8",k8)):
    ns=np.array([len(t) for t in o['trades']])
    print(f"TRIMK {lab} ntr_med={np.median(ns):.0f} top1pct_k_med={np.median([max(1,round(0.01*n)) for n in ns]):.0f} top5pct_k_med={np.median([max(1,round(0.05*n)) for n in ns]):.0f}")
# share of log terminal from best trades (K1, 0.5%)
for lab,o in (("K1_SINGLE",k1),("K8",k8)):
    for k in (1,3,5):
        sh=[]
        for trs in o['trades']:
            gs=np.sort(np.array([g-0.005 for *_,g in trs]))[::-1]
            tot=np.log(gs).sum(); sh.append(np.log(gs[:k]).sum()/tot if tot>0 else np.nan)
        print(f"LOGSHARE {lab} best{k}_share_of_sum_log_net05 med={np.nanmedian(sh):.4f} p10={np.nanpercentile(sh,10):.4f} p90={np.nanpercentile(sh,90):.4f} frac_seeds_sumlog_le0={np.mean([np.log(np.array([g-0.005 for *_,g in t])).sum()<=0 for t in o['trades']]):.4f} (K8 note: pooled trades across slots, not slot-weighted)")
# binomial SE note for P_ge2 (seeds share history -> understates)
for p in (0.58,0.33):
    print(f"BINOM_SE P={p} n=200 se={np.sqrt(p*(1-p)/200):.4f} (seeds share same history, true uncertainty larger, unverified)")
print("COMPARE_553 trim_best5pct_eventlayer ->0.6903 (553 method differs: event-layer, not per-seed cash-replacement; not directly comparable)")
print("TRIALS 1 descriptive calibre: K1 vs K8 x7 cost points x200 seeds + 7 trim modes x3 costs; no parameter scan/selection; rule family ~15000 sets unverified")
print("NOTE decay axis points 0.75/1.5/2% are slippage scenarios for description only; trimming is ex-post cash-replacement, not an executable rule; "
      "200 seeds share same candidate days/prices, P_ge2 = draw-luck share not strategy-edge sampling error; real slippage/impact of full-size single in cold names unverified; "
      "Cf dividend unverified; delist proxy unverified. Paper only, no orders, no recommendation.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
