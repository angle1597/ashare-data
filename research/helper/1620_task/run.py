#!/usr/bin/env python3
"""1620: 62 gate lag rerun. Only change vs frozen 1596 cold leg:
gate above[t] (entry-day close, lookahead per 1615) -> above[t-1]
(signal-day close, knowable). Everything else frozen: main-board,
real isST excl, price>=3, hist>=120, no |r|>25% in 61d; mask r20
pct>0.6 & amt20 pct<=0.2 & off60 pct<=0.2 within eligible at t-1;
signal t-1, buy t close (excl sealed LU, elig[t] recheck kept as in
1596), 8 slots random, hold 10d close sell, defer limit-down/halt.
Seeds 0-29 paired, costs 0.25/0.5/1% roundtrip. Original above[t]
rerun in same script as paired baseline (anchor 2.5349 @0.5%).
Random control: mask=elig with lag gate, same seeds."""
import os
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
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
dts = days[s0:e0+1]; COSTS = (0.0025, 0.005, 0.01)
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} window {days[s0]}..{days[e0]} ndays={e0-s0+1}")

# gate flip accounting on entry days t in [s0, e0)
flip = [t for t in range(s0, e0) if bool(above[t]) != bool(above[t-1])]
open_only_t = [t for t in flip if above[t] and not above[t-1]]   # orig on, lag off
close_only_t = [t for t in flip if not above[t] and above[t-1]]  # orig off, lag on
print(f"FLIP entry_days={e0-s0} flip_days={len(flip)} orig_on_lag_off={len(open_only_t)} orig_off_lag_on={len(close_only_t)} "
      f"gate_on_orig={int(above[s0:e0].sum())} gate_on_lag={int(above[s0-1:e0-1].sum())}")
cand_mask_days = sum(1 for t in range(s0, e0) if mask[t-1].any())
for lab, gate in [("orig", lambda t: above[t]), ("lag", lambda t: above[t-1])]:
    cd = [t for t in range(s0, e0) if gate(t) and (mask[t-1] & traded[t] & elig[t] & ~luS[t]).any()]
    csd = sum(int((mask[t-1] & traded[t] & elig[t] & ~luS[t]).sum()) for t in cd)
    print(f"CAND {lab} cand_days={len(cd)} cand_stockdays={csd}")

def cold_run(mask_, gate_lag, K=8, Hd=10, nsim=30):
    cands = [None]*T
    for t in range(s0, e0):
        if not above[t-gate_lag]: continue
        idx = np.where(mask_[t-1] & traded[t] & elig[t] & ~luS[t])[0]
        if len(idx): cands[t] = idx
    nc = len(COSTS); curves = []; ntr = np.zeros(nsim); alltr = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, nc)); ntl = 0; trs = []
        for t in range(s0, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(COSTS)); hold[j] = -1; ntl += 1
                    trs.append((ent[j], t, i, float(r)))
            if t < e0 and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-s0] = v.sum(0)
        curves.append(eq); ntr[k] = ntl; alltr.append(trs)
    return dict(curves=np.array(curves), ntr=ntr, trades=alltr)

orig = cold_run(mask, 0)
lag = cold_run(mask, 1)
rand = cold_run(elig, 1)
print(f"TRADES orig_med={int(np.median(orig['ntr']))} lag_med={int(np.median(lag['ntr']))} randlag_med={int(np.median(rand['ntr']))} "
      f"orig_range={int(orig['ntr'].min())}-{int(orig['ntr'].max())} lag_range={int(lag['ntr'].min())}-{int(lag['ntr'].max())}")

def st(curves):
    fin = curves[:, -1]; pk = np.maximum.accumulate(curves, 1); mdd = (curves/pk-1).min(1)
    return (f"med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} "
            f"mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f}")
for ci, cost in enumerate(COSTS):
    print(f"COST {cost}: orig {st(orig['curves'][:,:,ci])} | lag {st(lag['curves'][:,:,ci])} | randlag {st(rand['curves'][:,:,ci])}")
    fo, fl = orig['curves'][:, -1, ci], lag['curves'][:, -1, ci]
    print(f"PAIRED cost{cost} lag-orig med={np.median(fl-fo):.4f} p10={np.percentile(fl-fo,10):.4f} p90={np.percentile(fl-fo,90):.4f} "
          f"ratio_med={np.median(fl/fo):.4f} lag_wins={int((fl>fo).sum())}/30 sign_p={stats.binomtest(int((fl>fo).sum()),30,0.5).pvalue:.4f}")

def seg(cur, y0, y1):
    idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
    base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
    return cur[:, idx[-1]]/base
for lab, run in [("orig", orig), ("lag", lag), ("randlag", rand)]:
    c = run['curves'][:, :, 1]
    print(f"SEG {lab} 2021-23 med={np.median(seg(c,2021,2023)):.4f} p10={np.percentile(seg(c,2021,2023),10):.4f} "
          f"2024-26 med={np.median(seg(c,2024,2026)):.4f} p10={np.percentile(seg(c,2024,2026),10):.4f}")
    print(f"YEAR {lab} " + " ".join(f"{y}={np.median(seg(c,y,y)):.4f}" for y in range(2021, 2027)))
# paired segment/year diffs (lag-orig, 0.5%)
co, cl = orig['curves'][:, :, 1], lag['curves'][:, :, 1]
for y0, y1, lab in [(2021,2023,"2021-23"), (2024,2026,"2024-26")]+[(y,y,str(y)) for y in range(2021,2027)]:
    d_ = seg(cl,y0,y1)-seg(co,y0,y1)
    print(f"SEGDIFF {lab} lag-orig med={np.median(d_):.4f} lag_wins={int((d_>0).sum())}/30")

wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
groups = wk.groupby(wk).indices
def weekly(curves):
    return np.array([[curves[k][idx[-1]]/(curves[k][idx[0]-1] if idx[0] > 0 else 1.0)-1
                      for idx in groups.values()] for k in range(len(curves))])
eqw_curve = np.cumprod(1+mret[s0:e0+1])[None, :]
print(f"EQW terminal={np.prod(1+mret[s0:e0+1]):.4f} nweeks={len(groups)}")
we = weekly(eqw_curve)[0]
wl, wo, wr = weekly(cl), weekly(co), weekly(rand['curves'][:, :, 1])
for lab, w in [("orig", wo), ("lag", wl), ("randlag", wr)]:
    t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(30)]
    te = [stats.ttest_rel(w[k], we).statistic for k in range(30)]
    print(f"WEEKT {lab} vs0 t_med={np.median(t0):.3f} p10={np.percentile(t0,10):.3f} p90={np.percentile(t0,90):.3f} | "
          f"vsEQW t_med={np.median(te):.3f} p10={np.percentile(te,10):.3f} p90={np.percentile(te,90):.3f} "
          f"wk_mean_med={np.median(w.mean(1)):.5f}")
td = [stats.ttest_rel(wl[k], wo[k]).statistic for k in range(30)]
print(f"WEEKT lag-vs-orig paired t_med={np.median(td):.3f} p10={np.percentile(td,10):.3f} p90={np.percentile(td,90):.3f} "
      f"wk_diff_mean_med={np.median((wl-wo).mean(1)):.6f}")
tr_ = [stats.ttest_rel(wl[k], wr[k]).statistic for k in range(30)]
print(f"WEEKT lag-vs-randlag t_med={np.median(tr_):.3f} p10={np.percentile(tr_,10):.3f} p90={np.percentile(tr_,90):.3f}")

# flip-day trade differences
flipset, oset, cset = set(flip), set(open_only_t), set(close_only_t)
for lab, run, fset, flab in [("orig", orig, oset, "orig_on_lag_off"), ("lag", lag, cset, "orig_off_lag_on")]:
    cnts, rets_, allrets = [], [], []
    for k in range(30):
        ft = [tr for tr in run['trades'][k] if tr[0] in fset]
        cnts.append(len(ft)); rets_ += [tr[3]-0.005 for tr in ft]
        allrets += [tr[3]-0.005 for tr in run['trades'][k]]
    print(f"FLIPTRADE {lab} on_{flab}_days entries_med={np.median(cnts):.1f} entries_total30={sum(cnts)} "
          f"net_r_mean={np.mean(rets_) if rets_ else float('nan'):.4f} net_r_med={np.median(rets_) if rets_ else float('nan'):.4f} "
          f"win={np.mean(np.array(rets_)>0) if rets_ else float('nan'):.4f} | all_trades net_r_mean={np.mean(allrets):.4f} win={np.mean(np.array(allrets)>0):.4f}")
ov = []
for k in range(30):
    a = {(en, i) for en, ex, i, r in orig['trades'][k]}
    b = {(en, i) for en, ex, i, r in lag['trades'][k]}
    ov.append(len(a & b)/max(len(a | b), 1))
print(f"OVERLAP same(entry,stock) jaccard med={np.median(ov):.4f} p10={np.percentile(ov,10):.4f} p90={np.percentile(ov,90):.4f}")
# rolling pseudo-OOS yearly-fixed product 2023-26 (params full-sample chosen, as before)
for lab, c in [("orig", co), ("lag", cl)]:
    prod = np.ones(30)
    for y in range(2023, 2027): prod *= seg(c, y, y)
    print(f"ROLL pseudoOOS {lab} 2023-26 med={np.median(prod):.4f} p10={np.percentile(prod,10):.4f} p90={np.percentile(prod,90):.4f}")
print("DONE")
