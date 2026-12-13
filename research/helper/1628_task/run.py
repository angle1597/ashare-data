#!/usr/bin/env python3
"""1628 revised two-leg combo: 62 lag (1620) x W4 limit-price (1622 path A).
Cold leg: gate above[t-1] only change vs 1596. W4 leg: strict prior-2-days
no LU (1596 main), entry open<=0.97*prevclose incl <0.96 (0.97 limit order
at auction, fills at open), sell next close defer LD/halt, 1w lot fraction,
same-day multi random1, single slot. Combo=daily-rebalanced fixed weights
on daily simple returns, seeds0-29 paired k-k. Anchors in-script: cold lag
1.9272 (1620), orig combo55 (cold orig gate + W4 band strict) 3.0945 (1596).
Frozen 1-prior W4-limit as sensitivity only. Costs roundtrip per trade.
---1596 head doc follows---
1596: 62 cold x W4 correlation / drawdown sync / 5:5,7:3,3:7 combos.
Rules (frozen text): cold D+gate lag1 (62): main, real isST excl, price>=3,
hist>=120, no |r|>25% in 61d; mask r20 pct>0.6 & amt20 pct<=0.2 & off60
pct<=0.2 within eligible; gate main-EQW>MA20 on entry day; signal t-1,
buy t close (excl sealed LU), 8 slots random, hold 10d close sell, defer
limit-down/halt. W4 (task def): prev day LU>=9.5%, prior 2 days no LU,
rp60<=0.5, main nonST price>=3; buy next open in [0.96,0.97]*prevclose,
sell next close (defer LD/halt), single stock 1w lot fraction, same-day
multi random 1. Canonical variant (only 1 prior day no LU) reported as
sensitivity. Seeds 0-29 both legs, paired k-k. Combo = daily rebalanced
fixed weights on daily simple returns. Costs roundtrip per trade."""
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
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}")

valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
H60[59:] = np.nanmax(sw(H, 60, axis=0), axis=2); L60[59:] = np.nanmin(sw(L, 60, axis=0), axis=2)
H60b = np.full_like(C, np.nan); L60b = np.full_like(C, np.nan)
H60b[60:] = H60[60:]; L60b[60:] = L60[60:]
with np.errstate(invalid="ignore", divide="ignore"): rp60 = (Cf-L60b)/(H60b-L60b)
def w4_signals(prior2=True, mode='band'):
    sig = {}
    for t in range(3, T):
        c = LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) \
            & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5)
        if prior2: c &= ~LU[t-3]
        cand = np.where(c)[0]
        if len(cand):
            op = O[t, cand]/Cf[t-1, cand]
            keep = cand[(op >= 0.96) & (op <= 0.97)] if mode=='band' else cand[np.isfinite(op) & (op <= 0.97)]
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


def cold_run(mask_, gate_lag, K=8, Hd=10, costs=(0.0025, 0.005, 0.01), nsim=30):
    s = days.index("2021-01-04"); e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
    cands = [None]*T
    for t in range(s, e):
        if not above[t-gate_lag]: continue
        idx = np.where(mask_[t-1] & traded[t] & elig[t] & ~luS[t])[0]
        if len(idx): cands[t] = idx
    nc = len(costs); curves = []; ntr = np.zeros(nsim)
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e-s+1, nc)); ntl = 0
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
                    for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-s] = v.sum(0)
        curves.append(eq); ntr[k] = ntl
    return dict(curves=np.array(curves), ntr=ntr, s=s, e=e)

s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
dts = days[s0:e0+1]; COSTS = (0.0025, 0.005, 0.01)
cold_lag = cold_run(mask, 1)
cold_orig = cold_run(mask, 0)
sig_lim = w4_signals(True, "limit")      # main: strict prior2, open<=0.97 incl <0.96
sig_band = w4_signals(True, "band")      # 1596 anchor leg
sig_lim1 = w4_signals(False, "limit")    # sensitivity: frozen 1-prior
def sig_stats(sig, lab):
    days_in = [t for t in sig if s0 <= t < e0]
    n = sum(len(sig[t]) for t in days_in)
    deep = sum(int((O[t, sig[t]]/Cf[t-1, sig[t]] < 0.96).sum()) for t in days_in)
    print(f"SIG {lab} sig_days={len(days_in)} cand_stockdays={n} deep_lt096={deep} deep_share={deep/max(n,1):.4f}")
sig_stats(sig_lim, "W4limit_strict"); sig_stats(sig_band, "W4band_strict"); sig_stats(sig_lim1, "W4limit_frozen1prior")
w4tr = [w4_trades(s0, e0, k, sig_lim) for k in range(30)]
w4tr_band = [w4_trades(s0, e0, k, sig_band) for k in range(30)]
w4tr1 = [w4_trades(s0, e0, k, sig_lim1) for k in range(30)]
def deep_share(trades):
    tot = sum(len(t) for t in trades)
    deep = sum(1 for t in trades for tr in t if O[tr["en"], tr["i"]]/Cf[tr["en"]-1, tr["i"]] < 0.96)
    return deep, tot
d_, t_ = deep_share(w4tr)
print(f"window {days[s0]}..{days[e0]} ndays={e0-s0+1} coldlag_trades_med={int(np.median(cold_lag['ntr']))} "
      f"W4limit_trades_med={int(np.median([len(t) for t in w4tr]))} W4limit_filled_deep_share={d_/max(t_,1):.4f} ({d_}/{t_}) "
      f"W4band_trades_med={int(np.median([len(t) for t in w4tr_band]))}")
def st(curves):
    fin = curves[:, -1]; pk = np.maximum.accumulate(curves, 1); mdd = (curves/pk-1).min(1)
    return (f"med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} "
            f"mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f}")
def rets(curves):
    r = np.empty_like(curves); r[:, 0] = curves[:, 0]-1; r[:, 1:] = curves[:, 1:]/curves[:, :-1]-1; return r
def combo(cc, wc, w):
    rc, rw = rets(cc), rets(wc)
    return np.cumprod(1+w*rc+(1-w)*rw, axis=1)
for ci, cost in enumerate(COSTS):
    cc = cold_lag["curves"][:, :, ci]; wc = np.array([w4_curve(w4tr[k], s0, e0, cost) for k in range(30)])
    print(f"cost{cost}: coldlag {st(cc)} | W4limit {st(wc)}")
    for w, lab in [(0.5, "5:5"), (0.7, "7:3"), (0.3, "3:7")]:
        print(f"cost{cost}: combo{lab} {st(combo(cc, wc, w))}")
# anchors + paired vs original 1596 combo55
cc05 = cold_lag["curves"][:, :, 1]; wc05 = np.array([w4_curve(w4tr[k], s0, e0, 0.005) for k in range(30)])
orig55 = combo(cold_orig["curves"][:, :, 1], np.array([w4_curve(w4tr_band[k], s0, e0, 0.005) for k in range(30)]), 0.5)
print(f"ANCHOR orig1596_combo55 cost0.005 {st(orig55)} (1596: 3.0945/-19.75%) coldlag_anchor_med={np.median(cc05[:,-1]):.4f} (1620: 1.9272)")
for w, lab in [(0.5, "5:5"), (0.7, "7:3"), (0.3, "3:7")]:
    cb = combo(cc05, wc05, w); dlt = cb[:, -1]-orig55[:, -1]
    print(f"VSORIG combo{lab} minus_orig55 med={np.median(dlt):.4f} p10={np.percentile(dlt,10):.4f} p90={np.percentile(dlt,90):.4f} "
          f"ratio_med={np.median(cb[:,-1]/orig55[:,-1]):.4f} wins={int((dlt>0).sum())}/30")
wc1 = np.array([w4_curve(w4tr1[k], s0, e0, 0.005) for k in range(30)])
print(f"SENS W4limit_frozen1prior cost0.005 {st(wc1)} trades_med={int(np.median([len(t) for t in w4tr1]))}")
print(f"SENS combo55_frozenW4limit cost0.005 {st(combo(cc05, wc1, 0.5))}")
# correlation & drawdown sync at 0.5%
cc, wc = cc05, wc05; rc, rw = rets(cc), rets(wc)
cors, cors_act, samedown, bothdown, ddcorr, jac, dd5 = [], [], [], [], [], [], []
for k in range(30):
    cors.append(np.corrcoef(rc[k], rw[k])[0, 1])
    act = (rc[k] != 0) & (rw[k] != 0)
    cors_act.append(np.corrcoef(rc[k][act], rw[k][act])[0, 1])
    samedown.append(np.mean((rc[k][act] < 0) & (rw[k][act] < 0)))
    bothdown.append(np.mean((rc[k] < 0) & (rw[k] < 0)))
    def dd(cur): return cur/np.maximum.accumulate(cur)-1
    dc, dw = dd(cc[k]), dd(wc[k])
    ddcorr.append(np.corrcoef(dc, dw)[0, 1])
    a, b = dc < -0.05, dw < -0.05
    jac.append((a & b).sum()/max((a | b).sum(), 1)); dd5.append(((a & b).mean(), a.mean(), b.mean()))
def q(x): return f"med={np.median(x):.4f} p10={np.percentile(x,10):.4f} p90={np.percentile(x,90):.4f}"
print(f"CORR daily {q(cors)} | active_both_nonzero {q(cors_act)} active_days_med={int(np.median([((rc[k]!=0)&(rw[k]!=0)).sum() for k in range(30)]))}")
print(f"SYNC both_down_all_days {q(bothdown)} both_down_given_both_active {q(samedown)} "
      f"cold_down_share={np.median([(rc[k]<0).mean() for k in range(30)]):.4f} w4_down_share={np.median([(rw[k]<0).mean() for k in range(30)]):.4f}")
print(f"DDSYNC dd_series_corr {q(ddcorr)} dd<-5% jaccard {q(jac)} both_dd5_share_med={np.median([x[0] for x in dd5]):.4f} "
      f"cold_dd5={np.median([x[1] for x in dd5]):.4f} w4_dd5={np.median([x[2] for x in dd5]):.4f}")
def seg(cur, y0, y1):
    idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
    base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
    return cur[:, idx[-1]]/base
for w, lab in [(0.5, "5:5"), (0.7, "7:3"), (0.3, "3:7")]:
    cb = combo(cc, wc, w)
    print(f"SEG combo{lab} 2021-23 med={np.median(seg(cb,2021,2023)):.4f} 2024-26 med={np.median(seg(cb,2024,2026)):.4f}")
print(f"SEG coldlag 2021-23 med={np.median(seg(cc,2021,2023)):.4f} 2024-26 med={np.median(seg(cc,2024,2026)):.4f} | "
      f"W4limit 2021-23 med={np.median(seg(wc,2021,2023)):.4f} 2024-26 med={np.median(seg(wc,2024,2026)):.4f}")
cb55 = combo(cc, wc, 0.5)
for y in range(2021, 2027):
    yi = [i for i, x in enumerate(dts) if int(x[:4]) == y]
    print(f"YEAR {y} combo55={np.median(seg(cb55,y,y)):.4f} coldlag={np.median(seg(cc,y,y)):.4f} W4limit={np.median(seg(wc,y,y)):.4f} "
          f"corr_med={np.median([np.corrcoef(rc[k][yi], rw[k][yi])[0,1] for k in range(30)]):.4f}")
wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
groups = wk.groupby(wk).indices
def weekly(curves):
    return np.array([[curves[k][idx[-1]]/(curves[k][idx[0]-1] if idx[0] > 0 else 1.0)-1
                      for idx in groups.values()] for k in range(len(curves))])
print(f"EQW terminal={np.prod(1+mret[s0:e0+1]):.4f} nweeks={len(groups)}")
we = weekly(np.cumprod(1+mret[s0:e0+1])[None, :])[0]
for lab, cur in [("combo55", cb55), ("combo73", combo(cc,wc,0.7)), ("combo37", combo(cc,wc,0.3)), ("coldlag", cc), ("W4limit", wc)]:
    w_ = weekly(cur); ts = [stats.ttest_rel(w_[k], we).statistic for k in range(30)]
    t0 = [stats.ttest_1samp(w_[k], 0).statistic for k in range(30)]
    print(f"WEEKT {lab} vsEQW t_med={np.median(ts):.3f} p10={np.percentile(ts,10):.3f} p90={np.percentile(ts,90):.3f} | vs0 t_med={np.median(t0):.3f}")
# random control: cold random eligible lag-gate + W4 random main nonST on same limit-signal days
rand_cold = cold_run(elig, 1)
pool = {}
for t in sig_lim:
    if s0 <= t < e0:
        pool[t] = [int(i) for i in np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) & np.isfinite(O[t]))[0]]
rw4tr = [w4_trades(s0, e0, 1000+k, pool) for k in range(30)]
rc_ = rand_cold["curves"][:, :, 1]; rwc = np.array([w4_curve(rw4tr[k], s0, e0, 0.005) for k in range(30)])
rcb = combo(rc_, rwc, 0.5)
print(f"RANDOM combo55 {st(rcb)} cold_randlag {st(rc_)} w4_rand {st(rwc)}")
w1, w2 = weekly(cb55), weekly(rcb)
ts = [stats.ttest_rel(w1[k], w2[k]).statistic for k in range(30)]
print(f"WEEKT combo55 vs randomcombo t_med={np.median(ts):.3f} p10={np.percentile(ts,10):.3f} p90={np.percentile(ts,90):.3f}")
prod = np.ones(30)
for y in range(2023, 2027): prod *= seg(cb55, y, y)
print(f"ROLL pseudoOOS combo55 2023-26 yearly-fixed product med={np.median(prod):.4f} p10={np.percentile(prod,10):.4f} p90={np.percentile(prod,90):.4f}")
print("DONE")
