#!/usr/bin/env python3
"""486 市场状态分层: 主板等权代理指数(原指数/沪深300本地无序列,等价性未核实)
20日涨跌分牛(ret20>+3%)/熊(<-3%)/震荡(居中), 波动率vol20按扩张窗PIT中位分高/低.
状态只用信号日d收盘及以前: ret20=idx[d]/idx[d-20]-1, vol20=std(ew_r[d-19..d]).
策略: (1)62冷门干净口径同478 (门above[s], t=s+1收盘买, 8槽持10日, 30种子);
      (2)W4冻结同398/420 (t-1涨停,t-2无,rp60<=0.5,开盘96-97%买,en+1收盘卖,1万整手顺序).
每策略6臂: ALL/BULL/BEAR/RANGE/HIVOL/LOVOL (状态臂只在该状态入场).
阈值+-3%为本项预先写死圆整值未搜索; 但状态想法后于策略选出, 非纯净OOS.
事件层: 冷门按入场日候选均值(日为单位,10日收益-0.5%); W4按信号笔.
多重检验主族=10个状态格事件净均值. 纸面only."""
import os, hashlib, datetime as dt, time, math
import numpy as np, pandas as pd
from scipy import stats
t0=time.time(); W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
print("TRIALS arms=6x2strategies regime_cells=10 event_family=10 bonf_alpha=0.005 thresholds_fixed_not_searched")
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
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<= -0.095)&(Cf<=Lf*1.001)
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
# ---- EW proxy index (472 elig_b) + regime at signal day d (PIT, <=d) ----
valid=np.isfinite(C)&(np.abs(R)<=0.25)
elig_b=np.zeros_like(valid); elig_b[1:]=main&valid[:-1]&~ISST[:-1]&(Cf[:-1]>=3)&valid[1:]
cnt=elig_b.sum(1); ew_r=np.where(cnt>0,np.where(elig_b,R,0).sum(1)/np.maximum(cnt,1),0.0); ew_r[0]=0
ew_idx=np.cumprod(1+ew_r)
ret20=np.full(T,np.nan); vol20=np.full(T,np.nan)
for dd_ in range(20,T):
    ret20[dd_]=ew_idx[dd_]/ew_idx[dd_-20]-1
    vol20[dd_]=np.std(ew_r[dd_-19:dd_+1],ddof=1)
# expanding PIT vol median over signal days from S-1, >=250 prior obs
vol_hi=np.zeros(T,bool); vol_ok=np.zeros(T,bool); hist=[]
for dd_ in range(S-1,E):
    if len(hist)>=250:
        vol_ok[dd_]=True; vol_hi[dd_]=vol20[dd_]>np.median(hist)
    hist.append(vol20[dd_])
def regime(dd_):
    if ret20[dd_]>0.03: return "BULL"
    if ret20[dd_]<-0.03: return "BEAR"
    return "RANGE"
ARMS=["ALL","BULL","BEAR","RANGE","HIVOL","LOVOL"]
def arm_ok(arm,dd_):
    if arm=="ALL": return True
    if arm in ("BULL","BEAR","RANGE"): return regime(dd_)==arm
    if not vol_ok[dd_]: return False
    return vol_hi[dd_] if arm=="HIVOL" else not vol_hi[dd_]
sig_days=list(range(S-1,E-1))
for a in ARMS[1:]:
    print(f"REGIME_DAYS {a} signal_days={sum(arm_ok(a,x) for x in sig_days)}/{len(sig_days)} share={np.mean([arm_ok(a,x) for x in sig_days]):.3f}")
print(f"REGIME_DIST ret20 mean={np.nanmean(ret20[sig_days]):+.4f} sd={np.nanstd(ret20[sig_days]):.4f} vol20 mean={np.nanmean(vol20[sig_days]):.4f} corr={np.corrcoef(ret20[sig_days],vol20[sig_days])[0,1]:+.3f} vol_unassigned_first250")
print("PROXY_NOTE 主板等权代理指数, 原指数(上证/沪深300)本地无序列未核实, 等价性未核实")
# baseline curve gross (472, excl first day align in weekly)
def base_eq():
    eq=np.ones(E-S+1); v=1.0
    for i,t in enumerate(range(S,E+1)):
        v*=1+ew_r[t]; eq[i]=v
    return eq
beq=base_eq(); print(f"BASE_EW gross term={beq[-1]:.4f} mdd={(beq/np.maximum.accumulate(beq)-1).min():.4f} excl_first={beq[-1]/beq[0]:.4f}")
# ================= COLD =================
cand=[None]*T
for t in range(S,E):
    if above[t-1]:
        idx=np.where(mask[t-1]&traded[t]&~luS[t])[0]
        if len(idx): cand[t]=idx
print(f"COLD_FUNNEL cand_total={sum(len(c) for c in cand if c is not None)} entry_days={sum(c is not None for c in cand)}")
def run_cold(arm,start=S,end=E,seeds=range(30),K=8,Hd=10):
    costs=np.array([0.0025,0.005,0.01]); nc=3
    fin=np.zeros((len(list(seeds)),nc)); mdd=np.zeros_like(fin); ntr=np.zeros(len(fin)); curves=[]
    for si,seed in enumerate(seeds):
        rng=np.random.default_rng(seed); cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq=np.zeros((end-start+1,nc)); tl=0
        for t in range(start,end+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    cap[j]*=(P[t,i]/P[ent[j],i]-costs); tl+=1; hold[j]=-1
            if t<end and above[t-1] and cand[t] is not None and arm_ok(arm,t-1):
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0); cl=[int(i) for i in cand[t] if i not in held]
                    if cl:
                        pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                        for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-start]=v.sum(0)
        fin[si]=eq[-1]; mdd[si]=(eq/np.maximum.accumulate(eq,0)-1).min(0); curves.append(eq); ntr[si]=tl
    return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves))
def q3(v): return f"med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f}"
def weekly_log(dates,lr):
    out={}
    for x,v in zip(dates,lr):
        k=dt.date.fromisoformat(x).isocalendar()[:2]; out[k]=out.get(k,0.0)+v
    return out
ddates=days[S+1:E+1]; base_wk=np.array(list(weekly_log(ddates,np.diff(np.log(beq))).values()))
wk_keys=list(weekly_log(ddates,np.diff(np.log(beq))).keys())
cold={}
for arm in ARMS:
    o=run_cold(arm); cold[arm]=o
    print(f"COLD_ARM {arm} ntr_med={np.median(o['ntr']):.0f} "+" ".join(f"fin{c} {q3(o['fin'][:,i])}" for i,c in enumerate(['0.25%','0.5%','1%']))+f" MDDmed05={np.median(o['mdd'][:,1]):.4f}",flush=True)
    lr=np.diff(np.log(np.maximum(o['curves'][:,:,1],1e-12)),axis=1)
    wk=np.array([list(weekly_log(ddates,lr[i]).values()) for i in range(lr.shape[0])]).mean(0)
    for lab,sel in (("FULL",np.ones(len(wk),bool)),("2021-23",np.array([k[0] in (2021,2022,2023) for k in wk_keys])),("2024-26",np.array([k[0] in (2024,2025,2026) for k in wk_keys]))):
        ex=wk[sel]-base_wk[sel]; tt,pp=stats.ttest_1samp(ex,0)
        print(f"COLD_WEEKLY {arm} {lab} n={int(sel.sum())} excess_mean={ex.mean()*100:+.4f}% t={tt:+.2f} p={pp:.4f} win={int((ex>0).sum())}/{int(sel.sum())}")
    if arm!="ALL":
        lrA=np.diff(np.log(np.maximum(cold['ALL']['curves'][:,:,1],1e-12)),axis=1)
        wkA=np.array([list(weekly_log(ddates,lrA[i]).values()) for i in range(lrA.shape[0])]).mean(0)
        ex=wk-wkA; tt,pp=stats.ttest_1samp(ex,0)
        print(f"COLD_PAIRED {arm}_MINUS_ALL wk_excess_mean={ex.mean()*100:+.4f}% t={tt:+.2f} p={pp:.4f} share_seeds_term05_gt_ALL={np.mean(o['fin'][:,1]>cold['ALL']['fin'][:,1]):.3f}")
for lab,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
    s0=di[next(x for x in days if x>=a)]; e0=max(i for i,x in enumerate(days) if x<=b)
    for arm in ARMS:
        o=run_cold(arm,start=s0,end=e0)
        print(f"COLD_SEG {lab} {arm} fin05 {q3(o['fin'][:,1])} ntr_med={np.median(o['ntr']):.0f} MDDmed05={np.median(o['mdd'][:,1]):.4f}")
for y in range(2021,2027):
    s0=S if y==2021 else di[next(x for x in days if x>=f"{y}-01-01")]
    e0=E if y==2026 else max(i for i,x in enumerate(days) if x<=f"{y}-12-31")
    parts=[]
    for arm in ARMS:
        o=run_cold(arm,start=s0,end=e0); parts.append(f"{arm}={np.median(o['fin'][:,1]):.4f}(ntr{np.median(o['ntr']):.0f})")
    print(f"COLD_YEAR {y} fin05med "+" ".join(parts),flush=True)
# cold event: entry-day candidate mean 10d ret
ev=[]
for t in range(S,E-10):
    if cand[t] is not None and len(cand[t]):
        r=P[t+10,cand[t]]/P[t,cand[t]]-1; ev.append((t,r.mean(),len(cand[t])))
def event_report(name,vals):
    r=np.array(vals)
    if len(r)<2: print(f"EVENT {name} n={len(r)}"); return r
    tt=(r.mean()-0.005)/(r.std(ddof=1)/math.sqrt(len(r))); pp=2*stats.t.sf(abs(tt),len(r)-1)
    print(f"EVENT {name} n={len(r)} mean_gross={r.mean():+.4f} median={np.median(r):+.4f} win={np.mean(r>0):.3f} mean_net05={r.mean()-0.005:+.4f} t_net05={tt:+.2f} p={pp:.4f} sd={r.std(ddof=1):.4f}")
    return r
cold_ev={}
for arm in ARMS:
    cold_ev[arm]=event_report(f"COLD_{arm}_daymean",[v for t,v,n in ev if arm_ok(arm,t-1)])
    for lab,ys in (("2021-23",(2021,2022,2023)),("2024-26",(2024,2025,2026))):
        event_report(f"COLD_{arm}_{lab}",[v for t,v,n in ev if arm_ok(arm,t-1) and yrs[t] in ys])
for nm,cells in (("COLD_RET",["BULL","BEAR","RANGE"]),("COLD_VOL",["HIVOL","LOVOL"])):
    arrs=[cold_ev[c] for c in cells]
    if len(cells)==3:
        F,pF=stats.f_oneway(*arrs); Hk,pH=stats.kruskal(*arrs)
        print(f"OMNIBUS {nm} ANOVA p={pF:.4f} Kruskal p={pH:.4f}")
    for i in range(len(cells)):
        for j in range(i+1,len(cells)):
            tt=stats.ttest_ind(arrs[i],arrs[j],equal_var=False)
            print(f"PAIRWISE {nm} {cells[i]}-{cells[j]} diff={arrs[i].mean()-arrs[j].mean():+.4f} welch_t={tt.statistic:+.2f} p={tt.pvalue:.4f}")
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
print(f"W4_FUNNEL signals={sum(len(v) for v in SIG.values())} days={len(SIG)} by_year={ {y:sum(len(SIG[t]) for t in SIG if yrs[t]==y) for y in range(2021,2027)} }")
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
w4_ev={}
for arm in ARMS:
    vals=[float(PREP[t][1][k]) for t in sorted(SIG) if arm_ok(arm,t-1) for k in range(len(SIG[t])) if PREP[t][3][k]]
    w4_ev[arm]=event_report(f"W4_{arm}",vals)
    for lab,ys in (("2021-23",(2021,2022,2023)),("2024-26",(2024,2025,2026))):
        event_report(f"W4_{arm}_{lab}",[float(PREP[t][1][k]) for t in sorted(SIG) if arm_ok(arm,t-1) and yrs[t] in ys for k in range(len(SIG[t])) if PREP[t][3][k]])
for nm,cells,src in (("W4_RET",["BULL","BEAR","RANGE"],w4_ev),("W4_VOL",["HIVOL","LOVOL"],w4_ev)):
    arrs=[src[c] for c in cells]
    if len(cells)==3:
        F,pF=stats.f_oneway(*arrs); Hk,pH=stats.kruskal(*arrs); print(f"OMNIBUS {nm} ANOVA p={pF:.4f} Kruskal p={pH:.4f}")
    for i in range(len(cells)):
        for j in range(i+1,len(cells)):
            tt=stats.ttest_ind(arrs[i],arrs[j],equal_var=False)
            print(f"PAIRWISE {nm} {cells[i]}-{cells[j]} diff={arrs[i].mean()-arrs[j].mean():+.4f} welch_t={tt.statistic:+.2f} p={tt.pvalue:.4f}")
# W4 shared-draw sim
NSIM=2000; COSTS=np.array([0.0025,0.005,0.01])
wk_key={}; 
for t in range(S,E+1): wk_key[t]=dt.date.fromisoformat(days[t]).isocalendar()[:2]
weeks=sorted(set(wk_key.values())); wk_idx={k:i for i,k in enumerate(weeks)}; NW=len(weeks)
ew_wk=np.zeros(NW)
for t in range(S,E+1): ew_wk[wk_idx[wk_key[t]]]+=math.log1p(ew_r[t])
wk_year=np.array([k[0] for k in weeks])
def sim_w4(ys=None):
    rng=np.random.default_rng(486001)
    arms={k:dict(free=np.full(NSIM,S,int),logterm=np.zeros((NSIM,3)),eq=np.ones((NSIM,3)),peak=np.ones((NSIM,3)),mdd=np.zeros((NSIM,3)),ntr=np.zeros(NSIM,int),wk=np.zeros((NSIM,NW,3))) for k in ARMS}
    for en in sorted(SIG):
        if ys is not None and yrs[en] not in ys: continue
        idx=SIG[en]; x,r,f,ok=PREP[en]; j=rng.integers(len(idx),size=NSIM)
        for k in ARMS:
            if not arm_ok(k,en-1): continue
            A=arms[k]; active=(en>=A['free'])&ok[j]
            if not active.any(): continue
            A['free']=np.where(active,x[j]+1,A['free']); rec=active&(f[j]>0)
            if rec.any():
                fac=np.where(rec[:,None],1+f[j][:,None]*(r[j][:,None]-COSTS[None,:]),1.0)
                A['logterm']+=np.log(fac); A['eq']*=fac; A['peak']=np.maximum(A['peak'],A['eq'])
                A['mdd']=np.minimum(A['mdd'],A['eq']/A['peak']-1); A['ntr']+=rec
                A['wk'][:,wk_idx[wk_key[en]],:]+=np.log(fac)
    return {k:dict(term=np.exp(A['logterm']),mdd=A['mdd'],ntr=A['ntr'],wk=A['wk']) for k,A in arms.items()}
def tstats(diff):
    return diff.mean(1)/(diff.std(1,ddof=1)/math.sqrt(diff.shape[1]))
res=sim_w4()
for arm in ARMS:
    o=res[arm]
    print(f"W4_ARM {arm} ntr_med={np.median(o['ntr']):.0f} "+" ".join(f"fin{c} {q3(o['term'][:,i])}" for i,c in enumerate(['0.25%','0.5%','1%']))+f" MDDmed05={np.median(o['mdd'][:,1]):.4f}")
    for lab,maskw in (("FULL",np.ones(NW,bool)),("2021-23",np.isin(wk_year,[2021,2022,2023])),("2024-26",np.isin(wk_year,[2024,2025,2026]))):
        diff=o['wk'][:,maskw,1]-ew_wk[maskw][None,:]; ts=tstats(diff)
        print(f"W4_WEEKLY {arm} {lab} weeks={int(maskw.sum())} excess_wk_med={np.median(diff.mean(1)):+.5f} t_med={np.median(ts):+.2f} share_t>2={np.mean(ts>2):.3f}")
    if arm!="ALL":
        diff=o['wk'][:,:,1]-res['ALL']['wk'][:,:,1]; ts=tstats(diff)
        print(f"W4_PAIRED {arm}_MINUS_ALL wk_diff_med={np.median(diff.mean(1)):+.5f} t_med={np.median(ts):+.2f} share_draws_term05_gt_ALL={np.mean(o['term'][:,1]>res['ALL']['term'][:,1]):.3f}")
for lab,ys in [("2021-23",[2021,2022,2023]),("2024-26",[2024,2025,2026])]+[(str(y),[y]) for y in range(2021,2027)]:
    o=sim_w4(set(ys))
    print(f"W4_PERIOD {lab} "+" ".join(f"{arm}={np.median(o[arm]['term'][:,1]):.4f}(ntr{np.median(o[arm]['ntr']):.0f})" for arm in ARMS))
print("BONFERRONI main_family=10 regime-cell event net05 tests (5 cold day-mean + 5 W4) alpha=0.005; pairwise/omnibus/segment exploratory extra")
print("ROLLING_OOS ret thresholds fixed round +-3% not searched; vol expanding PIT median; segment/year standalone pseudo-OOS; regime idea post-dates strategy selection, not clean OOS")
print(f"NOTE proxy index unverified vs real index; slippage/auction fill unverified; cold event t+10 close approx (portfolio defers limit-down); same-day/overlap dependence inflates event t. Elapsed {time.time()-t0:.0f}s Paper only.")
print("DONE")
