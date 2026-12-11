#!/usr/bin/env python3
"""Item 352: limit-up unbuyable proxy via open price = limit-up price.

MANIFEST (frozen before run):
- 62 rule copied from 341_g2_yearly/run.py (itself from 334): universe main
  board incl delisted, PIT isST excluded daily, listed>=120d, close>=3,
  no |R|>25% prior 60d. Gates signal t-1: G1 r20 pct>0.6, G2 amt20 pct<=0.2,
  G3 off60 pct<=0.2; G4 entry day t main-board EW level>20d MA. 8 slots,
  entry t close, hold 10 trading days, exit close (sealed limit-down /
  suspension defer), costs 0.25/0.5/1% round trip, picking seeds 0..29.
  Window 2021-01-04..2026-11-30. Data cache_full5_v2.npz + bs_aligned_v2.npz.
- Variants (entry-day unbuyable judgement):
  (a) BASELINE: current sealed-limit-up exclusion luS (R>=0.095 & C>=H*0.999)
      removed from candidates, rest bought t close. Anchor med 2.535 @0.5%.
  (b) OPEN-LIMIT: additionally O_t >= C_{t-1}*thr treated unbuyable, thr in
      {1.09, 1.095, 1.10} (limit price rounding unverified, hence sensitivity).
      Two handlings: NEXT = blocked removed before picking (slot refilled by
      next candidate); VACANT = pick as baseline first, blocked pick leaves
      slot empty that day (no replacement). Rest bought t close.
      NOTE: (b) is incremental on top of (a); overlap of open-limit vs luS in
      the pre-luS pool is printed so gross vs incremental rates are separable.
  (c) RANDOM-DROP: each baseline candidate independently dropped with prob =
      (b, thr=1.095) incremental candidate-layer failure rate, per picking
      seed (removal rng seed 352000+seed, picking rng seed = baseline seed),
      NEXT handling (and VACANT as extra). Isolates pure thinning vs
      return-correlated failure.
- Failure rates: candidate layer (blocked / baseline candidates on G4-open
  days; also gross in pre-luS pool) and picked layer (blocked picks / picks
  in baseline runs, seeds 0..29). Correlation check: 10d fwd (t close ->
  t+10 close, gross) mean/median of blocked vs retained candidates + picks.
- Reporting: full / segments 2021-23,2024-26 / yearly standalone for (a),
  (b thr=1.095 NEXT+VACANT), (c NEXT); full only for other thresholds and
  (c VACANT). Weekly t vs main-board EW (0.5%) for main variants.
- Trials: 1 baseline + 3 thresholds x 2 handlings + 2 random-drop = 9
  portfolio variants, thresholds pre-specified sensitivity, no search.
- Limits: open=limit is a proxy (a stock opening at limit but closing below
  is buyable at close in reality; queue/fill at open unverified); limit-price
  rounding to cents unverified; overlapping 10d holds; close-fill slippage
  unverified. Paper only, no orders.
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
print(f"FUNNEL signal_mask_G123={int(mask[S-1:E-1].sum())} per_day={mask[S-1:E-1].sum()/(E-S-1):.2f}")
exec_t = traded & ~luS & elig
# open-limit blocked matrices per threshold: O_t >= C_{t-1}*thr (Cf prev close)
THRS = [1.09, 1.095, 1.10]
blocked_mat = {}
for thr in THRS:
    bm = np.zeros((T, N), bool)
    bm[1:] = np.isfinite(O[1:]) & (O[1:] >= Cf[:-1]*thr)
    blocked_mat[thr] = bm
print(f"OPEN finite share among traded in window={np.isfinite(O[S:E][traded[S:E]]).mean():.4f}")
cand_base = [None]*T; pool0 = [None]*T
for t in range(S, E):
    idx = np.where(mask[t-1] & exec_t[t])[0]
    if len(idx): cand_base[t] = idx
    idx0 = np.where(mask[t-1] & traded[t] & elig[t])[0]
    if len(idx0): pool0[t] = idx0
def cnt(cand, cond=None, gate_only=True):
    n = 0
    for t in range(S, E):
        if gate_only and not above[t]: continue
        if cand[t] is None: continue
        n += len(cand[t]) if cond is None else int(cond[t][cand[t]].sum())
    return n
n_pool0, n_lus, n_base = cnt(pool0), cnt(pool0, luS), cnt(cand_base)
print(f"FUNNEL G4open pool_pre_luS={n_pool0} luS_removed={n_lus} ({n_lus/max(n_pool0,1):.4f}) baseline_cand={n_base}")
fail_rate = {}
for thr in THRS:
    bm = blocked_mat[thr]
    gross = cnt(pool0, bm); both = sum(int((bm[t][pool0[t]] & luS[t][pool0[t]]).sum())
                                      for t in range(S, E) if above[t] and pool0[t] is not None)
    incr = cnt(cand_base, bm)
    fail_rate[thr] = incr/max(n_base, 1)
    print(f"FAIL thr={thr}: gross_openlimit_in_pool0={gross} ({gross/max(n_pool0,1):.4f}) "
          f"both_open_and_luS={both} open_not_luS={gross-both} luS_not_open={n_lus-both} "
          f"incremental_blocked_in_baseline_cand={incr} cand_fail_rate={fail_rate[thr]:.4f}")
    # by year (candidate layer, thr)
    for y in range(2021, 2027):
        ts = [t for t in range(S, E) if above[t] and days[t][:4] == str(y) and cand_base[t] is not None]
        ny = sum(len(cand_base[t]) for t in ts); by = sum(int(bm[t][cand_base[t]].sum()) for t in ts)
        print(f"FAIL_YEAR thr={thr} year={y} cand={ny} blocked={by} rate={by/max(ny,1):.4f}")

def run_port(cand, gate, seeds, start=S, end=E, equity=False, K=8, Hd=10,
             costs=(0.0025, 0.005, 0.01), blocked=None, mode="next", cand_by_seed=None):
    """mode next: cand already filtered. mode vacant: pick from cand, drop
    blocked picks leaving slot empty. blocked also used to count blocked picks
    in baseline (mode=count, picks kept). cand_by_seed: dict seed->cand list."""
    costs = np.array(costs); nc = len(costs)
    fin = np.zeros((len(seeds), nc)); mdd = np.zeros((len(seeds), nc)); ntr = np.zeros(len(seeds))
    curves = []; occ = np.zeros((len(seeds), end-start+1))
    picks = np.zeros(len(seeds)); bpicks = np.zeros(len(seeds))
    for si, seed in enumerate(seeds):
        rng = np.random.default_rng(seed)
        cand_s = cand_by_seed[seed] if cand_by_seed is not None else cand
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((end-start+1, nc)) if equity else None; tl = 0
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    cap[j] *= (1 + P[t, i]/P[ent[j], i] - 1 - costs); tl += 1; hold[j] = -1
            if t < end and gate[t] and cand_s[t] is not None and len(cand_s[t]):
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cand_s[t] if i not in held]
                    if cl:
                        pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                        for j, i in zip(free, pick):
                            picks[si] += 1
                            is_b = bool(blocked[t, i]) if blocked is not None else False
                            if is_b: bpicks[si] += 1
                            if mode == "vacant" and is_b:
                                continue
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
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves) if equity else None,
                occ=occ, picks=picks, bpicks=bpicks)

def summ(o, ci):
    f = o["fin"][:, ci]
    return (f"med={np.median(f):.3f} p10={np.percentile(f,10):.3f} p90={np.percentile(f,90):.3f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.3f} ntr_med={int(np.median(o['ntr']))}")
COSTS = ["0.25%", "0.5%", "1%"]
def report_full(nm, o):
    for ci, c in enumerate(COSTS):
        print(f"{nm} FULL cost={c}: {summ(o, ci)} occ_mean={o['occ'].mean():.2f} "
              f"picks_med={int(np.median(o['picks']))} blocked_picks_med={np.median(o['bpicks']):.1f}")

# candidate lists per variant
cand_next = {}
for thr in THRS:
    bm = blocked_mat[thr]; cl = [None]*T
    for t in range(S, E):
        if cand_base[t] is not None:
            keep = cand_base[t][~bm[t][cand_base[t]]]
            if len(keep): cl[t] = keep
    cand_next[thr] = cl
# (c) random drop, p = incremental fail rate thr=1.095
p_drop = fail_rate[1.095]
cand_rand = {}; blocked_rand = {}
for seed in range(30):
    rng = np.random.default_rng(352000+seed); cl = [None]*T; bm = np.zeros((T, N), bool)
    for t in range(S, E):
        if cand_base[t] is not None:
            drop = rng.random(len(cand_base[t])) < p_drop
            bm[t, cand_base[t][drop]] = True
            keep = cand_base[t][~drop]
            if len(keep): cl[t] = keep
    cand_rand[seed] = cl; blocked_rand[seed] = bm
realised = [sum(int(blocked_rand[s][t][cand_base[t]].sum()) for t in range(S, E)
                if above[t] and cand_base[t] is not None)/max(n_base, 1) for s in range(30)]
print(f"RANDDROP p_target={p_drop:.4f} realised_cand_rate_med={np.median(realised):.4f} "
      f"min={min(realised):.4f} max={max(realised):.4f}")

results = {}
results["A_BASELINE"] = run_port(cand_base, above, range(30), equity=True,
                                 blocked=blocked_mat[1.095], mode="count")
report_full("A_BASELINE", results["A_BASELINE"])
o = results["A_BASELINE"]
print(f"PICKED_LAYER thr=1.095 baseline picks_med={int(np.median(o['picks']))} "
      f"blocked_picks_med={np.median(o['bpicks']):.1f} blocked_share_med={np.median(o['bpicks']/o['picks']):.4f} "
      f"blocked_share_mean={(o['bpicks']/o['picks']).mean():.4f} total_picks_30seeds={int(o['picks'].sum())} "
      f"total_blocked={int(o['bpicks'].sum())} pooled_share={o['bpicks'].sum()/o['picks'].sum():.4f}")
for thr in THRS:
    oo = run_port(cand_base, above, range(30), equity=True, blocked=blocked_mat[thr], mode="count")
    print(f"PICKED_LAYER thr={thr} blocked_share_med={np.median(oo['bpicks']/oo['picks']):.4f} "
          f"pooled_share={oo['bpicks'].sum()/oo['picks'].sum():.4f} blocked_picks_med={np.median(oo['bpicks']):.1f}")
    assert np.allclose(oo["fin"], results["A_BASELINE"]["fin"])
for thr in THRS:
    for mode in ("next", "vacant"):
        nm = f"B_THR{thr}_{mode.upper()}"
        if mode == "next":
            results[nm] = run_port(cand_next[thr], above, range(30), equity=True)
        else:
            results[nm] = run_port(cand_base, above, range(30), equity=True,
                                   blocked=blocked_mat[thr], mode="vacant")
        report_full(nm, results[nm])
results["C_RAND_NEXT"] = run_port(None, above, range(30), equity=True, cand_by_seed=cand_rand)
report_full("C_RAND_NEXT", results["C_RAND_NEXT"])
# c vacant: pick from baseline, drop randomly-marked picks (per seed blocked mat)
fin_c = None
# emulate via cand_by_seed trick not possible for blocked per seed; loop seeds
outs = [run_port(cand_base, above, [s], equity=True, blocked=blocked_rand[s], mode="vacant")
        for s in range(30)]
results["C_RAND_VACANT"] = dict(
    fin=np.vstack([x["fin"] for x in outs]), mdd=np.vstack([x["mdd"] for x in outs]),
    ntr=np.concatenate([x["ntr"] for x in outs]), occ=np.vstack([x["occ"] for x in outs]),
    picks=np.concatenate([x["picks"] for x in outs]), bpicks=np.concatenate([x["bpicks"] for x in outs]),
    curves=np.vstack([x["curves"] for x in outs]))
report_full("C_RAND_VACANT", results["C_RAND_VACANT"])

# segments + yearly for main variants
MAIN = ["A_BASELINE", "B_THR1.095_NEXT", "B_THR1.095_VACANT", "C_RAND_NEXT"]
def run_variant(nm, start, end):
    if nm == "A_BASELINE":
        return run_port(cand_base, above, range(30), start=start, end=end, equity=True,
                        blocked=blocked_mat[1.095], mode="count")
    if nm == "B_THR1.095_NEXT":
        return run_port(cand_next[1.095], above, range(30), start=start, end=end, equity=True)
    if nm == "B_THR1.095_VACANT":
        return run_port(cand_base, above, range(30), start=start, end=end, equity=True,
                        blocked=blocked_mat[1.095], mode="vacant")
    if nm == "C_RAND_NEXT":
        return run_port(None, above, range(30), start=start, end=end, equity=True, cand_by_seed=cand_rand)
    raise ValueError(nm)
for seg, a, b in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
    s0 = days.index(next(x for x in days if x >= a)); e0 = max(i for i, x in enumerate(days) if x <= b)
    for nm in MAIN:
        oo = run_variant(nm, s0, e0)
        print(f"SEGMENT {seg} {nm} standalone: " + " | ".join(f"{c} {summ(oo,ci)}" for ci, c in enumerate(COSTS)))
for y in range(2021, 2027):
    s0 = S if y == 2021 else days.index(next(x for x in days if x >= f"{y}-01-01"))
    e0 = E if y == 2026 else max(i for i, x in enumerate(days) if x <= f"{y}-12-31")
    for nm in MAIN:
        oo = run_variant(nm, s0, e0)
        print(f"YEAR {y} {days[s0]}..{days[e0]} {nm}: " +
              " | ".join(f"{c} {summ(oo,ci)}" for ci, c in enumerate(COSTS)) + f" occ={oo['occ'].mean():.2f}")
# weekly t vs EW + bench
dd = np.array(days[S:E+1]); wk = {}
for i, x in enumerate(dd[1:]):
    k = dt.date.fromisoformat(x).isocalendar()[:2]; wk[k] = wk.get(k, 0) + mret[S+1+i]
br = np.array([wk[k] for k in sorted(wk)])
def weekly(curves):
    out = {}; lr = np.diff(np.log(np.maximum(curves, 1e-12)), axis=1)
    for i, x in enumerate(dd[1:]):
        k = dt.date.fromisoformat(x).isocalendar()[:2]; out[k] = out.get(k, 0) + lr[:, i]
    return np.array([out[k] for k in sorted(out)])
for nm in MAIN:
    wa = weekly(results[nm]["curves"][:, :, 1])
    tt, pp = stats.ttest_1samp(wa.mean(1)-br, 0)
    print(f"WEEKLY {nm} vs EW: n_weeks={len(br)} mean_diff={np.mean(wa.mean(1)-br):.5f} t={tt:.2f} p={pp:.4f}")
lv = np.cumprod(1+mret[S+1:E+1]); pk = np.maximum.accumulate(lv)
print(f"BENCH main-board EW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")
for y in range(2021, 2027):
    idx = [t for t in range(S, E+1) if days[t][:4] == str(y)]
    print(f"BENCH_EW year={y} ret={np.prod(1+mret[idx])-1:.4f} ndays={len(idx)}")
# fwd10 blocked vs retained (candidate layer, G4-open days, t+10<=E)
for thr in THRS:
    bm = blocked_mat[thr]; fb, fr = [], []
    for t in range(S, E):
        if not above[t] or cand_base[t] is None or t+10 > E: continue
        fwd = P[t+10, cand_base[t]]/P[t, cand_base[t]]-1
        is_b = bm[t][cand_base[t]]
        fb.extend(fwd[is_b].tolist()); fr.extend(fwd[~is_b].tolist())
    fb, fr = np.array(fb), np.array(fr)
    if len(fb) > 1:
        tt, pp = stats.ttest_ind(fb, fr, equal_var=False)
    else:
        tt, pp = float("nan"), float("nan")
    print(f"FWD10 thr={thr} blocked n={len(fb)} mean={fb.mean() if len(fb) else float('nan'):.4f} "
          f"med={np.median(fb) if len(fb) else float('nan'):.4f} share_pos={(fb>0).mean() if len(fb) else float('nan'):.4f} | "
          f"retained n={len(fr)} mean={fr.mean():.4f} med={np.median(fr):.4f} share_pos={(fr>0).mean():.4f} | "
          f"mean_diff={fb.mean()-fr.mean() if len(fb) else float('nan'):.4f} welch_t={tt:.2f} welch_p={pp:.4f} (naive, overlapping/clustered)")
# fwd of luS-removed (for contrast, gross pool)
fb, fr = [], []
for t in range(S, E):
    if not above[t] or pool0[t] is None or t+10 > E: continue
    fwd = P[t+10, pool0[t]]/P[t, pool0[t]]-1; is_b = luS[t][pool0[t]]
    fb.extend(fwd[is_b].tolist()); fr.extend(fwd[~is_b].tolist())
fb, fr = np.array(fb), np.array(fr)
print(f"FWD10 luS_removed n={len(fb)} mean={fb.mean() if len(fb) else float('nan'):.4f} "
      f"med={np.median(fb) if len(fb) else float('nan'):.4f} | not_luS n={len(fr)} mean={fr.mean():.4f} med={np.median(fr):.4f}")
print(f"TRIALS 9 portfolio variants (1 baseline + 3thr x next/vacant + rand next/vacant), "
      f"thresholds pre-specified, no search. Elapsed {time.time()-t0:.0f}s. "
      f"NOTE open=limit proxy, limit-price rounding未核实, queue fill未核实, overlapping holds; paper only.")
