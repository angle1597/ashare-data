#!/usr/bin/env python3
"""Item 366: rule-62 G4 gate switch: none / MA10 / MA20 / MA60 / MA120.
Frozen 62 old calibre (349/353 engine): main board incl delisted, PIT isST
excluded, listed>=120d, close>=3, no |R|>25% prior 60d; signal t-1
G1 r20 pct>0.6 / G2 amt20 pct<=0.2 / G3 off60 pct<=0.2; buy t close
(traded, not sealed LU, elig[t]), hold 10d, sell close (sealed LD/suspension
defer), 8 slots seeds 0..29, costs 0.25/0.5/1% roundtrip,
2021-01-04..2026-11-30. ONLY G4 window varies (5 cells).
GATE TIMING (explicit, old calibre): gate uses entry day t main-board EW
level lvl[t] vs its W-day MA including t, i.e. lvl[t]>MA_W[t], while buying
at t close. Item 348 showed this is a same-day timing misalignment (gate
not knowable before t close); kept ONLY for like-for-like comparison with
the 2.535 anchor, NOT executable as stated. Signal-day-known gate would be
lvl[t-1]>MA_W[t-1] (348 clean CLOSE 1.926@0.5% for W=20) - not rerun here.
Random control: same gate/slots/hold/costs, pool=elig[t-1]&elig[t] (353
semantics), seeds 0..29, full window only. Yearly/segment standalone =
pseudo-OOS (params full-sample chosen), NOT rolling OOS. Paper only."""
import os, hashlib, datetime as dt, time
import numpy as np, pandas as pd
from scipy import stats
t0=time.time()
W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"INPUT_SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()}",flush=True)
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
print(f"DATA v2 T={T} N={N} days {days[0]}..{days[-1]}")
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
bad60=rsum(bad,61)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x,el):
    P=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(el[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P[t,idx]=(o+0.5)/len(idx)
    return P
pr,pa,po=pct(r20,elig),pct(amt20,elig),pct(off60,elig)
G=[elig&(pr>0.6),elig&(pa<=0.2),elig&(po<=0.2)]
mask=G[0]&G[1]&G[2]
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret)
S=days.index(next(x for x in days if x>="2021-01-04"))
E=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days)")
for i,nm in enumerate(["G1_r20>0.6","G2_amt20<=0.2","G3_off60<=0.2"]):
    base=elig[S-1:E-1].sum(); pas=G[i][S-1:E-1].sum()
    print(f"FUNNEL {nm}: pass={int(pas)}/{int(base)} share={pas/base:.4f} per_day={pas/(E-S-1):.1f}")
print(f"FUNNEL elig_per_day={elig[S-1:E-1].sum()/(E-S-1):.1f} mask62_per_day={mask[S-1:E-1].sum()/(E-S-1):.2f}")

GATES={}
GATES["none"]=np.ones(T,dtype=bool)
for w_ in (10,20,60,120):
    ma=pd.Series(lvl).rolling(w_).mean().values
    GATES[f"MA{w_}"]=lvl>ma
exec_t=traded&~luS&elig
def make_cand(pool_mask,gate):
    cand=[None]*T
    for t in range(S,E):
        if not gate[t]: continue
        idx=np.where(pool_mask[t-1]&exec_t[t])[0]
        if len(idx): cand[t]=idx
    return cand
CAND={k:make_cand(mask,g) for k,g in GATES.items()}
RCAND={k:make_cand(elig,g) for k,g in GATES.items()}
for k,g in GATES.items():
    print(f"GATE {k}: open_days={int(g[S:E].sum())}/{E-S} share={g[S:E].mean():.4f} "
          f"cand_total={sum(len(CAND[k][t]) for t in range(S,E) if CAND[k][t] is not None)} "
          f"cand_days={sum(1 for t in range(S,E) if CAND[k][t] is not None)}")

def run_port(cand,seeds,start=S,end=E,K=8,Hd=10,costs=(0.0025,0.005,0.01)):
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
                    cap[j]*=(1+P[t,i]/P[ent[j],i]-1-costs); tl+=1; hold[j]=-1
            if t<end and cand[t] is not None and len(cand[t]):
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0)
                    cl=[int(i) for i in cand[t] if i not in held]
                    if cl:
                        pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                        for j,i in zip(free,pick):
                            hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            occ[si,t-start]=sum(1 for h in hold if h>=0)
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-start]=v.sum(0)
        fin[si]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[si]=(eq/pk-1).min(0); curves.append(eq); ntr[si]=tl
    return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves),occ=occ)

def summ(o,ci):
    f=o["fin"][:,ci]
    return (f"med={np.median(f):.3f} p10={np.percentile(f,10):.3f} p90={np.percentile(f,90):.3f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.3f} ntr_med={int(np.median(o['ntr']))}")

lv=np.cumprod(1+mret[S+1:E+1]); pk=np.maximum.accumulate(lv)
print(f"BENCH main-board EW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")
for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
    s0=days.index(next(x for x in days if x>=a)); e0=max(i for i,x in enumerate(days) if x<=b)
    lv2=np.cumprod(1+mret[s0+1:e0+1]); pk2=np.maximum.accumulate(lv2)
    print(f"BENCH_EW segment={seg} fin={lv2[-1]:.3f} mdd={(lv2/pk2-1).min():.3f}")
for y in range(2021,2027):
    idx=[t for t in range(S,E+1) if days[t][:4]==str(y)]
    print(f"BENCH_EW year={y} ret={np.prod(1+mret[idx])-1:.4f} ndays={len(idx)}")

dd=np.array(days[S:E+1]); wk={}
for i,x in enumerate(dd[1:]):
    k=dt.date.fromisoformat(x).isocalendar()[:2]; wk[k]=wk.get(k,0)+mret[S+1+i]
br=np.array([wk[k] for k in sorted(wk)])
print(f"WEEKS independent_iso_weeks={len(br)}")
def weekly(curves):
    out={}; lr=np.diff(np.log(np.maximum(curves,1e-12)),axis=1)
    for i,x in enumerate(dd[1:]):
        k=dt.date.fromisoformat(x).isocalendar()[:2]; out[k]=out.get(k,0)+lr[:,i]
    return np.array([out[k] for k in sorted(out)])

for k in ("none","MA10","MA20","MA60","MA120"):
    o=run_port(CAND[k],range(30))
    for ci,c in enumerate(["0.25%","0.5%","1%"]):
        print(f"GATE={k} FULL cost={c}: {summ(o,ci)} occ_mean={o['occ'].mean():.2f}")
    if k=="MA20":
        med=float(np.median(o["fin"][:,1])); md=float(np.median(o["mdd"][:,1]))
        print(f"ANCHOR MA20 vs known 2.535/-0.216: med={med:.3f} dev={med-2.535:+.3f} mdd={md:.3f} dev={md+0.216:+.3f}")
    wa=weekly(o["curves"][:,:,1])
    tt,pp=stats.ttest_1samp(wa.mean(1)-br,0)
    print(f"GATE={k} WEEKLY cost=0.5% vs EW: n_weeks={len(br)} mean_diff_log={np.mean(wa.mean(1)-br):.5f} t={tt:.2f} p={pp:.4f}")
    # matched random control, same gate
    orc=run_port(RCAND[k],range(30))
    for ci,c in enumerate(["0.25%","0.5%","1%"]):
        print(f"RANDOM gate={k} FULL cost={c}: {summ(orc,ci)} occ_mean={orc['occ'].mean():.2f}")
    wr=weekly(orc["curves"][:,:,1])
    tt2,pp2=stats.ttest_1samp(wa.mean(1)-wr.mean(1),0)
    tt3,pp3=stats.ttest_1samp(wr.mean(1)-br,0)
    print(f"GATE={k} WEEKLY cost=0.5% vs RANDOM(same gate): mean_diff_log={np.mean(wa.mean(1)-wr.mean(1)):.5f} t={tt2:.2f} p={pp2:.4f} | RANDOM vs EW t={tt3:.2f} p={pp3:.4f}")
    for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
        s0=days.index(next(x for x in days if x>=a)); e0=max(i for i,x in enumerate(days) if x<=b)
        os_=run_port(CAND[k],range(30),start=s0,end=e0)
        print(f"GATE={k} SEGMENT {seg} standalone: "+" | ".join(f"{c} {summ(os_,ci)}" for ci,c in enumerate(["0.25%","0.5%","1%"])))
    for y in range(2021,2027):
        s0=S if y==2021 else days.index(next(x for x in days if x>=f"{y}-01-01"))
        e0=E if y==2026 else max(i for i,x in enumerate(days) if x<=f"{y}-12-31")
        oy=run_port(CAND[k],range(30),start=s0,end=e0)
        print(f"GATE={k} YEAR {y} {days[s0]}..{days[e0]} cost=0.5%: {summ(oy,1)} occ={oy['occ'].mean():.2f}")
print(f"TRIALS 5 gate cells (none/10/20/60/120) x 3 costs; +5 matched random controls (not strategy cells). "
      f"Gate timing=entry-day t close lvl[t]>MA_W[t] OLD calibre with same-day misalignment per 348, comparison only, not executable. "
      f"Yearly/segment=pseudo-OOS not rolling OOS. Elapsed {time.time()-t0:.0f}s. close slippage未核实; paper only.")
