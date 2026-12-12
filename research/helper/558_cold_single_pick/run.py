"""558 冷门单票抽样分布: 每信号日候选中随机抽1只全仓 vs 八槽篮子 (553右尾延伸).
只描述分布, 不推荐单票/不扫新参数/不选最优种子/无过线门槛.
口径复用553/546干净口径: 2021-26 v2面板, elig=主板&traded&nhist>=120&Cf>=3
&~PIT isST&bad60==0&有限r20/off60&amt20>0; BASE=elig&r20分位>0.6&off60分位
<=0.2&amt20分位<=0.2(分位在elig内); 门above[s]=主板等权水平>MA20;
s=t-1信号, t收盘买(跳封涨停/停牌), 持10交易日收盘卖(封跌停/停牌顺延, 窗末强制).
八槽: K=8等权槽, 空槽当日从候选(剔已持有)无放回随机补, 种子0..29应复现
0.5%终值中位1.9264, 另跑0..199作同种子数分布对照.
单票: 同一引擎K=1全仓一槽——空仓且门开有候选时随机抽1只全仓买入持10日;
持仓期间新信号一律忽略(不重叠/不加仓/不换仓, 计数报missed), 门关/无候选/
持仓间隙持现金(乘数1). 与八槽差异: 暴露=单槽占用率(八槽为占用槽/8),
成交笔数约八分之一量级, 单笔权重100% vs 12.5%/槽, 现金拖累与右尾依赖放大.
成本0/0.25/0.5/1%四列(单笔往返扣减, 同553). 单票200种子0..199.
分段2021-23/2024-26独立重置+连续归因; 逐年独立重置(单票).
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

COSTS=["0%","0.25%","0.5%","1%"]
def run_port(cand_,seeds,start=S,end=E,K=8,Hd=10,costs=(0.0,0.0025,0.005,0.01)):
    costs=np.array(costs); nc=len(costs); seeds=list(seeds)
    fin=np.zeros((len(seeds),nc)); mdd=np.zeros((len(seeds),nc)); ntr=np.zeros(len(seeds))
    curves=[]; occ=np.zeros((len(seeds),end-start+1)); alltrades=[]
    missed=np.zeros(len(seeds)); entry_days=np.zeros(len(seeds))
    for si,seed in enumerate(seeds):
        rng=np.random.default_rng(seed)
        cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq=np.zeros((end-start+1,nc)); tl=0; trades=[]
        for t in range(start,end+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    gross=P[t,i]/P[ent[j],i]
                    trades.append((ent[j],t,int(i),float(gross)))
                    cap[j]*=(gross-costs); tl+=1; hold[j]=-1
            if t<end and t>=1 and above[t-1] and cand_[t] is not None and len(cand_[t]):
                free=[j for j in range(K) if hold[j]<0]
                if not free:
                    missed[si]+=1
                else:
                    held=set(h for h in hold if h>=0)
                    cl=[int(i) for i in cand_[t] if i not in held]
                    if cl:
                        pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                        for j,i in zip(free,pick):
                            hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
                        entry_days[si]+=1
            occ[si,t-start]=sum(1 for h in hold if h>=0)
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-start]=v.sum(0)
        fin[si]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[si]=(eq/pk-1).min(0)
        curves.append(eq); ntr[si]=tl; alltrades.append(trades)
    return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves),occ=occ,trades=alltrades,
                missed=missed,entry_days=entry_days)

def dist(f):
    return (f"mean={f.mean():.4f} med={np.median(f):.4f} p10={np.percentile(f,10):.4f} "
            f"p25={np.percentile(f,25):.4f} p75={np.percentile(f,75):.4f} p90={np.percentile(f,90):.4f} "
            f"min={f.min():.4f} max={f.max():.4f} P_ge2={(f>=2).mean():.4f}({int((f>=2).sum())}/{len(f)}) "
            f"P_ge1={(f>=1).mean():.4f} P_lt0.5={(f<0.5).mean():.4f}")
def summ(o,ci):
    f=o["fin"][:,ci]
    return (f"med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} "
            f"P_ge2={(f>=2).mean():.4f} mdd_med={np.median(o['mdd'][:,ci]):.4f} ntr_med={np.median(o['ntr']):.1f}")
def seg_bounds(a,b):
    return di[next(x for x in days if x>=a)],max(i for i,x in enumerate(days) if x<=b)

# 472 baseline + random control (553同法)
valid=np.isfinite(C)&(np.abs(R)<=0.25)
elig_b=np.zeros_like(valid); elig_b[1:]=main&valid[:-1]&~ISST[:-1]&(Cf[:-1]>=3)&valid[1:]
cnt=elig_b.sum(1); r_b=np.where(cnt>0,np.where(elig_b,R,0).sum(1)/np.maximum(cnt,1),0.0)
months={}
for t in range(S,E):
    idx=np.where(elig_b[t])[0]; nxt=np.where(elig_b[t+1])[0]
    if len(idx)==0 or len(nxt)==0: continue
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
    eq=base_curve(rate); pk=np.maximum.accumulate(eq)
    print(f"BASE472 cost={lab} term={eq[-1]:.4f} mdd={(eq/pk-1).min():.4f}")
cand_rand=[None]*T
for t in range(max(S,1),E):
    if above[t-1]:
        ridx=np.where(elig[t-1]&traded[t]&~luS[t])[0]
        if len(ridx): cand_rand[t]=ridx
rand=run_port(cand_rand,range(1000,1030),K=8)
for ci,c in enumerate(COSTS):
    print(f"FULL RANDOM_ELIG_K8 cost={c}: {summ(rand,ci)} occ_mean={rand['occ'].mean():.2f}",flush=True)
# 单票随机对照: 同引擎K=1从elig随机抽 (暴露匹配的对照, 种子1000..1199)
rand1=run_port(cand_rand,range(1000,1200),K=1)
for ci,c in enumerate(COSTS):
    print(f"FULL RANDOM_ELIG_K1 cost={c}: {summ(rand1,ci)} occ_frac={rand1['occ'].mean():.4f}",flush=True)
print(f"DIST RANDOM_K1_0.5%: {dist(rand1['fin'][:,2])}")

# ---- main: K8 200 seeds (first30 = 553复现) + K1 200 seeds ----
k8=run_port(cand,range(200),K=8)
print(f"REPRO K8 seeds0-29 0.5% med={np.median(k8['fin'][:30,2]):.4f} (553 target 1.9264)",flush=True)
for ci,c in enumerate(COSTS):
    print(f"FULL K8_200 cost={c}: {summ(k8,ci)} occ_mean={k8['occ'].mean():.2f} exposure={k8['occ'].mean()/8:.4f}",flush=True)
print(f"DIST K8_200_0.5%: {dist(k8['fin'][:,2])}")
print(f"MDD K8_200_0.5% med={np.median(k8['mdd'][:,2]):.4f} p10={np.percentile(k8['mdd'][:,2],10):.4f} p90={np.percentile(k8['mdd'][:,2],90):.4f} worst={k8['mdd'][:,2].min():.4f}")
print(f"K8 ntr med={np.median(k8['ntr']):.1f} p10={np.percentile(k8['ntr'],10):.1f} p90={np.percentile(k8['ntr'],90):.1f} missed_canddays_med={np.median(k8['missed']):.1f} entry_days_med={np.median(k8['entry_days']):.1f}")

k1=run_port(cand,range(200),K=1)
for ci,c in enumerate(COSTS):
    print(f"FULL K1_SINGLE_200 cost={c}: {summ(k1,ci)} occ_frac={k1['occ'].mean():.4f}",flush=True)
print(f"DIST K1_200_0.5%: {dist(k1['fin'][:,2])}")
for ci,c in enumerate(COSTS):
    f=k1['fin'][:,ci]
    print(f"K1_PROB cost={c} P_ge2={(f>=2).mean():.4f} P_ge3={(f>=3).mean():.4f} P_ge1={(f>=1).mean():.4f} P_lt1={(f<1).mean():.4f} P_lt0.5={(f<0.5).mean():.4f}")
print(f"MDD K1_200_0.5% med={np.median(k1['mdd'][:,2]):.4f} p10={np.percentile(k1['mdd'][:,2],10):.4f} p25={np.percentile(k1['mdd'][:,2],25):.4f} p75={np.percentile(k1['mdd'][:,2],75):.4f} p90={np.percentile(k1['mdd'][:,2],90):.4f} worst={k1['mdd'][:,2].min():.4f} P_mdd_lt-0.5={(k1['mdd'][:,2]<-0.5).mean():.4f} P_mdd_lt-0.3={(k1['mdd'][:,2]<-0.3).mean():.4f}")
print(f"MDD K1_200_1% med={np.median(k1['mdd'][:,3]):.4f} p10={np.percentile(k1['mdd'][:,3],10):.4f}")
print(f"K1 ntr med={np.median(k1['ntr']):.1f} p10={np.percentile(k1['ntr'],10):.1f} p90={np.percentile(k1['ntr'],90):.1f} min={k1['ntr'].min():.0f} max={k1['ntr'].max():.0f} "
      f"missed_canddays_while_holding med={np.median(k1['missed']):.1f} p10={np.percentile(k1['missed'],10):.1f} p90={np.percentile(k1['missed'],90):.1f} entry_days_med={np.median(k1['entry_days']):.1f} cash_day_frac={1-k1['occ'].mean():.4f}")
# paired-seed descriptive (same seed number, draws not paired stockwise)
ratio=k1['fin'][:,2]/k8['fin'][:,2]
print(f"RATIO K1/K8 same-seed-number 0.5% med={np.median(ratio):.4f} p10={np.percentile(ratio,10):.4f} p90={np.percentile(ratio,90):.4f} P_K1_gt_K8={(k1['fin'][:,2]>k8['fin'][:,2]).mean():.4f} (draws not paired, descriptive only)")
# log terminal dispersion
for lab,o in (("K1",k1),("K8",k8),("RANDK1",rand1)):
    lf=np.log(o['fin'][:,2])
    print(f"LOGTERM {lab} 0.5% mean={lf.mean():.4f} std={lf.std(ddof=1):.4f} iqr={np.percentile(lf,75)-np.percentile(lf,25):.4f}")
# pooled single trades
nets=np.array([g-1-0.005 for trs in k1['trades'] for _,_,_,g in trs])
print(f"K1_TRADES pooled n={len(nets)} net05 mean={nets.mean()*100:.4f}% med={np.median(nets)*100:.4f}% win={(nets>0).mean():.4f} "
      f"p95={np.percentile(nets,95):.4f} p99={np.percentile(nets,99):.4f} max={nets.max():.4f} min={nets.min():.4f} share_ge14pct={(nets>=0.1401).mean():.4f}")
# per-seed best-trade dependence (553延伸描述): 去掉每种子最好1笔现金化终值
fin_drop=[]
for si,trs in enumerate(k1['trades']):
    if not trs: fin_drop.append(1.0); continue
    gs=np.array([g-0.005 for _,_,_,g in trs])
    fin_drop.append(float(np.prod(np.where(np.arange(len(gs))==np.argmax(gs),1.0,gs))))
fin_drop=np.array(fin_drop)
print(f"K1_DROPBEST1 cash-replacement descriptive: {dist(fin_drop)} ratio_med={np.median(fin_drop/k1['fin'][:,2]):.4f}")

# weekly seed-mean t (553同法)
def weekly(dates,lr):
    out={}
    for x,v in zip(dates,lr):
        kk=dt.date.fromisoformat(x).isocalendar()[:2]; out[kk]=out.get(kk,0.0)+v
    return out
dd=days[S+1:E+1]
def wk_seedmean(curves_ci):
    lr=np.diff(np.log(np.maximum(curves_ci,1e-12)),axis=1)
    return np.array([list(weekly(dd,lr[i]).values()) for i in range(lr.shape[0])]).mean(0)
wb_g=np.array(list(weekly(dd,np.diff(np.log(base_curve(0.0)))).values()))
def tline(label,ex):
    tt,pp=stats.ttest_1samp(ex,0)
    print(f"{label}: n={len(ex)} excess_mean={ex.mean()*100:.4f}% excess_std={ex.std(ddof=1)*100:.4f}% t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")
wk_k1=wk_seedmean(k1['curves'][:,:,2]); wk_k8=wk_seedmean(k8['curves'][:,:,2]); wk_r1=wk_seedmean(rand1['curves'][:,:,2])
tline("WEEKLY K1_seedmean200@0.5% vs BASE472_gross",wk_k1-wb_g)
tline("WEEKLY K1_seedmean200@0.5% vs RANDOM_K1_seedmean200@0.5%",wk_k1-wk_r1)
tline("WEEKLY K8_seedmean200@0.5% vs BASE472_gross",wk_k8-wb_g)

# segments standalone + attribution
for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
    s0,e0=seg_bounds(a,b)
    o1=run_port(cand,range(200),start=s0,end=e0,K=1)
    o8=run_port(cand,range(30),start=s0,end=e0,K=8)
    print(f"SEGMENT {seg} K1_200 standalone: "+" | ".join(f"{c} {summ(o1,ci)}" for ci,c in enumerate(COSTS))+f" occ_frac={o1['occ'].mean():.4f}",flush=True)
    print(f"SEGMENT {seg} K1_200 DIST0.5%: {dist(o1['fin'][:,2])} mdd_med={np.median(o1['mdd'][:,2]):.4f} mdd_p10={np.percentile(o1['mdd'][:,2],10):.4f}")
    print(f"SEGMENT {seg} K8_30 standalone 0.5%: {summ(o8,2)} occ={o8['occ'].mean():.2f}",flush=True)
for lab,o in (("K1",k1),("K8",k8)):
    curves=o['curves'][:,:,2]; lr=np.diff(np.log(np.maximum(curves,1e-12)),axis=1); ad=days[S+1:E+1]
    for seg,ys in (("2021-23",(2021,2022,2023)),("2024-26",(2024,2025,2026))):
        sel=np.array([int(x[:4]) in ys for x in ad]); per=lr[:,sel].sum(1)
        print(f"{lab}_ATTR {seg} exp_med={np.exp(np.median(per)):.4f} exp_p10={np.exp(np.percentile(per,10)):.4f} exp_p90={np.exp(np.percentile(per,90)):.4f} P_seg_ge1={(per>=0).mean():.4f}")
for y in range(2021,2027):
    s0,e0=seg_bounds(f"{y}-01-01",f"{y}-12-31"); s0=max(s0,S); e0=min(e0,E)
    o1=run_port(cand,range(200),start=s0,end=e0,K=1)
    print(f"YEAR K1 {y} standalone 0.5%: {summ(o1,2)} occ_frac={o1['occ'].mean():.4f}",flush=True)

print("COMPARE_553 K8_30 0.5% med1.9264 p10 1.6831 p90 2.2308 mdd_med-0.2457; trim best5% ->0.6903; event best5% share_of_sum_net 4.6406")
print("TRIALS 1 descriptive calibre: K1 vs K8 x4 costs, 200 seeds each + random K1/K8 + 472 controls + segments/years; no parameter scan, no seed selection; rule family ~15000 sets unverified")
print("NOTE single-ticket = K=1 slot, signals while holding ignored (missed counted), cash otherwise; not overlapping daily cohorts; "
      "200 seeds share same candidate days/prices, seed distribution = draw luck only, not sampling error of strategy edge; "
      "same-seed K1/K8 draws not paired; cost beyond 0.5% slippage unverified (single full-size in cold small names, direction reasoning unverified); "
      "Cf dividend unverified; delist proxy unverified. Paper only, no orders, no recommendation.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
