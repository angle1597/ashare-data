#!/usr/bin/env python3
"""402
Cold pool v2 = strategy-62 engine on v2 data (same as item 373):
signal day s=t-1: eligible & r20 pct>0.6 & amt20 pct<=0.2 & off60 pct<=0.2;
gate: main-board EQW level > 20d MA.
LEGACY calibre: gate/elig evaluated on day t (uses t close), buy t close,
hold 10 trading days, sell close (sealed limit-down/suspension defer), 8 slots.
WARNING legacy has same-day misalignment (348), NOT executable; comparison only.
EXEC (headline, T+1 executable): all info through t close (signal t-1, gate and
eligibility at t), buy t+1 OPEN (skip if suspended/no open/open>=+9.5% vs t close),
sell close 10 trading days after entry day (defer sealed limit-down/suspension).
Universe: main board incl delisted, PIT isST excluded, listed>=120d, close>=3,
no |R|>25% prior 60d. Costs round-trip 0.25/0.5/1% deducted per trade.
Paper only, no orders. No parameter search in this item.
"""
import hashlib, os, datetime as dt, time, sys
import numpy as np, pandas as pd
from scipy import stats
MODE = "402"
t0=time.time()
W=os.path.expanduser("~/workspace/18w-work")
FILES=[f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", f"{W}/turn_aligned_v2.npz"]
for f in FILES: print(f"INPUT_SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()}",flush=True)
d=np.load(FILES[0],allow_pickle=True)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]; T,N=C.shape
bs=np.load(FILES[1],allow_pickle=True); assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
tu=np.load(FILES[2],allow_pickle=True); assert list(tu["days"])==days and list(tu["syms"])==syms
print(f"DATA v2 T={T} N={N} days {days[0]}..{days[-1]} MODE={MODE}")
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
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
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan)
with np.errstate(all="ignore"): hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x,el):
    P=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(el[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P[t,idx]=(o+0.5)/len(idx)
    return P
pr20,pamt,poff=pct(r20,elig),pct(amt20,elig),pct(off60,elig)
mask=elig&(pr20>0.6)&(pamt<=0.2)&(poff<=0.2)
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
S=days.index(next(x for x in days if x>="2021-01-04")); E=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days) gate_open_days={int(above[S:E].sum())}/{E-S}")
print(f"FUNNEL main={int(main.sum())}/{N} elig_stockdays_window={int(elig[S:E].sum())} cold_mask_stockdays_window={int(mask[S:E].sum())} isST_stockdays_main_window={int((ISST[S:E]&main).sum())}")
# candidate lists keyed by decision day t (legacy entry t close; exec entry t+1 open)
pool_cand={}; elig_cand={}; pool_exec={}; elig_exec={}
for t in range(S,E):
    if not above[t]: continue
    pool_cand[t]=np.where(mask[t-1]&traded[t]&~luS[t]&elig[t])[0]
    elig_cand[t]=np.where(elig[t]&traded[t]&~luS[t])[0]
    e=t+1
    fill=traded[e]&np.isfinite(O[e])&(O[e]>0)&(O[e]/Cf[t]-1<0.095)
    pool_exec[t]=pool_cand[t][fill[pool_cand[t]]] if len(pool_cand[t]) else pool_cand[t]
    elig_exec[t]=elig_cand[t][fill[elig_cand[t]]] if len(elig_cand[t]) else elig_cand[t]
print(f"FUNNEL gate_days={len(pool_cand)} pool_cand_days_legacy={sum(len(v) for v in pool_cand.values())} pool_cand_days_exec_fillable={sum(len(v) for v in pool_exec.values())} elig_cand_days_legacy={sum(len(v) for v in elig_cand.values())} elig_cand_days_exec_fillable={sum(len(v) for v in elig_exec.values())}")
COSTS=np.array([0.0025,0.005,0.01]); CLAB=["0.25%","0.5%","1%"]; K=8; HD=10
def sim(calibre, source, start, end, nsim, seed0=0, keep_curve=False):
    """Vectorised slot sim. source pool|rand. Entry decision days t in [start,end);
    legacy buys t close, exec buys t+1 open. Duplicates across slots in same sim
    possible in vectorised draws (rare for rand; pool checked vs scalar 30-seed legacy anchor).
    Returns fin (nsim,3), mdd, ntr, occ_mean, median curve (0.5%) if keep."""
    cand = (pool_cand if source=="pool" else elig_cand) if calibre=="legacy" else (pool_exec if source=="pool" else elig_exec)
    rng=np.random.default_rng(12345+seed0)
    cap=np.full((nsim,K,3),1.0/K); hold=np.full((nsim,K),-1,dtype=int)
    ent=np.zeros((nsim,K),dtype=int); exd=np.zeros((nsim,K),dtype=int); adj=np.ones((nsim,K))
    ntr=np.zeros(nsim); occ=np.zeros(end-start+1); peak=np.ones((nsim,3)); mdd=np.zeros((nsim,3))
    curve=np.zeros(end-start+1) if keep_curve else None
    for x in range(start,end+1):
        hclip=np.maximum(hold,0)
        can_exit=(hold>=0)&(x>=exd)&(((traded[x,hclip])&(~dnS[x,hclip]))|(x==end))
        if can_exit.any():
            r=P[x,hclip]/P[ent,hclip]*adj-1
            cap=np.where(can_exit[:,:,None],cap*(1+r[:,:,None]-COSTS[None,None,:]),cap)
            ntr+=can_exit.sum(1); hold=np.where(can_exit,-1,hold)
        # entry: decision day t = x (legacy) or x-1 (exec, buy x open)
        t = x if calibre=="legacy" else x-1
        if start<=t<end and t in cand and len(cand[t])>0 and (hold<0).any():
            idx=cand[t]; free=hold<0
            if source=="pool":
                # distinct picks, at most len(idx) slots filled (scalar-engine calibre)
                keys=rng.random((nsim,len(idx)))
                order=np.argsort(keys,axis=1)[:,:min(K,len(idx))]
                by_rank=idx[order]
                if by_rank.shape[1]<K: by_rank=np.pad(by_rank,((0,0),(0,K-by_rank.shape[1])),constant_values=-1)
                rank=np.cumsum(free,axis=1)-1
                pick=np.take_along_axis(by_rank,np.maximum(rank,0),axis=1)
                fill=free&(rank<len(idx))&(pick>=0)
                held_dup=(pick[:,:,None]==np.maximum(hold,-2)[:,None,:]).any(2)
                fill=fill&~held_dup
            else:
                pick=idx[rng.integers(0,len(idx),size=(nsim,K))]
                dup=free & (pick[:,:,None]==np.maximum(hold, -2)[:,None,:]).any(2)
                if dup.any(): pick=np.where(dup, idx[rng.integers(0,len(idx),size=(nsim,K))], pick)
                fill=free
            pick=np.maximum(pick,0)
            hold=np.where(fill,pick,hold); ent=np.where(fill,t,ent)
            exd=np.where(fill,x+HD,exd)
            a = np.ones((nsim,K)) if calibre=="legacy" else Cf[t,pick]/O[x,pick]
            adj=np.where(fill,a,adj)
        hclip=np.maximum(hold,0)
        mark=np.where(hold>=0,P[x,hclip]/P[ent,hclip]*adj,1.0)
        eq=(cap*mark[:,:,None]).sum(1)
        peak=np.maximum(peak,eq); mdd=np.minimum(mdd,eq/peak-1)
        occ[x-start]=(hold>=0).mean()
        if keep_curve: curve[x-start]=np.median(eq[:,1])
    fin=eq.copy()
    return dict(fin=fin,mdd=mdd,ntr=ntr,occ=occ.mean(),curve=curve)
def summ(o,ci):
    f=o["fin"][:,ci]
    return f"med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} mdd_med={np.median(o['mdd'][:,ci]):.4f} ntr_med={int(np.median(o['ntr']))} occ_slots={o['occ']*8:.2f}"
def bench(start,end):
    lv=np.cumprod(1+mret[start+1:end+1]); pk=np.maximum.accumulate(lv)
    return lv[-1],(lv/pk-1).min(),lv
def weekly_from_curve(curve,start):
    dd=days[start:start+len(curve)]; lr=np.diff(np.log(np.maximum(curve,1e-12))); out={}
    for i,x in enumerate(dd[1:]):
        k=dt.date.fromisoformat(x).isocalendar()[:2]; out[k]=out.get(k,0)+lr[i]
    return np.array([out[k] for k in sorted(out)])
def weekly_bench(start,end):
    out={}
    for i in range(start+1,end+1):
        k=dt.date.fromisoformat(days[i]).isocalendar()[:2]; out[k]=out.get(k,0)+mret[i]
    return np.array([out[k] for k in sorted(out)])
def wline(tag,curve,start,end,rand_curve=None):
    w=weekly_from_curve(curve,start); b=weekly_bench(start,end); n=min(len(w),len(b)); w,b=w[:n],b[:n]
    t1,p1=stats.ttest_1samp(w-b,0)
    s=f"WEEKLY {tag} vs EQW n={n} mean_diff={np.mean(w-b):.5f} t={t1:.2f} p={p1:.4f}"
    if rand_curve is not None:
        wr=weekly_from_curve(rand_curve,start)[:n]; t2,p2=stats.ttest_1samp(w-wr,0)
        s+=f" | vs RAND median-curve mean_diff={np.mean(w-wr):.5f} t={t2:.2f} p={p2:.4f}"
    print(s)
SEGS=[("FULL","2021-01-04","2026-11-30"),("SEG21_23","2021-01-04","2023-12-29"),("SEG24_26","2024-01-02","2026-11-30")]
def win(a,b):
    return days.index(next(x for x in days if x>=a)), max(i for i,x in enumerate(days) if x<=b)
if MODE=="401":
    trials=0
    for calibre in ("exec","legacy"):
        for lab,a,b in SEGS:
            s0,e0=win(a,b)
            o=sim(calibre,"pool",s0,e0,300,keep_curve=True); r=sim(calibre,"rand",s0,e0,300,keep_curve=True); trials+=2
            for ci in range(3): print(f"{lab} {calibre} POOL cost={CLAB[ci]}: {summ(o,ci)}",flush=True)
            for ci in range(3): print(f"{lab} {calibre} RAND300 cost={CLAB[ci]}: {summ(r,ci)}",flush=True)
            bf,bm,_=bench(s0,e0); print(f"{lab} BENCH EQW fin={bf:.4f} mdd={bm:.4f}")
            wline(f"{lab} {calibre} POOL 0.5%",o["curve"],s0,e0,r["curve"])
            if lab=="FULL":
                dd=days[s0:e0+1]
                for y in range(2021,2027):
                    idx=np.where([x[:4]==str(y) for x in dd])[0]
                    i0=max(idx[0]-1,0); rr=o["curve"][idx[-1]]/o["curve"][i0]-1 if y>2021 else o["curve"][idx[-1]]-1
                    print(f"YEARLY {calibre} POOL 0.5% median-curve {y}: ret={rr:.4f}")
    # rolling: yearly standalone folds + chained (same-seed product), 2y rolling windows
    for calibre in ("exec","legacy"):
        chained=None
        for y in range(2021,2027):
            a=f"{y}-01-01"; b=f"{y}-12-31" if y<2026 else "2026-11-30"
            s0,e0=win(a,b); o=sim(calibre,"pool",s0,e0,300); trials+=1
            print(f"ROLL_YEAR {calibre} {y} {days[s0]}..{days[e0]}: "+" | ".join(f"{CLAB[ci]} {summ(o,ci)}" for ci in range(3)),flush=True)
            chained=o["fin"].copy() if chained is None else chained*o["fin"]
            if y>=2023:
                print(f"ROLL_CHAINED_2021_{y} {calibre}: "+" | ".join(
                    f"{CLAB[ci]} med={np.median(chained[:,ci]):.4f} p10={np.percentile(chained[:,ci],10):.4f} p90={np.percentile(chained[:,ci],90):.4f}" for ci in range(3)))
        # OOS folds 2023-2026 chained only (rule frozen, no refit)
        ch=None
        for y in range(2023,2027):
            s0,e0=win(f"{y}-01-01", f"{y}-12-31" if y<2026 else "2026-11-30")
            o=sim(calibre,"pool",s0,e0,300,seed0=7); trials+=1
            ch=o["fin"].copy() if ch is None else ch*o["fin"]
        print(f"ROLL_OOS_2023_2026_CHAINED {calibre}: "+" | ".join(
            f"{CLAB[ci]} med={np.median(ch[:,ci]):.4f} p10={np.percentile(ch[:,ci],10):.4f} p90={np.percentile(ch[:,ci],90):.4f}" for ci in range(3)))
        for a,b in (("2021-01-04","2022-12-30"),("2022-01-04","2023-12-29"),("2023-01-03","2024-12-31"),("2024-01-02","2025-12-31"),("2025-01-02","2026-11-30")):
            s0,e0=win(a,b); o=sim(calibre,"pool",s0,e0,300); trials+=1
            print(f"ROLL2Y {calibre} {days[s0]}..{days[e0]}: "+" | ".join(f"{CLAB[ci]} {summ(o,ci)}" for ci in range(3)),flush=True)
    print(f"TRIALS {trials} portfolio runs (2 calibres x windows x pool/rand300, 3 costs each), no parameter search; thresholds historically derived full-sample so rolling= pseudo-OOS not true OOS. Elapsed {time.time()-t0:.0f}s. NOTE legacy same-day misalignment NOT executable; exec headline. Open-fill/slippage beyond cost 未核实; weekly t overlap optimistic; paper only.")
else:
    NSIM_RAND=int(os.environ.get("NSIM_RAND","10000")); NSIM_POOL=int(os.environ.get("NSIM_POOL","1000"))
    print(f"NSIM_RAND={NSIM_RAND} NSIM_POOL={NSIM_POOL} vectorised slot-layer (not basket approx); duplicate-across-slots possible after one redraw, noted.")
    trials=0
    for calibre in ("exec","legacy"):
        for lab,a,b in SEGS:
            s0,e0=win(a,b)
            o=sim(calibre,"pool",s0,e0,NSIM_POOL,keep_curve=True)
            r=sim(calibre,"rand",s0,e0,NSIM_RAND,keep_curve=True); trials+=2
            for ci in range(3):
                pm=np.median(o["fin"][:,ci]); rf=r["fin"][:,ci]
                pctile=(rf<pm).mean()*100; p_ge=(rf>=pm).mean()
                print(f"{lab} {calibre} cost={CLAB[ci]} POOL{NSIM_POOL} {summ(o,ci)} | RAND{NSIM_RAND} {summ(r,ci)} | pool_med_percentile_in_rand={pctile:.2f} rand_ge_poolmed={p_ge:.4f} pool_med_minus_rand_med={pm-np.median(rf):.4f}",flush=True)
            bf,bm,_=bench(s0,e0); print(f"{lab} BENCH EQW fin={bf:.4f} mdd={bm:.4f}")
            wline(f"{lab} {calibre} POOL 0.5%",o["curve"],s0,e0,r["curve"])
            if lab=="FULL":
                dd=days[s0:e0+1]
                for y in range(2021,2027):
                    idx=np.where([x[:4]==str(y) for x in dd])[0]; i0=max(idx[0]-1,0)
                    rr=o["curve"][idx[-1]]/o["curve"][i0]-1 if y>2021 else o["curve"][idx[-1]]-1
                    print(f"YEARLY {calibre} POOL 0.5% median-curve {y}: ret={rr:.4f}")
    for calibre in ("exec","legacy"):
        for y in range(2021,2027):
            s0,e0=win(f"{y}-01-01", f"{y}-12-31" if y<2026 else "2026-11-30")
            o=sim(calibre,"pool",s0,e0,NSIM_POOL); trials+=1
            print(f"YEAR_STANDALONE {calibre} {y} {days[s0]}..{days[e0]}: "+" | ".join(f"{CLAB[ci]} {summ(o,ci)}" for ci in range(3)),flush=True)
    print(f"TRIALS {trials} portfolio runs (2 calibres x 3 windows, pool {NSIM_POOL} + rand {NSIM_RAND} sims each, 3 costs), no parameter search. Elapsed {time.time()-t0:.0f}s. NOTE legacy same-day misalignment NOT executable; exec headline. Random=same gate/slots/hold/cost from same-day eligible (exec: fillable at t+1 open); open-fill/slippage 未核实; weekly t overlap optimistic; paper only.")
