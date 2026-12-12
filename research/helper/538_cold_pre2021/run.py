"""538 冷门池样本外压力 2018-2020: 独立复核 P3 冷门0.8883 + 补齐 P2 固定表.
口径 = 536 A1 / 497 基线冻结规则, 零新参数:
 elig=主板&traded&nhist>=120&Cf>=3&~PIT isST&bad60==0&有限r20/off60&amt20>0
 mask=elig & pct(r20)>0.6 & pct(off60)<=0.2 & pct(amt20)<=0.2 (分位在 elig 内)
 门 above[s]=主板等权水平[s]>MA20[s]; 信号 s=t-1, t 收盘买(跳封涨停/停牌),
 持10日收盘卖(封跌停/停牌顺延, 窗末强制), 8槽等权随机抽 种子0..29.
数据: 9y 面板 cache_full5_9y + bs_aligned_9y (同 P3). 先审计覆盖再跑.
对照: 472 PIT 主板等权(毛+月换手成本) + 简单主板日均等权(P3口径) + 随机 elig(种子1000..1029).
诚实标注: 规则在 2021-26 选出, 2018-20 未参与选参=伪OOS中较干净一段,
 但宇宙名单与2021后同源, 2018-20退市覆盖/幸存者偏差未核实. 纸面, 不下单."""
import os, hashlib, datetime as dt, time
import numpy as np, pandas as pd
from scipy import stats
t0=time.time()
W=os.path.expanduser("~/workspace/18w-work")
FILES=(f"{W}/data/cache_full5_9y.npz", f"{W}/bs_aligned_9y.npz", f"{W}/data/cache_full5_v2.npz")
for f in FILES:
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
d=np.load(FILES[0],allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape
bs=np.load(FILES[1],allow_pickle=False); assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL9Y T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
# 宇宙同源性: 与 v2 面板 syms 对比
d2=np.load(FILES[2],allow_pickle=False); syms2=[str(s) for s in d2["syms"]]; days2=[str(x)[:10] for x in d2["days"]]
print(f"UNIVERSE v2_panel {days2[0]}..{days2[-1]} N={len(syms2)} syms_identical_order={syms==syms2} "
      f"only9y={len(set(syms)-set(syms2))} onlyv2={len(set(syms2)-set(syms))}")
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
mask=elig&(pr>0.6)&(po<=0.2)&(pa<=0.2)
P=np.cumprod(1+Rc,axis=0)
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
di={x:i for i,x in enumerate(days)}
S,E=di["2018-01-02"],max(i for i,x in enumerate(days) if x<="2020-12-31")
print(f"WINDOW {days[S]}..{days[E]} ndays={E-S+1}")
# ---- 覆盖审计 ----
yrs=np.array([int(x[:4]) for x in days])
for y in (2018,2019,2020,2021):
    sel=(yrs==y)
    print(f"COVER y={y} ndays={int(sel.sum())} main_traded_per_day={traded[sel][:,main].sum(1).mean():.1f} "
          f"main_ST_per_day={(ISST[sel]&main).sum(1).mean():.1f} elig_per_day={elig[sel].sum(1).mean():.1f} "
          f"elig_min={elig[sel].sum(1).min()} mask_per_day={mask[sel].sum(1).mean():.2f} "
          f"gate_above_days={int(above[sel].sum())}/{int(sel.sum())}")
first_elig_day=next((days[t] for t in range(T) if elig[t].sum()>=300),None)
first_mask_day=next((days[t] for t in range(T) if mask[t].sum()>0),None)
print(f"COVER first_elig>=300_day={first_elig_day} first_mask_day={first_mask_day} "
      f"(nhist>=120暖机: 面板2018-01-02起, 此前无2017数据, 2018H1基本无信号)")
# 每只主板首/末成交
first_tr=np.where(traded.any(0),np.argmax(traded,0),-1)
last_tr=np.where(traded.any(0),T-1-np.argmax(traded[::-1],0),-1)
mb=np.where(main)[0]
for lab,cond in (("first_trade_2018H1_or_earlier_inpanel",first_tr[mb]<=max(i for i,x in enumerate(days) if x<="2018-06-30")),
                 ("first_trade_after_2020",first_tr[mb]>E),
                 ("first_trade_2019_2020",(first_tr[mb]>max(i for i,x in enumerate(days) if x<="2018-12-31"))&(first_tr[mb]<=E)),
                 ("last_trade_before_2021",(last_tr[mb]>=0)&(last_tr[mb]<=E)),
                 ("last_trade_2018_2020_and_traded_then",(last_tr[mb]>=S)&(last_tr[mb]<=E)),
                 ("never_traded",first_tr[mb]<0)):
    print(f"UNIVERSE main {lab}={int(cond.sum())}/{int(main.sum())}")
gone_pre=main&(last_tr>=S)&(last_tr<=E)
print(f"DELIST_PROXY main_last_trade_in_2018_2020={int(gone_pre.sum())} (退市/长停未区分, 未核实; "
      f"若宇宙为2021后名单回溯, 2018-20已退市且不在名单者完全缺失, 数量未核实)")
# isST 覆盖: ST 股数逐年首末日
for y in (2018,2019,2020):
    idx=np.where(yrs==y)[0]
    print(f"ISST y={y} main_ST_first={int((ISST[idx[0]]&main).sum())} last={int((ISST[idx[-1]]&main).sum())} "
          f"any_ST_main_syms={int((ISST[idx][:,main].any(0)).sum())}")
def make_cand(mk,a,b):
    cand=[None]*T; skip=0; denom=0
    for t in range(max(a,1),b):
        if above[t-1]:
            bb=mk[t-1]&traded[t]; denom+=int(bb.sum())
            idx=np.where(bb&~luS[t])[0]; skip+=int(bb.sum()-len(idx))
            if len(idx): cand[t]=idx
    return cand,denom,skip
cand,denom,skip=make_cand(mask,S,E)
cand_rand=[None]*T
for t in range(max(S,1),E):
    if above[t-1]:
        ridx=np.where(elig[t-1]&traded[t]&~luS[t])[0]
        if len(ridx): cand_rand[t]=ridx
tot=sum(len(c) for c in cand if c is not None)
first_entry=next((days[t] for t in range(S,E) if cand[t] is not None),None)
print(f"FUNNEL elig_signal_stockdays={int(elig[S:E-1].sum())} per_day={elig[S:E-1].sum()/(E-S-1):.1f} "
      f"mask={int(mask[S:E-1].sum())} per_day={mask[S:E-1].sum()/(E-S-1):.2f} "
      f"gate_open_signal_days={int(above[S:E-1].sum())}/{E-S-1} clean_cand={tot} denom={denom} skip_sealed={skip} "
      f"skip_rate={skip/max(denom,1):.4f} first_entry_day={first_entry} "
      f"cand_from_gone_pre2021={sum(int(gone_pre[c].sum()) for c in cand if c is not None)}")
def run_port(cand_,seeds,start,end,K=8,Hd=10,costs=(0.0,0.0025,0.005,0.01)):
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
        curves.append(eq); ntr[si]=tl
    return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves),occ=occ)
COSTS=["0%","0.25%","0.5%","1%"]
def summ(o,ci):
    f=o["fin"][:,ci]
    return (f"med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.4f} ntr_med={int(np.median(o['ntr']))} ntr_seed0={int(o['ntr'][0])}")
def seg_bounds(a,b):
    return di[next(x for x in days if x>=a)], max(i for i,x in enumerate(days) if x<=b)
# 472 基线 (同536, 窗口换2018-20)
valid=np.isfinite(C)&(np.abs(R)<=0.25)
elig_b=np.zeros_like(valid); elig_b[1:]=main&valid[:-1]&~ISST[:-1]&(Cf[:-1]>=3)&valid[1:]
cnt=elig_b.sum(1)
r_b=np.where(cnt>0,np.where(elig_b,R,0).sum(1)/np.maximum(cnt,1),0.0)
def base_curve(rate,start=S,end=E):
    months={}
    for t in range(start,end):
        idx=np.where(elig_b[t])[0]; nxt=np.where(elig_b[t+1])[0]
        if len(idx)==0 or len(nxt)==0: continue
        w=np.zeros(N); w[idx]=(1.0/len(idx))*(1+R[t,idx])/(1+r_b[t])
        tgt=np.zeros(N); tgt[nxt]=1.0/len(nxt)
        months[days[t][:7]]=months.get(days[t][:7],0.0)+0.5*np.abs(w-tgt).sum()
    eq=np.ones(end-start+1); v=1.0
    for i,t in enumerate(range(start,end+1)):
        v*=(1+r_b[t])
        if t==end or days[t+1][:7]!=days[t][:7]: v*=(1-rate*months.get(days[t][:7],0.0))
        eq[i]=v
    return eq
for rate,lab in ((0.0,"gross"),(0.0025,"0.25%"),(0.005,"0.5%"),(0.01,"1%")):
    eq=base_curve(rate); pk=np.maximum.accumulate(eq)
    s1=eq[di["2019-12-31"]-S]
    yr=" ".join(f"y{y}={np.prod(1+r_b[(yrs==y)&(np.arange(T)>=S)&(np.arange(T)<=E)]):.4f}" for y in (2018,2019,2020)) if rate==0 else ""
    print(f"BASE472 cost={lab} term={eq[-1]:.4f} mdd={(eq/pk-1).min():.4f} seg18-19={s1:.4f} seg2020={eq[-1]/s1:.4f} {yr}")
# 简单主板日均等权 (P3 对照口径复核)
ew=np.concatenate([[1.0],np.cumprod(1+mret[S+1:E+1])]); pk=np.maximum.accumulate(ew)
print(f"EW_SIMPLE_MAIN gross term={ew[-1]:.4f} mdd={(ew/pk-1).min():.4f} (P3报0.9571)")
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
wb_g=np.array(list(weekly(dd,np.diff(np.log(base_curve(0.0)))).values()))
def tline(label,ex):
    tt,pp=stats.ttest_1samp(ex,0)
    print(f"{label}: n={len(ex)} excess_mean={ex.mean()*100:.4f}% excess_std={ex.std(ddof=1)*100:.4f}% t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")
rand=run_port(cand_rand,range(1000,1030),S,E)
for ci,c in enumerate(COSTS):
    print(f"FULL RANDOM_ELIG cost={c}: {summ(rand,ci)} occ_mean={rand['occ'].mean():.2f}",flush=True)
wk_rand=wk_seedmean(rand["curves"][:,:,2])
full=run_port(cand,range(30),S,E)
for ci,c in enumerate(COSTS):
    print(f"FULL COLD_A1 cost={c}: {summ(full,ci)} occ_mean={full['occ'].mean():.2f}",flush=True)
print("P3_CHECK P3冷门终值中位@0.25/0.5/1%=0.9724/0.8883/0.7410 p10/p90@0.5%=0.8126/0.9467 mdd=-0.2819 ntr_seed0=295")
wk=wk_seedmean(full["curves"][:,:,2])
tline("WEEKLY COLD@0.5% vs BASE472_gross",wk-wb_g)
tline("WEEKLY COLD@0.5% vs RANDOM_0.5%",wk-wk_rand)
for seg,a,b in (("2018-19","2018-01-02","2019-12-31"),("2020","2020-01-01","2020-12-31")):
    s0,e0=seg_bounds(a,b); o=run_port(cand,range(30),s0,e0)
    print(f"SEGMENT COLD {seg} {days[s0]}..{days[e0]} standalone: "+" | ".join(f"{c} {summ(o,ci)}" for ci,c in enumerate(COSTS))+f" occ={o['occ'].mean():.2f}",flush=True)
    r_=run_port(cand_rand,range(1000,1030),s0,e0)
    print(f"SEGMENT RANDOM {seg} standalone 0.5%: {summ(r_,2)} occ={r_['occ'].mean():.2f}",flush=True)
    be=base_curve(0.0,s0,e0); print(f"SEGMENT BASE472 {seg} gross term={be[-1]:.4f}")
for y in (2018,2019,2020):
    s0,e0=seg_bounds(f"{y}-01-01",f"{y}-12-31"); s0=max(s0,S); e0=min(e0,E)
    o=run_port(cand,range(30),s0,e0)
    print(f"YEAR COLD {y} {days[s0]}..{days[e0]} standalone: "+" | ".join(f"{c} {summ(o,ci)}" for ci,c in enumerate(COSTS))+f" occ={o['occ'].mean():.2f}",flush=True)
    r_=run_port(cand_rand,range(1000,1030),s0,e0)
    print(f"YEAR RANDOM {y} standalone 0.5%: {summ(r_,2)}",flush=True)
    be=base_curve(0.0,s0,e0); print(f"YEAR BASE472 {y} gross term={be[-1]:.4f}")
print("TRIALS 1 frozen rule x4 costs + 2 segments + 3 years standalone + 1 random control 30 seeds + 2 EW controls; 0 new parameter sets searched in this item (rule family historically ~15000 sets, unverified count carried from 497/536)")
print("NOTE pseudo-OOS: rule selected on 2021-26, 2018-20 not used in selection; universe syms identical to v2 panel (2021-era list backfilled, survivorship/delisted coverage 2018-20 unverified, bias likely optimistic); panel starts 2018-01-02 with no 2017 warmup so nhist>=120 truncates 2018H1; slippage beyond cost unverified; Cf split-adjusted only, dividend unverified. Paper only, no orders.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
