#!/usr/bin/env python3
"""1617: holding-period sensitivity W4 / 62-cold, holds 3/5/10/15d + anchors.
Frozen rules copied from 1596_task/run.py (which reproduces 62=2.535 and
W4-strict=3.219); ONLY the holding period changes, entry unchanged.
- 62 cold D+gate lag1: main, real isST excl, price>=3, hist>=120, no
  |r|>25% in 61d; mask r20 pct>0.6 & amt20 pct<=0.2 & off60 pct<=0.2
  within eligible; gate main-EQW>MA20 on entry day; signal t-1, buy t
  close (excl sealed LU), 8 slots random among candidates, sell at
  close on/after entry+hold, defer limit-down/halt. SLOT OCCUPANCY:
  a slot stays occupied until the actual sell day (incl. deferral);
  candidates only fill slots free that day, no queue. Hold=15 thus
  mechanically cuts turnover / number of entries vs hold=3.
- W4 strict (1596 main口径): prev day LU>=9.5%, prior 2 days no LU,
  rp60<=0.5, main nonST price>=3; buy next open in [0.96,0.97]*prevclose,
  sell close on/after entry+hold, defer LD/halt; single stock, 1w lot
  fraction, same-day multi random 1; while holding, new signals skipped
  (next entry only after exit day). Anchor hold=1 = original W4
  (buy open, sell next close); anchor hold=10 = original 62.
Cost 0.5% roundtrip per trade. Seeds 0-29 both legs.
Trials: 4 holds x 2 legs = 8 cells (anchors are the frozen originals,
not new trials); no ex-post picking of best hold for upgrade.
Window 2021-01-04..2026-11-30. Segments 2021-23 / 2024-26, yearly,
weekly paired t vs main-board EQW and vs own anchor (same seed)."""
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
def w4_signals():
    sig = {}
    for t in range(3, T):
        c = LU[t-1] & ~LU[t-2] & ~LU[t-3] & main & valid[t-1] & ~ISST[t-1] \
            & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5)
        cand = np.where(c)[0]
        if len(cand):
            op = O[t, cand]/Cf[t-1, cand]
            keep = cand[(op >= 0.96) & (op <= 0.97)]
            if len(keep): sig[t] = [int(i) for i in keep]
    return sig
def exit_day(en, i, hold):
    x = en + hold
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def lot_fraction(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000//(p*100))*100
    return sh*p/10000 if sh > 0 else 0.0
def w4_trades(s, e, seed, sig, hold):
    # two-pass exactly as 1596 (rng sequence preserved; anchor must
    # reproduce 1596 W4-strict fin_med=3.2193 at hold=1)
    rng = np.random.default_rng(seed); tl = []; free = s
    for en in sorted(sig):
        if en < s or en >= e or en < free: continue  # holding blocks new signals
        idx = [i for i in sig[en] if np.isfinite(O[en, i])]
        if not idx: continue
        i = int(rng.choice(idx)); x = exit_day(en, i, hold)
        if x is None or x <= en: continue
        tl.append((en, x, i)); free = x + 1
    taken = []; free2 = s
    for en, x, i in tl:
        if en < free2: continue
        f = lot_fraction(O[en, i])
        if f <= 0: continue
        taken.append(dict(en=en, ex=x, i=i, f=f, r=float(C[x, i]/O[en, i]-1))); free2 = x + 1
    return taken
def w4_curve(trades, s, e, cost=0.005):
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

def cold_run(Hd, K=8, cost=0.005, nsim=30):
    s = days.index("2021-01-04"); e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
    cands = [None]*T
    for t in range(s, e):
        if not above[t]: continue
        idx = np.where(mask[t-1] & traded[t] & elig[t] & ~luS[t])[0]
        if len(idx): cands[t] = idx
    curves = []; ntr = np.zeros(nsim); occ = np.zeros(nsim); holdact = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros(e-s+1); ntl = 0; occdays = 0; spans = []
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-cost); hold[j] = -1
                    ntl += 1; spans.append(t-ent[j])
            if t < e and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            occdays += sum(1 for h in hold if h >= 0)
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-s] = v.sum()
        curves.append(eq); ntr[k] = ntl
        occ[k] = occdays/(K*(e-s+1)); holdact.append(np.mean(spans) if spans else np.nan)
    return dict(curves=np.array(curves), ntr=ntr, occ=occ, holdact=np.array(holdact), s=s, e=e)

s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
dts = days[s0:e0+1]
sig = w4_signals()
print(f"window {days[s0]}..{days[e0]} ndays={e0-s0+1} W4sig_days={sum(1 for t in sig if s0<=t<e0)} "
      f"EQW_terminal={np.prod(1+mret[s0:e0+1]):.4f}")
def seg(cur, y0, y1):
    idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
    base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
    return cur[:, idx[-1]]/base
wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
groups = list(wk.groupby(wk).indices.values())
def weekly(curves):
    return np.array([[curves[k][idx[-1]]/(curves[k][idx[0]-1] if idx[0] > 0 else 1.0)-1
                      for idx in groups] for k in range(len(curves))])
we = weekly(np.array([np.cumprod(1+mret[s0:e0+1])]))[0]
def report(leg, hold, curves, anchor_curves, extra):
    fin = curves[:, -1]; pk = np.maximum.accumulate(curves, 1); mdd = (curves/pk-1).min(1)
    w = weekly(curves)
    t_eqw = [stats.ttest_rel(w[k], we).statistic for k in range(len(curves))]
    wa = weekly(anchor_curves)
    t_anc = [stats.ttest_rel(w[k], wa[k]).statistic for k in range(len(curves))]
    yrs = " ".join(f"{y}={np.median(seg(curves,y,y)):.4f}" for y in range(2021, 2027))
    print(f"{leg} hold={hold} fin_med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} "
          f"p90={np.percentile(fin,90):.4f} mdd_med={np.median(mdd):.4f} {extra} "
          f"seg21-23={np.median(seg(curves,2021,2023)):.4f} seg24-26={np.median(seg(curves,2024,2026)):.4f} "
          f"wkT_vsEQW_med={np.median(t_eqw):.3f}({np.percentile(t_eqw,10):.3f}/{np.percentile(t_eqw,90):.3f}) "
          f"wkT_vsAnchor_med={np.median(t_anc):.3f}({np.percentile(t_anc,10):.3f}/{np.percentile(t_anc,90):.3f}) "
          f"nweeks={len(we)}")
    print(f"{leg} hold={hold} yearly {yrs}")

HOLDS = [3, 5, 10, 15]
# W4: anchor hold=1 first
w4_curves = {}
for hold in [1] + HOLDS:
    trs = [w4_trades(s0, e0, k, sig, hold) for k in range(30)]
    w4_curves[hold] = np.array([w4_curve(trs[k], s0, e0) for k in range(30)])
    ntr = np.median([len(t) for t in trs])
    act = np.median([np.mean([t["ex"]-t["en"] for t in trs[k]]) for k in range(30)])
    trunc = np.median([sum(1 for t in trs[k] if t["ex"] > e0) for k in range(30)])
    report("W4", hold, w4_curves[hold], w4_curves[1],
           f"trades_med={ntr:.0f} actual_hold_med={act:.2f} trunc_beyond_window_med={trunc:.0f}")
# 62 cold: anchor hold=10 (also in grid); compute all, then report in order
cold_res = {hold: cold_run(hold) for hold in HOLDS}
for hold in HOLDS:
    r = cold_res[hold]
    report("COLD62", hold, r["curves"], cold_res[10]["curves"],
           f"trades_med={np.median(r['ntr']):.0f} slot_occ_med={np.median(r['occ']):.4f} "
           f"actual_hold_mean_med={np.median(r['holdact']):.2f}")
print("TRIALS 4 holds x 2 legs = 8 cells; anchors W4=1d / COLD62=10d frozen originals, not new trials; no ex-post best-hold upgrade.")
print("DONE")
