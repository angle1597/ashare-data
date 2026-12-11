#!/usr/bin/env python3
"""Item 350: 62 stop-loss / take-profit grid, T+1-executable exit.

MANIFEST (frozen before run):
- 62 rule copied from 341_g2_yearly/run.py engine: G1 r20 pct>0.6,
  G2 amt20 pct<=0.2, G3 off60 pct<=0.2 (signal t-1), G4 entry-day
  main-board EW level>20d MA. Universe: main board incl delisted,
  point-in-time isST excluded daily, listed>=120d, close>=3, no |R|>25%
  prior 60d. Entry t close (eligible/traded/not sealed limit-up), 8 slots,
  seeds 0..29, costs 0.25/0.5/1% round trip (vector, all cells all costs).
  Window 2021-01-04..2026-11-30. Data cache_full5_v2 + bs_aligned_v2.
- Cells: baseline hold-10d + stop {-8,-12,-15%} x take {+20,+30,none} = 10.
- T+1-EXECUTABLE exit (new vs 296/323 same-day-close stop bookkeeping):
  on holding day k=1..9 (t=ent+k, traded that day), if close PnL
  P[t]/P[ent]-1 <= stop or >= take, exit is scheduled for t+1 close
  (sealed limit-down/suspension defer, same as baseline exit); the
  trigger-day close price is NEVER used as fill. No trigger check at
  k=10 (baseline exit that day anyway; would extend hold). First
  trigger only. Max scheduled hold = 10d (deferral may extend).
- Report per cell: 0.5% fin med/p10/p90, mdd, ntr, avg hold days,
  stop/take trigger counts, segments 2021-23/2024-26 standalone;
  P2 table needs 3 cost columns -> all cells x 3 costs printed.
  Best grid cell = max 0.5% median among the 9 (predeclared; selection
  among 9 cells stated, not a rule change). Weekly t vs main-board EW
  for baseline + best at 0.5%.
- Trial count: 10 cells x 3 costs = 30 (costs are sensitivity, cells are
  the search). 296/323 already showed stops fail; this adds take-profit
  and next-day execution. No cell-picking rule change.
- Limits: close-fill slippage unverified; trigger uses close PnL only
  (intraday touches ignored); overlapping holds. Paper only, no orders.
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
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
pr, pa, po = pct(r20, elig), pct(amt20, elig), pct(off60, elig)
G = [elig & (pr > 0.6), elig & (pa <= 0.2), elig & (po <= 0.2)]
mask = G[0] & G[1] & G[2]
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days) above={int(above[S:E].sum())} below={int((~above[S:E]).sum())}")
for i, nm in enumerate(["G1_r20>0.6", "G2_amt20<=0.2", "G3_off60<=0.2"]):
    base = elig[S-1:E-1].sum(); pas = G[i][S-1:E-1].sum()
    print(f"FUNNEL {nm}: pass={int(pas)}/{int(base)} share={pas/base:.4f} per_day={pas/(E-S-1):.1f}")
exec_t = traded & ~luS & elig
cand62 = [None]*T
for t in range(S, E):
    idx = np.where(mask[t-1] & exec_t[t])[0]
    if len(idx): cand62[t] = idx
print(f"FUNNEL cand62_above={sum(len(cand62[t]) for t in range(S,E) if above[t] and cand62[t] is not None)} "
      f"cand62_alldays={sum(len(c) for c in cand62 if c is not None)}")

def run_port(stop, take, seeds=range(30), start=S, end=E, K=8, Hd=10, costs=(0.0025, 0.005, 0.01)):
    """stop/take: None or fraction (stop negative). Trigger at close k=1..9 -> exit t+1."""
    costs = np.array(costs); nc = len(costs); seeds = list(seeds)
    fin = np.zeros((len(seeds), nc)); mdd = np.zeros((len(seeds), nc))
    ntr = np.zeros(len(seeds)); hold_days = np.zeros(len(seeds))
    n_stop = np.zeros(len(seeds)); n_take = np.zeros(len(seeds)); n_defer = np.zeros(len(seeds))
    curves = []
    for si, seed in enumerate(seeds):
        rng = np.random.default_rng(seed)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; trig = [False]*K
        eq = np.zeros((end-start+1, nc)); tl = 0; hd_sum = 0
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j]:
                    if (traded[t, i] and not dnS[t, i]) or t == end:
                        cap[j] *= (1 + P[t, i]/P[ent[j], i] - 1 - costs)
                        tl += 1; hd_sum += t - ent[j]; hold[j] = -1; trig[j] = False
                    else:
                        n_defer[si] += 1
            if t < end and above[t] and cand62[t] is not None and len(cand62[t]):
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cand62[t] if i not in held]
                    if cl:
                        pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                        for j, i in zip(free, pick):
                            hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; trig[j] = False
            # trigger check at close t, k=1..9, fill next close (never today)
            if stop is not None or take is not None:
                for j in range(K):
                    i = hold[j]
                    if i >= 0 and not trig[j] and 1 <= t-ent[j] <= Hd-1 and traded[t, i]:
                        pnl = P[t, i]/P[ent[j], i] - 1
                        if stop is not None and pnl <= stop:
                            exd[j] = t+1; trig[j] = True; n_stop[si] += 1
                        elif take is not None and pnl >= take:
                            exd[j] = t+1; trig[j] = True; n_take[si] += 1
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-start] = v.sum(0)
        fin[si] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[si] = (eq/pk-1).min(0)
        curves.append(eq); ntr[si] = tl
        hold_days[si] = hd_sum/max(tl, 1)
    return dict(fin=fin, mdd=mdd, ntr=ntr, hold_days=hold_days, n_stop=n_stop,
                n_take=n_take, n_defer=n_defer, curves=np.array(curves))

def summ(o, ci):
    f = o["fin"][:, ci]
    return (f"med={np.median(f):.3f} p10={np.percentile(f,10):.3f} p90={np.percentile(f,90):.3f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.3f}")

CELLS = [("BASE_hold10", None, None)] + [
    (f"stop{int(s*100)}_take{('none' if tk is None else '+'+str(int(tk*100)))}", s, tk)
    for s in (-0.08, -0.12, -0.15) for tk in (0.20, 0.30, None)]
results = {}
for nm, s, tk in CELLS:
    o = run_port(s, tk); results[nm] = o
    print(f"CELL {nm} FULL: " + " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(["0.25%","0.5%","1%"])) +
          f" ntr_med={int(np.median(o['ntr']))} hold_med={np.median(o['hold_days']):.2f} "
          f"stop_trig_med={np.median(o['n_stop']):.0f} take_trig_med={np.median(o['n_take']):.0f} "
          f"defer_med={np.median(o['n_defer']):.0f}", flush=True)
    for seg, a, b in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
        s0 = days.index(next(x for x in days if x >= a)); e0 = max(i for i, x in enumerate(days) if x <= b)
        oo = run_port(s, tk, start=s0, end=e0)
        print(f"SEGMENT {seg} {nm} standalone: " + " | ".join(f"{c} {summ(oo,ci)}" for ci, c in enumerate(["0.25%","0.5%","1%"])) +
              f" ntr_med={int(np.median(oo['ntr']))} hold_med={np.median(oo['hold_days']):.2f} "
              f"stop_trig_med={np.median(oo['n_stop']):.0f} take_trig_med={np.median(oo['n_take']):.0f}", flush=True)

grid = CELLS[1:]
best = max(grid, key=lambda c: np.median(results[c[0]]["fin"][:, 1]))[0]
base_med = np.median(results["BASE_hold10"]["fin"][:, 1])
print(f"BEST_GRID by 0.5% median (selection among 9 cells): {best} med={np.median(results[best]['fin'][:,1]):.3f} "
      f"vs BASE med={base_med:.3f} diff={np.median(results[best]['fin'][:,1])-base_med:+.3f}")
print("GRID_RANK 0.5% med desc: " + ", ".join(
    f"{nm}={np.median(results[nm]['fin'][:,1]):.3f}" for nm, _, _ in
    sorted(CELLS, key=lambda c: -np.median(results[c[0]]["fin"][:, 1]))))
# weekly t vs EW, baseline + best, 0.5%
dd = np.array(days[S:E+1]); wk = {}
for i, x in enumerate(dd[1:]):
    k = dt.date.fromisoformat(x).isocalendar()[:2]; wk[k] = wk.get(k, 0) + mret[S+1+i]
br = np.array([wk[k] for k in sorted(wk)])
def weekly(curves):
    out = {}; lr = np.diff(np.log(np.maximum(curves, 1e-12)), axis=1)
    for i, x in enumerate(dd[1:]):
        k = dt.date.fromisoformat(x).isocalendar()[:2]; out[k] = out.get(k, 0) + lr[:, i]
    return np.array([out[k] for k in sorted(out)])
for nm in ("BASE_hold10", best):
    wa = weekly(results[nm]["curves"][:, :, 1])
    tt, pp = stats.ttest_1samp(wa.mean(1)-br, 0)
    print(f"WEEKLY {nm} vs EW: n_weeks={len(br)} mean_diff={np.mean(wa.mean(1)-br):.5f} t={tt:.2f} p={pp:.4f}")
lv = np.cumprod(1+mret[S+1:E+1]); pk = np.maximum.accumulate(lv)
print(f"BENCH main-board EW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")
print(f"TRIALS 10 cells (baseline + 3 stops x 3 takes) x 3 costs = 30; seeds 0..29 same across cells. "
      f"Elapsed {time.time()-t0:.0f}s. NOTE trigger close never fills; next-close fill, defer on sealed "
      f"limit-down/suspension; close slippage未核实; paper only, no orders.")
