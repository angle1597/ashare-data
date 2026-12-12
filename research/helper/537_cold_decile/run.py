"""537 冷门池十分位单调性: turn20 十分位 D1..D10 逐档 10日收益与t值.
基线口径复用 536/497 (干净口径, 基线 BASE=amt20分位<=0.2 应复现 0.5% 终值中位 1.9264):
elig 内 r20分位>0.6 & off60分位<=0.2 & 门above[s], t收盘买(跳封涨停/停牌)
持10日收盘卖(封跌停/停牌顺延) 8槽等权 种子0..29. 唯一变化: turn20十分位逐档
D1 pt<=0.1, Dk ((k-1)/10,k/10], D10 pt>0.9; pt分位宇宙 elig_t=elig&turn20有限,
turn20=20日均(>=15有效日), turn单位%推定未核实. 10档全报不选最优, Holm校正.
事件层: 每干净候选 t 收盘买, t+10 收盘卖(封跌停/停牌顺延, 上限E), 净收益=P_exit/P_t-1-成本;
报 0.5% 净均值/中位/胜率 + 朴素t(事件重叠非独立, 仅对照) + 按入场日聚类均值t(主判读)."""
import os, hashlib, datetime as dt, time, itertools
import numpy as np, pandas as pd
from scipy import stats
t0=time.time()
W=os.path.expanduser("~/workspace/18w-work")
FILES=(f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", f"{W}/turn_aligned_v2.npz")
for f in FILES:
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
d=np.load(FILES[0],allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape
bs=np.load(FILES[1],allow_pickle=False); assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
tn=np.load(FILES[2],allow_pickle=False); assert list(tn["days"])==days and list(tn["syms"])==syms
TURN=tn["turn"].astype(float)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N} turn_finite_frac={np.isfinite(TURN).mean():.4f} turn_min={np.nanmin(TURN):.4f} turn_max={np.nanmax(TURN):.4f} (unit pct presumed, unverified)")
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
# turn20: 20日均值, 仅有限且>0日计入; 要求20日内>=15个有效日
tv=np.where(np.isfinite(TURN)&(TURN>0),TURN,0.0); tc=np.isfinite(TURN)&(TURN>0)
turn20=np.where(rsum(tc,20)>=15, rsum(tv,20)/np.maximum(rsum(tc,20),1), np.nan)
# vol20: 近20日 Rc 标准差 (含当日, 信号日s及之前)
m1=rsum(Rc,20)/20; m2=rsum(Rc**2,20)/20; vol20=np.sqrt(np.maximum(m2-m1**2,0))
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
# 分位宇宙: 同一 elig; turn/vol 缺失者分位为 nan -> 该腿不通过 (不改 elig 本身, A格与497完全一致)
elig_t=elig&np.isfinite(turn20); elig_v=elig&np.isfinite(vol20)
pr,pa,po=pct(r20,elig),pct(amt20,elig),pct(off60,elig)
pt,pv=pct(turn20,elig_t),pct(vol20,elig_v)
base_leg=elig&(pr>0.6)&(po<=0.2)
CELLS={"BASE":base_leg&(pa<=0.2)}
for i in range(1,11):
    lo,hi=(i-1)/10,i/10
    CELLS[f"D{i}"]=base_leg&((pt<=hi) if i==1 else (pt>lo)&(pt<=hi) if i<10 else (pt>lo))
P=np.cumprod(1+Rc,axis=0)
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
di={x:i for i,x in enumerate(days)}
S,E=di["2021-01-04"],di["2026-11-30"]
print(f"WINDOW {days[S]}..{days[E]} ndays={E-S+1} gate_above_s_days={int(above[S-1:E-1].sum())}")
base_n=int(elig[S-1:E-1].sum())
print(f"FUNNEL elig_signal_stockdays={base_n} per_day={base_n/(E-S-1):.1f} elig_t_share={elig_t[S-1:E-1].sum()/base_n:.4f} elig_v_share={elig_v[S-1:E-1].sum()/base_n:.4f}")
print(f"FUNNEL base_leg_r20>0.6&off60<=0.2={int(base_leg[S-1:E-1].sum())}")
for k,mask in CELLS.items():
    print(f"FUNNEL cell={k} mask={int(mask[S-1:E-1].sum())} per_day={mask[S-1:E-1].sum()/(E-S-1):.2f} zero_days={int((mask[S-1:E-1].sum(1)==0).sum())}/{E-S-1}")
for a,b in (("BASE","D1"),("BASE","D2"),("D1","D10"),("BASE","D10")):
    A_,B_=CELLS[a][S-1:E-1],CELLS[b][S-1:E-1]
    print(f"OVERLAP {a}&{b} inter={int((A_&B_).sum())} jaccard={(A_&B_).sum()/max((A_|B_).sum(),1):.4f}")
last_tr=np.where(traded.any(0),T-1-np.argmax(traded[::-1],0),-1)
gone=main&(last_tr<E-20)
print(f"DELIST_PROXY main_last_trade_before_{days[E-20]}={int(gone.sum())} of {int(main.sum())} (delisted vs long-suspension not distinguished, unverified)")
gate=np.zeros(T,bool); gate[S:E]=above[S-1:E-1]
def make_cand(mask):
    cand=[None]*T; skip=0; denom=0
    for t in range(S,E):
        if above[t-1]:
            b=mask[t-1]&traded[t]; denom+=int(b.sum())
            idx=np.where(b&~luS[t])[0]; skip+=int(b.sum()-len(idx))
            if len(idx): cand[t]=idx
    return cand,denom,skip
cand_rand=[None]*T
for t in range(S,E):
    if above[t-1]:
        ridx=np.where(elig[t-1]&traded[t]&~luS[t])[0]
        if len(ridx): cand_rand[t]=ridx

def run_port(cand_,gate_,seeds,start=S,end=E,K=8,Hd=10,costs=(0.0,0.0025,0.005,0.01)):
    costs=np.array(costs); nc=len(costs)
    fin=np.zeros((len(seeds),nc)); mdd=np.zeros((len(seeds),nc)); ntr=np.zeros(len(seeds))
    curves=[]; occ=np.zeros((len(seeds),end-start+1))
    for si,seed in enumerate(seeds):
        rng=np.random.default_rng(seed)
        cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq=np.zeros((end-start+1,nc)); tl=0
        for t in range(start,end+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    cap[j]*=(P[t,i]/P[ent[j],i]-costs); tl+=1; hold[j]=-1
            if t<end and gate_[t] and cand_[t] is not None and len(cand_[t]):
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
        curves.append(eq); ntr[si]=tl
    return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves),occ=occ)
COSTS=["0%","0.25%","0.5%","1%"]
def summ(o,ci):
    f=o["fin"][:,ci]
    return (f"med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.4f} ntr_med={int(np.median(o['ntr']))}")
def seg_bounds(a,b):
    return di[next(x for x in days if x>=a)], max(i for i,x in enumerate(days) if x<=b)
# 472 baseline (同497)
valid=np.isfinite(C)&(np.abs(R)<=0.25)
elig_b=np.zeros_like(valid); elig_b[1:]=main&valid[:-1]&~ISST[:-1]&(Cf[:-1]>=3)&valid[1:]
cnt=elig_b.sum(1)
r_b=np.where(cnt>0,np.where(elig_b,R,0).sum(1)/np.maximum(cnt,1),0.0)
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
def weekly(dates,lr):
    out={}
    for x,v in zip(dates,lr):
        kk=dt.date.fromisoformat(x).isocalendar()[:2]; out[kk]=out.get(kk,0.0)+v
    return out
dd=days[S+1:E+1]
def wk_seedmean(curves_ci):
    lr=np.diff(np.log(np.maximum(curves_ci,1e-12)),axis=1)
    wk=np.array([list(weekly(dd,lr[i]).values()) for i in range(lr.shape[0])])
    return wk.mean(0)
def wk_base(rate):
    return np.array(list(weekly(dd,np.diff(np.log(base_curve(rate)))).values()))
def tline(label,ex):
    tt,pp=stats.ttest_1samp(ex,0)
    print(f"{label}: n={len(ex)} excess_mean={ex.mean()*100:.4f}% excess_std={ex.std(ddof=1)*100:.4f}% t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")
    return tt,pp
rand=run_port(cand_rand,gate,range(1000,1030))
for ci,c in enumerate(COSTS):
    print(f"FULL RANDOM_ELIG cost={c}: {summ(rand,ci)} occ_mean={rand['occ'].mean():.2f}",flush=True)
wk_rand=wk_seedmean(rand["curves"][:,:,2]); wb_g=wk_base(0.0)
results={}
for name,mask in CELLS.items():
    cand,denom,skip=make_cand(mask)
    tot=sum(len(c) for c in cand if c is not None)
    print(f"CELL {name} clean_cand={tot} denom={denom} skip={skip} skip_rate={skip/max(denom,1):.4f} cand_from_gone={sum(int(gone[c].sum()) for c in cand if c is not None)}",flush=True)
    full=run_port(cand,gate,range(30))
    for ci,c in enumerate(COSTS):
        print(f"FULL cell={name} cost={c}: {summ(full,ci)} occ_mean={full['occ'].mean():.2f}",flush=True)
    wk=wk_seedmean(full["curves"][:,:,2])
    tline(f"WEEKLY cell={name}@0.5% vs BASE_gross",wk-wb_g)
    tline(f"WEEKLY cell={name}@0.5% vs RANDOM_0.5%",wk-wk_rand)
    if name!="BASE" and "BASE" in results:
        tline(f"WEEKLY cell={name}@0.5% vs BASE_0.5% (paired weeks)",wk-results["BASE"]["wk"])
    segs={}
    for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
        s0,e0=seg_bounds(a,b); o=run_port(cand,gate,range(30),start=s0,end=e0); segs[seg]=o
        print(f"SEGMENT cell={name} {seg} standalone: "+" | ".join(f"{c} {summ(o,ci)}" for ci,c in enumerate(COSTS)),flush=True)
    yr_med={}
    for y in range(2021,2027):
        s0,e0=seg_bounds(f"{y}-01-01",f"{y}-12-31"); s0=max(s0,S); e0=min(e0,E)
        o=run_port(cand,gate,range(30),start=s0,end=e0); yr_med[y]=float(np.median(o["fin"][:,2]))
        print(f"YEAR cell={name} {y} standalone 0.5%: {summ(o,2)} occ={o['occ'].mean():.2f}",flush=True)
    # 事件层: 干净候选逐个 10日净收益 (与组合同入场/顺延规则, 不限槽位)
    ev_r=[]; ev_t=[]
    for t in range(S,E):
        if cand[t] is None: continue
        for i in cand[t]:
            ex=min(t+Hd if False else t+10,E)
            while ex<E and not (traded[ex,i] and not dnS[ex,i]): ex+=1
            ev_r.append(P[ex,i]/P[t,i]-1); ev_t.append(t)
    ev_r=np.array(ev_r); ev_t=np.array(ev_t)
    for cst,lab in ((0.0025,"0.25%"),(0.005,"0.5%"),(0.01,"1%")):
        net=ev_r-cst; tt,pp=stats.ttest_1samp(net,0)
        print(f"EVENT cell={name} cost={lab} n={len(net)} net_mean={net.mean()*100:.4f}% net_med={np.median(net)*100:.4f}% gross_mean={ev_r.mean()*100:.4f}% win={float((net>0).mean()):.4f} naive_t={tt:.2f} naive_p={pp:.4g}",flush=True)
    net05=ev_r-0.005
    # 按入场日聚类: 先日均再对日均做 t (消除同日横截面相关; 跨日10日重叠仍在, 未核实残余相关)
    ud,inv=np.unique(ev_t,return_inverse=True)
    dmean=np.array([net05[inv==k].mean() for k in range(len(ud))])
    tt,pp=stats.ttest_1samp(dmean,0)
    print(f"EVENT_CLUSTER cell={name} cost=0.5% entry_days={len(ud)} daymean_mean={dmean.mean()*100:.4f}% daymean_std={dmean.std(ddof=1)*100:.4f}% cluster_t={tt:.2f} cluster_p={pp:.4g} win_days={int((dmean>0).sum())}/{len(ud)}",flush=True)
    # 入场日聚类稳健SE (CR1, 保持事件均值 estimand; 跨日10日重叠相关仍未处理, 未核实)
    mu=net05.mean(); sc=np.array([(net05[inv==k]-mu).sum() for k in range(len(ud))])
    G=len(ud); se=np.sqrt((G/(G-1))*np.sum(sc**2))/len(net05)
    cr_t=mu/se; cr_p=2*stats.t.sf(abs(cr_t),G-1)
    print(f"EVENT_CR cell={name} cost=0.5% n={len(net05)} entry_days={G} net_mean={mu*100:.4f}% cr_se={se*100:.4f}% cr_t={cr_t:.2f} cr_p={cr_p:.4g}",flush=True)
    results[name]=dict(full=full,wk=wk,segs=segs,yr=yr_med,ev_n=len(ev_r),ev_mean05=float(net05.mean()),ev_med05=float(np.median(net05)),ev_naive_t=float(stats.ttest_1samp(net05,0)[0]),ev_naive_p=float(stats.ttest_1samp(net05,0)[1]),ev_cl_t=float(tt),ev_cl_p=float(pp),ev_days=len(ud),ev_daymean=float(dmean.mean()),ev_cr_t=float(cr_t),ev_cr_p=float(cr_p))
# 多重检验: D1..D10 三族 Holm (周t vs基线毛 / 事件聚类t / 事件朴素t); BASE 不入族(复现校验)
def holm_print(label, items):
    order=sorted(items,key=lambda x:x[2]); m=len(items); holm={}; run=0
    for k,(n,tt,pp) in enumerate(order):
        run=max(run,min(pp*(m-k),1)); holm[n]=run
    print(f"MULTITEST {label} m={m}: "+" ".join(f"{n}:t={tt:.2f},p={pp:.4g},holm_p={holm[n]:.4g}" for n,tt,pp in items),flush=True)
    return holm
DN=[f"D{i}" for i in range(1,11)]
holm_print("weekly_vs_BASEgross",[(n,*stats.ttest_1samp(results[n]["wk"]-wb_g,0)) for n in DN])
holm_print("event_cluster_0.5%",[(n,results[n]["ev_cl_t"],results[n]["ev_cl_p"]) for n in DN])
holm_print("event_cr_0.5%",[(n,results[n]["ev_cr_t"],results[n]["ev_cr_p"]) for n in DN])
holm_print("event_naive_0.5%",[(n,results[n]["ev_naive_t"],results[n]["ev_naive_p"]) for n in DN])
holm_print("weekly_vs_random",[(n,*stats.ttest_1samp(results[n]["wk"]-wk_rand,0)) for n in DN])
# 单调性: 十分位序号 vs 组合终值中位/周均/事件净均值/事件日均 Spearman + 相邻档 + D10-D1
meds=np.array([np.median(results[n]["full"]["fin"][:,2]) for n in DN])
wkm=np.array([results[n]["wk"].mean() for n in DN])
evm=np.array([results[n]["ev_mean05"] for n in DN]); evd=np.array([results[n]["ev_daymean"] for n in DN])
for lab,arr in (("med05",meds),("wkmean",wkm),("event_netmean05",evm),("event_daymean05",evd)):
    rho=stats.spearmanr(range(1,11),arr)
    print(f"MONO {lab}: "+" ".join(f"{n}={v:.4f}" for n,v in zip(DN,arr))+f" spearman_rho={rho.statistic:.4f} p={rho.pvalue:.4g} monotone_decreasing={bool(np.all(np.diff(arr)<0))} monotone_increasing={bool(np.all(np.diff(arr)>0))} n_up_steps={int((np.diff(arr)>0).sum())}/9",flush=True)
print("MONO_ADJ_MED "+" ".join(f"{DN[i+1]}-{DN[i]}={meds[i+1]-meds[i]:+.4f}" for i in range(9)))
for i in range(9):
    tline(f"MONO_ADJ_WEEKLY {DN[i+1]}-{DN[i]} paired",results[DN[i+1]]["wk"]-results[DN[i]]["wk"])
tline("MONO_D10-D1 weekly paired",results["D10"]["wk"]-results["D1"]["wk"])
tline("MONO_D1-BASE weekly paired",results["D1"]["wk"]-results["BASE"]["wk"])
print("TRIALS 10 decile cells D1-D10 (turn20 deciles) + 1 BASE replication cell, x3 costs + segments/years standalone + event layer (naive+entry-day-cluster t) + 1 random control 30 seeds + monotonicity spearman/adjacent paired t + Holm m=10 x5 families; no threshold scan beyond fixed deciles, no selection of best; rule family itself from full-sample history (~15000 sets, unverified count carried from 497)")
print("NOTE standalone segment/year=pseudo-OOS (fixed rule, no param fitting, hence no true rolling OOS); decile cells have differing pool sizes/occupancy (hot cells typically fuller), terminal not occupancy-matched (unverified bias direction); turn unit/coverage unverified; slippage beyond cost unverified; Cf split-adjusted only, dividend unverified. Paper only, no orders.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
