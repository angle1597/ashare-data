#!/usr/bin/env python3
"""Item 356: 62 yearly turnover & cost decomposition (0/0.25/0.5/1% round trip).

MANIFEST (frozen before run):
- 62 baseline identical to 341/334: main board incl delisted, PIT isST excl,
  listed>=120d, close>=3, no |R|>25% prior 60d; G1 r20 pct>0.6, G2 amt20
  pct<=0.2, G3 off60 pct<=0.2 (signal t-1), G4 EW level>20d MA (entry t);
  t close buy (eligible/traded/not sealed LU), hold 10d, exit close
  (sealed LD/suspension defer), 8 slots, seeds 0..29, 2021-01-04..2026-11-30.
  Data cache_full5_v2.npz + bs_aligned_v2.npz, SHA256 printed.
- Engine cost = round-trip fraction deducted once at exit from that slot's
  capital (cap_j *= 1+ret-cost). Costs vector (0, .0025, .005, .01) run in
  parallel on identical picks (picks independent of cost).
- Turnover calibre (stated): per calendar year in the CONTINUOUS full run,
  buy_turnover = sum of slot capital at entry (entry-year attribution, per
  cost tier) / mean daily equity that year (that tier); sell_turnover =
  sum of slot capital just before exit-cost deduction / mean daily equity
  (exit-year). Report median over 30 seeds. Annualised full = total buy
  notional / mean daily equity / years (1431/252).
- Log drag: per seed ln(fin0/fin_c), median; check vs approx ntr*c/8
  (each trade hits 1 of 8 slots). Ratio printed.
- Breakeven round-trip cost: cost grid 0..3% step 0.1% in one parallel run,
  median fin crossing 1 linearly interpolated; also two segments.
  244 single-side 0.813% => symmetric round trip 1.626% for comparison only
  (244 calibre not re-verified here, marked 未核实 for its internals).
- Yearly standalone (capital reset each Jan) + two segments + weekly t vs
  EW per cost + mdd per cost. Trial count: 1 rule, 4 cost tiers + breakeven
  grid (deterministic transform, no parameter search/selection).
- Limits: close-fill slippage unverified; overlapping holds. Paper only.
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
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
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
      f"cand62_alldays={sum(len(c) for c in cand62 if c is not None)} above_days={int(above[S:E].sum())}")
YEARS = list(range(2021, 2027)); yidx = {y: i for i, y in enumerate(YEARS)}

def run_port(cand, gate, seeds, start=S, end=E, K=8, Hd=10, costs=(0.0, 0.0025, 0.005, 0.01)):
    costs = np.array(costs, dtype=float); nc = len(costs)
    fin = np.zeros((len(seeds), nc)); mdd = np.zeros((len(seeds), nc)); ntr = np.zeros(len(seeds))
    curves = []; occ = np.zeros((len(seeds), end-start+1))
    # per-year bookkeeping (only meaningful for full run): entries, exits,
    # buy/sell notional per cost tier
    ent_n = np.zeros((len(seeds), 6)); ex_n = np.zeros((len(seeds), 6))
    buy_not = np.zeros((len(seeds), 6, nc)); sell_not = np.zeros((len(seeds), 6, nc))
    hold_days = np.zeros(len(seeds))
    for si, seed in enumerate(seeds):
        rng = np.random.default_rng(seed)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((end-start+1, nc)); tl = 0
        for t in range(start, end+1):
            yr = yidx.get(int(days[t][:4]), -1)
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    gross_ret = P[t, i]/P[ent[j], i] - 1
                    if yr >= 0:
                        ex_n[si, yr] += 1
                        sell_not[si, yr] += cap[j]*(1+gross_ret)  # pre-cost proceeds
                    hold_days[si] += t - ent[j]
                    cap[j] *= (1 + gross_ret - costs); tl += 1; hold[j] = -1
            if t < end and gate[t] and cand[t] is not None and len(cand[t]):
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cand[t] if i not in held]
                    if cl:
                        pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                        for j, i in zip(free, pick):
                            hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
                            if yr >= 0:
                                ent_n[si, yr] += 1; buy_not[si, yr] += cap[j]
            occ[si, t-start] = sum(1 for h in hold if h >= 0)
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-start] = v.sum(0)
        fin[si] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[si] = (eq/pk-1).min(0)
        curves.append(eq); ntr[si] = tl
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves), occ=occ,
                ent_n=ent_n, ex_n=ex_n, buy_not=buy_not, sell_not=sell_not,
                hold_days=hold_days)

CLAB = ["0%", "0.25%", "0.5%", "1%"]; COSTS = [0.0, 0.0025, 0.005, 0.01]
def summ(o, ci):
    f = o["fin"][:, ci]
    return (f"med={np.median(f):.3f} p10={np.percentile(f,10):.3f} p90={np.percentile(f,90):.3f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.3f} ntr_med={int(np.median(o['ntr']))}")

full = run_port(cand62, above, range(30))
for ci, c in enumerate(CLAB):
    print(f"FULL cost={c}: {summ(full, ci)} occ_mean={full['occ'].mean():.2f}")
print(f"FULL ntr mean={full['ntr'].mean():.1f} min={int(full['ntr'].min())} max={int(full['ntr'].max())} "
      f"avg_hold_days_med={np.median(full['hold_days']/full['ntr']):.2f} occ_mean={full['occ'].mean():.3f} "
      f"occ_frac={full['occ'].mean()/8:.3f} trades_per_year_med={np.median(full['ntr'])/((E-S+1)/252):.1f}")
# log drag decomposition
for ci in (1, 2, 3):
    drag = np.log(full["fin"][:, 0]/full["fin"][:, ci])
    approx = full["ntr"]*COSTS[ci]/8
    print(f"DRAG cost={CLAB[ci]}: log_drag_med={np.median(drag):.4f} p10={np.percentile(drag,10):.4f} "
          f"p90={np.percentile(drag,90):.4f} approx_ntr_c_over_8_med={np.median(approx):.4f} "
          f"ratio_med={np.median(drag/approx):.3f} fin_ratio_med={np.median(full['fin'][:,ci]/full['fin'][:,0]):.4f} "
          f"drag_per_trade_med={np.median(drag/full['ntr']):.5f} (c/8={COSTS[ci]/8:.5f}) "
          f"annualised_log_drag={np.median(drag)/((E-S+1)/252):.4f}")
# yearly continuous-run turnover / counts / equity return
ddays = days[S:E+1]
for yi, y in enumerate(YEARS):
    rows = [i for i, x in enumerate(ddays) if x[:4] == str(y)]
    occ_y = full["occ"][:, rows].mean()
    parts = []
    for ci, c in enumerate(CLAB):
        avg_eq = full["curves"][:, rows, ci].mean(1)
        bt = full["buy_not"][:, yi, ci]/avg_eq; st = full["sell_not"][:, yi, ci]/avg_eq
        parts.append(f"{c}:buyTO_med={np.median(bt):.3f} sellTO_med={np.median(st):.3f} avgEq_med={np.median(avg_eq):.3f}")
    # continuous yearly return per cost (end/start of year equity)
    rets = []
    for ci in range(4):
        start_v = full["curves"][:, rows[0]-1, ci] if rows[0] > 0 else np.ones(30)
        rets.append(f"{CLAB[ci]}:{np.median(full['curves'][:, rows[-1], ci]/start_v)-1:+.4f}")
    print(f"YEAR_CONT {y} ndays={len(rows)} ent_med={np.median(full['ent_n'][:,yi]):.0f} "
          f"ex_med={np.median(full['ex_n'][:,yi]):.0f} occ={occ_y:.2f} cont_ret_med=" + "/".join(rets) +
          " | " + " | ".join(parts))
# full-period annualised turnover
for ci, c in enumerate(CLAB):
    avg_eq = full["curves"][:, :, ci].mean(1)
    bt = full["buy_not"][:, :, ci].sum(1)/avg_eq/((E-S+1)/252)
    st = full["sell_not"][:, :, ci].sum(1)/avg_eq/((E-S+1)/252)
    print(f"TURNOVER_ANN cost={c}: buy_med={np.median(bt):.3f} p10={np.percentile(bt,10):.3f} p90={np.percentile(bt,90):.3f} "
          f"sell_med={np.median(st):.3f} two_way_med={np.median(bt+st):.3f}")
# segments + yearly standalone
for seg, a, b in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
    s0 = days.index(next(x for x in days if x >= a)); e0 = max(i for i, x in enumerate(days) if x <= b)
    o = run_port(cand62, above, range(30), start=s0, end=e0)
    print(f"SEGMENT {seg} standalone: " + " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(CLAB)) +
          f" occ={o['occ'].mean():.2f}")
    for ci in (1, 2, 3):
        drag = np.log(o["fin"][:, 0]/o["fin"][:, ci]); approx = o["ntr"]*COSTS[ci]/8
        print(f"SEGMENT_DRAG {seg} cost={CLAB[ci]}: log_drag_med={np.median(drag):.4f} approx_med={np.median(approx):.4f} ratio_med={np.median(drag/approx):.3f}")
for y in YEARS:
    s0 = S if y == 2021 else days.index(next(x for x in days if x >= f"{y}-01-01"))
    e0 = E if y == 2026 else max(i for i, x in enumerate(days) if x <= f"{y}-12-31")
    o = run_port(cand62, above, range(30), start=s0, end=e0)
    print(f"YEAR_SOLO {y} {days[s0]}..{days[e0]} ndays={e0-s0+1}: " +
          " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(CLAB)) + f" occ={o['occ'].mean():.2f}")
# weekly t per cost vs EW
dd = np.array(days[S:E+1]); wk = {}
for i, x in enumerate(dd[1:]):
    k = dt.date.fromisoformat(x).isocalendar()[:2]; wk[k] = wk.get(k, 0) + mret[S+1+i]
br = np.array([wk[k] for k in sorted(wk)])
def weekly(curves):
    out = {}; lr = np.diff(np.log(np.maximum(curves, 1e-12)), axis=1)
    for i, x in enumerate(dd[1:]):
        k = dt.date.fromisoformat(x).isocalendar()[:2]; out[k] = out.get(k, 0) + lr[:, i]
    return np.array([out[k] for k in sorted(out)])
for ci, c in enumerate(CLAB):
    wa = weekly(full["curves"][:, :, ci])
    tt, pp = stats.ttest_1samp(wa.mean(1)-br, 0)
    print(f"WEEKLY cost={c} vs EW: n_weeks={len(br)} mean_diff={np.mean(wa.mean(1)-br):.5f} t={tt:.2f} p={pp:.4f}")
lv = np.cumprod(1+mret[S+1:E+1]); pk = np.maximum.accumulate(lv)
print(f"BENCH main-board EW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")
for y in YEARS:
    idx = [t for t in range(S, E+1) if days[t][:4] == str(y)]
    print(f"BENCH_EW year={y} ret={np.prod(1+mret[idx])-1:.4f} ndays={len(idx)}")
# breakeven grid
grid = np.round(np.arange(0, 0.0301, 0.001), 4)
def breakeven(o, label):
    med = np.median(o["fin"], axis=0)
    print(f"BREAKEVEN_GRID {label}: " + " ".join(f"{g*100:.1f}%:{v:.3f}" for g, v in zip(grid, med)))
    below = np.where(med < 1.0)[0]
    if len(below) == 0 or below[0] == 0:
        print(f"BREAKEVEN {label}: no crossing in grid (med0={med[0]:.3f} med_max={med[-1]:.3f})"); return
    i = below[0]; c_star = grid[i-1] + (med[i-1]-1)/(med[i-1]-med[i])*(grid[i]-grid[i-1])
    # per-seed breakeven by interpolation
    per = []
    for si in range(o["fin"].shape[0]):
        f = o["fin"][si]; j = np.where(f < 1.0)[0]
        if len(j) and j[0] > 0:
            jj = j[0]; per.append(grid[jj-1] + (f[jj-1]-1)/(f[jj-1]-f[jj])*(grid[jj]-grid[jj-1]))
    per = np.array(per)
    print(f"BREAKEVEN {label}: roundtrip_c_star_med={c_star*100:.3f}% single_side_equiv={c_star*50:.3f}% "
          f"per_seed_med={np.median(per)*100:.3f}% p10={np.percentile(per,10)*100:.3f}% p90={np.percentile(per,90)*100:.3f}% "
          f"n_seeds_crossing={len(per)}/30 | 244 single-side 0.813% => symmetric roundtrip 1.626% (244 internals未核实)")
breakeven(run_port(cand62, above, range(30), costs=grid), "FULL")
for seg, a, b in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
    s0 = days.index(next(x for x in days if x >= a)); e0 = max(i for i, x in enumerate(days) if x <= b)
    breakeven(run_port(cand62, above, range(30), start=s0, end=e0, costs=grid), seg)
print(f"TRIALS 1 rule x 4 cost tiers + breakeven grid 31 pts (deterministic, no search/selection). "
      f"Elapsed {time.time()-t0:.0f}s. NOTE overlapping holds; close slippage未核实; paper only, no orders.")
