#!/usr/bin/env python3
"""Item 236: ablation of cold-pool rule 62 (D+gate lag1), removing one rule at a time.
Rules ablated: main-board only / price>=3 / earnings-not-loss / entry-not-limitup-sealed / ST exclusion.
Notes: (a) cache_full5_v2 panel contains ONLY main-board prefixes (verified in output),
  so removing main-board filter is identity inside this panel; effect of adding
  ChiNext/STAR/BSE is 未核实 (no aligned panel).
  (b) earnings filter was execution-layer only in 62, NOT in its terminal backtest;
  so 'removing' it = baseline by construction. We additionally run baseline+earnings
  (point-in-time epsTTM<0 excluded on signal day) to quantify what adding it does.
Engine identical to 62 run.py (8 slots, hold 10d, T signal T+1 close buy, gate entry-day
main EQW > 20d MA, r20 top40% & amt20 lowest20% & off60 deepest20%, costs roundtrip).
Percentile ranks recomputed within each variant's eligible pool.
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
for f in ["data/cache_full5_v2.npz","bs_aligned_v2.npz","data/daily_bs.parquet","data/fin_bs.parquet","data/meta.csv"]:
    print(f"dep {f}: exists={os.path.exists(os.path.join(W,f))}")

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

# earnings point-in-time matrix: latest pubDate <= day, epsTTM<0 -> bad; no record -> ok
fin_ok = np.ones((T, N), dtype=bool); fin_known = np.zeros((T, N), dtype=bool)
try:
    try: fin = pd.read_parquet(f"{W}/data/fin_bs.parquet", engine="pyarrow")
    except Exception: fin = pd.read_parquet(f"{W}/data/fin_bs.parquet", engine="fastparquet")
    fin["epsTTM"] = pd.to_numeric(fin["epsTTM"], errors="coerce")
    fin["code2"] = fin["code"].str.replace(".", "", regex=False)
    fin = fin.sort_values(["pubDate","statDate"])
    sidx = {s:i for i,s in enumerate(syms)}; didx = {x:i for i,x in enumerate(days)}
    eps_mat = np.full((T,N), np.nan)
    for code, g in fin.groupby("code2"):
        if code not in sidx: continue
        # last record per pubDate
        g = g.groupby("pubDate").tail(1)
        pos = np.searchsorted(np.array(days), g["pubDate"].astype(str).str[:10].values, side="left")
        vals = g["epsTTM"].values
        for p, v in zip(pos, vals):
            if p < T: eps_mat[p, sidx[code]] = v
    # forward fill per column (only where a new record landed; nan record = unknown -> keep ok but mark known=False after?)
    for j in range(N):
        col = eps_mat[:, j]; last = np.nan; known = False
        for t in range(T):
            if np.isfinite(col[t]): last = col[t]; known = True
            if known:
                fin_known[t,j] = True; fin_ok[t,j] = not (last < 0)
    print(f"fin rows {len(fin)} pubDate {fin['pubDate'].min()}..{fin['pubDate'].max()} fin_known frac(last day) {fin_known[-1].mean():.3f} eps<0 frac among known {float((~fin_ok[-1]&fin_known[-1]).sum()/max(fin_known[-1].sum(),1)):.3f}")
except Exception as e:
    print(f"fin load FAILED {e!r} -> earnings variant 未核实")

def make_mask(elig):
    def pct(x):
        P = np.full_like(x, np.nan)
        for t in range(T):
            idx = np.where(elig[t])[0]
            if len(idx) < 300: continue
            o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
        return P
    return elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)

P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:,None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

def run(mask_, elig, allow_lu=False, K=8, Hd=10, lag=1, costs=(0.0025,0.005,0.01),
        start="2021-01-04", end="2026-11-30", nsim=30, curve=False):
    s = days.index(next(x for x in days if x >= start)); e = max(i for i,x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s, e):
        if not above[t]: continue
        mm = mask_[t-lag] & traded[t] & elig[t] & (True if allow_lu else ~luS[t])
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
    out=dict(fin=fin_,mdd=mdd,ntr=ntr,yrs=(e-s)/243,s=s,e=e)
    if curve: out["curves"]=np.array(curves)
    return out

def summ(o, ci):
    f=o["fin"][:,ci]; md=o["mdd"][:,ci]; med=np.median(f)
    return dict(med=round(float(med),3),p10=round(float(np.percentile(f,10)),3),
                p90=round(float(np.percentile(f,90)),3),mdd_med=round(float(np.median(md)),3),
                ntr=int(np.median(o["ntr"])))

VARIANTS = [
 ("baseline_62",      base_common & main & (Cf>=3) & (~ISST), False, None),
 ("no_main",          base_common & (Cf>=3) & (~ISST), False, None),
 ("no_price3",        base_common & main & (~ISST), False, None),
 ("no_lu_sealed",     base_common & main & (Cf>=3) & (~ISST), True, None),
 ("no_ST",            base_common & main & (Cf>=3), False, None),
 ("plus_earnings",    base_common & main & (Cf>=3) & (~ISST), False, "fin"),
]
s0 = days.index("2021-01-04"); e0 = max(i for i,x in enumerate(days) if x <= "2026-11-30")
results = {}
for name, elig, allow_lu, extra in VARIANTS:
    mask_ = make_mask(elig)
    if extra == "fin": mask_ = mask_ & fin_ok
    cand_per_day = mask_[s0:e0+1].sum(1); elig_per_day = elig[s0:e0+1].sum(1)
    o = run(mask_, elig, allow_lu=allow_lu, curve=(name=="baseline_62"))
    seg1 = summ(run(mask_, elig, allow_lu=allow_lu, end="2023-12-29"),1)
    seg2 = summ(run(mask_, elig, allow_lu=allow_lu, start="2024-01-02"),1)
    r = dict(costs={f"cost{c}":summ(o,ci) for ci,c in enumerate((0.0025,0.005,0.01))},
             seg2021_23=seg1, seg2024_26=seg2,
             elig_mean=round(float(elig_per_day.mean()),1),
             cand_mean=round(float(cand_per_day.mean()),2),
             cand_median=float(np.median(cand_per_day)),
             zero_cand_days=int((cand_per_day==0).sum()), window_days=int(e0-s0+1))
    results[name]=r
    print(f"VARIANT {name}: {r}", flush=True)
    if name=="baseline_62": base_o, base_mask, base_elig = o, mask_, elig

# baseline extras: yearly, weekly t, benchmark, random, rolling fixed-param yearly
cur = base_o["curves"][:,:,1]; dts = np.array(days[base_o["s"]:base_o["e"]+1]); yr={}
for y in range(2021,2027):
    idx=np.where([x[:4]==str(y) for x in dts])[0]; i0=max(idx[0]-1,0); i1=idx[-1]
    rr = cur[:,i1]/cur[:,i0]-1 if y>2021 else cur[:,i1]-1
    yr[y]=(round(float(np.median(rr)),3), round(float(np.percentile(rr,10)),3))
print(f"BASELINE yearly_0.5% med/p10: {yr}")
lr=np.diff(np.log(np.median(cur,axis=0))); br=mret[base_o["s"]+1:base_o["e"]+1]; wk={}
for i,dd in enumerate(dts[1:]):
    key=dt.date.fromisoformat(dd).isocalendar()[:2]; wk.setdefault(key,[0.0,0.0]); wk[key][0]+=lr[i]; wk[key][1]+=br[i]
keys=sorted(wk); a=np.array([wk[k][0] for k in keys]); b=np.array([wk[k][1] for k in keys])
tt,pp=stats.ttest_rel(a,b)
print(f"BASELINE weekly t vs mainEQW: n_weeks={len(keys)} mean_wk_excess={np.mean(a-b):.4f} t={tt:.2f} p={pp:.4f}")
bench = float(lvl[e0]/lvl[s0-1]) if s0>0 else float(lvl[e0])
bpk=np.maximum.accumulate(lvl[s0:e0+1]); bmdd=float((lvl[s0:e0+1]/bpk-1).min())
print(f"BENCH mainEQW terminal(2021-01-04..2026-11-30, from prev close)={bench:.3f} mdd={bmdd:.3f}")
o_rc = run(base_elig, base_elig)
print(f"RANDOM control gated: {{ {', '.join(f'cost{c}: {summ(o_rc,ci)}' for ci,c in enumerate((0.0025,0.005,0.01)))} }}")
print(f"SELECTION contribution 0.5% med diff: {results['baseline_62']['costs']['cost0.005']['med']-summ(o_rc,1)['med']:.3f}")
# rolling OOS: params fixed (62 rule), each calendar year 2023-2026 standalone, cumulative product of medians
cum=1.0; parts={}
for y in range(2023,2027):
    oy=run(base_mask, base_elig, start=f"{y}-01-01", end=f"{y}-12-31" if y<2026 else "2026-11-30")
    sy=summ(oy,1); parts[y]=sy; cum*=sy["med"]
print(f"ROLLING fixed-param yearly standalone 0.5%: {parts} cum_product_of_medians={cum:.3f}")
# deltas vs baseline
bm = results['baseline_62']['costs']['cost0.005']
for name,r in results.items():
    c=r['costs']['cost0.005']
    print(f"DELTA {name}: med {c['med']} ({c['med']-bm['med']:+.3f}) p10 {c['p10']} ({c['p10']-bm['p10']:+.3f}) mdd {c['mdd_med']} ({c['mdd_med']-bm['mdd_med']:+.3f}) cand_mean {r['cand_mean']} elig_mean {r['elig_mean']} ntr {c['ntr']}")
print(f"BENCH alt lvl[e]/lvl[s]={lvl[e0]/lvl[s0]:.3f} (62 report 1.346, convention diff)")
# diagnostic: share of <3 yuan among no_price3 candidates
elig_np = base_common & main & (~ISST); mask_np = make_mask(elig_np)
sel = mask_np[s0:e0+1]; pr = Cf[s0:e0+1][sel]
print(f"DIAG no_price3 candidates total={int(sel.sum())} share_price<3={float((pr<3).mean()):.3f} share_price<2={float((pr<2).mean()):.3f} median_price={float(np.median(pr)):.2f}")
print("TRIALS: 6 variants (baseline+4 removals+1 addition), each 30 seeds x 3 costs; no parameter search")
