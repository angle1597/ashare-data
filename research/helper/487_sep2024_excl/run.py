#!/usr/bin/env python3
"""487 2024年9月极端行情(924)专项: 前后拆分 + 剔除后结论是否成立.

窗口预先定义(事件日锚定, 未按收益搜索/优化):
  A CORE : 2024-09-24..2024-10-08 (924政策日 至 国庆后首个交易日, 6交易日)
  B MONTH: 2024-09-01..2024-09-30 (9月整月, 交易日在内)
两种剔除口径:
  SPLICE(主): 收益拼接剔除 - 冷门逐日MTM对数收益删窗口日后复利(存量持仓在窗口内
    的涨跌也删); 等权对照同法删。W4为1日交易, 交易对数因子按入场日归属删,
    故W4的SPLICE与BLOCK等价(窗口前入场、窗口内离场者保留, 与冷门不对称, 明示)。
  BLOCK(辅): 禁新入场 - 窗口内不新开仓, 存量持仓照常持有/离场(测"靠窗口内开仓"
    还是"靠存量持仓吃行情")。
策略: (1)62冷门干净口径同478/486 (门above[s], t=s+1收盘买, 8槽持10日, 30种子);
      (2)W4冻结同398/420/486 (t-1涨停,t-2无,rp60<=0.5,开盘96-97%买,en+1收盘卖,
      1万整手顺序占用, 2000共享抽)。
对照=472主板等权代理(毛)。两段/逐年为拼接曲线分段增长(非独立起跑, 与478/486
独立起跑口径不同, 明示)。纸面only, 不下单; 滑点/竞价成交未核实。
"""
import os, hashlib, datetime as dt, time, math
import numpy as np, pandas as pd
from scipy import stats
t0=time.time(); W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
print("TRIALS strategies=2 windows=2(A_core,B_month_predefined) excl_methods=2(splice,block) cells=8+ALL_baseline no_window_search")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape; bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=False)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
di={x:i for i,x in enumerate(days)}; yrs=np.array([int(x[:4]) for x in days])
S,E=di["2021-01-04"],di["2026-11-30"]
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} WINDOW {days[S]}..{days[E]}")
WIN={"A_CORE":("2024-09-24","2024-10-08"),"B_MONTH":("2024-09-01","2024-09-30")}
win_idx={}
for k,(a,b) in WIN.items():
    idx=[t for t in range(S,E+1) if a<=days[t]<=b]; win_idx[k]=set(idx)
    print(f"WINDEF {k} {a}..{b} trading_days={len(idx)} {days[idx[0]]}..{days[idx[-1]]}")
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
r20s=np.full_like(C,np.nan); r20s[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan)
with np.errstate(invalid="ignore"): hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20s)&np.isfinite(off60)&(amt20>0)
def pct(x,el):
    P_=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(el[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P_[t,idx]=(o+0.5)/len(idx)
    return P_
pr,pa,po=pct(r20s,elig),pct(amt20,elig),pct(off60,elig)
mask=elig&(pr>0.6)&(pa<=0.2)&(po<=0.2)
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
valid=np.isfinite(C)&(np.abs(R)<=0.25)
elig_b=np.zeros_like(valid); elig_b[1:]=main&valid[:-1]&~ISST[:-1]&(Cf[:-1]>=3)&valid[1:]
cnt=elig_b.sum(1); ew_r=np.where(cnt>0,np.where(elig_b,R,0).sum(1)/np.maximum(cnt,1),0.0); ew_r[0]=0
# EW daily log returns aligned t=S..E (day t return), splice by deleting window days
ew_lr=np.log1p(ew_r[S:E+1]); day_list=list(range(S,E+1))
def splice_stats(lr_by_day, excl_set):
    """lr: (n_draws, ndays) daily log rets for days S..E. Return term/mdd per draw spliced."""
    keep=np.array([t not in excl_set for t in day_list])
    cum=np.cumsum(np.where(keep[None,:],lr_by_day,0.0),axis=1)
    eq=np.exp(cum); term=eq[:,-1]
    mdd=(eq/np.maximum.accumulate(eq,axis=1)-1).min(axis=1)
    return term,mdd,keep
def seg_growth(lr_by_day, excl_set, a, b):
    sel=np.array([(a<=days[t]<=b) and (t not in excl_set) for t in day_list])
    return np.exp(lr_by_day[:,sel].sum(axis=1))
def q3(v): return f"med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f}"
def weekly_from(dates_lr):
    out={}
    for x,v in dates_lr:
        k=dt.date.fromisoformat(x).isocalendar()[:2]; out[k]=out.get(k,0.0)+v
    return out
# EW report: ALL / window-only / pre / post / spliced
for k in ["ALL","A_CORE","B_MONTH"]:
    excl=set() if k=="ALL" else win_idx[k]
    term,mdd,_=splice_stats(ew_lr[None,:],excl)
    s21=seg_growth(ew_lr[None,:],excl,"2021-01-04","2023-12-29")[0]
    s24=seg_growth(ew_lr[None,:],excl,"2024-01-01","2026-11-30")[0]
    y24=seg_growth(ew_lr[None,:],excl,"2024-01-01","2024-12-31")[0]
    print(f"EW {k} term={term[0]:.4f} mdd={mdd[0]:.4f} seg21-23={s21:.4f} seg24-26={s24:.4f} y2024={y24:.4f}")
for k,(a,b) in WIN.items():
    w=np.exp(ew_lr[[i for i,t in enumerate(day_list) if t in win_idx[k]]].sum())
    pre=np.exp(ew_lr[[i for i,t in enumerate(day_list) if days[t]<a]].sum())
    post=np.exp(ew_lr[[i for i,t in enumerate(day_list) if days[t]>b]].sum())
    print(f"EW_SPLIT {k} pre(<{a})={pre:.4f} window={w:.4f} post(>{b})={post:.4f} check_prod={pre*w*post:.4f}")
# ================= COLD =================
cand=[None]*T
for t in range(S,E):
    if above[t-1]:
        idx=np.where(mask[t-1]&traded[t]&~luS[t])[0]
        if len(idx): cand[t]=idx
print(f"COLD_FUNNEL cand_total={sum(len(c) for c in cand if c is not None)} entry_days={sum(c is not None for c in cand)} "
      + " ".join(f"{k}_entry_days={sum(1 for t in win_idx[k] if cand[t] is not None)} {k}_cand={sum(len(cand[t]) for t in win_idx[k] if cand[t] is not None)}" for k in WIN))
def run_cold(block_set=set(),seeds=range(30),K=8,Hd=10):
    costs=np.array([0.0025,0.005,0.01]); nc=3
    fin=np.zeros((30,nc)); mdd=np.zeros_like(fin); ntr=np.zeros(30); curves=[]; ent_win={k:np.zeros(30) for k in WIN}; occ_win={k:np.zeros(30) for k in WIN}
    for si,seed in enumerate(seeds):
        rng=np.random.default_rng(seed); cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq=np.zeros((E-S+1,nc)); tl=0
        for t in range(S,E+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==E):
                    cap[j]*=(P[t,i]/P[ent[j],i]-costs); tl+=1; hold[j]=-1
            if t<E and t not in block_set and above[t-1] and cand[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0); cl=[int(i) for i in cand[t] if i not in held]
                    if cl:
                        pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                        for j,i in zip(free,pick):
                            hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
                            for k in WIN:
                                if t in win_idx[k]: ent_win[k][si]+=1
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-S]=v.sum(0)
            for k in WIN:
                if t in win_idx[k]: occ_win[k][si]+=sum(1 for h in hold if h>=0)
        fin[si]=eq[-1]; mdd[si]=(eq/np.maximum.accumulate(eq,0)-1).min(0); curves.append(eq); ntr[si]=tl
    return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves),ent_win=ent_win,occ_win=occ_win)
def cold_daily_lr(curves,ci):
    # daily log ret for day t=S..E; day S ret=0 (entry at S close)
    eq=curves[:,:,ci]; lr=np.zeros_like(eq); lr[:,1:]=np.diff(np.log(np.maximum(eq,1e-12)),axis=1); return lr
def weekly_t(strat_lr_mean, excl_set):
    # days S+1..E, delete window days, aggregate ISO weeks (partial weeks kept)
    pairs=[(days[t],strat_lr_mean[t-S]) for t in range(S+1,E+1) if t not in excl_set]
    pairs_b=[(days[t],ew_lr[t-S]) for t in range(S+1,E+1) if t not in excl_set]
    wk=weekly_from(pairs); wb=weekly_from(pairs_b); keys=sorted(wk)
    ex=np.array([wk[k]-wb[k] for k in keys]); tt,pp=stats.ttest_1samp(ex,0)
    out=f"n_weeks={len(keys)} excess_mean={ex.mean()*100:+.4f}% t={tt:+.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}"
    for lab,ys in (("2021-23",(2021,2022,2023)),("2024-26",(2024,2025,2026))):
        sel=np.array([k[0] in ys for k in keys]); tt2,pp2=stats.ttest_1samp(ex[sel],0)
        out+=f" | {lab} n={int(sel.sum())} ex={ex[sel].mean()*100:+.4f}% t={tt2:+.2f} p={pp2:.4f}"
    return out
cold_all=run_cold()
arms_cold={"ALL":(cold_all,set())}
for k in WIN: arms_cold[f"BLOCK_{k}"]=(run_cold(block_set=win_idx[k]),win_idx[k])
for name,(o,excl) in arms_cold.items():
    print(f"COLD_ARM {name} ntr_med={np.median(o['ntr']):.0f} "+" ".join(
        f"fin{c} {q3(o['fin'][:,i])}" for i,c in enumerate(['0.25%','0.5%','1%']))+f" MDDmed05={np.median(o['mdd'][:,1]):.4f}",flush=True)
    lr=cold_daily_lr(o['curves'],1)
    print(f"COLD_WEEKLY {name}@0.5% vs EWgross(full,block-curve) "+weekly_t(lr.mean(0),set()))
    print(f"COLD_ENTRIES_IN_WIN {name} "+" ".join(f"{k} entries_med={np.median(o['ent_win'][k]):.0f} entries_max={o['ent_win'][k].max():.0f} occ_daysum_med={np.median(o['occ_win'][k]):.0f}" for k in WIN))
    # segment/year spliced growth at 0.5% (for BLOCK, curve already excludes entries; excl=set for growth)
    exg=set()
    print(f"COLD_SEG {name} 21-23 {q3(seg_growth(lr,exg,'2021-01-04','2023-12-29'))} 24-26 {q3(seg_growth(lr,exg,'2024-01-01','2026-11-30'))} "
          +" ".join(f"y{y}={np.median(seg_growth(lr,exg,f'{y}-01-01',f'{y}-12-31')):.4f}" for y in range(2021,2027)))
# SPLICE arms from ALL curves
for k in WIN:
    excl=win_idx[k]
    for ci,c in enumerate(['0.25%','0.5%','1%']):
        lr=cold_daily_lr(cold_all['curves'],ci); term,mdd,_=splice_stats(lr,excl)
        print(f"COLD_SPLICE {k} cost={c} term {q3(term)} MDDmed={np.median(mdd):.4f}")
    lr=cold_daily_lr(cold_all['curves'],1)
    print(f"COLD_WEEKLY SPLICE_{k}@0.5% vs EWgross(same-excl) "+weekly_t(lr.mean(0),excl))
    print(f"COLD_SEG SPLICE_{k} 21-23 {q3(seg_growth(lr,excl,'2021-01-04','2023-12-29'))} 24-26 {q3(seg_growth(lr,excl,'2024-01-01','2026-11-30'))} "
          +" ".join(f"y{y}={np.median(seg_growth(lr,excl,f'{y}-01-01',f'{y}-12-31')):.4f}" for y in range(2021,2027)))
    a,b=WIN[k]
    print(f"COLD_SPLIT {k}@0.5% pre {q3(seg_growth(lr,set(),'2021-01-04',str(dt.date.fromisoformat(a)-dt.timedelta(days=1))))} "
          f"window {q3(seg_growth(lr,set(),a,b))} post {q3(seg_growth(lr,set(),str(dt.date.fromisoformat(b)+dt.timedelta(days=1)),'2026-11-30'))}")
# cold event layer: entry-day candidate mean 10d ret, in vs out of window
ev=[]
for t in range(S,E-10):
    if cand[t] is not None and len(cand[t]):
        r=P[t+10,cand[t]]/P[t,cand[t]]-1; ev.append((t,r.mean(),len(cand[t])))
def event_report(name,vals):
    r=np.array(vals)
    if len(r)<2: print(f"EVENT {name} n={len(r)} mean_gross={r.mean() if len(r) else float('nan'):+.4f}"); return r
    tt=(r.mean()-0.005)/(r.std(ddof=1)/math.sqrt(len(r))); pp=2*stats.t.sf(abs(tt),len(r)-1)
    print(f"EVENT {name} n={len(r)} mean_gross={r.mean():+.4f} median={np.median(r):+.4f} win={np.mean(r>0):.3f} mean_net05={r.mean()-0.005:+.4f} t_net05={tt:+.2f} p={pp:.4f} sd={r.std(ddof=1):.4f}")
    return r
event_report("COLD_ALL_daymean",[v for t,v,n in ev])
for k in WIN:
    event_report(f"COLD_IN_{k}",[v for t,v,n in ev if t in win_idx[k]])
    event_report(f"COLD_OUT_{k}",[v for t,v,n in ev if t not in win_idx[k]])
# ================= W4 =================
LU=valid&(R>=0.095)
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().to_numpy(); L60=pd.DataFrame(L).rolling(60,min_periods=1).min().to_numpy()
H60[:60]=np.nan; L60[:60]=np.nan
with np.errstate(invalid="ignore",divide="ignore"): rp60=(Cf-L60)/(H60-L60)
SIG={}
for t in range(max(2,S),E):
    a=LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5)
    candw=np.where(a)[0]
    if len(candw):
        op=O[t,candw]/Cf[t-1,candw]; keep=candw[(op>=0.96)&(op<=0.97)]
        if len(keep): SIG[t]=keep.astype(int)
print(f"W4_FUNNEL signals={sum(len(v) for v in SIG.values())} days={len(SIG)} "
      +" ".join(f"{k}_signals={sum(len(SIG[t]) for t in SIG if t in win_idx[k])} {k}_days={sum(1 for t in SIG if t in win_idx[k])}" for k in WIN)
      +f" sig_dates_in_A={[days[t] for t in sorted(SIG) if t in win_idx['A_CORE']]} sig_dates_in_B={[days[t] for t in sorted(SIG) if t in win_idx['B_MONTH']]}")
def prep(cbd):
    out={}
    for en,idx in cbd.items():
        idx=np.asarray(idx,int); x=np.full(len(idx),en+1,int)
        for _ in range(T):
            xc=np.minimum(x,T-1); badx=(x<T)&(~np.isfinite(C[xc,idx])|(valid[xc,idx]&(R[xc,idx]<=-0.095)))
            if not badx.any(): break
            x=np.where(badx,x+1,x)
        ok=(x<T)&np.isfinite(C[np.minimum(x,T-1),idx])&(x>en); xc=np.minimum(x,T-1)
        r=np.where(ok,C[xc,idx]/O[en,idx]-1,0.0); p=O[en,idx]
        sh=np.where(np.isfinite(p)&(p>0),(10000.0//(np.where(p>0,p,np.nan)*100))*100,0)
        f=np.where(sh>0,sh*p/10000.0,0.0); out[en]=(x,r,f,ok)
    return out
PREP=prep(SIG)
event_report("W4_ALL",[float(PREP[t][1][k]) for t in sorted(SIG) for k in range(len(SIG[t])) if PREP[t][3][k]])
for k in WIN:
    event_report(f"W4_IN_{k}",[float(PREP[t][1][j]) for t in sorted(SIG) if t in win_idx[k] for j in range(len(SIG[t])) if PREP[t][3][j]])
    event_report(f"W4_OUT_{k}",[float(PREP[t][1][j]) for t in sorted(SIG) if t not in win_idx[k] for j in range(len(SIG[t])) if PREP[t][3][j]])
NSIM=2000; COSTS=np.array([0.0025,0.005,0.01])
wk_key={t:dt.date.fromisoformat(days[t]).isocalendar()[:2] for t in range(S,E+1)}
weeks=sorted(set(wk_key.values())); wk_idx={k:i for i,k in enumerate(weeks)}; NW=len(weeks)
wk_year=np.array([k[0] for k in weeks])
def ew_weekly(excl):
    pairs=[(days[t],ew_lr[t-S]) for t in range(S,E+1) if t not in excl]
    wk=weekly_from(pairs); return np.array([wk.get(k,0.0) for k in weeks])
ARMS=["ALL","EXCL_A_CORE","EXCL_B_MONTH"]  # W4 splice(block)=entry exclusion
def sim_w4():
    rng=np.random.default_rng(487001)
    arms={k:dict(free=np.full(NSIM,S,int),logterm=np.zeros((NSIM,3)),eq=np.ones((NSIM,3)),peak=np.ones((NSIM,3)),
                 mdd=np.zeros((NSIM,3)),ntr=np.zeros(NSIM,int),wk=np.zeros((NSIM,NW,3)),
                 bucket={b:np.zeros((NSIM,3)) for b in ["preA","inA","inB_only","postA","y21_23","y24_26"]+
                         [f"y{y}" for y in range(2021,2027)]}) for k in ARMS}
    for en in sorted(SIG):
        idx=SIG[en]; x,r,f,ok=PREP[en]; j=rng.integers(len(idx),size=NSIM)
        for k in ARMS:
            if k=="EXCL_A_CORE" and en in win_idx["A_CORE"]: continue
            if k=="EXCL_B_MONTH" and en in win_idx["B_MONTH"]: continue
            A=arms[k]; active=(en>=A['free'])&ok[j]
            if not active.any(): continue
            A['free']=np.where(active,x[j]+1,A['free']); rec=active&(f[j]>0)
            if rec.any():
                fac=np.where(rec[:,None],1+f[j][:,None]*(r[j][:,None]-COSTS[None,:]),1.0)
                lf=np.log(fac); A['logterm']+=lf; A['eq']*=fac
                A['peak']=np.maximum(A['peak'],A['eq']); A['mdd']=np.minimum(A['mdd'],A['eq']/A['peak']-1)
                A['ntr']+=rec; A['wk'][:,wk_idx[wk_key[en]],:]+=lf
                bk=[]
                if days[en]<"2024-09-24": bk.append("preA")
                if en in win_idx["A_CORE"]: bk.append("inA")
                if en in win_idx["B_MONTH"] and en not in win_idx["A_CORE"]: bk.append("inB_only")
                if days[en]>"2024-10-08": bk.append("postA")
                bk.append("y21_23" if yrs[en]<=2023 else "y24_26"); bk.append(f"y{yrs[en]}")
                for b in bk: A['bucket'][b]+=lf
    return arms
res=sim_w4()
def tstats(diff): return diff.mean(1)/(diff.std(1,ddof=1)/math.sqrt(diff.shape[1]))
for arm in ARMS:
    A=res[arm]; term=np.exp(A['logterm'])
    print(f"W4_ARM {arm} ntr_med={np.median(A['ntr']):.0f} "+" ".join(
        f"fin{c} {q3(term[:,i])}" for i,c in enumerate(['0.25%','0.5%','1%']))+f" MDDmed05={np.median(A['mdd'][:,1]):.4f}")
    excl=set() if arm=="ALL" else win_idx[arm.replace("EXCL_","")]
    ew_wk=ew_weekly(excl)
    for lab,maskw in (("FULL",np.ones(NW,bool)),("2021-23",np.isin(wk_year,[2021,2022,2023])),("2024-26",np.isin(wk_year,[2024,2025,2026]))):
        diff=A['wk'][:,maskw,1]-ew_wk[maskw][None,:]; ts=tstats(diff)
        print(f"W4_WEEKLY {arm} {lab} weeks={int(maskw.sum())} excess_wk_med={np.median(diff.mean(1)):+.5f} t_med={np.median(ts):+.2f} share_t>2={np.mean(ts>2):.3f}")
    print(f"W4_SEG {arm}@0.5% 21-23 {q3(np.exp(A['bucket']['y21_23'][:,1]))} 24-26 {q3(np.exp(A['bucket']['y24_26'][:,1]))} "
          +" ".join(f"y{y}={np.median(np.exp(A['bucket'][f'y{y}'][:,1])):.4f}" for y in range(2021,2027)))
A=res["ALL"]
print(f"W4_SPLIT ALL@0.5% preA {q3(np.exp(A['bucket']['preA'][:,1]))} inA {q3(np.exp(A['bucket']['inA'][:,1]))} "
      f"inB_only {q3(np.exp(A['bucket']['inB_only'][:,1]))} postA {q3(np.exp(A['bucket']['postA'][:,1]))}")
print("NOTE windows predefined by event date, not return-searched; cold splice deletes MTM incl. pre-existing holdings, "
      "W4 excl deletes by entry date (pre-window entries exiting in window kept) - asymmetry stated; segment/year = spliced-curve "
      "growth, not standalone rerun (differs from 478/486); EW gross proxy, real index unverified; slippage/auction fill unverified; "
      f"cold event t+10 approx, overlap inflates t. Elapsed {time.time()-t0:.0f}s Paper only.")
print("DONE")
