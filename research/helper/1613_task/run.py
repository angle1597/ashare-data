#!/usr/bin/env python3
"""1613: rolling pseudo-OOS 36m train / 12m test for W4(strict)+62cold, 5:5 combo.
Frozen rules exactly as 1596_task/run.py (cold D+gate lag1; W4 prior2-no-LU strict,
rp60<=0.5, open in [0.96,0.97]*prevclose). Two versions per fold:
 (A) frozen params; (B) reselected in PREDECLARED small neighbourhood on train
 median terminal (0.5% cost), legs selected separately.
 Cold grid: r20thr{0.5,0.6,0.7} x q{0.15,0.20,0.25}(amt20&off60 pct<=q) x hold{8,10,12}=27
 W4 grid:   rp60{0.4,0.5,0.6} x openband{[.95,.96],[.96,.97],[.97,.98]}=9
 Trials: 36 param sets/fold x 3 folds = 108 train evaluations (+108 test evals
 for rank-stability only, not selection). Folds: train2021-23->test2024,
 2022-24->2025, 2023-25->2026(to 2026-11-30, 11m). Each test year starts fresh
 capital; stitched OOS = seed-wise product of yearly finals / concat daily rets.
 HONEST: frozen params & neighbourhood centre were chosen on full sample -> pseudo-OOS.
 Seeds 0-29 paired. Costs roundtrip/trade. Combo=daily-rebalanced 5:5."""
import os, itertools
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
Pr, Pa, Po = pct(r20), pct(amt20), pct(off60)
def cold_mask(rthr, q): return elig & (Pr > rthr) & (Pa <= q) & (Po <= q)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}", flush=True)

valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
H60[59:] = np.nanmax(sw(H, 60, axis=0), axis=2); L60[59:] = np.nanmin(sw(L, 60, axis=0), axis=2)
H60b = np.full_like(C, np.nan); L60b = np.full_like(C, np.nan)
H60b[60:] = H60[60:]; L60b[60:] = L60[60:]
with np.errstate(invalid="ignore", divide="ignore"): rp60 = (Cf-L60b)/(H60b-L60b)
def w4_signals(rp_thr, lo, hi):
    sig = {}
    for t in range(3, T):
        c = LU[t-1] & ~LU[t-2] & ~LU[t-3] & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) \
            & np.isfinite(rp60[t-1]) & (rp60[t-1] <= rp_thr)
        cand = np.where(c)[0]
        if len(cand):
            op = O[t, cand]/Cf[t-1, cand]
            keep = cand[(op >= lo) & (op <= hi)]
            if len(keep): sig[t] = [int(i) for i in keep]
    return sig
def exit_day(en, i):
    x = en+1
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def lot_fraction(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000//(p*100))*100
    return sh*p/10000 if sh > 0 else 0.0
def w4_trades(s, e, seed, sig):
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
        taken.append(dict(en=en, ex=x, i=i, f=f, r=float(C[x, i]/O[en, i]-1))); free2 = x+1
    return taken
def w4_curve(trades, s, e, cost):
    eq = np.ones(e-s+1); cur = 1.0; ti = 0
    trades = [t for t in trades if s <= t["en"] < e]
    for t in range(s, e+1):
        while ti < len(trades) and trades[ti]["ex"] < t: ti += 1
        if ti < len(trades) and trades[ti]["en"] <= t <= trades[ti]["ex"]:
            tr = trades[ti]
            if t == tr["ex"]:
                cur = cur*(1+tr["f"]*(tr["r"]-cost)); eq[t-s] = cur; ti += 1
            else: eq[t-s] = cur*((1-tr["f"]) + tr["f"]*Cf[t, tr["i"]]/O[tr["en"], tr["i"]])
        else: eq[t-s] = cur
    return eq

COSTS = (0.0025, 0.005, 0.01)
def cold_run(mask_, s, e, Hd=10, K=8, nsim=30):
    cands = [None]*T
    for t in range(s, e):
        if not above[t]: continue
        idx = np.where(mask_[t-1] & traded[t] & elig[t] & ~luS[t])[0]
        if len(idx): cands[t] = idx
    nc = len(COSTS); curves = []; ntr = np.zeros(nsim)
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e-s+1, nc)); ntl = 0
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(COSTS)); hold[j] = -1; ntl += 1
            if t < e and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-s] = v.sum(0)
        curves.append(eq); ntr[k] = ntl
    return np.array(curves), ntr  # [seed, day, cost]

def yr_bounds(y):
    s = next(i for i, x in enumerate(days) if x >= f"{y}-01-01")
    e = max(i for i, x in enumerate(days) if x <= (f"{y}-11-30" if y == 2026 else f"{y}-12-31"))
    return s, e
def st(curves):
    fin = curves[:, -1]; pk = np.maximum.accumulate(curves, 1); mdd = (curves/pk-1).min(1)
    return (f"med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} "
            f"mdd_med={np.median(mdd):.4f}")
def rets(curves):
    r = np.empty_like(curves); r[:, 0] = curves[:, 0]-1; r[:, 1:] = curves[:, 1:]/curves[:, :-1]-1; return r
def combo(cc, wc): return np.cumprod(1+0.5*rets(cc)+0.5*rets(wc), axis=1)

COLD_GRID = list(itertools.product((0.5, 0.6, 0.7), (0.15, 0.20, 0.25), (8, 10, 12)))
W4_GRID = list(itertools.product((0.4, 0.5, 0.6), ((0.95, 0.96), (0.96, 0.97), (0.97, 0.98))))
FROZEN_C, FROZEN_W = (0.6, 0.20, 10), (0.5, (0.96, 0.97))
cold_masks = {(r, q): cold_mask(r, q) for r, q, h in COLD_GRID}
w4_sigs = {g: w4_signals(g[0], g[1][0], g[1][1]) for g in W4_GRID}
print(f"GRID cold={len(COLD_GRID)} w4={len(W4_GRID)} trials_per_fold={len(COLD_GRID)+len(W4_GRID)} folds=3 total_train_evals={3*(len(COLD_GRID)+len(W4_GRID))}")

# full-sample frozen sanity vs 1596
s0, _ = yr_bounds(2021); _, e0 = yr_bounds(2026)
cc_full, ntr_full = cold_run(cold_masks[(0.6, 0.20)], s0, e0, 10)
wc_full = np.array([w4_curve(w4_trades(s0, e0, k, w4_sigs[FROZEN_W]), s0, e0, 0.005) for k in range(30)])
print(f"SANITY full2021-26 cost0.005 cold {st(cc_full[:,:,1])} W4 {st(wc_full)} combo55 {st(combo(cc_full[:,:,1], wc_full))} cold_trades_med={int(np.median(ntr_full))} (1596: 2.5349/3.2193/3.0945)")

FOLDS = [(2021, 2024), (2022, 2025), (2023, 2026)]
store = {}  # (version, leg) -> list per fold of curves per cost [seed,day] ; version frozen/resel
eqw_years, rand_years = [], []
for tr_y0, te_y in FOLDS:
    tr_s, _ = yr_bounds(tr_y0); _, tr_e = yr_bounds(tr_y0+2)
    te_s, te_e = yr_bounds(te_y)
    print(f"\nFOLD train {days[tr_s]}..{days[tr_e]} -> test {days[te_s]}..{days[te_e]} ndays_test={te_e-te_s+1}", flush=True)
    # cold grid train+test medians (0.5%)
    c_train, c_test, c_test_curves = {}, {}, {}
    for g in COLD_GRID:
        cur, _ = cold_run(cold_masks[(g[0], g[1])], tr_s, tr_e, g[2])
        c_train[g] = np.median(cur[:, -1, 1])
        cur_te, ntr_te = cold_run(cold_masks[(g[0], g[1])], te_s, te_e, g[2])
        c_test[g] = np.median(cur_te[:, -1, 1]); c_test_curves[g] = (cur_te, ntr_te)
    w_train, w_test, w_test_trades = {}, {}, {}
    for g in W4_GRID:
        tr = [w4_trades(tr_s, tr_e, k, w4_sigs[g]) for k in range(30)]
        w_train[g] = np.median([w4_curve(tr[k], tr_s, tr_e, 0.005)[-1] for k in range(30)])
        te_tr = [w4_trades(te_s, te_e, k, w4_sigs[g]) for k in range(30)]
        w_test[g] = np.median([w4_curve(te_tr[k], te_s, te_e, 0.005)[-1] for k in range(30)])
        w_test_trades[g] = te_tr
    sel_c = max(c_train, key=c_train.get); sel_w = max(w_train, key=w_train.get)
    def rank_of(dic, key): return 1 + sum(v > dic[key] for v in dic.values())
    rho_c = stats.spearmanr([c_train[g] for g in COLD_GRID], [c_test[g] for g in COLD_GRID]).statistic
    rho_w = stats.spearmanr([w_train[g] for g in W4_GRID], [w_test[g] for g in W4_GRID]).statistic
    print(f"SELECT cold frozen{FROZEN_C} train_med={c_train[FROZEN_C]:.4f} train_rank={rank_of(c_train,FROZEN_C)}/27 test_rank={rank_of(c_test,FROZEN_C)}/27 | "
          f"resel{sel_c} train_med={c_train[sel_c]:.4f} test_rank={rank_of(c_test,sel_c)}/27 | spearman_train_test={rho_c:.3f} grid_test_med_range=[{min(c_test.values()):.4f},{max(c_test.values()):.4f}]")
    print(f"SELECT w4 frozen{FROZEN_W} train_med={w_train[FROZEN_W]:.4f} train_rank={rank_of(w_train,FROZEN_W)}/9 test_rank={rank_of(w_test,FROZEN_W)}/9 | "
          f"resel{sel_w} train_med={w_train[sel_w]:.4f} test_rank={rank_of(w_test,sel_w)}/9 | spearman_train_test={rho_w:.3f} grid_test_med_range=[{min(w_test.values()):.4f},{max(w_test.values()):.4f}]")
    for ver, cg, wg in [("frozen", FROZEN_C, FROZEN_W), ("resel", sel_c, sel_w)]:
        cc_te, ntr_te = c_test_curves[cg]
        for ci, cost in enumerate(COSTS):
            wc_te = np.array([w4_curve(w_test_trades[wg][k], te_s, te_e, cost) for k in range(30)])
            cb = combo(cc_te[:, :, ci], wc_te)
            store.setdefault((ver, ci), []).append((cc_te[:, :, ci], wc_te, cb, te_s, te_e))
            if ci == 1:
                print(f"TEST{te_y} {ver} cost0.005 cold {st(cc_te[:,:,1])} trades_med={int(np.median(ntr_te))} | "
                      f"W4 {st(wc_te)} trades_med={int(np.median([len(t) for t in w_test_trades[wg]]))} | combo55 {st(cb)}")
    eqw_years.append(np.cumprod(1+mret[te_s:te_e+1])[None, :])
    print(f"TEST{te_y} EQW terminal={np.prod(1+mret[te_s:te_e+1]):.4f}")
    # random control (frozen structure): cold mask=elig, W4 same frozen signal days random main nonST
    rc_te, _ = cold_run(elig, te_s, te_e, 10)
    pool = {t: [int(i) for i in np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) & np.isfinite(O[t]))[0]]
            for t in w4_sigs[FROZEN_W] if te_s <= t < te_e}
    rw_tr = [w4_trades(te_s, te_e, 1000+k, pool) for k in range(30)]
    rw_te = np.array([w4_curve(rw_tr[k], te_s, te_e, 0.005) for k in range(30)])
    rand_years.append(combo(rc_te[:, :, 1], rw_te))
    print(f"TEST{te_y} RANDOM combo55 {st(rand_years[-1])}")

# stitched OOS
def stitch(year_curves):
    fin = np.prod([c[:, -1] for c in year_curves], axis=0)
    rets_all = np.concatenate([rets(c) for c in year_curves], axis=1)
    curve = np.cumprod(1+rets_all, axis=1)
    return fin, curve, rets_all
for ver in ("frozen", "resel"):
    for ci, cost in enumerate(COSTS):
        yrs = store[(ver, ci)]
        for li, lab in [(0, "cold"), (1, "W4"), (2, "combo55")]:
            fin, curve, _ = stitch([y[li] for y in yrs])
            pk = np.maximum.accumulate(curve, 1); mdd = (curve/pk-1).min(1)
            print(f"STITCH {ver} cost{cost} {lab} med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} mdd_med={np.median(mdd):.4f} "
                  f"seg2024_med={np.median(yrs[0][li][:,-1]):.4f} seg2025-26_med={np.median(yrs[1][li][:,-1]*yrs[2][li][:,-1]):.4f}")
fin_e, curve_e, _ = stitch(eqw_years)
print(f"STITCH EQW terminal={fin_e[0]:.4f}")
fin_r, curve_r, _ = stitch(rand_years)
print(f"STITCH RANDOM combo55 med={np.median(fin_r):.4f} p10={np.percentile(fin_r,10):.4f} p90={np.percentile(fin_r,90):.4f}")

# weekly t on stitched test days (2024-2026)
test_days = []
for _, te_y in FOLDS:
    a, b = yr_bounds(te_y); test_days += days[a:b+1]
wk = pd.Series(test_days).str[:4] + "-" + pd.Series(pd.to_datetime(test_days)).dt.isocalendar().week.astype(str).str.zfill(2)
groups = list(wk.groupby(wk).indices.values())
def weekly_from_rets(r):
    curve = np.cumprod(1+r, axis=1)
    return np.array([[curve[k][idx[-1]]/(curve[k][idx[0]-1] if idx[0] > 0 else 1.0)-1 for idx in groups] for k in range(len(curve))])
we = weekly_from_rets(rets(np.concatenate(eqw_years, axis=1)) if False else np.concatenate([rets(c) for c in eqw_years], axis=1))
for ver in ("frozen", "resel"):
    yrs = store[(ver, 1)]
    for li, lab in [(0, "cold"), (1, "W4"), (2, "combo55")]:
        r_all = np.concatenate([rets(y[li]) for y in yrs], axis=1)
        w = weekly_from_rets(r_all)
        ts = [stats.ttest_rel(w[k], we[0]).statistic for k in range(30)]
        print(f"WEEKT stitch {ver} {lab} vsEQW t_med={np.median(ts):.3f} p10={np.percentile(ts,10):.3f} p90={np.percentile(ts,90):.3f} nweeks={len(groups)}")
    r_cb = np.concatenate([rets(y[2]) for y in yrs], axis=1)
    w1 = weekly_from_rets(r_cb); w2 = weekly_from_rets(np.concatenate([rets(c) for c in rand_years], axis=1))
    ts = [stats.ttest_rel(w1[k], w2[k]).statistic for k in range(30)]
    print(f"WEEKT stitch {ver} combo55 vs randomcombo t_med={np.median(ts):.3f} p10={np.percentile(ts,10):.3f} p90={np.percentile(ts,90):.3f}")
print("DONE")
