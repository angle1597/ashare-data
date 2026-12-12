"""530 冷门池换手率分位阈值邻域: 工单字面口径 pt(turn20)<=10/15/20/25/30分位 五档全列不选最优;
同时并列现行基线口径 pa(amt20)<=同五档 作对照(507已证换手不能替代成交额, 两口径不混淆).
其余同507/497干净口径: elig内 r20分位>0.6 & off60分位<=0.2 & 门above[s],
t收盘买(跳封涨停/停牌) 持10日收盘卖(封跌停/停牌顺延) 8槽等权 种子0..29.
turn=turn_aligned_v2.npz 真实换手字段(单位%推定, 未核实), turn20=20日均值(>=15有效日).
共10格: T10,T15,T20,T25,T30(换手,工单口径) + A10,A15,A20,A25,A30(成交额,对照); A20应复现基线1.9264."""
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
CELLS={"A20":base_leg&(pa<=0.20)}
for thr in (0.10,0.15,0.20,0.25,0.30):
    CELLS[f"T{int(thr*100)}"]=base_leg&(pt<=thr)
for thr in (0.10,0.15,0.25,0.30):
    CELLS[f"A{int(thr*100)}"]=base_leg&(pa<=thr)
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
for a,b in [(f"T{x}",f"A{x}") for x in (10,15,20,25,30)]+[(f"T{x}",f"T{y}") for x,y in zip((10,15,20,25),(15,20,25,30))]+[(f"A{x}",f"A{y}") for x,y in zip((10,15,20,25),(15,20,25,30))]:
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
    if name!="A20":
        tline(f"WEEKLY cell={name}@0.5% vs A20_0.5% (paired weeks)",wk-results["A20"]["wk"])
    segs={}
    for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
        s0,e0=seg_bounds(a,b); o=run_port(cand,gate,range(30),start=s0,end=e0); segs[seg]=o
        print(f"SEGMENT cell={name} {seg} standalone: "+" | ".join(f"{c} {summ(o,ci)}" for ci,c in enumerate(COSTS)),flush=True)
    yr_med={}
    for y in range(2021,2027):
        s0,e0=seg_bounds(f"{y}-01-01",f"{y}-12-31"); s0=max(s0,S); e0=min(e0,E)
        o=run_port(cand,gate,range(30),start=s0,end=e0); yr_med[y]=float(np.median(o["fin"][:,2]))
        print(f"YEAR cell={name} {y} standalone 0.5%: {summ(o,2)} occ={o['occ'].mean():.2f}",flush=True)
    results[name]=dict(full=full,wk=wk,segs=segs,yr=yr_med)
# 多重检验: 10格周t(vs基线毛) Bonferroni/Holm; 另报换手5档族内校正与vs A20配对校正
ps=[]
for name in CELLS:
    ex=results[name]["wk"]-wb_g; tt,pp=stats.ttest_1samp(ex,0); ps.append((name,tt,pp))
order=sorted(ps,key=lambda x:x[2]); m=len(ps)
print(f"MULTITEST m={m} cells vs BASE_gross weekly t: "+" ".join(f"{n}:t={tt:.2f},p={pp:.4f},p_bonf={min(pp*m,1):.4f}" for n,tt,pp in ps))
holm={}; run=0
for i,(n,tt,pp) in enumerate(order):
    run=max(run,min(pp*(m-i),1)); holm[n]=run
print("MULTITEST holm_p: "+" ".join(f"{n}={holm[n]:.4f}" for n,_,_ in ps))
for fam,names in (("TURN5",[f"T{x}" for x in (10,15,20,25,30)]),("AMT5",["A20","A10","A15","A25","A30"]),("ALL10",list(CELLS))):
    pp_=[]
    for n in names:
        tt,pp=stats.ttest_1samp(results[n]["wk"]-results["A20"]["wk"],0) if n!="A20" else (0.0,1.0)
        pp_.append((n,tt,pp))
    m_=len([x for x in pp_ if x[0]!="A20"])
    print(f"MULTITEST_PAIRED_vsA20 fam={fam} m={m_}: "+" ".join(f"{n}:t={tt:.2f},p={pp:.4f},p_bonf={min(pp*m_,1):.4f}" for n,tt,pp in pp_))
    pp2=[(n,)+tuple(stats.ttest_1samp(results[n]["wk"]-wb_g,0)) for n in names]
    print(f"MULTITEST_vsBASE fam={fam} m={len(names)}: "+" ".join(f"{n}:t={tt:.2f},p={pp:.4f},p_bonf={min(pp*len(names),1):.4f}" for n,tt,pp in pp2))
# 邻域平坦度描述(不选最优): 五档0.5%终值中位极差/相对A20或T20
for fam,names,ref in (("TURN",[f"T{x}" for x in (10,15,20,25,30)],"T20"),("AMT",["A10","A15","A20","A25","A30"],"A20")):
    meds={n:float(np.median(results[n]["full"]["fin"][:,2])) for n in names}
    print(f"NBHD fam={fam} med05="+" ".join(f"{n}={meds[n]:.4f}" for n in names)+f" range={max(meds.values())-min(meds.values()):.4f} max_over_ref={max(meds.values())/meds[ref]:.4f} min_over_ref={min(meds.values())/meds[ref]:.4f} ref={ref}={meds[ref]:.4f} (descriptive only, no selection)")
print("TRIALS 10 cells (T10-30 turnover literal + A10-30 amt20 contrast) x3 costs + segments/years standalone + 1 random control 30 seeds; threshold neighbourhood reported in full, NO selection of best; discount: Bonf/Holm over 10 (and 5-per-family); rule family itself from full-sample history (~15000 sets, unverified count carried from 497)")
print("NOTE standalone segment/year=pseudo-OOS (fixed rule, no param fitting, hence no true rolling OOS); thinner-threshold cells have lower occupancy/cash drag, terminal not occupancy-matched (unverified bias direction); turn unit/coverage unverified; slippage beyond cost unverified; Cf split-adjusted only, dividend unverified. Paper only, no orders.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
