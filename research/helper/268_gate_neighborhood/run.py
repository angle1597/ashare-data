#!/usr/bin/env python3
"""268: 62 gate neighbourhood robustness - replace main-board EW 20d MA gate with 10/20/60d.
Only 3 cells (10/20/60 replace), no parameter search beyond the mandated neighbourhood.
254 already did 60 overlay (20&60: 2.004) and 60 replace (2.095); this reruns 20/60
in the same engine as replication check and adds the missing 10d replace cell.
Gate: entry day t EW level > MA_k[t] (t close buy, same convention as original 20d gate
in 236/254). Below gate = no NEW entries; holdings held to schedule (10d), not force-sold.
Index = main-board equal-weight proxy (main&traded&~bad, clipped returns, as 236/254);
original CSI All Share / zhongzheng quanzhi consistency: unverified, no local data.
Engine = 236/254 62 engine verbatim except gate parameterised to above10/20/60."""
import json, math, datetime as dt
from collections import Counter, defaultdict
from datetime import date
import numpy as np, pandas as pd
from scipy import stats

W = "/home/hatch/workspace/18w-work"
COSTS = (0.0025, 0.005, 0.01)

# ================= 62 part (236 engine, gate parameterised) =================
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape
print(f"PANEL62 T={T} N={N} {days[0]}..{days[-1]} prefixes={dict(Counter(s[:5] for s in syms))}", flush=True)
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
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
elig62 = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) \
         & (amt20 > 0) & main & (Cf >= 3) & (~ISST)
def make_mask(elig):
    def pct(x):
        P = np.full_like(x, np.nan)
        for t in range(T):
            idx = np.where(elig[t])[0]
            if len(idx) < 300: continue
            o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
        return P
    return elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
mask62 = make_mask(elig62)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:,None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
ma10 = pd.Series(lvl).rolling(10).mean().values; above10 = lvl > ma10
ma20 = pd.Series(lvl).rolling(20).mean().values; above20 = lvl > ma20
ma60 = pd.Series(lvl).rolling(60).mean().values; above60 = lvl > ma60
s0 = days.index("2021-01-04"); e0 = max(i for i,x in enumerate(days) if x <= "2026-11-30")
win = slice(s0, e0+1)
print(f"FUNNEL panel_days={T} syms={N} window_days={e0-s0+1} "
      f"elig_stock_days={int(elig62[win].sum())} mask62_stock_days={int(mask62[win].sum())} "
      f"mask62_days_with_candidates={int((mask62[win].sum(1)>0).sum())}", flush=True)
print(f"GATE62 window_days={e0-s0+1} above10_days={int(above10[win].sum())} above20_days={int(above20[win].sum())} "
      f"above60_days={int(above60[win].sum())} 10&20={int((above10&above20)[win].sum())} 10only_vs20={int((above10&~above20)[win].sum())} "
      f"20only_vs10={int((~above10&above20)[win].sum())} neither10_20={int((~above10&~above20)[win].sum())} "
      f"20&60={int((above20&above60)[win].sum())} neither20_60={int((~above20&~above60)[win].sum())}", flush=True)
for y in range(2021, 2027):
    idx = [t for t in range(s0, e0+1) if int(days[t][:4]) == y]
    print(f"GATE62 year{y} days={len(idx)} above10={int(above10[idx].sum())} above20={int(above20[idx].sum())} above60={int(above60[idx].sum())}", flush=True)

def run62(mask_, elig, gate, K=8, Hd=10, lag=1, start="2021-01-04", end="2026-11-30", nsim=30):
    s = days.index(next(x for x in days if x >= start)); e = max(i for i,x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s, e):
        if not gate[t]: continue
        idx = np.where(mask_[t-lag] & traded[t] & elig[t] & ~luS[t])[0]
        if len(idx): cands[t] = idx
    nc = len(COSTS); fin_ = np.zeros((nsim,nc)); mdd = np.zeros((nsim,nc)); ntr = np.zeros(nsim); curves=[]
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K,nc), 1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq = np.zeros((e-s+1,nc)); ntl=0
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t,i] and not dnS[t,i] or t == e):
                    r = P[t,i]/P[ent[j],i]-1; cap[j] *= (1+r-np.array(COSTS)); hold[j]=-1; ntl+=1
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
        curves.append(eq)
    return dict(fin=fin_, mdd=mdd, ntr=ntr, s=s, e=e, curves=np.array(curves))

def summ62(o, ci):
    f=o["fin"][:,ci]
    return dict(med=round(float(np.median(f)),3), p10=round(float(np.percentile(f,10)),3),
                p90=round(float(np.percentile(f,90)),3),
                mdd_med=round(float(np.median(o["mdd"][:,ci])),3), ntr=int(np.median(o["ntr"])))

def yearly62(o):
    cur = o["curves"][:,:,1]; dts = np.array(days[o["s"]:o["e"]+1]); yr={}
    for y in range(2021,2027):
        idx=np.where([x[:4]==str(y) for x in dts])[0]; i0=max(idx[0]-1,0); i1=idx[-1]
        rr = cur[:,i1]/cur[:,i0]-1 if y>2021 else cur[:,i1]-1
        yr[y]=(round(float(np.median(rr)),3), round(float(np.percentile(rr,10)),3))
    return yr

def weekly62(o):
    cur = o["curves"][:,:,1]; dts = np.array(days[o["s"]:o["e"]+1])
    lr=np.diff(np.log(np.median(cur,axis=0))); br=mret[o["s"]+1:o["e"]+1]; wk={}
    for i,dd in enumerate(dts[1:]):
        key=dt.date.fromisoformat(dd).isocalendar()[:2]; wk.setdefault(key,[0.0,0.0])
        wk[key][0]+=lr[i]; wk[key][1]+=br[i]
    keys=sorted(wk); a=np.array([wk[k][0] for k in keys]); b=np.array([wk[k][1] for k in keys])
    tt,pp=stats.ttest_rel(a,b)
    return dict(n_weeks=len(keys), mean_wk_excess=round(float(np.mean(a-b)),4),
                t=round(float(tt),2), p=round(float(pp),4))

GATES62 = {"replace10": above10, "base20": above20, "replace60": above60}
res62 = {}
for name, gate in GATES62.items():
    o = run62(mask62, elig62, gate)
    seg1 = summ62(run62(mask62, elig62, gate, end="2023-12-29"),1)
    seg2 = summ62(run62(mask62, elig62, gate, start="2024-01-02"),1)
    orc = run62(elig62, elig62, gate)
    roll = {}; cum = 1.0
    for y in range(2023,2027):
        oy = run62(mask62, elig62, gate, start=f"{y}-01-01", end=f"{y}-12-31" if y<2026 else "2026-11-30")
        roll[y] = summ62(oy,1); cum *= roll[y]["med"]
    r = dict(costs={f"cost{c}": summ62(o,ci) for ci,c in enumerate(COSTS)},
             seg2021_23=seg1, seg2024_26=seg2, yearly=yearly62(o), weekly=weekly62(o),
             random_costs={f"cost{c}": summ62(orc,ci) for ci,c in enumerate(COSTS)},
             rolling_yearly=roll, rolling_cum_product_medians=round(float(cum),3),
             gate_open_days=int(gate[win].sum()), window_days=int(e0-s0+1))
    res62[name] = r
    print(f"62 {name}: {json.dumps(r)}", flush=True)
bench = float(lvl[e0]/lvl[s0-1]); bpk=np.maximum.accumulate(lvl[win]); bmdd=float((lvl[win]/bpk-1).min())
print(f"BENCH62 mainEQW terminal_from_prev_close={bench:.3f} mdd={bmdd:.3f} alt_lvl[e]/lvl[s]={lvl[e0]/lvl[s0]:.3f} (236: 1.363 / -0.308, alt 1.346)", flush=True)
bm = res62["base20"]["costs"]["cost0.005"]
for name, r in res62.items():
    c = r["costs"]["cost0.005"]
    print(f"DELTA62 {name}: med {c['med']} ({c['med']-bm['med']:+.3f}) p10 {c['p10']} ({c['p10']-bm['p10']:+.3f}) "
          f"mdd {c['mdd_med']} ({c['mdd_med']-bm['mdd_med']:+.3f}) ntr {c['ntr']} gate_open {r['gate_open_days']}", flush=True)


print("REPLICATION254 base20_cost0.005_med_expected=2.535 replace60_expected=2.095 (254 report)", flush=True)
print("TRIALS cells=3 (10/20/60 replace only) x30 seeds x3 costs + segments/yearly/weekly/random-control/rolling; no other parameter searched", flush=True)
