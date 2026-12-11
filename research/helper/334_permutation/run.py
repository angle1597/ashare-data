#!/usr/bin/env python3
"""Item 334: label-shuffle (permutation) test for each gate of strategy 62.

MANIFEST (frozen before run, ashare_backtest_preflight):
- Data: ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz
  (SHA256 printed at read time; engine/universe identical to helper-292/321).
- 62 = cold 3 gates (signal t-1) + market gate (entry day t), 8 slots,
  T+1 close buy (eligible/traded/not sealed limit-up), hold 10 trading days
  close sell (sealed limit-down/suspension defer), costs 0.25/0.5/1% round trip.
  Gates: G1 r20 pct>0.6 ; G2 amt20 pct<=0.2 ; G3 off60 pct<=0.2 ;
         G4 main-board EW level > 20d MA on entry day.
- Universe: main board incl delisted, point-in-time isST excluded daily,
  listed>=120d, close>=3, no |R|>25% in prior 60d. Window 2021-01-04..2026-11-30.
- Permutation design (one gate at a time, other gates untouched):
  * Stock gates G1-G3: on each entry day t with G4 open, pool = stocks passing
    the OTHER two stock gates at t-1 and entry-executable at t; k = number in
    pool passing the tested gate. Shuffle the tested gate's label within the
    pool that day => exactly k candidates/day preserved, day effects and all
    other gates preserved. This is the exact label-shuffle null.
  * Market gate G4: shuffle above/below labels across entry days in window
    (817 above / 613 below preserved), cold candidates unchanged.
    Robustness: circular shift of the above series (preserves run lengths /
    autocorrelation), offset uniform in [60, window-60].
  * B=999 permutations per gate (+999 shifts for G4). Statistic: median final
    value over picking seeds 0,1,2 (same seeds for observed and permuted),
    per cost. One-sided p = (1+#{perm>=obs})/(B+1): does the real gate beat
    its own shuffled label? Holm adjustment across the 4 primary p (0.5%).
  * Auxiliary signal-level statistic from the same shuffles: mean gross
    10d forward return (entry t close -> t+10 close, t+10<=end) of ALL
    candidates (not just slot-picked), same one-sided p.
- Trial count: 4 gates x 1 design, no parameter search. Baseline 30 seeds
  (seed=0..29) must reproduce 2.535 @0.5% (helper-62/292/321).
- Limitations carried with numbers: overlapping 10d holds; picking-seed median
  of 3 is noisier than 30-seed median (observed stat uses same 3 seeds, fair);
  G4 day-shuffle destroys clustering (hence shift robustness); close-fill
  slippage unverified. Paper only, no orders.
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
G = [elig & (pr > 0.6), elig & (pa <= 0.2), elig & (po <= 0.2)]  # G1,G2,G3 at signal day
mask = G[0] & G[1] & G[2]
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days) above={int(above[S:E].sum())} below={int((~above[S:E]).sum())}")
# funnel per gate (signal days S-1..E-2, eligible base)
for i, nm in enumerate(["G1_r20>0.6", "G2_amt20<=0.2", "G3_off60<=0.2"]):
    base = elig[S-1:E-1].sum(); pas = G[i][S-1:E-1].sum()
    print(f"FUNNEL {nm}: pass={int(pas)}/{int(base)} share={pas/base:.4f} per_day={pas/(E-S-1):.1f}")
print(f"FUNNEL cold_all3 cand_days_above={sum(len(np.where(mask[t-1]&traded[t]&~luS[t]&elig[t])[0]) for t in range(S,E) if above[t])} "
      f"cand_days_below={sum(len(np.where(mask[t-1]&traded[t]&~luS[t]&elig[t])[0]) for t in range(S,E) if not above[t])}")

cand_obs = [None]*T
for t in range(S, E):
    idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
    if len(idx): cand_obs[t] = idx

def run_port(cand, gate, seeds, start=S, end=E, equity=False, K=8, Hd=10, costs=(0.0025, 0.005, 0.01)):
    costs = np.array(costs); nc = len(costs)
    fin = np.zeros((len(seeds), nc)); mdd = np.zeros((len(seeds), nc)); ntr = np.zeros(len(seeds))
    curves = []; occ = np.zeros((len(seeds), end-start+1))
    for si, seed in enumerate(seeds):
        rng = np.random.default_rng(seed)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((end-start+1, nc)) if equity else None; tl = 0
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
            if equity:
                v = cap.copy()
                for j in range(K):
                    if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
                eq[t-start] = v.sum(0)
        if equity:
            fin[si] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[si] = (eq/pk-1).min(0); curves.append(eq)
        else:
            fin[si] = cap.sum(0)
        ntr[si] = tl
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves) if equity else None, occ=occ)

def summ(o, ci):
    f = o["fin"][:, ci]
    return (f"med={np.median(f):.3f} p10={np.percentile(f,10):.3f} p90={np.percentile(f,90):.3f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.3f} ntr_med={int(np.median(o['ntr']))}")

base = run_port(cand_obs, above, range(30), equity=True)
for ci, c in enumerate(["0.25%", "0.5%", "1%"]):
    print(f"BASELINE62 cost={c}: {summ(base, ci)} occ_mean={base['occ'].mean():.2f}")
obs3 = np.median(run_port(cand_obs, above, range(3))["fin"], axis=0)
print(f"OBS_STAT median_seeds0-2 fin: 0.25%={obs3[0]:.4f} 0.5%={obs3[1]:.4f} 1%={obs3[2]:.4f} "
      f"(30-seed medians {[round(float(np.median(base['fin'][:,i])),3) for i in range(3)]})")
# segments / yearly / weekly for baseline (P2), as helper-321
for seg, a, b in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
    s0 = days.index(next(x for x in days if x >= a)); e0 = max(i for i, x in enumerate(days) if x <= b)
    o = run_port(cand_obs, above, range(30), start=s0, end=e0, equity=True)
    print(f"SEGMENT {seg} baseline62 standalone 0.5%: {summ(o,1)} occ={o['occ'].mean():.2f}")
dd = np.array(days[S:E+1]); cur = base["curves"][:, :, 1]; yr = {}
for y in range(2021, 2027):
    idx = np.where([x[:4] == str(y) for x in dd])[0]
    i0 = max(idx[0]-1, 0); rr = cur[:, idx[-1]]/cur[:, i0]-1 if y > 2021 else cur[:, idx[-1]]-1
    yr[y] = (round(float(np.median(rr)), 3), round(float(np.percentile(rr, 10)), 3))
print(f"YEARLY baseline62 0.5% med/p10: {yr}")
def weekly(curves):
    out = {}; lr = np.diff(np.log(np.maximum(curves, 1e-12)), axis=1)
    for i, x in enumerate(dd[1:]):
        k = dt.date.fromisoformat(x).isocalendar()[:2]; out[k] = out.get(k, 0) + lr[:, i]
    return np.array([out[k] for k in sorted(out)])
wk = {}
for i, x in enumerate(dd[1:]):
    k = dt.date.fromisoformat(x).isocalendar()[:2]; wk[k] = wk.get(k, 0) + mret[S+1+i]
br = np.array([wk[k] for k in sorted(wk)]); wa = weekly(cur)
tt, pp = stats.ttest_1samp(wa.mean(1)-br, 0)
print(f"WEEKLY baseline62 vs EW: n={len(br)} mean_diff={np.mean(wa.mean(1)-br):.5f} t={tt:.2f} p={pp:.4f}")
lv = np.cumprod(1+mret[S+1:E+1]); pk = np.maximum.accumulate(lv)
print(f"BENCH main-board EW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")

# candidate forward-return auxiliary (all candidates, gross, t->t+10)
day_fwd_sum = np.zeros(T); day_fwd_n = np.zeros(T)
for t in range(S, E-9):
    if cand_obs[t] is not None:
        day_fwd_sum[t] = np.sum(P[t+10, cand_obs[t]]/P[t, cand_obs[t]] - 1); day_fwd_n[t] = len(cand_obs[t])
obs_cand_mean = day_fwd_sum[S:E-9][above[S:E-9]].sum() / day_fwd_n[S:E-9][above[S:E-9]].sum()
print(f"OBS_CAND fwd10_gross_mean={obs_cand_mean:.4f} n_cand={int(day_fwd_n[S:E-9][above[S:E-9]].sum())} "
      f"(entry days above, t+10<=end)")

B = 999
results = {}
def report_gate(name, perm_fin, perm_cand):
    line = [f"PERM {name} B={len(perm_fin)}"]
    ps = []
    for ci, c in enumerate(["0.25%", "0.5%", "1%"]):
        pf = perm_fin[:, ci]; p = (1 + np.sum(pf >= obs3[ci])) / (len(pf)+1); ps.append(p)
        line.append(f"cost{c}: obs={obs3[ci]:.3f} perm_med={np.median(pf):.3f} perm_p10={np.percentile(pf,10):.3f} "
                    f"perm_p90={np.percentile(pf,90):.3f} perm_max={pf.max():.3f} obs/perm_med={obs3[ci]/np.median(pf):.3f} p={p:.4f}")
    pc = (1 + np.sum(perm_cand >= obs_cand_mean)) / (len(perm_cand)+1)
    line.append(f"cand_fwd10: obs={obs_cand_mean:.4f} perm_med={np.median(perm_cand):.4f} "
                f"perm_p90={np.percentile(perm_cand,90):.4f} p={pc:.4f}")
    print("\n ".join(line), flush=True)
    results[name] = (ps, pc, perm_fin, perm_cand)

# G1-G3 stock-gate shuffles
above_days = [t for t in range(S, E) if above[t]]
for gi, nm in enumerate(["G1_r20", "G2_amt20", "G3_off60"]):
    others = [j for j in range(3) if j != gi]
    pool = {}; kk = {}
    for t in above_days:
        pm = G[others[0]][t-1] & G[others[1]][t-1] & traded[t] & ~luS[t] & elig[t]
        idx = np.where(pm)[0]; pool[t] = idx
        kk[t] = int(np.sum(G[gi][t-1][idx])) if len(idx) else 0
    tot_pool = sum(len(pool[t]) for t in above_days); tot_k = sum(kk.values())
    print(f"POOL {nm}: pool_cand_days={tot_pool} k_total={tot_k} k_share={tot_k/max(tot_pool,1):.4f} "
          f"pool_per_day={tot_pool/len(above_days):.2f} k_per_day={tot_k/len(above_days):.2f}", flush=True)
    rng = np.random.default_rng(334000 + gi)
    perm_fin = np.zeros((B, 3)); perm_cand = np.zeros(B)
    for b in range(B):
        cand = [None]*T; fs = 0.0; fn = 0
        for t in above_days:
            idx, k = pool[t], kk[t]
            if k == 0 or len(idx) == 0: continue
            sel = idx if k >= len(idx) else rng.choice(idx, k, replace=False)
            cand[t] = sel
            if t <= E-10:
                fs += np.sum(P[t+10, sel]/P[t, sel] - 1); fn += len(sel)
        perm_cand[b] = fs/max(fn, 1)
        perm_fin[b] = np.median(run_port(cand, above, range(3))["fin"], axis=0)
        if (b+1) % 200 == 0: print(f" {nm} {b+1}/{B} elapsed={time.time()-t0:.0f}s", flush=True)
    report_gate(nm, perm_fin, perm_cand)

# G4 market-gate shuffle + circular shift
for mode in ["G4_market_shuffle", "G4_market_circshift"]:
    rng = np.random.default_rng(334100 if mode.endswith("shuffle") else 334101)
    perm_fin = np.zeros((B, 3)); perm_cand = np.zeros(B); seg = above[S:E].copy()
    for b in range(B):
        if mode.endswith("shuffle"):
            gseg = rng.permutation(seg)
        else:
            off = int(rng.integers(60, len(seg)-60)); gseg = np.roll(seg, off)
        gate = above.copy(); gate[S:E] = gseg
        sel_days = np.arange(S, E-9)[gseg[:E-9-S]]
        perm_cand[b] = day_fwd_sum[sel_days].sum() / max(day_fwd_n[sel_days].sum(), 1)
        perm_fin[b] = np.median(run_port(cand_obs, gate, range(3))["fin"], axis=0)
        if (b+1) % 200 == 0: print(f" {mode} {b+1}/{B} elapsed={time.time()-t0:.0f}s", flush=True)
    report_gate(mode, perm_fin, perm_cand)

# Holm across 4 primary gates at 0.5% (portfolio p); circshift is robustness, excluded
prim = ["G1_r20", "G2_amt20", "G3_off60", "G4_market_shuffle"]
pvals = {n: results[n][0][1] for n in prim}
order = sorted(prim, key=lambda n: pvals[n]); holm = {}; run_max = 0.0
for rank, n in enumerate(order):
    run_max = max(run_max, min(1.0, (len(prim)-rank)*pvals[n])); holm[n] = run_max
for n in prim + ["G4_market_circshift"]:
    ps, pc, _, _ = results[n]
    print(f"PVAL {n}: portfolio p 0.25%={ps[0]:.4f} 0.5%={ps[1]:.4f} 1%={ps[2]:.4f} cand_fwd_p={pc:.4f} "
          + (f"holm_0.5%={holm[n]:.4f}" if n in holm else "holm=n/a(robustness)"))
print(f"TRIALS 4 gates x B={B} permutations (+{B} circshift robustness), 1 design, no search. "
      f"One-sided p=(1+#perm>=obs)/(B+1). Elapsed {time.time()-t0:.0f}s. "
      f"NOTE overlapping holds; obs stat=median seeds0-2 (fair vs perm); close slippage未核实; paper only.")
