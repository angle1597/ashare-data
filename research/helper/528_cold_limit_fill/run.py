#!/usr/bin/env python3
"""528 冷门池涨停买不进占比: 信号日次日开盘涨停封死比例, 按年.
干净口径复用518/511 (基线CLOSE D0 0.5%终值中位1.9264): 主板含退市, PIT isST剔除,
elig[s]: 上市>=120日,价>=3,近60日无|R|>25%; mask: r20分位>0.6 & amt20分位<=0.2 & off60分位<=0.2;
门 above[s]=主板等权水平>20日均线; 信号s=t-1, 入场日t.
封板定义对齐511: 开盘封死(近似)=traded[t]且O[t]>=Cf[t-1]*1.095; 开盘不可成交=停牌或开盘封死;
收盘封板 luS=traded & R>=0.095 & Cf>=Hf*0.999; 一字=涨停且O~C且H~L.
被剔笔事后收益仅诊断(假设成交价不可执行): r_close10=P[t+10]/P[t]-1, r_open10含Cf[t]/O[t]因子,
顺延1/2日首个可成交收盘买持10日. 退出近似不顺延跌停. 纸面only, 不下单."""
import os, hashlib, datetime as dt, time
import numpy as np, pandas as pd
from scipy import stats
t0=time.time(); W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
print("TRIALS diagnostic_only=1 definition_fixed_from_511 no_param_search; rule family from full-sample history (~15000 prior trials)")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape; bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=False)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
di={x:i for i,x in enumerate(days)}; S,E=di["2021-01-04"],di["2026-11-30"]
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} WINDOW entry {days[S]}..{days[E-1]} (511 sig t in [S,E)) ndays={E-S}")
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
oneword=traded&(R>=0.095)&np.isfinite(O)&(np.abs(O-Cf)<=0.001*Cf)&(Hf-Lf<=0.001*Cf)
open_sealed=traded&np.isfinite(O)&(O>=np.vstack([Cf[:1],Cf[:-1]])*1.095)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan)
with np.errstate(invalid="ignore"): hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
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
mask=elig&(pr>0.6)&(pa<=0.2)&(po<=0.2)
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
yrs=np.array([int(x[:4]) for x in days])
# candidates (511 exact): entry t in [S,E), gate above[t-1], mask[t-1]
cand=[]  # (t,i)
for t in range(S,E):
    if above[t-1]:
        cand += [(t,int(i)) for i in np.where(mask[t-1])[0]]
print(f"FUNNEL gate_days={int(above[S-1:E-1].sum())} signal_candidates={len(cand)} entry_days_with_cand={len(set(t for t,_ in cand))}")
def cat(t,i):
    return dict(susp=not traded[t,i], oseal=bool(open_sealed[t,i]), cseal=bool(luS[t,i]),
                ow=bool(oneword[t,i]))
def r_close10(t,i):
    return P[t+10,i]/P[t,i]-1 if t+10<T else np.nan
def r_open10(t,i):
    return (P[t+10,i]/P[t,i])*(Cf[t,i]/O[t,i])-1 if t+10<T and np.isfinite(O[t,i]) and O[t,i]>0 else np.nan
def r_defer(t,i,defer):
    for tt in range(t+1,t+defer+1):
        if traded[tt,i] and not luS[tt,i] and tt+10<T:
            return P[tt+10,i]/P[tt,i]-1
    return np.nan
def summ(vals):
    v=np.array([x for x in vals if np.isfinite(x)],float)
    if len(v)==0: return "n=0"
    return f"n={len(v)} gross_mean={v.mean():+.4f} gross_med={np.median(v):+.4f} win={np.mean(v>0):.3f} net05_mean={v.mean()-0.005:+.4f}"
groups={}
for lab,sel in [("ALL",lambda y:True),("2021-23",lambda y:y<=2023),("2024-26",lambda y:y>=2024)]+[(str(y),lambda yy,y=y:yy==y) for y in range(2021,2027)]:
    groups[lab]=[(t,i) for t,i in cand if sel(yrs[t])]
for lab,cs in groups.items():
    n=len(cs); cc=[cat(t,i) for t,i in cs]
    susp=sum(c["susp"] for c in cc); oseal=sum(c["oseal"] for c in cc); cseal=sum(c["cseal"] for c in cc)
    ow=sum(c["ow"] for c in cc); both=sum(c["oseal"] and c["cseal"] for c in cc)
    o_only=sum(c["oseal"] and not c["cseal"] for c in cc); c_only=sum(c["cseal"] and not c["oseal"] for c in cc)
    ounf=susp+oseal; cunf=susp+cseal
    print(f"YEAR {lab} cand={n} open_sealed={oseal} share_open_sealed={oseal/max(n,1):.4f} suspended={susp} open_unfillable={ounf} share_open_unfillable={ounf/max(n,1):.4f} "
          f"close_sealed={cseal} share_close_sealed={cseal/max(n,1):.4f} close_unfillable={cunf} share_close_unfillable={cunf/max(n,1):.4f} "
          f"oneword={ow} both_open_close={both} open_only={o_only} close_only_open_fillable={c_only}")
    for name,sel in [("OPEN_SEALED",lambda c:c["oseal"]),("OPEN_UNFILLABLE",lambda c:c["susp"] or c["oseal"]),
                     ("CLOSE_SEALED",lambda c:c["cseal"]),("OPEN_FILLABLE",lambda c:not c["susp"] and not c["oseal"]),
                     ("CLOSE_FILLABLE_CLEAN",lambda c:not c["susp"] and not c["cseal"])]:
        sub=[(t,i) for (t,i),c in zip(cs,cc) if sel(c)]
        print(f"  EXPOST {lab} {name} r_close10 {summ([r_close10(t,i) for t,i in sub])} | r_open10_hypothetical {summ([r_open10(t,i) for t,i in sub])} "
              f"| defer1_close {summ([r_defer(t,i,1) for t,i in sub])} | defer2_close {summ([r_defer(t,i,2) for t,i in sub])}")
# list open-sealed events (diagnostic detail)
print("OPEN_SEALED_EVENTS date sym close_sealed oneword r_close10 r_open10")
for t,i in cand:
    if open_sealed[t,i]:
        print(f"  {days[t]} {syms[i]} cseal={int(luS[t,i])} oneword={int(oneword[t,i])} r_close10={r_close10(t,i):+.4f} r_open10={r_open10(t,i):+.4f}")
# weekly paired diff: open-sealed vs open-fillable r_close10 weekly means (weeks with both)
wk={}
for t,i in cand:
    if not traded[t,i]: continue
    k=dt.date.fromisoformat(days[t]).isocalendar()[:2]
    wk.setdefault(k,[[],[]])[0 if open_sealed[t,i] else 1].append(r_close10(t,i))
diffs=np.array([np.mean(a)-np.mean(b) for a,b in wk.values() if a and b and np.all(np.isfinite(a+b))])
if len(diffs)>1:
    tt,pp=stats.ttest_1samp(diffs,0)
    print(f"WEEKLY_PAIRED open_sealed_minus_fillable r_close10 weeks_both={len(diffs)} mean_diff={diffs.mean():+.4f} t={tt:+.2f} p={pp:.4f}")
else:
    print(f"WEEKLY_PAIRED weeks_both={len(diffs)} t=unverified_small_n")
# ---- P2 baseline: CLOSE D0 clean arm + random + BASE472 (511 code trimmed) ----
sig=[None]*T; cand_rand=[None]*T
for t in range(S,E):
    if above[t-1]:
        idx=np.where(mask[t-1])[0]
        if len(idx): sig[t]=idx
        rb=np.where(elig[t-1]&traded[t]&~luS[t])[0]
        if len(rb): cand_rand[t]=rb
valid=np.isfinite(C)&(np.abs(R)<=0.25)
elig_b=np.zeros_like(valid); elig_b[1:]=main&valid[:-1]&~ISST[:-1]&(Cf[:-1]>=3)&valid[1:]
cnt=elig_b.sum(1); r_b=np.where(cnt>0,np.where(elig_b,R,0).sum(1)/np.maximum(cnt,1),0.0)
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
for rate,lab in ((0.0,"gross"),(0.0025,"0.25%"),(0.005,"0.5%"),(0.01,"1%")):
    eq=base_curve(rate); pk=np.maximum.accumulate(eq); s1=eq[di["2023-12-29"]-S]
    yr=" ".join(f"y{y}={np.prod(1+r_b[(yrs==y)&(np.arange(T)>=S)&(np.arange(T)<=E)]):.4f}" for y in range(2021,2027)) if rate==0 else ""
    print(f"BASE472 cost={lab} term={eq[-1]:.4f} mdd={(eq/pk-1).min():.4f} seg21-23={s1:.4f} seg24-26={eq[-1]/s1:.4f} {yr}")
COSTS=np.array([0.0025,0.005,0.01]); CLAB=["0.25%","0.5%","1%"]
def q3(v): return f"med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f}"
def run_arm(start=S,end=E,seeds=range(30),K=8,Hd=10,random_pool=False):
    seeds=list(seeds); fin=np.zeros((len(seeds),3)); mdd=np.zeros_like(fin); ntr=np.zeros(len(seeds))
    occ=np.zeros((len(seeds),end-start+1)); curves=[]; entry_days=set()
    for si,seed in enumerate(seeds):
        rng=np.random.default_rng(seed); cap=np.full((K,3),1.0/K)
        hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq=np.zeros((end-start+1,3)); tl=0
        for t in range(start,end+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    cap[j]*=(P[t,i]/P[ent[j],i]-COSTS); tl+=1; hold[j]=-1
            if t<end and t>=S:
                if random_pool:
                    src=cand_rand[t]; pool=[int(i) for i in src] if src is not None else []
                elif above[t-1] and sig[t] is not None:
                    pool=[int(i) for i in sig[t] if traded[t,i] and not luS[t,i]]
                else: pool=[]
                free=[j for j in range(K) if hold[j]<0]
                if free and pool:
                    held=set(h for h in hold if h>=0); cl=[i for i in pool if i not in held]
                    if cl:
                        pick=list(rng.choice(len(cl),len(free),replace=False)) if len(cl)>len(free) else list(range(len(cl)))
                        for j,pi in zip(free,pick):
                            i=cl[int(pi)]; hold[j]=i; ent[j]=t; exd[j]=t+Hd; entry_days.add(t)
            occ[si,t-start]=sum(1 for h in hold if h>=0)
            vv=cap.copy()
            for j in range(K):
                if hold[j]>=0: vv[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-start]=vv.sum(0)
        fin[si]=eq[-1]; mdd[si]=(eq/np.maximum.accumulate(eq,0)-1).min(0)
        curves.append(eq); ntr[si]=tl
    return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves),occ=occ,
                entry_weeks=len(set(dt.date.fromisoformat(days[t]).isocalendar()[:2] for t in entry_days)))
base=run_arm(); print(f"ARM CLOSE D0 ntr_med={np.median(base['ntr']):.0f} occ={base['occ'].mean():.2f} entry_weeks={base['entry_weeks']} "
    +" ".join(f"fin{c} {q3(base['fin'][:,i])}" for i,c in enumerate(CLAB))
    +" MDDmed "+" ".join(f"{c}={np.median(base['mdd'][:,i]):.4f}" for i,c in enumerate(CLAB)),flush=True)
rand=run_arm(seeds=range(1000,1030),random_pool=True)
print(f"RANDOM CLOSE D0 ntr_med={np.median(rand['ntr']):.0f} occ={rand['occ'].mean():.2f} "
    +" ".join(f"fin{c} {q3(rand['fin'][:,i])}" for i,c in enumerate(CLAB))+f" MDDmed05={np.median(rand['mdd'][:,1]):.4f}")
def weekly_log(dates,lr):
    out={}
    for x,vv in zip(dates,lr):
        k=dt.date.fromisoformat(x).isocalendar()[:2]; out[k]=out.get(k,0.0)+vv
    return out
ddates=days[S+1:E+1]
base_wk=np.array(list(weekly_log(ddates,np.diff(np.log(base_curve(0.0)))).values()))
def wk_of(o):
    lr=np.diff(np.log(np.maximum(o["curves"][:,:,1],1e-12)),axis=1)
    return np.array([list(weekly_log(ddates,lr[i]).values()) for i in range(lr.shape[0])]).mean(0)
for lab,ex in [("WEEKLY CLOSE D0 @0.5% vs BASE_gross",wk_of(base)-base_wk),
               ("WEEKLY CLOSE D0 @0.5% vs RANDOM_0.5%",wk_of(base)-wk_of(rand))]:
    tt,pp=stats.ttest_1samp(ex,0)
    print(f"{lab}: n={len(ex)} mean={ex.mean()*100:+.4f}% t={tt:+.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")
def seg_bounds(a,b): return di[next(x for x in days if x>=a)], max(i for i,x in enumerate(days) if x<=b)
for lab,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
    s0,e0=seg_bounds(a,b); o=run_arm(start=s0,end=e0)
    print(f"SEG {lab} CLOSE D0 fin05 {q3(o['fin'][:,1])} ntr_med={np.median(o['ntr']):.0f} MDDmed05={np.median(o['mdd'][:,1]):.4f}")
for y in range(2021,2027):
    s0,e0=seg_bounds(f"{y}-01-01",f"{y}-12-31"); s0=max(s0,S); e0=min(e0,E)
    o=run_arm(start=s0,end=e0)
    print(f"YEARARM {y} CLOSE D0 fin05 {q3(o['fin'][:,1])} ntr_med={np.median(o['ntr']):.0f}")
print("NOTE open-sealed 1.095 approx (per-stock limit price incl ST/new-stock not verified; candidates are non-ST at s but limit tick rounding unverified); open at limit does not prove zero fill all day (intraday open unverified, no minute data here); close-sealed names may have been buyable intraday/open; ex-post returns hypothetical, not executable, exit approx no limit-down defer, overlapping candidates not independent; standalone seg/year pseudo-OOS, no rolling OOS; slippage beyond cost unverified; Cf split-adjusted only, dividend unverified. Paper only, no orders.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
