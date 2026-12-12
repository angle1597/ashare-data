"""571 cold-pool holding-period neighbourhood (descriptive, no selection): reuse 567/563/558 BASE cold candidates, gate above, s=t-1 signal, t close buy (skip sealed limit-up/suspension), K=8 slots, sell at close after Hd trading days (sealed limit-down/suspension defer, force at window end), roundtrip additive cost net=gross-C. Only Hd in {5,8,10,12,15} varies, seeds 0..199. Paper only, no orders, no recommendation."""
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


COSTS=[0.0025,0.005,0.01]
CLAB=["0.25%","0.5%","1%"]
def run_port(cand_,seeds,start=S,end=E,K=8,Hd=10,costs=COSTS):
    costs=np.array(costs); nc=len(costs); seeds=list(seeds)
    fin=np.zeros((len(seeds),nc)); mdd=np.zeros((len(seeds),nc)); ntr=np.zeros(len(seeds))
    occ=np.zeros((len(seeds),end-start+1)); alltrades=[]; eqs=np.zeros((len(seeds),end-start+1,nc))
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
        eqs[si]=eq; fin[si]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[si]=(eq/pk-1).min(0)
        ntr[si]=tl; alltrades.append(trades)
    return dict(fin=fin,mdd=mdd,ntr=ntr,occ=occ,trades=alltrades,K=K,eqs=eqs,start=start,end=end)

def stats(f):
    return dict(med=float(np.median(f)),p10=float(np.percentile(f,10)),p90=float(np.percentile(f,90)),
                pge2=float((f>=2).mean()),pge1=float((f>=1).mean()),plt1=float((f<1).mean()))



# ===== 571: holding-period neighbourhood, descriptive only =====
HDS=[5,8,10,12,15]
# benchmark: main-board equal weight (mret/lvl from engine head), invested at start close
def bench_term(a,b):  # buy at a close, sell at b close
    return float(np.prod(1+mret[a+1:b+1]))
# week-end indices within [S,E]: last trading day of each ISO week
wk_end=[]
for t in range(S,E+1):
    y,w,_=dt.date.fromisoformat(days[t]).isocalendar()
    if t==E or dt.date.fromisoformat(days[t+1]).isocalendar()[:2]!=(y,w):
        wk_end.append(t)
wk_end=np.array(wk_end)
# benchmark weekly returns: lvl ratio between consecutive week ends, first from S-1 close lvl
bench_wk=np.empty(len(wk_end)); prev=lvl[S-1]
for i,t in enumerate(wk_end):
    bench_wk[i]=lvl[t]/prev-1; prev=lvl[t]
def tstat(x):
    x=np.asarray(x,float); n=len(x)
    if n<3 or x.std(ddof=1)==0: return float('nan'),n
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(n))),n
bt,bn=tstat(bench_wk)
print(f"BENCH main_equal_weight term_{days[S]}close_to_{days[E]}close={bench_term(S,E):.4f} weekly_n={bn} weekly_mean={bench_wk.mean():.6f} weekly_t={bt:.4f}")
seg_bounds=[("2021-2023",S,max(i for i,x in enumerate(days) if x<="2023-12-31")),
            ("2024-2026",min(i for i,x in enumerate(days) if x>="2024-01-01"),E)]
for lab,a,b in seg_bounds:
    print(f"BENCH_SEG {lab} {days[a]}..{days[b]} term={bench_term(a,b):.4f}")
years=sorted(set(int(days[t][:4]) for t in range(S,E+1)))
results={}
for Hd in HDS:
    o=run_port(cand,range(200),K=8,Hd=Hd)
    results[Hd]=o
    line=f"HD {Hd} ntr_med={np.median(o['ntr']):.0f} ntr_min={o['ntr'].min():.0f} ntr_max={o['ntr'].max():.0f} occ_mean={o['occ'].mean():.4f}"
    for ci,cl in enumerate(CLAB):
        s=stats(o['fin'][:,ci])
        line+=f" | cost{cl} med={s['med']:.4f} p10={s['p10']:.4f} p90={s['p90']:.4f} P_ge2={s['pge2']:.4f} P_lt1={s['plt1']:.4f} mdd_med={np.median(o['mdd'][:,ci]):.4f}"
    print(line,flush=True)
    # weekly t at 0.5% (cost idx1): per-seed week-end eq returns, first week from 1.0
    eq=o['eqs'][:,wk_end-S,1]  # seeds x weeks
    wk=np.empty_like(eq); wk[:,0]=eq[:,0]-1; wk[:,1:]=eq[:,1:]/eq[:,:-1]-1
    ts=np.array([tstat(wk[si])[0] for si in range(200)])
    # seed-averaged weekly return and excess vs benchmark
    avg_wk=wk.mean(0); at,_=tstat(avg_wk); et,_=tstat(avg_wk-bench_wk)
    # per-seed excess t median
    ets=np.array([tstat(wk[si]-bench_wk)[0] for si in range(200)])
    print(f"WEEKLY Hd={Hd} cost0.5% nweeks={len(wk_end)} per_seed_t med={np.median(ts):.4f} p10={np.percentile(ts,10):.4f} p90={np.percentile(ts,90):.4f} seedavg_weekly_mean={avg_wk.mean():.6f} seedavg_t={at:.4f} excess_vs_bench_seedavg_t={et:.4f} excess_per_seed_t_med={np.median(ets):.4f} bench_weekly_t={bt:.4f}",flush=True)
    results[Hd]['weekly_t_med']=float(np.median(ts)); results[Hd]['nweeks']=len(wk_end)
    # yearly event net mean at 0.5%: per-seed mean of (gross-1-0.005) by entry year, median across seeds
    yline=f"YEARLY Hd={Hd} cost0.5% event_net_mean_per_seed_median:"
    for y in years:
        per=[]
        for trs in o['trades']:
            v=[g-1-0.005 for _,ent,_,_,g in trs if int(days[ent][:4])==y]
            if v: per.append((np.mean(v),len(v)))
        if per:
            yline+=f" {y}:mean={np.median([p[0] for p in per]):+.4f},ntr_med={np.median([p[1] for p in per]):.0f}"
        else:
            yline+=f" {y}:none"
    print(yline,flush=True)
    # segments, capital reset, 0.5% (run all 3 costs, report 0.5%)
    for lab,a,b in seg_bounds:
        so=run_port(cand,range(200),start=a,end=b,K=8,Hd=Hd)
        s=stats(so['fin'][:,1])
        print(f"SEGMENT Hd={Hd} {lab} {days[a]}..{days[b]} cost0.5% med={s['med']:.4f} p10={s['p10']:.4f} p90={s['p90']:.4f} P_ge2={s['pge2']:.4f} mdd_med={np.median(so['mdd'][:,1]):.4f} ntr_med={np.median(so['ntr']):.0f} bench_term={bench_term(a,b):.4f}",flush=True)

# Hd=10 reproduction note vs historical eight-slot magnitude (old universe, unverified here)
o10=results[10]; s10=stats(o10['fin'][:,1])
print(f"REPRO Hd=10 K8 cost0.5% med={s10['med']:.4f} p10={s10['p10']:.4f} p90={s10['p90']:.4f} mdd_med={np.median(o10['mdd'][:,1]):.4f} ntr_med={np.median(o10['ntr']):.0f} (historical cold 8x10d ~2.59x/-29% was pre-rebuild universe, not directly comparable; magnitude check only)")
# multiple-comparison discount: best of 5 Hd by per-seed-median weekly t
best=max(HDS,key=lambda h:results[h]['weekly_t_med'])
tbest=results[best]['weekly_t_med']; df=results[best]['nweeks']-1
from scipy.stats import t as tdist
p_raw=float(2*tdist.sf(abs(tbest),df))
p_bonf=min(1.0,5*p_raw); p_sidak=1-(1-p_raw)**5
print(f"MULTCOMP best_of_5_by_weekly_t_med Hd={best} t_med={tbest:.4f} df={df} p_raw_two_sided={p_raw:.6g} p_bonferroni_x5={p_bonf:.6g} p_sidak={p_sidak:.6g} (descriptive discount only; 5 Hd share same history/candidates, tests highly correlated so Bonferroni/Sidak conservative; per-seed t median is not a single-sample t, p is illustrative/unverified as formal inference)")
for Hd in HDS:
    tt=results[Hd]['weekly_t_med']
    pp=float(2*tdist.sf(abs(tt),df))
    print(f"MULTCOMP_ALL Hd={Hd} t_med={tt:.4f} p_raw={pp:.6g} p_bonf={min(1,5*pp):.6g}")
print("TRIALS 5 holding periods {5,8,10,12,15} x 3 costs x 200 seeds, K=8 only, no other parameter scan/selection in this item; rule family ~15000 sets unverified; best-of-5 must carry multiple-comparison discount above")
print("NOTE weekly t: week-end mark-to-market eq at 0.5% cost, cost deducted at exit only, overlapping holds => weekly returns autocorrelated, t overstated/unverified as formal inference; seeds share same history so seed dispersion = draw-luck only; segment capital reset each segment; yearly = event net mean by entry year (median across seeds); Cf dividend unverified; delist proxy unverified; real slippage/impact unverified. Descriptive neighbourhood only: no optimum selected, no recommendation, paper only, no orders.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
