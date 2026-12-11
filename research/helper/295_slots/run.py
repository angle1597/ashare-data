#!/usr/bin/env python3
"""Item 295: 62 slot-count neighbourhood K=4/6/8/10/12 (only K varies, weight=1/K).
62 = cold pool (r20 pct>0.6 & amt20 pct<=0.2 & off60 pct<=0.2), T signal, T+1 close buy
(entry-day recheck elig/traded/not sealed limit-up, gate: main-board EQW above 20d MA),
hold 10 trading days close sell (sealed limit-down/suspension defer), empty slots cash.
Main board, point-in-time isST, incl. delisted, listed>=120d, price>=3, no |R|>25% in 60d.
Costs 0.25/0.5/1% round-trip per trade. 30 seeds (0..29) each K; control = same-shape
random eligible picks under same gate (seed stream 10000+k) + main-board EQW bench.
Engine verbatim from item 292 (62/240/289); K=8 must reproduce 2.535.
Data: cache_full5_v2.npz + bs_aligned_v2.npz (daily_bs.parquet-derived point-in-time isST).
Trials: 5 slot counts x 3 costs, pre-fixed neighbourhood, no other search.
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

def run(mode, K=8, Hd=10, costs=(0.0025,0.005,0.01), nsim=30, start=S, end=E):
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
                if above[t]:
                    if mode=='cold': cands,rng,tp=cold[t],rngc,'cold'
                    else: cands,rng,tp=rand[t],rngr,'rand'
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

def summ(o,ci=1):
    f=o["fin"][:,ci]
    return dict(med=round(float(np.median(f)),3),p10=round(float(np.percentile(f,10)),3),
                p90=round(float(np.percentile(f,90)),3),mdd_med=round(float(np.median(o["mdd"][:,ci])),3),
                ntr=int(np.median(o["ntr"])))


KS=(4,6,8,10,12)
gate_open=int(above[S:E].sum()); gate_closed=(E-S)-gate_open
print(f"GATE open={gate_open} closed={gate_closed} closed_share={gate_closed/(E-S):.3f}")
cn=np.array([int(mask[t].sum()) for t in range(S,E)])
print(f"FUNNEL cold candidates/day(signal-day mask) med={np.median(cn):.0f} mean={cn.mean():.2f} zero_days={int((cn==0).sum())} max={cn.max()}")

res={}; rnd={}
for K in KS:
    o=run('cold',K=K); res[K]=o
    for ci,c in ((0,'0.25%'),(1,'0.5%'),(2,'1%')):
        s=summ(o,ci)
        print(f"FULL K={K} cost={c} med={s['med']} p10={s['p10']} p90={s['p90']} spread90_10={s['p90']-s['p10']:.3f} "
              f"mdd_med={s['mdd_med']} mdd_p10={np.percentile(o['mdd'][:,ci],10):.3f} ntr_med={s['ntr']} "
              f"occ_mean={o['occ'].mean():.2f} occ_share={o['occ'].mean()/K:.3f} cash_share={1-o['occ'].mean()/K:.3f}",flush=True)
    r=run('rand',K=K); rnd[K]=r
    s=summ(r,1)
    print(f"CONTROL random-sameshape K={K} cost=0.5% med={s['med']} p10={s['p10']} p90={s['p90']} mdd_med={s['mdd_med']} ntr_med={s['ntr']} "
          f"sel_contrib_med_diff={summ(o,1)['med']-s['med']:.3f}",flush=True)
    # paired vs K=8 filled later; per-trade pooled
    rr=np.array([x[3]-0.005 for tl in o['trades'] for x in tl])
    print(f"TRADES K={K} pooled_n={len(rr)} net0.5 mean={rr.mean():.4f} med={np.median(rr):.4f} win={np.mean(rr>0):.3f}")

for K in KS:
    if K==8: continue
    d=res[K]['fin'][:,1]-res[8]['fin'][:,1]
    print(f"PAIRED K={K} minus K=8 (same seed,0.5%): diff_med={np.median(d):.3f} p10={np.percentile(d,10):.3f} p90={np.percentile(d,90):.3f} share_K>K8={np.mean(d>0):.3f}")

dd=np.array(days[S:E+1])
for K in KS:
    cur=res[K]['curves'][:,:,1]; yr={}
    for y in range(2021,2027):
        idx=np.where([x[:4]==str(y) for x in dd])[0]
        i0=max(idx[0]-1,0); rr=cur[:,idx[-1]]/cur[:,i0]-1 if y>2021 else cur[:,idx[-1]]-1
        yr[y]=(round(float(np.median(rr)),3),round(float(np.percentile(rr,10)),3))
    print(f"YEARLY K={K} 0.5% med/p10: {yr}")

def seg_run(K,a,b):
    s0=days.index(next(x for x in days if x>=a)); e0=max(i for i,x in enumerate(days) if x<=b)
    return run('cold',K=K,start=s0,end=e0)
for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
    for K in KS:
        print(f"SEGMENT {seg} K={K} standalone 0.5%: {summ(seg_run(K,a,b),1)}",flush=True)

def weekly(o,ci=1):
    cur=o['curves'][:,:,ci]; out={}
    lr=np.diff(np.log(np.maximum(cur,1e-12)),axis=1)
    for i,x in enumerate(dd[1:]):
        key=dt.date.fromisoformat(x).isocalendar()[:2]
        out[key]=out.get(key,0)+lr[:,i]
    return np.array([out[k] for k in sorted(out)])
wk={}
for i,x in enumerate(dd[1:]):
    key=dt.date.fromisoformat(x).isocalendar()[:2]; wk[key]=wk.get(key,0)+mret[S+1+i]
br=np.array([wk[k] for k in sorted(wk)])
w8=weekly(res[8]).mean(1)
for K in KS:
    w=weekly(res[K]).mean(1)
    for tag,diff in ((f"K={K} vs EQW",w-br),(f"K={K} vs K=8",w-w8)):
        if K==8 and tag.endswith('vs K=8'): continue
        t,p=stats.ttest_1samp(diff,0)
        print(f"WEEKLY {tag}: n={len(diff)} mean_weekly_diff={diff.mean():.5f} t={t:.2f} p={p:.4f}")
lv=np.cumprod(1+mret[S+1:E+1]); pk=np.maximum.accumulate(lv)
print(f"BENCH main-board EQW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")

# fixed-param yearly standalone + rolling selection of K by prior 3y (test 2024/25/26)
fy={}
for y in range(2021,2027):
    a=f"{y}-01-01"; b="2026-11-30" if y==2026 else f"{y}-12-31"
    fy[y]={K:summ(seg_run(K,a,b),1)['med'] for K in KS}
    print(f"FIXED yearly standalone {y} 0.5% med by K: {fy[y]}",flush=True)
for K in KS:
    print(f"FIXED cum2023-26 K={K}: {np.prod([fy[y][K] for y in (2023,2024,2025,2026)]):.3f}")
cum=1.0; picks=[]
for y in (2024,2025,2026):
    prior={K:float(np.prod([fy[yy][K] for yy in (y-3,y-2,y-1)])) for K in KS}
    best=max(prior,key=prior.get); picks.append((y,best,round(prior[best],3),fy[y][best]))
    cum*=fy[y][best]
print(f"ROLLING-OOS choose K by prior-3y standalone med product, test next year: picks={picks} cum2024-26={cum:.3f}")
for K in KS:
    print(f"ROLLING compare fixed K={K} cum2024-26={np.prod([fy[y][K] for y in (2024,2025,2026)]):.3f}")
print("NOTE: params full-sample-chosen neighbourhood; rolling only re-selects K among 5. "
      "Weekly t uses seed-mean curve, 10d overlap => significance optimistic. Close-fill slippage 未核实. Paper only.")
