#!/usr/bin/env python3
"""490 T+1入场价敏感度: 同信号 次日开盘/次日收盘/次日VWAP代理 三价配对.
策略: (1)62冷门干净口径同478/348 (门above[s],8槽持10日,t+10收盘卖,30种子);
      (2)W4冻结 (t-1涨停,t-2无,rp60<=0.5,开盘96-97%前收为信号,en+1收盘卖,1万整手,2000共享抽).
主口径=同池配对: 三价共用同一候选集(任一价不可成交即剔除), 只换成交价, 隔离纯价格效应
(348三价池不同: OPEN多105个盘中封板者, 池效应与价格效应混杂).
VWAP: 本地无全量分钟数据/cache无成交额字段(AMT=C*V), 真VWAP不可得;
      VWAPp=(O+H+L+C)/4 日线代理, 未核实, 不得冒充真VWAP.
W4收盘/VWAPp买=见低开信号后当日买入, 可执行但持有期短于开盘买; 信号定义仍由开盘带触发.
成本0.25/0.5/1%往返逐笔. 纸面only, 不下单."""
import os, hashlib, datetime as dt, time, math
import numpy as np, pandas as pd
from scipy import stats
t0=time.time(); W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
print("TRIALS strategies=2 prices=3 costs=3 paired_common_pool=primary no_param_search")
print("VWAP_NOTE no full minute data, no amount field; VWAPp=(O+H+L+C)/4 proxy ONLY, unverified, NOT true VWAP")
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
# EW baseline 472
valid=np.isfinite(C)&(np.abs(R)<=0.25)
elig_b=np.zeros_like(valid); elig_b[1:]=main&valid[:-1]&~ISST[:-1]&(Cf[:-1]>=3)&valid[1:]
cnt=elig_b.sum(1); ew_r=np.where(cnt>0,np.where(elig_b,R,0).sum(1)/np.maximum(cnt,1),0.0); ew_r[0]=0
beq=np.ones(E-S+1); v=1.0
for i,t in enumerate(range(S,E+1)): v*=1+ew_r[t]; beq[i]=v
print(f"BASE_EW gross term={beq[-1]:.4f} mdd={(beq/np.maximum.accumulate(beq)-1).min():.4f}")
# entry prices: OPEN / VWAPp / CLOSE ; sanity O,H,L scale vs Cf
VWAPp=(O+H+L+C)/4.0
PRICES={"OPEN":O,"VWAPp":VWAPp,"CLOSE":C}
for nm,px in PRICES.items():
    r=px[traded]/Cf[traded]-1
    print(f"PRICE_SANITY {nm} vs_close mean={np.nanmean(r):+.5f} med={np.nanmedian(r):+.5f} p1={np.nanpercentile(r,1):+.4f} p99={np.nanpercentile(r,99):+.4f} finite_share_traded={np.isfinite(px[traded]).mean():.4f}")
def q3(v): return f"med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f}"
def weekly_log(dates,lr):
    out={}
    for x,vv in zip(dates,lr):
        k=dt.date.fromisoformat(x).isocalendar()[:2]; out[k]=out.get(k,0.0)+vv
    return out
ddates=days[S+1:E+1]; base_wk=np.array(list(weekly_log(ddates,np.diff(np.log(beq))).values()))
wk_keys=list(weekly_log(ddates,np.diff(np.log(beq))).keys())
COSTS=np.array([0.0025,0.005,0.01])
# ================= COLD =================
# common pool: mask[s]&above[s]&traded[t]&~luS[t](close fillable)&open finite>0&not open-LU approx
cand=[None]*T; denom=0; excl=dict(sealed_close=0,open_bad=0)
for t in range(S,E):
    if above[t-1]:
        idx=np.where(mask[t-1]&traded[t])[0]; denom+=len(idx)
        keep=[]
        for i in idx:
            if luS[t,i]: excl['sealed_close']+=1; continue
            if not(np.isfinite(O[t,i]) and O[t,i]>0 and O[t,i]<Cf[t-1,i]*1.095 and np.isfinite(VWAPp[t,i])): excl['open_bad']+=1; continue
            keep.append(i)
        if keep: cand[t]=np.array(keep)
print(f"COLD_FUNNEL denom={denom} common_pool={sum(len(c) for c in cand if c is not None)} entry_days={sum(c is not None for c in cand)} excl={excl}")
def run_cold(price,start=S,end=E,seeds=range(30),K=8,Hd=10):
    px=PRICES[price]; seeds=list(seeds)
    fin=np.zeros((len(seeds),3)); mdd=np.zeros_like(fin); ntr=np.zeros(len(seeds)); curves=[]
    for si,seed in enumerate(seeds):
        rng=np.random.default_rng(seed); cap=np.full((K,3),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K; efac=[1.0]*K
        eq=np.zeros((end-start+1,3)); tl=0
        for t in range(start,end+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    cap[j]*=(P[t,i]/P[ent[j],i]*efac[j]-COSTS); tl+=1; hold[j]=-1
            if t<end and above[t-1] and cand[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0); cl=[int(i) for i in cand[t] if i not in held]
                    if cl:
                        pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                        for j,i in zip(free,pick):
                            hold[j]=int(i); ent[j]=t; exd[j]=t+Hd; efac[j]=Cf[t,i]/px[t,i]
            vv=cap.copy()
            for j in range(K):
                if hold[j]>=0: vv[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]*efac[j]
            eq[t-start]=vv.sum(0)
        fin[si]=eq[-1]; mdd[si]=(eq/np.maximum.accumulate(eq,0)-1).min(0); curves.append(eq); ntr[si]=tl
    return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves))
cold={}
for price in PRICES:
    o=run_cold(price); cold[price]=o
    print(f"COLD {price} ntr_med={np.median(o['ntr']):.0f} "+" ".join(f"fin{c} {q3(o['fin'][:,i])}" for i,c in enumerate(['0.25%','0.5%','1%']))+f" MDDmed05={np.median(o['mdd'][:,1]):.4f}",flush=True)
    lr=np.diff(np.log(np.maximum(o['curves'][:,:,1],1e-12)),axis=1)
    wk=np.array([list(weekly_log(ddates,lr[i]).values()) for i in range(lr.shape[0])]).mean(0); o['wk']=wk
    for lab,sel in (("FULL",np.ones(len(wk),bool)),("2021-23",np.array([k[0] in (2021,2022,2023) for k in wk_keys])),("2024-26",np.array([k[0] in (2024,2025,2026) for k in wk_keys]))):
        ex=wk[sel]-base_wk[sel]; tt,pp=stats.ttest_1samp(ex,0)
        print(f"COLD_WEEKLY {price} {lab} n={int(sel.sum())} excess_mean={ex.mean()*100:+.4f}% t={tt:+.2f} p={pp:.4f}")
for a,b in (("OPEN","CLOSE"),("VWAPp","CLOSE"),("OPEN","VWAPp")):
    ex=cold[a]['wk']-cold[b]['wk']; tt,pp=stats.ttest_1samp(ex,0)
    ratio=cold[a]['fin'][:,1]/cold[b]['fin'][:,1]
    print(f"COLD_PAIRED {a}_MINUS_{b} wk_diff_mean={ex.mean()*100:+.4f}% t={tt:+.2f} p={pp:.4f} term_ratio05 {q3(ratio)} share_seeds_gt={np.mean(ratio>1):.3f}")
for lab,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
    s0=di[next(x for x in days if x>=a)]; e0=max(i for i,x in enumerate(days) if x<=b)
    for price in PRICES:
        o=run_cold(price,start=s0,end=e0)
        print(f"COLD_SEG {lab} {price} fin05 {q3(o['fin'][:,1])} ntr_med={np.median(o['ntr']):.0f} MDDmed05={np.median(o['mdd'][:,1]):.4f}")
for y in range(2021,2027):
    s0=S if y==2021 else di[next(x for x in days if x>=f"{y}-01-01")]
    e0=E if y==2026 else max(i for i,x in enumerate(days) if x<=f"{y}-12-31")
    print(f"COLD_YEAR {y} fin05med "+" ".join(f"{p}={np.median(run_cold(p,start=s0,end=e0)['fin'][:,1]):.4f}" for p in PRICES),flush=True)
# cold event paired: all common candidates, exit t+10 close (approx, no defer), day-cluster
ev={p:[] for p in PRICES}; ev_days=[]
for t in range(S,E-10):
    if cand[t] is not None and len(cand[t]):
        ev_days.append(t)
        for p,px in PRICES.items():
            r=Cf[t+10,cand[t]]/px[t,cand[t]]*(P[t+10,cand[t]]/P[t,cand[t]])/(Cf[t+10,cand[t]]/Cf[t,cand[t]])-1
            ev[p].append(r.mean())
for p in PRICES:
    r=np.array(ev[p]); tt=(r.mean()-0.005)/(r.std(ddof=1)/math.sqrt(len(r))); pp=2*stats.t.sf(abs(tt),len(r)-1)
    print(f"EVENT COLD_{p}_daymean n_days={len(r)} mean_gross={r.mean():+.4f} median={np.median(r):+.4f} win={np.mean(r>0):.3f} mean_net05={r.mean()-0.005:+.4f} t_net05={tt:+.2f} p={pp:.4f}")
for a,b in (("OPEN","CLOSE"),("VWAPp","CLOSE"),("OPEN","VWAPp")):
    dd_=np.array(ev[a])-np.array(ev[b]); tt,pp=stats.ttest_1samp(dd_,0)
    print(f"EVENT_PAIRED COLD {a}_MINUS_{b} daymean_diff={dd_.mean():+.5f} ({dd_.mean()*10000:+.1f}bp/trade) med={np.median(dd_):+.5f} t={tt:+.2f} p={pp:.4f} share_days_pos={np.mean(dd_>0):.3f}")
# entry price gaps on common candidates
gaps={k:[] for k in ("OPEN/CLOSE-1","VWAPp/CLOSE-1","OPEN/VWAPp-1")}
for t in range(S,E):
    if cand[t] is not None:
        gaps["OPEN/CLOSE-1"].extend((O[t,cand[t]]/Cf[t,cand[t]]-1).tolist())
        gaps["VWAPp/CLOSE-1"].extend((VWAPp[t,cand[t]]/Cf[t,cand[t]]-1).tolist())
        gaps["OPEN/VWAPp-1"].extend((O[t,cand[t]]/VWAPp[t,cand[t]]-1).tolist())
for k,vv in gaps.items():
    vv=np.array(vv); print(f"ENTRY_GAP COLD {k} n={len(vv)} mean={vv.mean():+.5f} med={np.median(vv):+.5f} p10={np.percentile(vv,10):+.4f} p90={np.percentile(vv,90):+.4f}")
# ================= W4 =================
LU=valid&(R>=0.095)
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().to_numpy(); L60=pd.DataFrame(L).rolling(60,min_periods=1).min().to_numpy()
H60[:60]=np.nan; L60[:60]=np.nan
with np.errstate(invalid="ignore",divide="ignore"): rp60=(Cf-L60)/(H60-L60)
SIG={}; SIG_ALL={}; sig_all=0; excl_w=0
for t in range(max(2,S),E):
    a=LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5)
    candw=np.where(a)[0]
    if len(candw):
        op=O[t,candw]/Cf[t-1,candw]; keep=candw[(op>=0.96)&(op<=0.97)]; sig_all+=len(keep)
        # common pool: close fillable (not sealed LU), VWAPp finite
        keep2=np.array([i for i in keep if not luS[t,i] and np.isfinite(VWAPp[t,i]) and traded[t,i]],dtype=int)
        excl_w+=len(keep)-len(keep2)
        if len(keep): SIG_ALL[t]=keep.astype(int)
        if len(keep2): SIG[t]=keep2
print(f"W4_FUNNEL signals_all={sig_all} common_pool={sum(len(v) for v in SIG.values())} days={len(SIG)} excl_sealed_close_or_bad={excl_w} by_year={ {y:sum(len(SIG[t]) for t in SIG if yrs[t]==y) for y in range(2021,2027)} }")
def prep_w4(price):
    px=PRICES[price]; out={}
    for en,idx in SIG.items():
        idx=np.asarray(idx,int); x=np.full(len(idx),en+1,int)
        for _ in range(T):
            xc=np.minimum(x,T-1); badx=(x<T)&(~np.isfinite(C[xc,idx])|(valid[xc,idx]&(R[xc,idx]<=-0.095)))
            if not badx.any(): break
            x=np.where(badx,x+1,x)
        ok=(x<T)&np.isfinite(C[np.minimum(x,T-1),idx])&(x>en); xc=np.minimum(x,T-1)
        r=np.where(ok,C[xc,idx]/px[en,idx]-1,0.0); p=px[en,idx]
        sh=np.where(np.isfinite(p)&(p>0),(10000.0//(np.where(p>0,p,np.nan)*100))*100,0)
        f=np.where(sh>0,sh*p/10000.0,0.0); out[en]=(x,r,f,ok)
    return out
PREP={p:prep_w4(p) for p in PRICES}
w4ev={}
for p in PRICES:
    vals=[float(PREP[p][t][1][k]) for t in sorted(SIG) for k in range(len(SIG[t])) if PREP[p][t][3][k]]
    w4ev[p]=np.array(vals); r=w4ev[p]
    tt=(r.mean()-0.005)/(r.std(ddof=1)/math.sqrt(len(r))); pp=2*stats.t.sf(abs(tt),len(r)-1)
    print(f"EVENT W4_{p} n={len(r)} mean_gross={r.mean():+.4f} median={np.median(r):+.4f} win={np.mean(r>0):.3f} mean_net05={r.mean()-0.005:+.4f} t_net05={tt:+.2f} p={pp:.4f} sd={r.std(ddof=1):.4f}")
    for lab,ys in (("2021-23",(2021,2022,2023)),("2024-26",(2024,2025,2026))):
        vv=np.array([float(PREP[p][t][1][k]) for t in sorted(SIG) if yrs[t] in ys for k in range(len(SIG[t])) if PREP[p][t][3][k]])
        print(f"EVENT W4_{p}_{lab} n={len(vv)} mean_gross={vv.mean():+.4f} mean_net05={vv.mean()-0.005:+.4f}")
for a,b in (("OPEN","CLOSE"),("VWAPp","CLOSE"),("OPEN","VWAPp")):
    dd_=w4ev[a]-w4ev[b]; tt,pp=stats.ttest_1samp(dd_,0)
    print(f"EVENT_PAIRED W4 {a}_MINUS_{b} diff_mean={dd_.mean():+.5f} ({dd_.mean()*10000:+.1f}bp/trade) med={np.median(dd_):+.5f} t={tt:+.2f} p={pp:.4f} share_pos={np.mean(dd_>0):.3f}")
gaps={k:[] for k in ("OPEN/CLOSE-1","VWAPp/CLOSE-1","OPEN/VWAPp-1")}
for t,idx in SIG.items():
    gaps["OPEN/CLOSE-1"].extend((O[t,idx]/Cf[t,idx]-1).tolist())
    gaps["VWAPp/CLOSE-1"].extend((VWAPp[t,idx]/Cf[t,idx]-1).tolist())
    gaps["OPEN/VWAPp-1"].extend((O[t,idx]/VWAPp[t,idx]-1).tolist())
for k,vv in gaps.items():
    vv=np.array(vv); print(f"ENTRY_GAP W4 {k} n={len(vv)} mean={vv.mean():+.5f} med={np.median(vv):+.5f} p10={np.percentile(vv,10):+.4f} p90={np.percentile(vv,90):+.4f}")
NSIM=2000
wk_key={t:dt.date.fromisoformat(days[t]).isocalendar()[:2] for t in range(S,E+1)}
weeks=sorted(set(wk_key.values())); wk_idx={k:i for i,k in enumerate(weeks)}; NW=len(weeks)
ew_wk=np.zeros(NW)
for t in range(S,E+1): ew_wk[wk_idx[wk_key[t]]]+=math.log1p(ew_r[t])
wk_year=np.array([k[0] for k in weeks])
def sim_w4(ys=None):
    rng=np.random.default_rng(490001)
    arms={k:dict(free=np.full(NSIM,S,int),logterm=np.zeros((NSIM,3)),eq=np.ones((NSIM,3)),peak=np.ones((NSIM,3)),mdd=np.zeros((NSIM,3)),ntr=np.zeros(NSIM,int),wk=np.zeros((NSIM,NW,3))) for k in PRICES}
    for en in sorted(SIG):
        if ys is not None and yrs[en] not in ys: continue
        idx=SIG[en]; j=rng.integers(len(idx),size=NSIM)  # same draw all prices: paired
        for k in PRICES:
            x,r,f,ok=PREP[k][en]; A=arms[k]; active=(en>=A['free'])&ok[j]
            if not active.any(): continue
            A['free']=np.where(active,x[j]+1,A['free']); rec=active&(f[j]>0)
            if rec.any():
                fac=np.where(rec[:,None],1+f[j][:,None]*(r[j][:,None]-COSTS[None,:]),1.0)
                A['logterm']+=np.log(fac); A['eq']*=fac; A['peak']=np.maximum(A['peak'],A['eq'])
                A['mdd']=np.minimum(A['mdd'],A['eq']/A['peak']-1); A['ntr']+=rec
                A['wk'][:,wk_idx[wk_key[en]],:]+=np.log(fac)
    return {k:dict(term=np.exp(A['logterm']),mdd=A['mdd'],ntr=A['ntr'],wk=A['wk']) for k,A in arms.items()}
def tstats(diff): return diff.mean(1)/(diff.std(1,ddof=1)/math.sqrt(diff.shape[1]))
res=sim_w4()
for p in PRICES:
    o=res[p]
    print(f"W4 {p} ntr_med={np.median(o['ntr']):.0f} "+" ".join(f"fin{c} {q3(o['term'][:,i])}" for i,c in enumerate(['0.25%','0.5%','1%']))+f" MDDmed05={np.median(o['mdd'][:,1]):.4f}")
    for lab,maskw in (("FULL",np.ones(NW,bool)),("2021-23",np.isin(wk_year,[2021,2022,2023])),("2024-26",np.isin(wk_year,[2024,2025,2026]))):
        diff=o['wk'][:,maskw,1]-ew_wk[maskw][None,:]; ts=tstats(diff)
        print(f"W4_WEEKLY {p} {lab} weeks={int(maskw.sum())} excess_wk_med={np.median(diff.mean(1)):+.5f} t_med={np.median(ts):+.2f} share_t>2={np.mean(ts>2):.3f}")
for a,b in (("OPEN","CLOSE"),("VWAPp","CLOSE"),("OPEN","VWAPp")):
    diff=res[a]['wk'][:,:,1]-res[b]['wk'][:,:,1]; ts=tstats(diff)
    ratio=res[a]['term'][:,1]/res[b]['term'][:,1]
    print(f"W4_PAIRED {a}_MINUS_{b} wk_diff_med={np.median(diff.mean(1)):+.5f} t_med={np.median(ts):+.2f} term_ratio05 {q3(ratio)} share_draws_gt={np.mean(ratio>1):.3f}")
for lab,ys in [("2021-23",[2021,2022,2023]),("2024-26",[2024,2025,2026])]+[(str(y),[y]) for y in range(2021,2027)]:
    o=sim_w4(set(ys))
    print(f"W4_PERIOD {lab} "+" ".join(f"{p}={np.median(o[p]['term'][:,1]):.4f}(ntr{np.median(o[p]['ntr']):.0f})" for p in PRICES))

# native W4 OPEN reference (247 signals incl sealed-close day: open fillable) - pool effect
def prep_generic(sig,price):
    px=PRICES[price]; out={}
    for en,idx in sig.items():
        idx=np.asarray(idx,int); x=np.full(len(idx),en+1,int)
        for _ in range(T):
            xc=np.minimum(x,T-1); badx=(x<T)&(~np.isfinite(C[xc,idx])|(valid[xc,idx]&(R[xc,idx]<=-0.095)))
            if not badx.any(): break
            x=np.where(badx,x+1,x)
        ok=(x<T)&np.isfinite(C[np.minimum(x,T-1),idx])&(x>en); xc=np.minimum(x,T-1)
        r=np.where(ok,C[xc,idx]/px[en,idx]-1,0.0); pp=px[en,idx]
        sh=np.where(np.isfinite(pp)&(pp>0),(10000.0//(np.where(pp>0,pp,np.nan)*100))*100,0)
        f=np.where(sh>0,sh*pp/10000.0,0.0); out[en]=(x,r,f,ok)
    return out
PREP_NAT=prep_generic(SIG_ALL,"OPEN")
vals=np.array([float(PREP_NAT[t][1][k]) for t in sorted(SIG_ALL) for k in range(len(SIG_ALL[t])) if PREP_NAT[t][3][k]])
print(f"EVENT W4_OPEN_NATIVE n={len(vals)} mean_gross={vals.mean():+.4f} median={np.median(vals):+.4f} win={np.mean(vals>0):.3f} mean_net05={vals.mean()-0.005:+.4f}")
sealed=[(t,int(i)) for t in sorted(SIG_ALL) for i in SIG_ALL[t] if luS[t,i]]
print(f"W4_SEALED_CLOSE_SUBSET n={len(sealed)} open_entry_ret_to_exit={[round(float(C[min(t+1,T-1),i]/O[t,i]-1),4) for t,i in sealed]}")
rng=np.random.default_rng(490001); free=np.full(NSIM,S,int); logterm=np.zeros((NSIM,3)); eq=np.ones((NSIM,3)); peak=np.ones((NSIM,3)); mddn=np.zeros((NSIM,3)); ntrn=np.zeros(NSIM,int)
for en in sorted(SIG_ALL):
    idx=SIG_ALL[en]; j=rng.integers(len(idx),size=NSIM); x,r,f,ok=PREP_NAT[en]
    active=(en>=free)&ok[j]
    if not active.any(): continue
    free=np.where(active,x[j]+1,free); rec=active&(f[j]>0)
    if rec.any():
        fac=np.where(rec[:,None],1+f[j][:,None]*(r[j][:,None]-COSTS[None,:]),1.0)
        logterm+=np.log(fac); eq*=fac; peak=np.maximum(peak,eq); mddn=np.minimum(mddn,eq/peak-1); ntrn+=rec
termn=np.exp(logterm)
print(f"W4 OPEN_NATIVE ntr_med={np.median(ntrn):.0f} "+" ".join(f"fin{c} {q3(termn[:,i])}" for i,c in enumerate(['0.25%','0.5%','1%']))+f" MDDmed05={np.median(mddn[:,1]):.4f}")
print("BONFERRONI main_family=6 paired diffs (2 strategies x 3 price pairs) event layer alpha=0.0083; weekly/segment exploratory")
print("ROLLING_OOS none; segment/year standalone pseudo-OOS; prices fixed, no search; strategy rules pre-selected full-sample")
print(f"NOTE VWAPp proxy unverified not true VWAP; auction/open fill & slippage unverified; cold event t+10 close approx; overlap inflates cold event t. Elapsed {time.time()-t0:.0f}s Paper only.")
print("DONE")
