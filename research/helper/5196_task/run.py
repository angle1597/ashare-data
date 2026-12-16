#!/usr/bin/env python3
"""5196: 62 cold-pool parameter neighbourhood grid.

Frozen rule source: research/helper/62_cold_final/report.md + run.py
  selected version D+gate lag1 = 8 slots, daily roll, hold 10d,
  thresholds r20p>0.6 / amtp<=0.2 / offp<=0.2, market 20d-MA gate, NO stop-loss.
Original headline 2.535x (0.5% cost) is VOID / superseded (same-day-close
lookahead: gate and eligibility were evaluated on the entry day's close while
buying at that same close). This script therefore runs a T+1-executable
correction as the grid baseline:
  - signal day T close: mask + gate (above[T]) known;
  - buy T+1 close if traded and not limit-up sealed that day;
  - sell at entry+Hd close, defer if limit-down sealed / not traded;
  - stop-loss (grid only, not in frozen rule): if close return vs entry
    <= stop on day t>entry, sell at t+1 close (defer if sealed/not traded).
One diagnostic cell replicates the original entry-day gate/eligibility timing
to check reproduction of 2.535; it is NOT used for conclusions.

Grid (trial count = 36 cells):
  hold Hd in {8,10,12}            (10 x 0.8 / 1.0 / 1.2)
  pool size K slots in {6,8,10}   (8 x 0.8=6.4->6, x1.2=9.6->10; rounding noted)
  stop in {none,-8%,-10%,-12%}   (frozen rule has no stop; -10% is a declared
                                   reference anchor, -8/-12 are its -/+20%;
                                   'none' is the frozen baseline)
Each cell: 30 seeds (0..29), costs 0.25%/0.5%/1% in parallel, window
2021-01-04..2026-11-30, panel cache_full5_v2 (1500x3446, to 2026-12-08)
+ bs_aligned_v2 isST. ~/workspace/data-3y/ starts 2023-12-12 and cannot
cover the frozen window, so it is not used for the grid.
No cell is cherry-picked as a passing candidate; formal_pass=0 unless the
frozen baseline passes five lines AND odd/even split-half (not run here
because this is a neighbourhood audit, not a new candidate).
"""
import datetime as dt
import itertools
import os

import numpy as np
import pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]
syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
T, N = C.shape
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]}")

# ---- features: same formulas as 62_cold_final/run.py ----
main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t - 1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25
Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf * 0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf * 1.001)


def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out


bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf * np.nan_to_num(V), 0.0)
amt20 = rsum(AMT, 20) / 20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) \
    & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)


def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300:
            continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o + 0.5) / len(idx)
    return P


r20p = pct(r20); amtp = pct(amt20); offp = pct(off60)
mask = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)
P = np.cumprod(1 + Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1 + mret)
ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma

S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} trading_days={E - S + 1} years={(E - S) / 243:.2f}")
pool_sizes = mask[S:E].sum(1)
print(f"FUNNEL signal-day pool: median={np.median(pool_sizes):.0f} mean={pool_sizes.mean():.2f} "
      f"zero_days={int((pool_sizes == 0).sum())}/{len(pool_sizes)} "
      f"elig_median={np.median(elig[S:E].sum(1)):.0f} gate_open_share={above[S:E].mean():.3f}")


def build_cands(mode, mask_=None):
    """mode='corrected': gate+mask on signal day T, buy T+1.
       mode='original': gate+elig on entry day (diagnostic, lookahead)."""
    mask_ = mask if mask_ is None else mask_
    cands = [None] * T
    for t in range(S, E):
        if mode == "corrected":
            if not above[t - 1]:
                continue
            mm = mask_[t - 1] & traded[t] & ~luS[t]
        else:
            if not above[t]:
                continue
            mm = mask_[t - 1] & traded[t] & ~luS[t] & elig[t]
        idx = np.where(mm)[0]
        if len(idx):
            cands[t] = idx
    return cands


CANDS = build_cands("corrected")
CANDS_ORIG = build_cands("original")
CANDS_RAND = build_cands("corrected", mask_=elig)
COSTS = np.array([0.0025, 0.005, 0.01])


def run(cands, K=8, Hd=10, stop=None, nsim=30, s=S, e=E, curve=False):
    nc = len(COSTS)
    fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    nstop = np.zeros(nsim); curves = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0 / K)
        hold = [-1] * K; ent = [0] * K; exd = [0] * K; stopped = [False] * K
        eq = np.zeros((e - s + 1, nc)); ntl = 0; nst = 0
        for t in range(s, e + 1):
            for j in range(K):
                i = hold[j]
                if i < 0:
                    continue
                # stop trigger observed at close t -> exit scheduled t+1
                if stop is not None and not stopped[j] and t > ent[j] and t < exd[j]:
                    if P[t, i] / P[ent[j], i] - 1 <= stop:
                        exd[j] = t + 1; stopped[j] = True; nst += 1
                if t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                    r = P[t, i] / P[ent[j], i] - 1
                    cap[j] *= (1 + r - COSTS); hold[j] = -1; stopped[j] = False; ntl += 1
            if t < e and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    if cl:
                        pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                        for j, i in zip(free, pick):
                            hold[j] = int(i); ent[j] = t; exd[j] = t + Hd; stopped[j] = False
            v = cap.copy()
            for j in range(K):
                i = hold[j]
                if i >= 0:
                    v[j] = cap[j] * P[t, i] / P[ent[j], i]
            eq[t - s] = v.sum(0)
        fin[k] = eq[-1]
        pk = np.maximum.accumulate(eq, 0)
        mdd[k] = (eq / pk - 1).min(0)
        ntr[k] = ntl; nstop[k] = nst
        if curve:
            curves.append(eq)
    out = dict(fin=fin, mdd=mdd, ntr=ntr, nstop=nstop)
    if curve:
        out["curves"] = np.array(curves)
    return out


def summ(o, ci=1):
    f = o["fin"][:, ci]
    return dict(med=float(np.median(f)), p10=float(np.percentile(f, 10)),
                p90=float(np.percentile(f, 90)), mdd=float(np.median(o["mdd"][:, ci])),
                ntr=int(np.median(o["ntr"])), nstop=int(np.median(o["nstop"])))


# ---- diagnostic: original timing (expected ~2.535, void) ----
orig = summ(run(CANDS_ORIG))
print(f"DIAGNOSTIC original-timing K8 Hd10 nostop 0.5%: med={orig['med']:.4f} "
      f"p10={orig['p10']:.4f} p90={orig['p90']:.4f} mdd={orig['mdd']:.4f} ntr={orig['ntr']}")

# ---- grid: 3 x 3 x 4 = 36 cells ----
HOLDS = [8, 10, 12]
KS = [6, 8, 10]
STOPS = [None, -0.08, -0.10, -0.12]
cells = {}
for Hd, K, stop in itertools.product(HOLDS, KS, STOPS):
    o = run(CANDS, K=K, Hd=Hd, stop=stop)
    cells[(Hd, K, stop)] = (o, summ(o))
    s_ = cells[(Hd, K, stop)][1]
    print(f"CELL Hd={Hd} K={K} stop={stop} med={s_['med']:.4f} p10={s_['p10']:.4f} "
          f"p90={s_['p90']:.4f} mdd={s_['mdd']:.4f} ntr={s_['ntr']} nstop={s_['nstop']}")

base_o, base = cells[(10, 8, None)]
print(f"\nBASELINE corrected frozen (Hd10 K8 nostop): med={base['med']:.4f} p10={base['p10']:.4f} "
      f"p90={base['p90']:.4f} mdd={base['mdd']:.4f} ntr={base['ntr']}")
for ci, c in enumerate(COSTS):
    s_ = summ(base_o, ci)
    print(f"BASELINE cost={c}: med={s_['med']:.4f} p10={s_['p10']:.4f} p90={s_['p90']:.4f} mdd={s_['mdd']:.4f}")

# heat tables: median terminal 0.5%, Hd rows x K cols, per stop
for stop in STOPS:
    print(f"\nHEAT stop={stop} rows=Hd{ HOLDS} cols=K{KS} (median terminal, 0.5% cost)")
    for Hd in HOLDS:
        print("  Hd=%2d " % Hd + " ".join(f"{cells[(Hd, K, stop)][1]['med']:.4f}" for K in KS))
print("\nHEAT p10 (0.5%) stop=None")
for Hd in HOLDS:
    print("  Hd=%2d " % Hd + " ".join(f"{cells[(Hd, K, None)][1]['p10']:.4f}" for K in KS))

meds = np.array([v[1]["med"] for v in cells.values()])
p10s = np.array([v[1]["p10"] for v in cells.values()])
print(f"\nGRID cells={len(cells)} med_min={meds.min():.4f} med_max={meds.max():.4f} "
      f"med_of_meds={np.median(meds):.4f}")
print(f"STABLE share med>1.0: {(meds > 1).mean():.4f} ({int((meds > 1).sum())}/{len(meds)})")
print(f"STABLE share med>=1.44: {(meds >= 1.44).mean():.4f} ({int((meds >= 1.44).sum())}/{len(meds)})")
print(f"STABLE share p10>1.0: {(p10s > 1).mean():.4f} ({int((p10s > 1).sum())}/{len(p10s)})")
lo, hi = base["med"] * 0.8, base["med"] * 1.2
print(f"STABLE share within +/-20% of baseline med [{lo:.4f},{hi:.4f}]: "
      f"{((meds >= lo) & (meds <= hi)).mean():.4f} ({int(((meds >= lo) & (meds <= hi)).sum())}/{len(meds)})")
# marginal means per axis
for name, vals, key in [("Hd", HOLDS, 0), ("K", KS, 1), ("stop", STOPS, 2)]:
    for v in vals:
        sel = [s_["med"] for kk, (o, s_) in cells.items() if kk[key] == v]
        print(f"MARGINAL {name}={v} mean_med={np.mean(sel):.4f} min={np.min(sel):.4f} max={np.max(sel):.4f}")
best = max(cells.items(), key=lambda kv: kv[1][1]["med"])
worst = min(cells.items(), key=lambda kv: kv[1][1]["med"])
print(f"BEST_CELL (audit only, not a candidate) {best[0]} med={best[1][1]['med']:.4f}")
print(f"WORST_CELL {worst[0]} med={worst[1][1]['med']:.4f}")

# ---- baseline P2 extras: segments, yearly, weekly t, random control ----
base_curve_o = run(CANDS, curve=True)
cur = base_curve_o["curves"][:, :, 1]
dts = days[S:E + 1]
for y in range(2021, 2027):
    idx = [i for i, x in enumerate(dts) if x[:4] == str(y)]
    i0 = max(idx[0] - 1, 0); i1 = idx[-1]
    rr = cur[:, i1] / cur[:, i0] - 1 if y > 2021 else cur[:, i1] - 1
    print(f"YEAR {y} med={np.median(rr):.4f} p10={np.percentile(rr, 10):.4f}")
for seg, (a, b) in [("2021-23", ("2021-01-04", "2023-12-29")), ("2024-26", ("2024-01-02", "2026-11-30"))]:
    s2 = days.index(next(x for x in days if x >= a)); e2 = max(i for i, x in enumerate(days) if x <= b)
    s_ = summ(run(CANDS, s=s2, e=e2))
    print(f"SEGMENT {seg} med={s_['med']:.4f} p10={s_['p10']:.4f} mdd={s_['mdd']:.4f} ntr={s_['ntr']}")
lr = np.diff(np.log(np.median(cur, axis=0))); br = mret[S + 1:E + 1]
wk = {}
for i, dd in enumerate(dts[1:]):
    key = dt.date.fromisoformat(dd).isocalendar()[:2]
    wk.setdefault(key, [0.0, 0.0]); wk[key][0] += lr[i]; wk[key][1] += br[i]
keys = sorted(wk)
a_ = np.array([wk[k][0] for k in keys]); b_ = np.array([wk[k][1] for k in keys])
tt, pp = stats.ttest_rel(a_, b_)
bench = float(np.prod(1 + mret[S + 1:E + 1]))
print(f"WEEKLY n={len(keys)} mean_excess={np.mean(a_ - b_):.5f} t={tt:.3f} p={pp:.4f} bench_terminal={bench:.4f}")
rc = summ(run(CANDS_RAND))
print(f"RANDOM_CONTROL corrected K8 Hd10 nostop 0.5%: med={rc['med']:.4f} p10={rc['p10']:.4f} "
      f"p90={rc['p90']:.4f} mdd={rc['mdd']:.4f} ntr={rc['ntr']}")
print(f"TRIALS grid_cells=36 diagnostic_original=1 segments=2 random_control=1 total_configs=40 seeds_per_config=30")
print("formal_pass=0")
