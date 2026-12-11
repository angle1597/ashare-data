#!/usr/bin/env python3
"""Item 306: seed robustness of strategy 62 with 100 seeds.
Engine identical to item 292 A arm (=62): 8 slots, hold 10d, T signal/T+1 close buy,
gate=main-board EW level above 20d MA, gate-closed hold cash, cold 3 conditions.
Seed set: cold-pick rng seed=k for k=0..99 (first 30 identical to items 62/292).
Costs 0.25/0.5/1% round-trip. Main board incl delisted, point-in-time isST.
Reports terminal/drawdown distributions, median vs seed count (nested prefixes
10/30/50/100), segments (standalone), yearly (continuous), weekly t distribution
(per-seed t vs EW bench + seed-mean t). Data: cache_full5_v2 + bs_aligned_v2.
"""
import json, os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]}")

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)     # sealed limit-up: cannot buy at close
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)    # sealed limit-down: cannot sell
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60 - 1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
mask = elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
# market-wide sealed limit-up / limit-down counts (main board, non-ST)
lu_cnt = (main & ~ISST & luS).sum(1); dn_cnt = (main & ~ISST & dnS).sum(1)

S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days)")

def run(mode, K=8, Hd=10, costs=(0.0025,0.005,0.01), nsim=100, start=S, end=E):
    cold=[None]*T; rand=[None]*T
    for t in range(start,end):
        idx=np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx): cold[t]=idx
        idx=np.where(elig[t] & traded[t] & ~luS[t])[0]
        if len(idx): rand[t]=idx
    nc=len(costs); fin=np.zeros((nsim,nc)); mdd=np.zeros((nsim,nc)); ntr=np.zeros(nsim)
    curves=[]; all_trades=[]; occ=np.zeros((nsim,end-start+1))
    for k in range(nsim):
        rngc=np.random.default_rng(k); rngr=np.random.default_rng(10000+k)
        cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K; typ=['']*K
        eq=np.zeros((end-start+1,nc)); tl=[]
        for t in range(start,end+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    r=P[t,i]/P[ent[j],i]-1
                    cap[j]*=(1+r-np.array(costs)); hold[j]=-1; tl.append((ent[j],t,i,r,typ[j]))
            if t<end:
                if mode=='nogate' or above[t]:
                    cands,rng,tp=cold[t],rngc,'cold'
                elif mode=='random_closed':
                    cands,rng,tp=rand[t],rngr,'rand_closed'
                else:
                    cands=None
                if cands is not None:
                    free=[j for j in range(K) if hold[j]<0]
                    if free:
                        held=set(h for h in hold if h>=0)
                        cl=[i for i in cands if i not in held]
                        pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                        for j,i in zip(free,pick):
                            hold[j]=int(i); ent[j]=t; exd[j]=t+Hd; typ[j]=tp
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-start]=v.sum(0); occ[k,t-start]=sum(1 for h in hold if h>=0)
        fin[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0); ntr[k]=len(tl)
        curves.append(eq); all_trades.append(tl)
    return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves),trades=all_trades,occ=occ,start=start,end=end)


def q(x):
    x=np.asarray(x,float)
    return (f"min={x.min():.3f} p10={np.percentile(x,10):.3f} p25={np.percentile(x,25):.3f} "
            f"med={np.median(x):.3f} mean={x.mean():.3f} p75={np.percentile(x,75):.3f} "
            f"p90={np.percentile(x,90):.3f} max={x.max():.3f} sd={x.std(ddof=1):.3f} iqr={np.percentile(x,75)-np.percentile(x,25):.3f}")

gate_open=int(above[S:E].sum()); gate_closed=(E-S)-gate_open
mx=cur=0
for t in range(S,E):
    cur=0 if above[t] else cur+1; mx=max(mx,cur)
print(f"GATE open={gate_open} closed={gate_closed} closed_share={gate_closed/(E-S):.3f} longest_closed_streak_td={mx}")
cn=np.array([int(mask[t].sum()) for t in range(S,E)])
print(f"FUNNEL cold candidates/day med={np.median(cn):.0f} mean={cn.mean():.2f} zero_days={int((cn==0).sum())}")
print("SEEDS cold-pick rng seed=0..99 (100 seeds; first 30 = items 62/292 seed set)")

A=run('cash',nsim=100)
print(f"TRADES per-seed n: {q(A['ntr'])} occ_mean={A['occ'].mean():.2f}")
for ci,c in ((0,'0.25%'),(1,'0.5%'),(2,'1%')):
    print(f"FIN cost {c}: {q(A['fin'][:,ci])} share_fin>1={np.mean(A['fin'][:,ci]>1):.3f} share_fin>2={np.mean(A['fin'][:,ci]>2):.3f}")
    print(f"MDD cost {c}: {q(A['mdd'][:,ci])}")
# median stability: nested prefixes + bootstrap resample of 100 (rng 306, 2000 draws) for scale
rngb=np.random.default_rng(306)
for ci,c in ((0,'0.25%'),(1,'0.5%'),(2,'1%')):
    f=A['fin'][:,ci]
    pref=" ".join(f"n{n}:med={np.median(f[:n]):.3f},p10={np.percentile(f[:n],10):.3f},p90={np.percentile(f[:n],90):.3f}" for n in (10,30,50,100))
    print(f"MEDIAN-STABILITY FIN cost {c} nested-prefix {pref}")
    for n in (10,30,50,100):
        meds=np.median(rngb.choice(f,size=(2000,n),replace=True),axis=1)
        print(f"BOOTSTRAP-MEDIAN cost {c} n={n}: sd={meds.std(ddof=1):.3f} p10={np.percentile(meds,10):.3f} p90={np.percentile(meds,90):.3f} (2000 resamples rng=306, from 100-seed empirical dist)")
    md=A['mdd'][:,ci]
    print(f"MEDIAN-STABILITY MDD cost {c} nested-prefix "+" ".join(f"n{n}:med={np.median(md[:n]):.3f}" for n in (10,30,50,100)))
# rank of first-30 median inside 100
for ci,c in ((1,'0.5%'),):
    f=A['fin'][:,ci]; print(f"CHECK first30 med={np.median(f[:30]):.3f} vs 100 med={np.median(f):.3f} diff={np.median(f[:30])-np.median(f):+.3f} pctile_of_first30med_in_100={100*np.mean(f<np.median(f[:30])):.1f}")

dd=np.array(days[S:E+1])
cur=A['curves'][:,:,1]
yr={}
for y in range(2021,2027):
    idx=np.where([x[:4]==str(y) for x in dd])[0]
    i0=max(idx[0]-1,0); rr=cur[:,idx[-1]]/cur[:,i0]-1 if y>2021 else cur[:,idx[-1]]-1
    yr[y]=f"med={np.median(rr):.3f} p10={np.percentile(rr,10):.3f} p90={np.percentile(rr,90):.3f} share>0={np.mean(rr>0):.3f}"
    print(f"YEARLY continuous 0.5% {y}: {yr[y]}")
for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
    s0=days.index(next(x for x in days if x>=a)); e0=max(i for i,x in enumerate(days) if x<=b)
    o=run('cash',nsim=100,start=s0,end=e0)
    for ci,c in ((0,'0.25%'),(1,'0.5%'),(2,'1%')):
        print(f"SEGMENT {seg} standalone cost {c}: FIN {q(o['fin'][:,ci])} MDDmed={np.median(o['mdd'][:,ci]):.3f} ntr_med={np.median(o['ntr']):.0f}")

def weekly(o,ci=1):
    cur=o['curves'][:,:,ci]; out={}
    lr=np.diff(np.log(cur),axis=1)
    for i,x in enumerate(dd[1:]):
        key=dt.date.fromisoformat(x).isocalendar()[:2]
        out[key]=out.get(key,0)+lr[:,i]
    return np.array([out[k] for k in sorted(out)])  # weeks x seeds
wa=weekly(A)
wk={}
for i,x in enumerate(dd[1:]):
    key=dt.date.fromisoformat(x).isocalendar()[:2]; wk[key]=wk.get(key,0)+mret[S+1+i]
br=np.array([wk[k] for k in sorted(wk)])
for ci,c in ((0,'0.25%'),(1,'0.5%'),(2,'1%')):
    w=weekly(A,ci); diff=w-br[:,None]
    ts=np.array([stats.ttest_1samp(diff[:,k],0).statistic for k in range(100)])
    ps=np.array([stats.ttest_1samp(diff[:,k],0).pvalue for k in range(100)])
    tmean,pmean=stats.ttest_1samp(diff.mean(1),0)
    print(f"WEEKLY cost {c} vs EQW bench weeks={len(br)} seed-mean mean_diff={diff.mean():.5f} t={tmean:.2f} p={pmean:.4f}")
    print(f"WEEKLY-T-DIST cost {c} per-seed t: {q(ts)} share_t>0={np.mean(ts>0):.3f} share_p<0.05={np.mean(ps<0.05):.3f} share_p<0.10={np.mean(ps<0.10):.3f}")
    # t of seed-mean using only prefixes
    print(f"WEEKLY-T seed-mean by prefix cost {c}: "+" ".join(f"n{n}:t={stats.ttest_1samp(diff[:,:n].mean(1),0).statistic:.2f}" for n in (10,30,50,100)))
lv=np.cumprod(1+mret[S+1:E+1]); pk=np.maximum.accumulate(lv)
print(f"BENCH main-board EW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")
rr=np.array([r-0.005 for tl in A['trades'] for en,ex,i,r,t2 in tl])
print(f"TRADES pooled 100 seeds 0.5% net: n={len(rr)} mean={rr.mean():.4f} med={np.median(rr):.4f} win={np.mean(rr>0):.3f} (overlapping, not independent)")
print("NOTE: nested prefixes share seeds (not independent estimates); bootstrap resamples empirical 100-seed dist, adds no new info. "
      "Params full-sample chosen, no rolling OOS. Close-fill slippage 未核实. Paper only.")
