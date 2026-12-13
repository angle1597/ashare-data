#!/usr/bin/env python3
"""1609: bull/bear segment split of 62 cold leg and W4 leg, 2021-2026.

Segment definition (task): entry day t classified by index vs its 20d line
using PRIOR day close (no lookahead): seg_above[t] = lvl[t-1] > MA20(lvl)[t-1],
MA20 over lvl[t-20..t-1].
INDEX PROXY: no SSE (sh000001) daily series found locally (searched ~/workspace
for 000001/index/shangzheng files; panel syms contain only stocks, sz000001 is
Ping An Bank stock; repo research/data listing has no index file). Proxy =
main-board equal-weight index lvl (same series as 62 gate), labelled
"上证数据缺，代理未核实". No index levels are fabricated; only the
above/below classification of the proxy is used.
NOTE: 62 gate itself is main-EQW > MA20 on ENTRY day t (same-day, frozen
1596 code: above[t] with lvl incl. day t). Segment uses t-1. Related but
different: 62 entries can fall in the below segment only on cross-up days.
Legs frozen per 1596 run.py:
 62 cold D+gate lag1: main, real isST excl, price>=3, hist>=120, no |r|>25%
   in 61d; mask r20 pct>0.6 & amt20 pct<=0.2 & off60 pct<=0.2 in eligible;
   gate EQW>MA20 entry day; signal t-1, buy t close (excl sealed LU),
   8 slots random, hold 10d close sell, defer limit-down/halt.
 W4 main = canonical frozen (prior 1 day no LU; terminal anchor 3.800):
   prev day LU>=9.5%, day before no LU, rp60<=0.5, main nonST price>=3;
   buy next open in [0.96,0.97]*prevclose, sell next close (defer LD/halt),
   single stock 1w lot fraction f, same-day multi random 1.
 W4 strict sensitivity (prior 2 days no LU, 1596 main口径) segment terminals
   also printed.
Seeds 0-29 both legs. Costs roundtrip per trade 0.25/0.5/1%, main 0.5%.
Segment terminal = per-trade compounding within segment, chronological:
 62: prod(1+(r-cost)/8)  [1/8 slot weight per trade; overlapping slots
     compressed, NOT the portfolio curve terminal]
 W4: prod(1+f*(r-cost))  [f=1w lot fraction]
Segment maxDD from that per-trade compounding curve (0.5%).
Weekly series: full ISO-week grid of window; segment weekly return =
 prod of segment trade factors EXITING that week - 1 (0 if none).
 Weekly t = one-sample t vs 0; diff t = paired t vs EQW weekly returns.
 Win rate / mean at 0.5%: share / mean of (r-cost) per trade (62 raw r).
Trials: main segmentation = 2 segments x 2 legs = 4 cells (+2 strict-W4
 sensitivity cells). No parameter search."""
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
# segment label for entry day t: prior-day proxy close vs its MA20
seg_above = np.zeros(T, dtype=bool)
seg_above[1:] = lvl[:-1] > ma[:-1]
seg_valid = np.zeros(T, dtype=bool); seg_valid[1:] = np.isfinite(ma[:-1])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}")
print("INDEX proxy=main-EQW (上证数据缺，代理未核实); seg_above[t]=lvl[t-1]>MA20[t-1]")

valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
H60[59:] = np.nanmax(sw(H, 60, axis=0), axis=2); L60[59:] = np.nanmin(sw(L, 60, axis=0), axis=2)
H60b = np.full_like(C, np.nan); L60b = np.full_like(C, np.nan)
H60b[60:] = H60[60:]; L60b[60:] = L60[60:]
with np.errstate(invalid="ignore", divide="ignore"): rp60 = (Cf-L60b)/(H60b-L60b)
def w4_signals(prior2=True):
    sig = {}
    for t in range(3, T):
        c = LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) \
            & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5)
        if prior2: c &= ~LU[t-3]
        cand = np.where(c)[0]
        if len(cand):
            op = O[t, cand]/Cf[t-1, cand]
            keep = cand[(op >= 0.96) & (op <= 0.97)]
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

def cold_run(mask_, K=8, Hd=10, costs=(0.0025, 0.005, 0.01), nsim=30):
    s = days.index("2021-01-04"); e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
    cands = [None]*T
    for t in range(s, e):
        if not above[t]: continue
        idx = np.where(mask_[t-1] & traded[t] & elig[t] & ~luS[t])[0]
        if len(idx): cands[t] = idx
    nc = len(costs); curves = []; ntr = np.zeros(nsim); all_trades = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e-s+1, nc)); ntl = 0; trades = []
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(costs)); hold[j] = -1; ntl += 1
                    trades.append(dict(en=int(ent[j]), ex=int(t), i=int(i), f=1.0/K, r=float(r)))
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
        curves.append(eq); ntr[k] = ntl; all_trades.append(sorted(trades, key=lambda z: (z["en"], z["ex"])))
    return dict(curves=np.array(curves), ntr=ntr, s=s, e=e, trades=all_trades)

s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
dts = days[s0:e0+1]; COSTS = (0.0025, 0.005, 0.01)
cold = cold_run(mask)
sig_canon, sig_strict = w4_signals(False), w4_signals(True)
w4tr = [w4_trades(s0, e0, k, sig_canon) for k in range(30)]
w4tr_strict = [w4_trades(s0, e0, k, sig_strict) for k in range(30)]

win = np.arange(s0, e0+1)
print(f"window {days[s0]}..{days[e0]} ndays={e0-s0+1} "
      f"seg_above_days={int((seg_above[win] & seg_valid[win]).sum())} "
      f"seg_below_days={int((~seg_above[win] & seg_valid[win]).sum())} "
      f"gate_above_days={int(above[win].sum())} "
      f"gate_above_but_seg_below_days={int((above[win] & ~seg_above[win]).sum())} "
      f"gate_below_but_seg_above_days={int((~above[win] & seg_above[win]).sum())}")
print(f"trades_med cold={int(np.median(cold['ntr']))} W4canon={int(np.median([len(t) for t in w4tr]))} "
      f"W4strict={int(np.median([len(t) for t in w4tr_strict]))} "
      f"W4canon_sig_days={sum(1 for t in sig_canon if s0<=t<e0)}")

def q(x):
    x = np.asarray(x, dtype=float)
    return f"med={np.median(x):.4f} p10={np.percentile(x,10):.4f} p90={np.percentile(x,90):.4f}"
def st(curves):
    fin = curves[:, -1]; pk = np.maximum.accumulate(curves, 1); mdd = (curves/pk-1).min(1)
    return f"term {q(fin)} mdd_med={np.median(mdd):.4f}"
for ci, cost in enumerate(COSTS):
    cc = cold["curves"][:, :, ci]
    wc = np.array([w4_curve(w4tr[k], s0, e0, cost) for k in range(30)])
    print(f"ANCHOR portfolio cost{cost}: cold62 {st(cc)} | W4canon {st(wc)}")
print(f"EQW terminal={np.prod(1+mret[s0:e0+1]):.4f}")

# weekly grid
wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
week_keys = list(dict.fromkeys(wk))
week_of_day = {s0+i: wk.iloc[i] for i in range(len(dts))}
eqw_wk = []
for key in week_keys:
    idx = [s0+i for i in range(len(dts)) if wk.iloc[i] == key]
    eqw_wk.append(np.prod(1+mret[idx])-1)
eqw_wk = np.array(eqw_wk)
print(f"nweeks={len(week_keys)} eqw_weekly_mean={eqw_wk.mean():.5f}")

def seg_stats(leg, trades_by_seed):
    """trades_by_seed: list of list of dict(en,ex,f,r). Prints segment stats."""
    for seg_name, want_above in [("above", True), ("below", False), ("all", None)]:
        per = {c: [] for c in COSTS}
        ntr, winr, meanr, medr, mdds, wt, dt_, nactwk = [], [], [], [], [], [], [], []
        yr = {y: [] for y in range(2021, 2027)}
        half = {(2021, 2023): [], (2024, 2026): []}
        for k in range(30):
            trs = [t for t in trades_by_seed[k]
                   if want_above is None or bool(seg_above[t["en"]]) == want_above]
            trs = sorted(trs, key=lambda z: (z["en"], z["ex"]))
            ntr.append(len(trs))
            for c in COSTS:
                per[c].append(float(np.prod([1+t["f"]*(t["r"]-c) for t in trs])) if trs else 1.0)
            if trs:
                net = np.array([t["r"]-0.005 for t in trs])
                winr.append(float((net > 0).mean())); meanr.append(float(net.mean()))
                medr.append(float(np.median(net)))
                curve = np.cumprod([1+t["f"]*(t["r"]-0.005) for t in trs])
                curve = np.concatenate([[1.0], curve])
                mdds.append(float((curve/np.maximum.accumulate(curve)-1).min()))
            else:
                winr.append(np.nan); meanr.append(np.nan); medr.append(np.nan); mdds.append(0.0)
            # weekly realization series
            wkret = {key: 1.0 for key in week_keys}; act = set()
            for t in trs:
                key = week_of_day.get(t["ex"])
                if key is not None:
                    wkret[key] *= 1+t["f"]*(t["r"]-0.005); act.add(key)
            wseries = np.array([wkret[key]-1 for key in week_keys])
            nactwk.append(len(act))
            wt.append(float(stats.ttest_1samp(wseries, 0).statistic) if wseries.std() > 0 else np.nan)
            dt_.append(float(stats.ttest_rel(wseries, eqw_wk).statistic) if (wseries-eqw_wk).std() > 0 else np.nan)
            for y in range(2021, 2027):
                sub = [t for t in trs if int(days[t["en"]][:4]) == y]
                yr[y].append(float(np.prod([1+t["f"]*(t["r"]-0.005) for t in sub])) if sub else 1.0)
            for (y0, y1) in half:
                sub = [t for t in trs if y0 <= int(days[t["en"]][:4]) <= y1]
                half[(y0, y1)].append(float(np.prod([1+t["f"]*(t["r"]-0.005) for t in sub])) if sub else 1.0)
        pseudo = np.ones(30)
        for y in range(2023, 2027): pseudo *= np.array(yr[y])
        print(f"SEG {leg} {seg_name}: ntrades {q(ntr)} active_exit_weeks_med={np.median(nactwk):.0f}")
        for c in COSTS:
            print(f"SEG {leg} {seg_name} cost{c}: term_pertrade {q(per[c])}")
        print(f"SEG {leg} {seg_name} cost0.005: winrate {q(winr)} mean_net {q(meanr)} "
              f"median_net {q(medr)} mdd_pertrade_med={np.median(mdds):.4f}")
        print(f"SEG {leg} {seg_name} weekly_t_vs0 {q(wt)} diff_t_vsEQW {q(dt_)} nweeks={len(week_keys)}")
        print(f"SEG {leg} {seg_name} half 2021-23 med={np.median(half[(2021,2023)]):.4f} "
              f"2024-26 med={np.median(half[(2024,2026)]):.4f}")
        print(f"SEG {leg} {seg_name} yearly_med " +
              " ".join(f"{y}={np.median(yr[y]):.4f}" for y in range(2021, 2027)) +
              f" pseudoOOS2023-26 {q(pseudo)}")

seg_stats("cold62", cold["trades"])
seg_stats("W4canon", w4tr)
# strict sensitivity: segment terminals only, 0.5%
for seg_name, want_above in [("above", True), ("below", False)]:
    terms, ns = [], []
    for k in range(30):
        trs = [t for t in w4tr_strict[k] if bool(seg_above[t["en"]]) == want_above]
        ns.append(len(trs))
        terms.append(float(np.prod([1+t["f"]*(t["r"]-0.005) for t in trs])) if trs else 1.0)
    print(f"SENS W4strict {seg_name}: ntrades {q(ns)} term_pertrade_cost0.005 {q(terms)}")
print("TRIALS main=2seg x 2legs=4 cells; sens W4strict 2 cells; no parameter search")
print("DONE")
