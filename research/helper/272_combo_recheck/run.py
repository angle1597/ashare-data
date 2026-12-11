#!/usr/bin/env python3
"""Item 272: recheck of 242 (62 cold x W4 overlap/corr/merged curve, 0.5%)
+ NEW angle: merged-curve yearly decomposition (endpoint equity, yearly
p10/p90 factor, yearly MDD, vol, daily corr, overlap, log contribution,
rebal-vs-buyhold yearly gap, worst month). Engines verbatim from 242.

Cold62 engine verbatim from helper-236 (D+gate lag1, 8 slots, hold 10d,
T signal T+1 close buy, r20 top40% & amt20 lowest20% & off60 deepest20%
within eligible, main-EQW>20dMA gate on entry day, real isST, price>=3).
W4 engine verbatim from 116_deep (prev-day LU>=9.5%, day before not, rp60<=0.5,
main, point-in-time non-ST, price>=3; entry open in [0.96,0.97]*prevclose;
exit en+1 close, defer missing/limit-down; single stock, 1w, 100-share lot,
two-pass, 30 seeds). Selection cost-independent for W4; cold simulated per cost
in one pass (3 cost columns share picks).

Combo primary: daily-rebalanced 50/50 (daily simple return = mean of legs),
seed k of cold paired with seed k of W4, 30 pairs. Sensitivity: buy-and-hold
halves (0.5*cold_curve+0.5*W4_curve, no rebalance).
W4 daily curve: MTM during hold ((1-f)+f*C[t]/O[en]) * pre-entry equity,
realised 1+f*(r-cost) at exit day; cash otherwise. Cold curve: daily MTM
from 236 engine. Window 2021-01-04..2026-11-30 both legs.
Trials: 1 combo weight (50/50, as tasked) x 30 seed pairs x 3 costs; no search.
"""
import os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]}")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"main-board {int(main.sum())}/{N}")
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
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) \
       & (amt20 > 0) & main & (Cf >= 3) & (~ISST)
def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:,None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

# ---- W4 arrays (116_deep verbatim口径) ----
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
H60[59:] = np.nanmax(sw(H, 60, axis=0), axis=2)
L60[59:] = np.nanmin(sw(L, 60, axis=0), axis=2)
# 116 loops t>=60 with window t-59..t; replicate: shift so rp60[t] uses that window
H60b = np.full_like(C, np.nan); L60b = np.full_like(C, np.nan)
H60b[60:] = H60[60:]; L60b[60:] = L60[60:]
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf-L60b)/(H60b-L60b)
w4_cand_pre = {}   # entry day t -> idx array before open filter
w4_sig = {}        # entry day t -> list idx after open filter
for t in range(2, T):
    cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                    & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
    if len(cand):
        w4_cand_pre[t] = cand
        op = O[t, cand]/Cf[t-1, cand]
        keep = cand[(op >= 0.96) & (op <= 0.97)]
        if len(keep): w4_sig[t] = [int(i) for i in keep]
def exit_day(en, i, hold=1):
    x = en+hold
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def lot_fraction(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000//(p*100))*100
    return sh*p/10000 if sh > 0 else 0.0
def w4_trades(s, e, seed, sig=None):
    """116 two-pass single-stock; entries in [s,e). Returns trade list."""
    sig = w4_sig if sig is None else sig
    rng = np.random.default_rng(seed); tl = []; free = s
    for en in sorted(sig):
        if en < s or en >= e or en < free: continue
        idx = [i for i in sig[en] if np.isfinite(O[en, i])]
        if not idx: continue
        i = int(rng.choice(idx)); x = exit_day(en, i)
        if x is None or x <= en: continue
        tl.append((en, x, i)); free = x+1
    taken = []; free2 = s
    for en, x, i in tl:
        if en < free2: continue
        f = lot_fraction(O[en, i])
        if f <= 0: continue
        taken.append(dict(en=en, ex=x, i=i, f=f, r=float(C[x, i]/O[en, i]-1)))
        free2 = x+1
    return taken
def w4_curve(trades, s, e, cost):
    """Daily MTM equity over days[s..e] inclusive, start 1.0 at s-1 close equiv:
    curve[0] is value at day s. Trades entered before s not included."""
    eq = np.ones(e-s+1); cur = 1.0; ti = 0
    trades = [t for t in trades if s <= t["en"] < e]
    for t in range(s, e+1):
        while ti < len(trades) and trades[ti]["ex"] < t:
            ti += 1
        if ti < len(trades) and trades[ti]["en"] <= t <= trades[ti]["ex"]:
            tr = trades[ti]
            if t == tr["ex"]:
                cur = cur*(1+tr["f"]*(tr["r"]-cost)); eq[t-s] = cur; ti += 1
            else:
                eq[t-s] = cur*((1-tr["f"]) + tr["f"]*Cf[t, tr["i"]]/O[tr["en"], tr["i"]])
        else:
            eq[t-s] = cur
    return eq
def w4_random_sig(s, e):
    pool = {}
    for t in range(max(s,1), e):
        U = np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3))[0]
        pool[t] = [int(i) for i in U]
    return {t: pool[t] for t in w4_sig if s <= t < e}

# ---- cold62 engine (236 verbatim, +pick recording) ----
def cold_run(mask_, elig_, K=8, Hd=10, lag=1, costs=(0.0025,0.005,0.01),
             start="2021-01-04", end="2026-11-30", nsim=30, seed0=0):
    s = days.index(next(x for x in days if x >= start))
    e = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s, e):
        if not above[t]: continue
        mm = mask_[t-lag] & traded[t] & elig_[t] & ~luS[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    nc = len(costs); curves = []; ntr = np.zeros(nsim); allpicks = []
    for k in range(nsim):
        rng = np.random.default_rng(seed0+k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e-s+1, nc)); ntl = 0; picks = []
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(costs)); hold[j] = -1; ntl += 1
            if t < e and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; picks.append((t, int(i)))
            v = cap.copy()
            for j in range(K):
                i = hold[j]
                if i >= 0: v[j] = cap[j]*P[t, i]/P[ent[j], i]
            eq[t-s] = v.sum(0)
        curves.append(eq); ntr[k] = ntl; allpicks.append(picks)
    return dict(curves=np.array(curves), ntr=ntr, s=s, e=e, cands=cands, picks=allpicks)

COSTS = (0.0025, 0.005, 0.01)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
cold = cold_run(mask, elig)
assert cold["s"] == s0 and cold["e"] == e0
w4tr = [w4_trades(s0, e0, k) for k in range(30)]
print(f"window {days[s0]}..{days[e0]} days={e0-s0+1}")
print(f"cold trades median={int(np.median(cold['ntr']))}  W4 trades median={int(np.median([len(t) for t in w4tr]))} "
      f"W4 signals total={sum(len(v) for t,v in w4_sig.items() if s0<=t<e0)} signal_days={sum(1 for t in w4_sig if s0<=t<e0)}")

def stats_curve(curves):
    """curves (nsim, ndays) starting value day0 (not 1.0-normalised at day-1):
    terminal = last / 1.0 since both engines start equity 1.0 before s.
    Cold eq[s] already includes day-s MTM from entries at s (entry at close s,
    so eq[s]=1 if entered that day); W4 eq[s] MTM. Terminal as-is."""
    fin = curves[:, -1]; pk = np.maximum.accumulate(curves, 1)
    mdd = (curves/pk-1).min(1)
    return dict(med=round(float(np.median(fin)),3), p10=round(float(np.percentile(fin,10)),3),
                p90=round(float(np.percentile(fin,90)),3),
                mdd_med=round(float(np.median(mdd)),4),
                mdd_worst=round(float(mdd.min()),4))

def combo_curves(cold_cur, w4_cur_list, mode="rebal"):
    out = []
    for k in range(30):
        a, b = cold_cur[k], w4_cur_list[k]
        if mode == "bh":
            out.append(0.5*a+0.5*b)
        else:
            ra = np.empty_like(a); rb = np.empty_like(b)
            ra[0] = a[0]-1; rb[0] = b[0]-1
            ra[1:] = a[1:]/a[:-1]-1; rb[1:] = b[1:]/b[:-1]-1
            out.append(np.cumprod(1+0.5*ra+0.5*rb))
    return np.array(out)

for ci, cost in enumerate(COSTS):
    cc = cold["curves"][:, :, ci]
    wc = [w4_curve(w4tr[k], s0, e0, cost) for k in range(30)]
    print(f"cost{cost}: cold={stats_curve(cc)}")
    print(f"cost{cost}: W4={stats_curve(np.array(wc))}")
    print(f"cost{cost}: combo_rebal50/50={stats_curve(combo_curves(cc, wc))}")
    print(f"cost{cost}: combo_buyhold_halves={stats_curve(combo_curves(cc, wc, 'bh'))}")

# ---- 272: recheck asserts vs 242 + yearly merged-curve decomposition (0.5%) ----
cc = cold["curves"][:, :, 1]; wc = np.array([w4_curve(w4tr[k], s0, e0, 0.005) for k in range(30)])
combo = combo_curves(cc, list(wc)); combo_bh = combo_curves(cc, list(wc), "bh")
dts = days[s0:e0+1]
# recheck: exact 242 headline medians (rounded 3dp as printed there)
chk = dict(cold=stats_curve(cc)["med"], W4=stats_curve(wc)["med"],
           combo=stats_curve(combo)["med"], combo_bh=stats_curve(combo_bh)["med"],
           combo_mdd=stats_curve(combo)["mdd_med"])
print("RECHECK272", chk, "expect cold2.535 W4 3.8 combo3.348 bh3.154 combo_mdd-0.1902")
assert chk == dict(cold=2.535, W4=3.8, combo=3.348, combo_bh=3.154, combo_mdd=-0.1902), chk
def rets(curves):
    r = np.empty_like(curves); r[:,0]=curves[:,0]-1; r[:,1:]=curves[:,1:]/curves[:,:-1]-1; return r
rc, rw, rcombo = rets(cc), rets(wc), rets(combo)
cold_cand = {t:set(int(i) for i in cold["cands"][t]) for t in range(s0,e0) if cold["cands"][t] is not None}
w4_cand = {t:set(w4_sig[t]) for t in w4_sig if s0<=t<e0}
print("YEARLY272 y ndays combo_factor_med/p10/p90 combo_mdd_med combo_vol_ann cold_f W4_f bh_f corr_daily_med overlap_inter/W4cands logcontrib_cold_share endpoint_combo_med/p10/p90")
for y in range(2021,2027):
    idx=[i for i,x in enumerate(dts) if int(x[:4])==y]; i0,i1=idx[0],idx[-1]
    def fac(cur):
        base=cur[:,i0-1] if i0>0 else np.ones(len(cur)); return cur[:,i1]/base
    def ymdd(cur):
        seg=cur[:,max(i0-1,0):i1+1]; pk=np.maximum.accumulate(seg,1); return (seg/pk-1).min(1)
    f,fc,fw,fb=fac(combo),fac(cc),fac(wc),fac(combo_bh)
    vol=np.median(np.std(rcombo[:,idx],axis=1,ddof=1)*np.sqrt(252))
    cors=[np.corrcoef(rc[k,idx],rw[k,idx])[0,1] for k in range(30)]
    # overlap that year (entry-candidate layer)
    inter=sum(len(cold_cand.get(s0+i,set()) & w4_cand.get(s0+i,set())) for i in idx)
    nw4=sum(len(w4_cand.get(s0+i,set())) for i in idx)
    # log contribution: mean daily log approx split by leg simple-ret halves
    lc=np.median(np.sum(np.log1p(0.5*rc[:,idx]),axis=1)); lw=np.median(np.sum(np.log1p(0.5*rw[:,idx]),axis=1))
    share=lc/(lc+lw) if (lc+lw)!=0 else float('nan')
    ep=combo[:,i1]
    print(f"Y{y} n={len(idx)} f={np.median(f):.3f}/{np.percentile(f,10):.3f}/{np.percentile(f,90):.3f} "
          f"mdd={np.median(ymdd(combo)):.4f} vol={vol:.3f} cold={np.median(fc):.3f} W4={np.median(fw):.3f} bh={np.median(fb):.3f} "
          f"corr={np.median(cors):.4f} overlap={inter}/{nw4} cold_logshare={share:.3f} "
          f"endpoint={np.median(ep):.3f}/{np.percentile(ep,10):.3f}/{np.percentile(ep,90):.3f}")
# worst/best month of merged curve (median across seeds of monthly factor), rebal vs bh
months=sorted(set(x[:7] for x in dts)); mf={}
for mo in months:
    idx=[i for i,x in enumerate(dts) if x[:7]==mo]; i0,i1=idx[0],idx[-1]
    base=combo[:,i0-1] if i0>0 else np.ones(30); mf[mo]=float(np.median(combo[:,i1]/base))
worst=sorted(mf.items(),key=lambda kv:kv[1])[:5]; best=sorted(mf.items(),key=lambda kv:kv[1])[-5:]
print("MONTH272 worst5", [(m,round(v,3)) for m,v in worst])
print("MONTH272 best5", [(m,round(v,3)) for m,v in best])
print(f"MONTH272 neg_months={sum(1 for v in mf.values() if v<1)}/{len(mf)}")
# yearly standalone-vs-continuous note: max drawdown date span of median-seed combo
med_k=int(np.argsort(combo[:,-1])[15]); curve=combo[med_k]
pk=np.maximum.accumulate(curve); dd=curve/pk-1; trough=int(np.argmin(dd)); peak=int(np.argmax(curve[:trough+1]))
print(f"MDD272 median_seed{med_k} mdd={dd[trough]:.4f} peak={dts[peak]}({curve[peak]:.3f}) trough={dts[trough]}({curve[trough]:.3f})")
# diversification ratio yearly: combo vol vs avg leg vol
for y in range(2021,2027):
    idx=[i for i,x in enumerate(dts) if int(x[:4])==y]
    vc=np.median(np.std(rc[:,idx],axis=1,ddof=1)); vw=np.median(np.std(rw[:,idx],axis=1,ddof=1)); vm=np.median(np.std(rcombo[:,idx],axis=1,ddof=1))
    print(f"DIV272 {y} vol_combo={vm:.5f} avg_leg_vol={0.5*(vc+vw):.5f} ratio={vm/(0.5*(vc+vw)):.3f}")
print("DONE")
