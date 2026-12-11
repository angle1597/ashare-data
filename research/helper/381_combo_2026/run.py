#!/usr/bin/env python3
"""Item 381: 62+W4 combo, 2026 standalone paper NAV & drawdown.

Frozen before run:
- Window: fresh start NAV=1 at last 2025 close, entries from first 2026
  trading day to data end (latest day in panel, printed). No carry-in.
- Weights 62:W4 = 5:5 and 7:3 (345 title order, 62 first). Primary
  construction daily-rebalanced (rebal, friction NOT deducted, unverified);
  buy-hold drift (bh) as sensitivity. Costs 0.25/0.5/1% roundtrip per leg
  trade at exit. 30 seed pairs (seed k both legs). Trials: 2 weights x
  2 62-calibres x 2 constructions x 3 costs = 24 combo sets; no search.
- 62 ANCHOR calibre (345/343): signal s=t-1 (r20 pct>0.6 & amt20 pct<=0.2 &
  off60 pct<=0.2 within elig[s]), gate above[t] (main-EW level>20d MA at t),
  cand mask[s]&traded[t]&elig[t]&~luS[t], buy t close, 8 slots, hold 10d,
  sell close (sealed limit-down/suspension defer, force at end).
  *** Contains 348 same-day timing misalignment: gate known only at t
  close while fill assumed at that same close. Labelled, not executable
  as stated. ***
- 62 CLEAN calibre (348 CLOSE): gate above[s] (signal-day close info only),
  cand mask[s]&traded[t]&~luS[t], buy t close, else identical. This is the
  executable combo reported alongside.
- W4 (345/116): prev-day limit-up (>=9.5%), none in prior 2d... precisely
  LU[t-1]&~LU[t-2], main, PIT non-ST[t-1], price>=3, rp60[t-1]<=0.5;
  buy t open if open in [0.96,0.97]*prev close, sell next close
  (missing/limit-down defer), single stock, 10k lot rounding, sequential.
- Universe: main board 600/601/603/605/000/001/002/003 incl delisted,
  PIT isST excluded daily (bs_aligned_v2), 62 also listed>=120d, price>=3,
  no |R|>25% prior 60d. Signals use only <=s (clean) / <=t-1 (W4) info;
  anchor gate exception noted above.
- Controls: main-board EW (no cost); random combo = random62 (343 same
  shape: cand elig[s]&traded[t]&elig[t]&~luS[t], same anchor gate/slots/
  hold) + randomW4 (same W4 entry days, random main PIT-nonST price>=3
  stock, buy open sell next close, same lot/sequential rule), same weights.
- 2026 sample is ~11 months: descriptive only, NOT extrapolable; params
  chosen full-sample, this is not true OOS. Paper only, no orders.
"""
import os, datetime as dt, hashlib
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
for fp in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"INPUT {fp} sha256={hashlib.sha256(open(fp,'rb').read()).hexdigest()} bytes={os.path.getsize(fp)}")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} latest={days[-1]}")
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
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) \
       & (amt20 > 0) & main & (Cf >= 3) & (~ISST)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

# W4 signals (345 verbatim)
valid = np.isfinite(C) & (np.abs(R) <= 0.25); LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
H60[59:] = np.nanmax(sw(H, 60, axis=0), axis=2); L60[59:] = np.nanmin(sw(L, 60, axis=0), axis=2)
H60b = np.full_like(C, np.nan); L60b = np.full_like(C, np.nan)
H60b[60:] = H60[60:]; L60b[60:] = L60[60:]
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf-L60b)/(H60b-L60b)
w4_sig, w4_pre = {}, {}
for t in range(2, T):
    cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                    & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
    if len(cand):
        w4_pre[t] = cand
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
def w4_trades(s, e, seed, sig):
    rng = np.random.default_rng(seed); tl = []; free = s
    for en in sorted(sig):
        if en < s or en >= e or en < free: continue
        idx = [i for i in sig[en] if np.isfinite(O[en, i]) and O[en, i] > 0]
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
    eq = np.ones(e-s+1); cur = 1.0; ti = 0
    trades = [t for t in trades if s <= t["en"] < e]
    for t in range(s, e+1):
        while ti < len(trades) and trades[ti]["ex"] < t: ti += 1
        if ti < len(trades) and trades[ti]["en"] <= t <= trades[ti]["ex"]:
            tr = trades[ti]
            if t == tr["ex"]:
                cur = cur*(1+tr["f"]*(tr["r"]-cost)); eq[t-s] = cur; ti += 1
            else:
                eq[t-s] = cur*((1-tr["f"]) + tr["f"]*Cf[t, tr["i"]]/O[tr["en"], tr["i"]])
        else:
            eq[t-s] = cur
    return eq

S = days.index(next(x for x in days if x >= "2026-01-01")); E = T-1
dts = days[S:E+1]
print(f"WINDOW2026 base={days[S-1]}(NAV=1) {dts[0]}..{dts[-1]} ndays={len(dts)} main={int(main.sum())}/{N} "
      f"gate_anchor_above[t]_days={int(above[S:E].sum())} gate_clean_above[s]_days={int(above[S-1:E-1].sum())}")
print(f"FUNNEL2026 elig_mean/day={elig[S:E].sum(1).mean():.1f} mask_mean/day={mask[S:E].sum(1).mean():.2f} "
      f"W4_preopen_cand={sum(len(v) for t,v in w4_pre.items() if S<=t<E)} "
      f"W4_signals={sum(len(v) for t,v in w4_sig.items() if S<=t<E)} "
      f"W4_signal_days={sum(1 for t in w4_sig if S<=t<E)}")

def cold_cands(calibre):
    cands = [None]*T
    for t in range(S, E):
        if calibre == "anchor":
            if not above[t]: continue
            mm = mask[t-1] & traded[t] & elig[t] & ~luS[t]
        elif calibre == "clean":
            if not above[t-1]: continue
            mm = mask[t-1] & traded[t] & ~luS[t]
        else:  # random62, 343 same-shape
            if not above[t]: continue
            mm = elig[t-1] & traded[t] & elig[t] & ~luS[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    return cands
COSTS = (0.0025, 0.005, 0.01)
def cold_run(cands, K=8, Hd=10, nsim=30):
    nc = len(COSTS); curves = []; ntr = np.zeros(nsim); occ = np.zeros((nsim, E-S+1))
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((E-S+1, nc)); ntl = 0
        for t in range(S, E+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == E):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(COSTS)); hold[j] = -1; ntl += 1
            if t < E and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    if cl:
                        pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                        for j, i in zip(free, pick):
                            hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            occ[k, t-S] = sum(1 for h in hold if h >= 0)
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-S] = v.sum(0)
        curves.append(eq); ntr[k] = ntl
    return dict(curves=np.array(curves), ntr=ntr, occ=occ)

legs = {}
for cal in ("anchor", "clean", "random62"):
    cd = cold_cands(cal); legs[cal] = cold_run(cd)
    tot = sum(len(c) for c in cd if c is not None)
    print(f"FUNNEL62 {cal}: cand_total={tot} cand_days={sum(1 for c in cd if c is not None)} "
          f"ntr_med={int(np.median(legs[cal]['ntr']))} occ_mean={legs[cal]['occ'].mean():.2f}/8")
w4tr = [w4_trades(S, E, k, w4_sig) for k in range(30)]
rand_sig = {}
for t in w4_sig:
    if S <= t < E:
        U = np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) & traded[t])[0]
        rand_sig[t] = [int(i) for i in U]
rw4tr = [w4_trades(S, E, k, rand_sig) for k in range(30)]
print(f"W4 trades_med={int(np.median([len(t) for t in w4tr]))} range={min(len(t) for t in w4tr)}..{max(len(t) for t in w4tr)} "
      f"randomW4 trades_med={int(np.median([len(t) for t in rw4tr]))}")

def st(curves):
    fin = curves[:, -1]; pk = np.maximum.accumulate(np.column_stack([np.ones(len(curves)), curves]), 1)
    mdd = (np.column_stack([np.ones(len(curves)), curves])/pk-1).min(1)
    return dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                p90=float(np.percentile(fin, 90)), mdd_med=float(np.median(mdd)),
                mdd_worst=float(mdd.min()))
def fmt(x): return " ".join(f"{k}={v:.4f}" for k, v in x.items())
def rets(curves):
    r = np.empty_like(curves); r[:, 0] = curves[:, 0]-1; r[:, 1:] = curves[:, 1:]/curves[:, :-1]-1; return r
def combo(cc, wc, w_w4, mode):
    if mode == "bh": return (1-w_w4)*cc + w_w4*wc
    return np.cumprod(1+(1-w_w4)*rets(cc)+w_w4*rets(wc), axis=1)

ew = lvl[S:E+1]/lvl[S-1]
ewb = np.concatenate([[1.0], ew])
print(f"BENCH mainEW term={ew[-1]:.4f} ret={ew[-1]-1:.4f} mdd={(ewb/np.maximum.accumulate(ewb)-1).min():.4f} (no cost)")
WEIGHTS = [(0.5, "5:5"), (0.3, "7:3")]
res = {}
for ci, cost in enumerate(COSTS):
    wc = np.array([w4_curve(w4tr[k], S, E, cost) for k in range(30)])
    rwc = np.array([w4_curve(rw4tr[k], S, E, cost) for k in range(30)])
    for cal in ("anchor", "clean"):
        print(f"LEG cost={cost} 62-{cal} {fmt(st(legs[cal]['curves'][:,:,ci]))}")
    print(f"LEG cost={cost} W4 {fmt(st(wc))}")
    print(f"LEG cost={cost} random62 {fmt(st(legs['random62']['curves'][:,:,ci]))} randomW4 {fmt(st(rwc))}")
    for cal in ("anchor", "clean"):
        cc = legs[cal]["curves"][:, :, ci]
        for w_w4, wn in WEIGHTS:
            for mode in ("rebal", "bh"):
                cur = combo(cc, wc, w_w4, mode); res[(cost, cal, wn, mode)] = cur
                print(f"COMBO cost={cost} 62-{cal}+W4 {wn} {mode} {fmt(st(cur))}")
    for w_w4, wn in WEIGHTS:
        cur = combo(legs["random62"]["curves"][:, :, ci], rwc, w_w4, "rebal")
        res[(cost, "random", wn, "rebal")] = cur
        print(f"COMBO cost={cost} RANDOM {wn} rebal {fmt(st(cur))}")

# cross-checks vs 343 / 345 (independent recomputation targets)
a62 = float(np.median(legs["anchor"]["curves"][:, -1, 1]))
i1130 = dts.index("2026-11-30")
c55 = float(np.median(res[(0.005, "anchor", "5:5", "rebal")][:, i1130]))
c73 = float(np.median(res[(0.005, "anchor", "7:3", "rebal")][:, i1130]))
print(f"RECHECK 62-anchor2026_med005={a62:.4f} (343: 0.9815) combo_MTM_slice_to2026-11-30 5:5={c55:.4f} 7:3={c73:.4f} "
      f"(345 OOS_YEAR2026 force-closed at 11-30 with cost: 0.999/0.992; gap = open-position exit cost not yet deducted in MTM slice)")
assert abs(a62-0.9815) < 0.002 and 0 < c55-0.999 < 0.02 and 0 < c73-0.992 < 0.02

# 0.5% rebal detail: slices, contribution, correlation, weekly t, MDD span
wc = np.array([w4_curve(w4tr[k], S, E, 0.005) for k in range(30)])
def slice_med(curves, d0, d1):
    idx = [i for i, x in enumerate(dts) if d0 <= x <= d1]
    base = curves[:, idx[0]-1] if idx[0] > 0 else np.ones(len(curves))
    ret = curves[:, idx[-1]]/base-1
    seg = np.column_stack([base, curves[:, idx]]); pk = np.maximum.accumulate(seg, 1)
    return ret, (seg/pk-1).min(1)
for cal in ("anchor", "clean"):
    cc = legs[cal]["curves"][:, :, 1]
    for w_w4, wn in WEIGHTS:
        cur = res[(0.005, cal, wn, "rebal")]
        for lab, d0, d1 in [("H1", "2026-01-01", "2026-06-30"), ("H2", "2026-07-01", "2026-12-31"),
                            ("to1130", "2026-01-01", "2026-11-30"), ("DecPartial", "2026-12-01", "2026-12-31")]:
            ret, mdd = slice_med(cur, d0, d1)
            print(f"SLICE {cal} {wn} rebal005 {lab}: ret_med={np.median(ret):.4f} p10={np.percentile(ret,10):.4f} "
                  f"p90={np.percentile(ret,90):.4f} mdd_med={np.median(mdd):.4f}")
        # exact arithmetic sleeve contribution (rebal): sum NAV_{t-1}*w*r_leg
        navprev = np.column_stack([np.ones(30), cur[:, :-1]])
        con62 = (navprev*(1-w_w4)*rets(cc)).sum(1); conw4 = (navprev*w_w4*rets(wc)).sum(1)
        assert np.allclose(con62+conw4, cur[:, -1]-1, atol=1e-9)
        print(f"CONTRIB {cal} {wn} rebal005 (NAV points, med/p10/p90): 62={np.median(con62):.4f}/{np.percentile(con62,10):.4f}/{np.percentile(con62,90):.4f} "
              f"W4={np.median(conw4):.4f}/{np.percentile(conw4,10):.4f}/{np.percentile(conw4,90):.4f} total_med={np.median(cur[:,-1]-1):.4f}")
        med_k = int(np.argsort(cur[:, -1])[15]); curve = np.concatenate([[1.0], cur[med_k]])
        ddv = curve/np.maximum.accumulate(curve)-1; tr = int(np.argmin(ddv)); pk = int(np.argmax(curve[:tr+1]))
        alld = [days[S-1]]+dts
        print(f"MDDSPAN {cal} {wn} rebal005 median_seed{med_k} mdd={ddv[tr]:.4f} peak={alld[pk]}({curve[pk]:.4f}) trough={alld[tr]}({curve[tr]:.4f}) term={curve[-1]:.4f}")
        vol = float(np.median(rets(cur).std(1, ddof=1)*np.sqrt(252)))
        print(f"VOL {cal} {wn} rebal005 ann_vol_med={vol:.4f} share_days_medNAV>1={np.mean(np.median(cur,0)>1):.3f} "
              f"medNAV_max={np.median(cur,0).max():.4f}@{dts[int(np.argmax(np.median(cur,0)))]} medNAV_min={np.median(cur,0).min():.4f}@{dts[int(np.argmin(np.median(cur,0)))]}")
    # correlation 2026 only
    rc, rw = rets(cc), rets(wc)
    pear = np.array([np.corrcoef(rc[k], rw[k])[0, 1] for k in range(30)])
    spear = np.array([stats.spearmanr(rc[k], rw[k]).statistic for k in range(30)])
    print(f"CORR2026 {cal} daily_pearson n={rc.shape[1]} med={np.median(pear):.4f} p10={np.percentile(pear,10):.4f} p90={np.percentile(pear,90):.4f} "
          f"spearman_med={np.median(spear):.4f} seedmean_curve={np.corrcoef(rc.mean(0),rw.mean(0))[0,1]:.4f}")
    for name, sel in [("both_nonzero", lambda k: (rc[k]!=0)&(rw[k]!=0)),
                      ("w4_nonzero", lambda k: rw[k]!=0),
                      ("bench_down", lambda k: mret[S:E+1] < 0)]:
        vals, ns = [], []
        for k in range(30):
            mm = sel(k); ns.append(int(mm.sum()))
            vals.append(np.corrcoef(rc[k][mm], rw[k][mm])[0, 1] if mm.sum() > 10 else np.nan)
        print(f"CORR2026 {cal} {name} n_med={int(np.median(ns))} med={np.nanmedian(vals):.4f} p10={np.nanpercentile(vals,10):.4f} p90={np.nanpercentile(vals,90):.4f}")
    def agg(r, keys):
        lr = np.log1p(r); out = {}
        for j, kk in enumerate(keys): out[kk] = out.get(kk, 0.0)+lr[j]
        return np.array([out[kk] for kk in sorted(out)])
    wk_keys = [dt.date.fromisoformat(x).isocalendar()[:2] for x in dts]
    mo_keys = [x[:7] for x in dts]
    for name, keys in [("weekly_log", wk_keys), ("monthly_log", mo_keys)]:
        vals = np.array([np.corrcoef(agg(rc[k], keys), agg(rw[k], keys))[0, 1] for k in range(30)])
        print(f"CORR2026 {cal} {name} n={len(set(keys))} med={np.median(vals):.4f} p10={np.percentile(vals,10):.4f} p90={np.percentile(vals,90):.4f}")
    print(f"LEGDAYS {cal} 62_nonzero_ret_days_med={int(np.median((rc!=0).sum(1)))} W4_nonzero_ret_days_med={int(np.median((rw!=0).sum(1)))} of {rc.shape[1]}")

# weekly t (median curve, paired) vs EW and random combo; paired seed shares
def weekly_nav(nav):
    lr = np.diff(np.log(np.concatenate([[1.0], nav]))); out = {}
    for j, x in enumerate(dts):
        kk = dt.date.fromisoformat(x).isocalendar()[:2]; out[kk] = out.get(kk, 0.0)+lr[j]
    return np.array([out[kk] for kk in sorted(out)])
web = weekly_nav(ew)
for cal in ("anchor", "clean"):
    for wn in ("5:5", "7:3"):
        cur = res[(0.005, cal, wn, "rebal")]; w = weekly_nav(np.median(cur, 0))
        wr = weekly_nav(np.median(res[(0.005, "random", wn, "rebal")], 0))
        tb, pb = stats.ttest_1samp(w-web, 0); tr_, pr = stats.ttest_1samp(w-wr, 0); t0, p0 = stats.ttest_1samp(w, 0)
        print(f"WEEKLYT {cal} {wn} rebal005 weeks={len(w)} vsEW t={tb:.2f} p={pb:.4f} vsRANDOM t={tr_:.2f} p={pr:.4f} vs0 t={t0:.2f} p={p0:.4f}")
        fin, rfin = cur[:, -1], res[(0.005, "random", wn, "rebal")][:, -1]
        print(f"PAIRED {cal} {wn} rebal005 term>random_med_share={np.mean(fin>np.median(rfin)):.3f} "
              f"med_minus_random_med={np.median(fin)-np.median(rfin):.4f} term>1_share={np.mean(fin>1):.3f} term>EW_share={np.mean(fin>ew[-1]):.3f}")
# monthly checkpoints (0.5% rebal medians)
print("MONTHEND medNAV 005 rebal: date anchor55 anchor73 clean55 clean73 random55 EW 62anchor 62clean W4")
for mon in sorted(set(x[:7] for x in dts)):
    i = max(j for j, x in enumerate(dts) if x[:7] == mon)
    vals = [np.median(res[(0.005, c, wn, "rebal")][:, i]) for c, wn in
            [("anchor","5:5"),("anchor","7:3"),("clean","5:5"),("clean","7:3"),("random","5:5")]]
    print(f"  {dts[i]} " + " ".join(f"{v:.4f}" for v in vals) +
          f" {ew[i]:.4f} {np.median(legs['anchor']['curves'][:,i,1]):.4f} {np.median(legs['clean']['curves'][:,i,1]):.4f} {np.median(wc[:,i]):.4f}")
# full daily median NAV (0.5% rebal)
print("DAILY medNAV 005 rebal: date anchor55 anchor73 clean55 clean73 EW")
for i, x in enumerate(dts):
    print(f"  {x} {np.median(res[(0.005,'anchor','5:5','rebal')][:,i]):.4f} {np.median(res[(0.005,'anchor','7:3','rebal')][:,i]):.4f} "
          f"{np.median(res[(0.005,'clean','5:5','rebal')][:,i]):.4f} {np.median(res[(0.005,'clean','7:3','rebal')][:,i]):.4f} {ew[i]:.4f}")
print("TRIALS 24 combo sets (2 weights x 2 calibres x 2 constructions x 3 costs) + legs/random controls; no search. "
      "2026 ~11mo descriptive, not extrapolable, not true OOS. Rebal friction & W4 open fill unverified. Paper only.")
print("DONE 381")
