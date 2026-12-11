#!/usr/bin/env python3
"""Item 354: 62 price-gate neighbourhood Cf>=2/3/4/5 yuan, final-value change.

MANIFEST (frozen before run):
- 62 baseline copied from 341_g2_yearly/run.py (itself from 334): data
  cache_full5_v2.npz + bs_aligned_v2.npz; main board incl delisted,
  point-in-time isST excluded daily, listed>=120d, no |R|>25% prior 60d;
  signal t-1 G1 r20 pct>0.6, G2 amt20 pct<=0.2, G3 off60 pct<=0.2
  (percentiles inside eligible, eligible INCLUDES the price gate, so the
  percentile pool itself changes with the gate -- primary design);
  G4 entry-day main-board EW level>20d MA; t close buy (eligible/traded/
  not sealed limit-up), hold 10 trading days, exit close (sealed
  limit-down/suspension defer), 8 slots, seeds 0..29, costs
  0.25/0.5/1% round trip, window 2021-01-04..2026-11-30.
- Varied ONLY: price gate Cf>=2/3/4/5 (3=baseline, must reproduce 2.535
  at 0.5%). Prior context given in task (not re-verified here): item 236
  dropping >=3 gave 1.512; items 261/325 tested price bands; this item is
  a unified-calibre neighbourhood, platform check only, gate NOT changed.
- Auxiliary fixed-pool sensitivity: percentiles/gates computed once in the
  >=3 eligible pool, then Cf>=p applied at t-1 and t; isolates pool-shift
  vs pure candidate exclusion (p=3 identical to primary by construction).
- Report per gate: funnel, candidate count, full final 3 costs + mdd,
  two segments standalone, yearly standalone, weekly t vs EW (0.5%).
- Trials: 4 gates x 3 costs = 12 primary + 4 auxiliary fixed-pool.
  No parameter search / no gate change on this evidence alone.
- Limits: overlapping 10d holds; close-fill slippage unverified; yearly
  standalone = pseudo-OOS (params full-sample). Paper only, no orders.
"""
import os, hashlib, datetime as dt, time
import numpy as np, pandas as pd
from scipy import stats
t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"INPUT_SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()}", flush=True)
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"DATA v2 T={T} N={N} days {days[0]}..{days[-1]}")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig_base = main & traded & (nhist >= 120) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days) above={int(above[S:E].sum())} below={int((~above[S:E]).sum())}")
lv = np.cumprod(1+mret[S+1:E+1]); pk = np.maximum.accumulate(lv)
print(f"BENCH main-board EW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")
for y in range(2021, 2027):
    idx = [t for t in range(S, E+1) if days[t][:4] == str(y)]
    print(f"BENCH_EW year={y} ret={np.prod(1+mret[idx])-1:.4f} ndays={len(idx)}")

def run_port(cand, gate, seeds, start=S, end=E, K=8, Hd=10, costs=(0.0025, 0.005, 0.01)):
    costs = np.array(costs); nc = len(costs)
    fin = np.zeros((len(seeds), nc)); mdd = np.zeros((len(seeds), nc)); ntr = np.zeros(len(seeds))
    curves = []; occ = np.zeros((len(seeds), end-start+1))
    for si, seed in enumerate(seeds):
        rng = np.random.default_rng(seed)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((end-start+1, nc)); tl = 0
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    cap[j] *= (1 + P[t, i]/P[ent[j], i] - 1 - costs); tl += 1; hold[j] = -1
            if t < end and gate[t] and cand[t] is not None and len(cand[t]):
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cand[t] if i not in held]
                    if cl:
                        pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                        for j, i in zip(free, pick):
                            hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            occ[si, t-start] = sum(1 for h in hold if h >= 0)
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-start] = v.sum(0)
        fin[si] = eq[-1]; pk2 = np.maximum.accumulate(eq, 0); mdd[si] = (eq/pk2-1).min(0); curves.append(eq)
        ntr[si] = tl
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves), occ=occ)

def summ(o, ci):
    f = o["fin"][:, ci]
    return (f"med={np.median(f):.3f} p10={np.percentile(f,10):.3f} p90={np.percentile(f,90):.3f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.3f} ntr_med={int(np.median(o['ntr']))}")

dd = np.array(days[S:E+1]); wk = {}
for i, x in enumerate(dd[1:]):
    k = dt.date.fromisoformat(x).isocalendar()[:2]; wk[k] = wk.get(k, 0) + mret[S+1+i]
br = np.array([wk[k] for k in sorted(wk)])
def weekly_t(curves):
    out = {}; lr = np.diff(np.log(np.maximum(curves, 1e-12)), axis=1)
    for i, x in enumerate(dd[1:]):
        k = dt.date.fromisoformat(x).isocalendar()[:2]; out[k] = out.get(k, 0) + lr[:, i]
    wa = np.array([out[k] for k in sorted(out)])
    tt, pp = stats.ttest_1samp(wa.mean(1)-br, 0)
    return len(br), np.mean(wa.mean(1)-br), tt, pp

def build(pgate, fixed_mask=None):
    """fixed_mask: if given, signal mask from >=3 pool; price gate applied after."""
    elig = elig_base & (Cf >= pgate)
    if fixed_mask is None:
        pr, pa, po = pct(r20, elig), pct(amt20, elig), pct(off60, elig)
        G = [elig & (pr > 0.6), elig & (pa <= 0.2), elig & (po <= 0.2)]
        mask = G[0] & G[1] & G[2]
    else:
        G = None; mask = fixed_mask & (Cf >= pgate)
    exec_t = traded & ~luS & elig
    cand = [None]*T
    for t in range(S, E):
        idx = np.where(mask[t-1] & exec_t[t])[0]
        if len(idx): cand[t] = idx
    return elig, G, mask, cand

segs = []
for seg, a, b in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
    segs.append((seg, days.index(next(x for x in days if x >= a)), max(i for i, x in enumerate(days) if x <= b)))
years = []
for y in range(2021, 2027):
    s0 = S if y == 2021 else days.index(next(x for x in days if x >= f"{y}-01-01"))
    e0 = E if y == 2026 else max(i for i, x in enumerate(days) if x <= f"{y}-12-31")
    years.append((y, s0, e0))

mask3 = None
for pgate in (2, 3, 4, 5):
    elig, G, mask, cand = build(pgate)
    if pgate == 3: mask3 = mask
    base = elig[S-1:E-1].sum()
    print(f"FUNNEL price>={pgate}: elig_stockdays={int(base)} per_day={base/(E-S-1):.1f} " +
          " ".join(f"{nm}={int(G[i][S-1:E-1].sum())}" for i, nm in enumerate(["G1", "G2", "G3"])) +
          f" mask_signal={int(mask[S-1:E-1].sum())}")
    ncand = sum(len(cand[t]) for t in range(S, E) if above[t] and cand[t] is not None)
    ncand_all = sum(len(c) for c in cand if c is not None)
    ndays_cand = sum(1 for t in range(S, E) if above[t] and cand[t] is not None)
    print(f"FUNNEL price>={pgate}: cand_above={ncand} cand_alldays={ncand_all} cand_days_above={ndays_cand} cand_per_above_day={ncand/max(int(above[S:E].sum()),1):.2f}")
    o = run_port(cand, above, range(30))
    for ci, c in enumerate(["0.25%", "0.5%", "1%"]):
        print(f"FULL price>={pgate} cost={c}: {summ(o, ci)} occ_mean={o['occ'].mean():.2f}")
    nw, md, tt, pp = weekly_t(o["curves"][:, :, 1])
    print(f"WEEKLY price>={pgate} vs EW: n_weeks={nw} mean_diff={md:.5f} t={tt:.2f} p={pp:.4f}")
    for seg, s0, e0 in segs:
        os_ = run_port(cand, above, range(30), start=s0, end=e0)
        print(f"SEGMENT {seg} price>={pgate} standalone: " + " | ".join(f"{c} {summ(os_,ci)}" for ci, c in enumerate(["0.25%","0.5%","1%"])))
    for y, s0, e0 in years:
        oy = run_port(cand, above, range(30), start=s0, end=e0)
        ncy = sum(len(cand[t]) for t in range(s0, e0) if above[t] and cand[t] is not None)
        print(f"YEAR {y} price>={pgate} cand_above={ncy}: " +
              " | ".join(f"{c} {summ(oy,ci)}" for ci, c in enumerate(["0.25%","0.5%","1%"])) +
              f" occ={oy['occ'].mean():.2f}")
    print(flush=True)

print("FIXEDPOOL auxiliary: percentiles/gates from >=3 pool, price gate applied after (p=3 identical)")
for pgate in (2, 3, 4, 5):
    elig, G, mask, cand = build(pgate, fixed_mask=mask3)
    ncand = sum(len(cand[t]) for t in range(S, E) if above[t] and cand[t] is not None)
    o = run_port(cand, above, range(30))
    print(f"FIXEDPOOL price>={pgate} cand_above={ncand}: " +
          " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(["0.25%","0.5%","1%"])) +
          f" occ_mean={o['occ'].mean():.2f}", flush=True)
print(f"TRIALS 4 gates x 3 costs = 12 primary + 4 fixed-pool auxiliary, no search, gate not changed. "
      f"Elapsed {time.time()-t0:.0f}s. NOTE percentile pool changes with gate (primary); "
      f"overlapping holds; close slippage未核实; paper only.")
