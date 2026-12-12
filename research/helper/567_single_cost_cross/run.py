"""567 单票成本交叉点敏感: 563的0.61%交叉点在种子数/成本口径(单边vs往返)下稳健性, 只描述.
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

def stats(f):
    return dict(med=float(np.median(f)),p10=float(np.percentile(f,10)),p90=float(np.percentile(f,90)),
                pge2=float((f>=2).mean()),pge1=float((f>=1).mean()),plt1=float((f<1).mean()))


# ===== 567: crossing robustness to seed count & cost calibre (descriptive only) =====
# Engine cost (563/558): per roundtrip trade net_mult = gross - C  (C subtracted once, additive).
k1=run_port(cand,range(400),K=1)
trades=k1['trades']
grosses=[np.array([g for *_,g in trs]) for trs in trades]
print(f"NTR K1 seeds0-399 med={np.median(k1['ntr']):.0f} min={k1['ntr'].min():.0f} max={k1['ntr'].max():.0f} occ={k1['occ'].mean():.4f}")
# reconstruction check vs engine at 0.5% (cost idx2)
rec=np.array([np.prod(g-0.005) for g in grosses])
print(f"RECON max_abs_diff_vs_engine_0.5%={np.abs(rec-k1['fin'][:,2]).max():.2e}")
print(f"REPRO K1 200seeds(0-199) 0.5% med={np.median(k1['fin'][:200,2]):.4f} P_ge2={(k1['fin'][:200,2]>=2).mean():.4f} p10={np.percentile(k1['fin'][:200,2],10):.4f} mdd_med={np.median(k1['mdd'][:200,2]):.4f} (563 target 2.2118/0.5800/1.1780/-0.3890)")

def fin_matrix(costs,mode="add_rt"):
    """400 x len(costs) terminal values under a cost calibre. mode:
    add_rt: net=g-C ; mult_rt: net=g*(1-C) ; oneside_mult: net=g*(1-c)/(1+c) ;
    oneside_add: net=g-2c (c = one-side additive)."""
    costs=np.asarray(costs,float); out=np.empty((len(grosses),len(costs)))
    for si,g in enumerate(grosses):
        if mode=="add_rt": net=g[None,:]-costs[:,None]
        elif mode=="mult_rt": net=g[None,:]*(1-costs[:,None])
        elif mode=="oneside_mult": net=g[None,:]*((1-costs)/(1+costs))[:,None]
        elif mode=="oneside_add": net=g[None,:]-2*costs[:,None]
        else: raise ValueError(mode)
        out[si]=np.prod(net,axis=1)
    return out

def cross(xs_pct,ys,target):
    xs=np.asarray(xs_pct,float); ys=np.asarray(ys,float)
    for i in range(len(xs)-1):
        if (ys[i]-target)*(ys[i+1]-target)<=0 and ys[i]!=ys[i+1]:
            return xs[i]+(target-ys[i])*(xs[i+1]-xs[i])/(ys[i+1]-ys[i])
    return float('nan')

def crossings(F,costs_pct,idx):
    sub=F[idx]
    meds=np.median(sub,axis=0); p2=(sub>=2).mean(axis=0); p1=(sub>=1).mean(axis=0)
    return cross(costs_pct,meds,2),cross(costs_pct,p2,0.5),cross(costs_pct,meds,1),cross(costs_pct,p1,0.5)

# fine grid 0..2% step 0.01pp ; coarse = 563 grid
fine=np.arange(0,0.0200001,0.0001); fine_pct=fine*100
F=fin_matrix(fine,"add_rt")
coarse=np.array(COSTS); Fc=fin_matrix(coarse,"add_rt")
for n in (50,100,200,400):
    idx=np.arange(n)
    cm,cp,cm1,cp1=crossings(F,fine_pct,idx)
    cmc,cpc,_,_=crossings(Fc,coarse*100,idx)
    line=f"SEEDN n={n} seeds0-{n-1} cross_fine med2={cm:.4f}% Pge2_0.5={cp:.4f}% med1={cm1:.4f}% Pge1_0.5={cp1:.4f}% | cross_coarse563grid med2={cmc:.4f}% Pge2_0.5={cpc:.4f}%"
    for c,cl in ((0.0025,"0.25%"),(0.005,"0.5%"),(0.01,"1%")):
        f=np.array([np.prod(g-c) for g in grosses[:n]]); s=stats(f)
        ci=COSTS.index(c)
        line+=f" | cost{cl} med={s['med']:.4f} p10={s['p10']:.4f} p90={s['p90']:.4f} P_ge2={s['pge2']:.4f} mdd_med={np.median(k1['mdd'][:n,ci]):.4f}"
    print(line,flush=True)

# independent blocks
for bs_ in (50,100):
    cms=[];cps=[]
    for b in range(400//bs_):
        idx=np.arange(b*bs_,(b+1)*bs_)
        cm,cp,_,_=crossings(F,fine_pct,idx); cms.append(cm);cps.append(cp)
        f=k1['fin'][idx,2]
        print(f"BLOCK size={bs_} seeds{b*bs_}-{(b+1)*bs_-1} cross_med2={cm:.4f}% cross_Pge2={cp:.4f}% at0.5% med={np.median(f):.4f} P_ge2={(f>=2).mean():.4f}")
    cms=np.array(cms);cps=np.array(cps)
    print(f"BLOCKSUM size={bs_} nblocks={len(cms)} cross_med2 min={cms.min():.4f} max={cms.max():.4f} sd={cms.std(ddof=1):.4f} range_pp={cms.max()-cms.min():.4f} | cross_Pge2 min={cps.min():.4f} max={cps.max():.4f} sd={cps.std(ddof=1):.4f} range_pp={cps.max()-cps.min():.4f} (pp=percentage points)")

# bootstrap over seeds (draw-luck / MC error only; seeds share same history)
grid=np.arange(0.002,0.0100001,0.0002); gp=grid*100  # 0.2..1.0% step 0.02pp
Fg=fin_matrix(grid,"add_rt")
rng=np.random.default_rng(12345)
for n in (50,100,200,400):
    B=1000; cms=np.empty(B);cps=np.empty(B)
    for b in range(B):
        idx=rng.integers(0,400,n)
        cm,cp,_,_=crossings(Fg,gp,idx); cms[b]=cm;cps[b]=cp
    for lab,arr in (("med2",cms),("Pge2",cps)):
        q=np.nanpercentile(arr,[5,25,50,75,95])
        print(f"BOOT n={n} B={B} cross_{lab} p5={q[0]:.4f} p25={q[1]:.4f} p50={q[2]:.4f} p75={q[3]:.4f} p95={q[4]:.4f} sd={np.nanstd(arr):.4f} nan_frac={np.isnan(arr).mean():.4f} (resample seeds from 400, MC error only)")

# cost calibre conversions at n=200 and n=400
allg=np.concatenate(grosses)
print(f"TRADE_GROSS pooled400 med={np.median(allg):.4f} mean={allg.mean():.4f} p10={np.percentile(allg,10):.4f} p90={np.percentile(allg,90):.4f} ntrades_pooled={len(allg)}")
for n in (200,400):
    idx=np.arange(n)
    for mode,lab in (("add_rt","A_additive_roundtrip_C net=g-C"),
                     ("mult_rt","B_multiplicative_roundtrip_C net=g*(1-C)"),
                     ("oneside_mult","C_oneside_multiplicative_c_bothsides net=g*(1-c)/(1+c)"),
                     ("oneside_add","D_oneside_additive_c net=g-2c")):
        Fm=fin_matrix(fine,mode)
        cm,cp,cm1,cp1=crossings(Fm,fine_pct,idx)
        print(f"CALIBRE n={n} {lab} cross_med2={cm:.4f}% cross_Pge2={cp:.4f}% cross_med1={cm1:.4f}% cross_Pge1={cp1:.4f}%")
# exact equivalence of engine C=0.5% to one-side multiplicative c, by gross g: c=(C/g)/(2-C/g)
for g in (0.9,1.0,1.1,float(np.median(allg))):
    C=0.005; c=(C/g)/(2-C/g)
    print(f"EQUIV engine_C=0.5000% at gross={g:.4f} -> oneside_mult_c={c*100:.4f}% (x2={2*c*100:.4f}%) ; oneside_add_c=0.2500% exactly")
# misreading: 0.61% taken as one-side => roundtrip additive ~1.22%
for n in (200,400):
    cm,cp,_,_=crossings(F,fine_pct,np.arange(n))
    for lab,c in (("cross_as_oneside_add_rt=2*cross_med2",2*cm/100),("fixed_1.22%",0.0122),("fixed_1.00%_if_0.5_were_oneside",0.01)):
        f=np.array([np.prod(g-c) for g in grosses[:n]]); s=stats(f)
        print(f"MISREAD n={n} {lab} rt_cost={c*100:.4f}% med={s['med']:.4f} p10={s['p10']:.4f} p90={s['p90']:.4f} P_ge2={s['pge2']:.4f} P_lt1={s['plt1']:.4f}")

# two segments at 0.5%, n=200 (P2 cell; descriptive, capital reset each segment)
for lab,a,b in (("2021-2023",S,max(i for i,x in enumerate(days) if x<="2023-12-31")),
                ("2024-2026",min(i for i,x in enumerate(days) if x>="2024-01-01"),E)):
    o=run_port(cand,range(200),start=a,end=b,K=1)
    f=o['fin'][:,2]; s=stats(f)
    print(f"SEGMENT {lab} {days[a]}..{days[b]} n=200 cost0.5% med={s['med']:.4f} p10={s['p10']:.4f} p90={s['p90']:.4f} P_ge2={s['pge2']:.4f} mdd_med={np.median(o['mdd'][:,2]):.4f} ntr_med={np.median(o['ntr']):.0f}")

print("TRIALS 1 descriptive calibre: K1 only, nested seed counts 50/100/200/400 + 8x50/4x100 blocks + bootstrap B=1000 x4 seed-counts + 4 cost-calibre definitions; no parameter scan/selection; rule family ~15000 sets unverified")
print("NOTE crossing = linear interp on fine grid step 0.01pp (boot grid 0.02pp); seeds share same candidate days/prices so seed/bootstrap dispersion = draw-luck MC error only, not history/strategy uncertainty (unverified, larger); "
      "calibre conversions are definitional, real one-side fees/slippage/impact unverified; Cf dividend unverified; delist proxy unverified. Paper only, no orders, no recommendation.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
