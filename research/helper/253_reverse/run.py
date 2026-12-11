#!/usr/bin/env python3
"""Item 253: reverse (mirror) test of cold-pool signal 62, directionality check.

Baseline 62 (helper-236 engine, unchanged): within eligible pool
  pct(r20) > 0.6  (20d gain top 40%)
  & pct(amt20) <= 0.2  (20d mean amount lowest 20%)
  & pct(off60) <= 0.2  (drawdown from 60d high deepest 20%)
Primary reverse_mirror (exact percentile mirror, predeclared):
  pct(r20) <= 0.4  (20d gain bottom 40%)
  & pct(amt20) > 0.8  (amount highest 20%)
  & pct(off60) > 0.8  (drawdown shallowest 20%, i.e. nearest 60d high)
Secondary diagnostic hot_intuitive (the colloquial 'hottest' reading; only the
r20 leg differs from the mirror -- top40 kept, amount/drawdown flipped):
  pct(r20) > 0.6 & pct(amt20) > 0.8 & pct(off60) > 0.8
Everything else identical across variants: eligible = main-board & price>=3 &
non-ST (point-in-time isST) & listed>=120d & no |ret|>25% in 61d; gate =
entry-day main-board EQW level > 20d MA (gate NOT flipped, to isolate the
signal legs); T signal, T+1 close buy (entry recheck eligible/traded/not
limit-up-sealed), 8 slots, hold 10d close sell (limit-down/suspension defer),
roundtrip costs 0.25/0.5/1%, 30 seeds. Percentiles within eligible pool.
Trials: 3 variants x 30 seeds x 3 costs + random control; no parameter search.
Also: candidate-level forward 10d return (entry close -> +10d close, gross,
overlapping, gated entry days) for baseline/reverse/hot/eligible, to separate
signal direction from slot-frequency/cost drag.
"""
import os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
from collections import Counter

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
T, N = C.shape
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]}")
print(f"prefix counter: {dict(Counter(s[:5] for s in syms))}")

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"main-board syms {int(main.sum())}/{N}")
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
base_common = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
elig = base_common & main & (Cf >= 3) & (~ISST)

def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
pr, pa, po = pct(r20), pct(amt20), pct(off60)
MASKS = {
 "baseline_62":    elig & (pr > 0.6)  & (pa <= 0.2) & (po <= 0.2),
 "reverse_mirror": elig & (pr <= 0.4) & (pa > 0.8)  & (po > 0.8),
 "hot_intuitive":  elig & (pr > 0.6)  & (pa > 0.8)  & (po > 0.8),
}

P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:,None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

def run(mask_, K=8, Hd=10, lag=1, costs=(0.0025,0.005,0.01),
        start="2021-01-04", end="2026-11-30", nsim=30, curve=False):
    s = days.index(next(x for x in days if x >= start)); e = max(i for i,x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s, e):
        if not above[t]: continue
        mm = mask_[t-lag] & traded[t] & elig[t] & ~luS[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    nc = len(costs); fin_ = np.zeros((nsim,nc)); mdd = np.zeros((nsim,nc)); ntr = np.zeros(nsim); curves=[]
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K,nc), 1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq = np.zeros((e-s+1,nc)); ntl=0
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t,i] and not dnS[t,i] or t == e):
                    r = P[t,i]/P[ent[j],i]-1; cap[j] *= (1+r-np.array(costs)); hold[j]=-1; ntl+=1
            if t < e and cands[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0); cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            v=cap.copy()
            for j in range(K):
                i=hold[j]
                if i>=0: v[j]=cap[j]*P[t,i]/P[ent[j],i]
            eq[t-s]=v.sum(0)
        fin_[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0); ntr[k]=ntl
        if curve: curves.append(eq)
    out=dict(fin=fin_,mdd=mdd,ntr=ntr,s=s,e=e)
    if curve: out["curves"]=np.array(curves)
    return out

def summ(o, ci):
    f=o["fin"][:,ci]; md=o["mdd"][:,ci]
    return dict(med=round(float(np.median(f)),3),p10=round(float(np.percentile(f,10)),3),
                p90=round(float(np.percentile(f,90)),3),mdd_med=round(float(np.median(md)),3),
                ntr=int(np.median(o["ntr"])), frac_below1=round(float((f<1).mean()),3))

def weekly_stats(o):
    cur = o["curves"][:,:,1]; dts = np.array(days[o["s"]:o["e"]+1])
    lr=np.diff(np.log(np.median(cur,axis=0))); br=mret[o["s"]+1:o["e"]+1]; wk={}
    for i,dd in enumerate(dts[1:]):
        key=dt.date.fromisoformat(dd).isocalendar()[:2]; wk.setdefault(key,[0.0,0.0]); wk[key][0]+=lr[i]; wk[key][1]+=br[i]
    keys=sorted(wk); a=np.array([wk[k][0] for k in keys]); b=np.array([wk[k][1] for k in keys])
    tt,pp=stats.ttest_rel(a,b); t0,p0=stats.ttest_1samp(a,0.0)
    return dict(n_weeks=len(keys), mean_wk=float(np.mean(a)), mean_wk_excess=float(np.mean(a-b)),
                t_excess=float(tt), p_excess=float(pp), t_abs=float(t0), p_abs=float(p0))

def yearly(o):
    cur = o["curves"][:,:,1]; dts = np.array(days[o["s"]:o["e"]+1]); yr={}
    for y in range(2021,2027):
        idx=np.where([x[:4]==str(y) for x in dts])[0]; i0=max(idx[0]-1,0); i1=idx[-1]
        rr = cur[:,i1]/cur[:,i0]-1 if y>2021 else cur[:,i1]-1
        yr[y]=(round(float(np.median(rr)),3), round(float(np.percentile(rr,10)),3))
    return yr

s0 = days.index("2021-01-04"); e0 = max(i for i,x in enumerate(days) if x <= "2026-11-30")
results, objs = {}, {}
for name, mask_ in MASKS.items():
    cand_per_day = mask_[s0:e0+1].sum(1); elig_per_day = elig[s0:e0+1].sum(1)
    o = run(mask_, curve=True); objs[name] = o
    seg1 = summ(run(mask_, end="2023-12-29"),1)
    seg2 = summ(run(mask_, start="2024-01-02"),1)
    r = dict(costs={f"cost{c}":summ(o,ci) for ci,c in enumerate((0.0025,0.005,0.01))},
             seg2021_23=seg1, seg2024_26=seg2,
             elig_mean=round(float(elig_per_day.mean()),1),
             cand_mean=round(float(cand_per_day.mean()),2),
             cand_median=float(np.median(cand_per_day)),
             zero_cand_days=int((cand_per_day==0).sum()), window_days=int(e0-s0+1))
    results[name]=r
    print(f"VARIANT {name}: {r}", flush=True)
    print(f"YEARLY {name} 0.5% med/p10: {yearly(o)}")
    ws = weekly_stats(o)
    print(f"WEEKLY {name}: n_weeks={ws['n_weeks']} mean_wk={ws['mean_wk']:.4f} mean_wk_excess={ws['mean_wk_excess']:.4f} "
          f"t_excess={ws['t_excess']:.2f} p_excess={ws['p_excess']:.4f} t_abs={ws['t_abs']:.2f} p_abs={ws['p_abs']:.4f}")

bench = float(lvl[e0]/lvl[s0-1])
bpk=np.maximum.accumulate(lvl[s0:e0+1]); bmdd=float((lvl[s0:e0+1]/bpk-1).min())
print(f"BENCH mainEQW terminal(2021-01-04..2026-11-30, from prev close)={bench:.3f} mdd={bmdd:.3f}")
print(f"BENCH alt lvl[e]/lvl[s]={lvl[e0]/lvl[s0]:.3f} (62/236 report convention 1.346)")
o_rc = run(elig)
print(f"RANDOM control gated: {{ {', '.join(f'cost{c}: {summ(o_rc,ci)}' for ci,c in enumerate((0.0025,0.005,0.01)))} }}")

# rolling fixed-param yearly standalone for primary reverse (+baseline for reference)
for name in ("baseline_62","reverse_mirror","hot_intuitive"):
    cum=1.0; parts={}
    for y in range(2023,2027):
        oy=run(MASKS[name], start=f"{y}-01-01", end=f"{y}-12-31" if y<2026 else "2026-11-30")
        sy=summ(oy,1); parts[y]=sy; cum*=sy["med"]
    print(f"ROLLING {name} fixed-param yearly standalone 0.5%: {parts} cum_product_of_medians={cum:.3f}")

# candidate-level forward 10d gross return, gated entry days, overlapping
def fwd(mask_):
    vals=[]
    for t in range(s0, e0-9):
        if not above[t]: continue
        mm = mask_[t-1] & traded[t] & elig[t] & ~luS[t]
        idx=np.where(mm)[0]
        if len(idx): vals.append(P[t+10,idx]/P[t,idx]-1)
    v=np.concatenate(vals) if vals else np.array([])
    return v
for name, mask_ in list(MASKS.items())+[("eligible_all", elig)]:
    v=fwd(mask_)
    # naive t (overlapping candidates/days -> inflated, diagnostic only)
    tt = float(v.mean()/(v.std(ddof=1)/np.sqrt(len(v)))) if len(v)>1 else float('nan')
    print(f"FWD10 {name}: n={len(v)} mean={v.mean():.4f} median={np.median(v):.4f} "
          f"p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f} win={float((v>0).mean()):.3f} naive_t={tt:.2f}")

bm = results['baseline_62']['costs']['cost0.005']
for name,r in results.items():
    c=r['costs']['cost0.005']
    print(f"DELTA_VS_BASE {name}: med {c['med']} ({c['med']-bm['med']:+.3f}) p10 {c['p10']} ({c['p10']-bm['p10']:+.3f}) "
          f"mdd {c['mdd_med']} ({c['mdd_med']-bm['mdd_med']:+.3f}) cand_mean {r['cand_mean']} ntr {c['ntr']}")
print("TRIALS: 3 variants (baseline + primary reverse mirror + hot diagnostic), each 30 seeds x 3 costs, + random control; no parameter search")
