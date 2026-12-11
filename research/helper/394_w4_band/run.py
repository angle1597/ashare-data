#!/usr/bin/env python3
"""394: W4 low-open band 2D neighbourhood heatmap (lower x upper).

Increment over 377 (which did four disjoint 1pp bands 2-3/3-4/4-5/5-6%):
here lower in {0.95,0.955,0.96,0.965} x upper in {0.965,0.97,0.975,0.98},
lower<upper => 15 cells, band = [lower,upper] inclusive both ends
(original W4 = [0.96,0.97]). Cells are nested/overlapping by construction;
this is a plateau-vs-spike sensitivity read, NOT a band re-selection:
changing the band from this heatmap is prohibited (would be ex-post picking
among 15 correlated cells on the same full sample that chose W4).

Base W4 identical to 359/377: t-1 limit-up >=9.5%, t-2 not limit-up,
rp60<=0.5, main board, PIT non-ST at t-1, prev close>=3, entry t open,
exit en+1 close (defer missing/limit-down), T+1 executable, single stock
10000 yuan, 100-share lot, sequential free=exit+1, uniform pick among
candidates, 5000 draws/cell. Common random numbers: every cell uses seed
377002 (=377's 3-4% seed) so the original cell reproduces the 377 anchor
exactly and cross-cell MC noise is partly shared. Shape-matched random
control 2000 draws/cell, seed 377102 for all cells.
Trials: 15 heatmap cells (Bonferroni alpha=0.05/15); random arms are
controls, costs/segments/yearly/weekly are re-reads of the same cells.
Cumulative search history (W4 discovery + 377's 8 cells + ...) is larger;
exact cumulative count 未核实. Paper only, no orders.
"""
import os, hashlib, math, time
from datetime import date
import numpy as np, pandas as pd
from scipy import stats

t0 = time.time(); W = os.path.expanduser("~/workspace/18w-work")
NSIM = 5000; NRAND = 2000
COSTS = np.array([0.0025, 0.005, 0.01]); CLAB = ["0.25%", "0.5%", "1%"]
LOWERS = [0.95, 0.955, 0.96, 0.965]; UPPERS = [0.965, 0.97, 0.975, 0.98]
CELLS = [(lo, hi) for lo in LOWERS for hi in UPPERS if lo < hi]
ORIG = (0.96, 0.97)
assert len(CELLS) == 15 and ORIG in CELLS
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print(f"MANIFEST nsim_cell={NSIM} nrand_cell={NRAND} cells=15 lowers={LOWERS} uppers={UPPERS} "
      f"band=[lo,hi] inclusive seed_all_cells=377002 rand_seed=377102 segment_seed=377202 "
      f"trials=15 bonferroni_alpha={0.05/15:.5f} band_change_from_heatmap=PROHIBITED")

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape; di = {x: i for i, x in enumerate(days)}
yrs = np.array([int(x[:4]) for x in days])
main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25); LU = valid & (R >= 0.095)
s0 = di["2021-01-04"]; e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW entry {days[s0]}..{days[e0-1]} (t<2026-11-30 as 359/377) days={e0-s0}")
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"): rp60 = (Cf - L60) / (H60 - L60)
elig = np.zeros_like(valid); elig[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
cnt = elig.sum(1); ew_r = np.where(cnt > 0, np.where(elig, R, 0).sum(1) / np.maximum(cnt, 1), 0.); ew_r[0] = 0
ew_term = float(np.prod(1 + ew_r[s0:e0])); ew_eq = np.cumprod(1 + ew_r[s0:e0])
print(f"BENCH main_EW terminal={ew_term:.4f} mdd={float((ew_eq/np.maximum.accumulate(ew_eq)-1).min()):.4f}")
wk_key = {t: date(*map(int, days[t].split('-'))).isocalendar()[:2] for t in range(s0, e0)}
weeks = sorted(set(wk_key.values())); wk_idx = {k: i for i, k in enumerate(weeks)}
ew_wk = np.zeros(len(weeks))
for t in range(s0, e0): ew_wk[wk_idx[wk_key[t]]] += math.log1p(ew_r[t])

# funnel + base pool (ratio stored once; cells are slices of it)
base = {}   # t -> (idx array, open/prevclose array)
funnel = dict(days_scanned=0, lu_prev=0, not_lu_prev2=0, main_valid_nonst_price=0, rp60=0)
for t in range(2, T):
    if t < s0 or t >= e0: continue
    funnel["days_scanned"] += 1
    a = np.where(LU[t-1])[0]; funnel["lu_prev"] += len(a)
    a = a[~LU[t-2, a]]; funnel["not_lu_prev2"] += len(a)
    a = a[main[a] & valid[t-1, a] & ~ISST[t-1, a] & (Cf[t-1, a] >= 3)]
    funnel["main_valid_nonst_price"] += len(a)
    a = a[np.isfinite(rp60[t-1, a]) & (rp60[t-1, a] <= 0.5)]; funnel["rp60"] += len(a)
    if len(a):
        op = O[t, a] / Cf[t-1, a]; keep = np.isfinite(O[t, a]) & np.isfinite(op)
        if keep.any(): base[t] = (a[keep].astype(int), op[keep])
print("FUNNEL " + " ".join(f"{k}={v}" for k, v in funnel.items()) +
      f" base_days_with_cand={len(base)} base_cand_finite_open={sum(len(v[0]) for v in base.values())}")

def signals(lo, hi):
    out = {}
    for t, (a, op) in base.items():
        k = a[(op >= lo) & (op <= hi)]
        if len(k): out[t] = k
    return out

def prep(cand):
    out = {}
    for en, idx in cand.items():
        idx = np.asarray(idx, int); x = np.full(len(idx), en + 1, int)
        for _ in range(T):
            xc = np.minimum(x, T - 1)
            bad = (x < T) & (~np.isfinite(C[xc, idx]) | (valid[xc, idx] & (R[xc, idx] <= -0.095)))
            if not bad.any(): break
            x = np.where(bad, x + 1, x)
        ok = (x < T) & np.isfinite(C[np.minimum(x, T - 1), idx]) & (x > en)
        xc = np.minimum(x, T - 1); p = O[en, idx].copy()
        r = np.where(ok, C[xc, idx] / p - 1, 0.)
        sh = np.where(np.isfinite(p) & (p > 0), (10000. // (np.where(p > 0, p, np.nan) * 100)) * 100, 0)
        f = np.where(sh > 0, sh * p / 10000., 0.)
        out[en] = (x, r, f, ok, p)
    return out

def simulate(cand, PRE, seed, entry_days, nsim, want_wk=False, want_yr=False):
    rng = np.random.default_rng(seed); n = nsim; free = np.full(n, s0, int)
    logt = np.zeros((n, 3)); eq = np.ones((n, 3)); peak = np.ones((n, 3))
    mdd = np.zeros((n, 3)); ntr = np.zeros(n, int)
    wk = np.zeros((n, len(weeks))) if want_wk else None
    yr = np.zeros((n, 6)) if want_yr else None
    for en in entry_days:
        idx = cand.get(en, [])
        if len(idx) == 0: continue
        x, r, f, ok, p = PRE[en]; j = rng.integers(len(idx), size=n)
        act = (en >= free) & ok[j]
        if not act.any(): continue
        free = np.where(act, x[j] + 1, free); rec = act & (f[j] > 0)
        if rec.any():
            fac = np.where(rec[:, None], 1 + f[j][:, None] * (r[j][:, None] - COSTS[None, :]), 1.)
            logt += np.log(fac); eq *= fac; peak = np.maximum(peak, eq)
            mdd = np.minimum(mdd, eq / peak - 1); ntr += rec
            if want_wk: wk[:, wk_idx[wk_key[en]]] += np.log(fac[:, 1])
            if want_yr: yr[:, yrs[en] - 2021] += np.log(fac[:, 1])
    return dict(term=np.exp(logt), mdd=mdd, ntr=ntr, wk=wk,
                yr=np.exp(yr) if want_yr else None)

res = {}
for lo, hi in CELLS:
    lab = f"[{lo:.3f},{hi:.3f}]"; cand = signals(lo, hi); edays = sorted(cand)
    PRE = prep(cand)
    tot = sum(len(v[0]) for v in PRE.values())
    inv = sum(int((~v[3]).sum()) for v in PRE.values())
    f0 = sum(int((v[2] <= 0).sum()) for v in PRE.values())
    defer = sum(int((v[0] > en + 1).sum()) for en, v in PRE.items())
    ev = []; rows = []
    for en, idx in cand.items():
        x, r, f, ok, p = PRE[en]
        for jj, i in enumerate(idx):
            if not ok[jj]: continue
            rows.append((en, int(i), float(O[en, i] / Cf[en-1, i] - 1), float(r[jj])))
            ev.append(r[jj])
    ev = np.array(ev)
    o = simulate(cand, PRE, 377002, edays, NSIM, True, True)
    # shape-matched random: same entry days/band, main/PIT-nonST/price>=3, excl. true cand
    pool = {}
    for t in edays:
        bp = np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) & np.isfinite(O[t]))[0]
        g = O[t, bp] / Cf[t-1, bp]; bp = bp[(g >= lo) & (g <= hi)]
        pool[t] = np.array([i for i in bp if i not in set(cand[t].tolist())], int)
    orr = simulate(pool, prep(pool), 377102, edays, NRAND, True)
    med05 = float(np.median(o["term"][:, 1])); ntr_med = float(np.median(o["ntr"]))
    mi = int(np.argsort(o["term"][:, 1])[NSIM // 2])
    t_ew, p_ew = stats.ttest_1samp(o["wk"][mi] - ew_wk, 0)
    ri = int(np.argsort(orr["term"][:, 1])[NRAND // 2])
    t_rd, p_rd = stats.ttest_1samp(o["wk"][mi] - orr["wk"][ri], 0)
    segs = {}
    for lab2, yset in [("2021-23", {2021, 2022, 2023}), ("2024-26", {2024, 2025, 2026}),
                       ("roll2022-24", {2022, 2023, 2024}), ("roll2023-25", {2023, 2024, 2025})]:
        ed = [t for t in edays if yrs[t] in yset]
        os_ = simulate(cand, PRE, 377202, ed, NSIM)
        segs[lab2] = (len(ed), float(np.median(os_["ntr"])),
                      float(np.median(os_["term"][:, 1])), float(np.percentile(os_["term"][:, 1], 10)))
    res[(lo, hi)] = dict(lab=lab, signals=tot, entry_days=len(edays),
                         indep_weeks=len({wk_key[t] for t in edays}),
                         no_exit=inv, lot_f0=f0, defer=defer, ev_mean=float(ev.mean()),
                         ev_med=float(np.median(ev)), ev_win=float(np.mean(ev > 0)),
                         ev_sd=float(ev.std(ddof=1)),
                         ev_t=float(ev.mean() / (ev.std(ddof=1) / math.sqrt(len(ev)))),
                         term_med=[float(np.median(o["term"][:, ci])) for ci in range(3)],
                         p10=float(np.percentile(o["term"][:, 1], 10)),
                         p90=float(np.percentile(o["term"][:, 1], 90)),
                         mdd_med=float(np.median(o["mdd"][:, 1])), ntr_med=ntr_med,
                         rand_med05=float(np.median(orr["term"][:, 1])),
                         rand_pctile=float(100 * np.mean(orr["term"][:, 1] < med05)),
                         rand_n_ge=int((orr["term"][:, 1] >= med05).sum()),
                         t_ew=float(t_ew), p_ew=float(p_ew), t_rd=float(t_rd), p_rd=float(p_rd),
                         segs=segs, yearly=[float(np.median(o["yr"][:, y - 2021])) for y in range(2021, 2027)],
                         rows=rows)
    r_ = res[(lo, hi)]
    print(f"CELL {lab} width={hi-lo:.3f} signals={tot} entry_days={len(edays)} indep_weeks={r_['indep_weeks']} "
          f"no_exit={inv} lot_f0={f0} exit_deferred={defer} event_n={len(ev)} event_mean={r_['ev_mean']:.4f} "
          f"event_med={r_['ev_med']:.4f} win={r_['ev_win']:.3f} sd={r_['ev_sd']:.4f} t={r_['ev_t']:.2f} "
          f"net05_event_mean={r_['ev_mean']-0.005:.4f}")
    for ci in range(3):
        v = o["term"][:, ci]
        print(f"CELL {lab} cost={CLAB[ci]} term_med={np.median(v):.4f} p10={np.percentile(v,10):.4f} "
              f"p90={np.percentile(v,90):.4f} mean={v.mean():.4f} share>1={np.mean(v>1):.3f} "
              f"share>2={np.mean(v>2):.3f} MDDmed={np.median(o['mdd'][:,ci]):.4f}")
    print(f"CELL {lab} ntr_med={ntr_med:.0f} ntr_mean={o['ntr'].mean():.1f} "
          f"log_term05_per_trade_med={math.log(med05)/ntr_med if ntr_med>0 else float('nan'):.5f} "
          f"rand05_med={r_['rand_med05']:.4f} pctile_vs_rand={r_['rand_pctile']:.2f} n_ge={r_['rand_n_ge']}/{NRAND}")
    print(f"CELL {lab} WEEKLY weeks={len(weeks)} vsEW t={t_ew:.2f} p={p_ew:.4f} vsRANDmed t={t_rd:.2f} p={p_rd:.4f}")
    for lab2, (nd, nm, tm, p10) in segs.items():
        print(f"CELL {lab} SEGMENT {lab2} entry_days={nd} ntr_med={nm:.0f} term05_med={tm:.4f} p10={p10:.4f}")
    print(f"CELL {lab} YEARLY " + " ".join(f"{y}={r_['yearly'][y-2021]:.4f}" for y in range(2021, 2027)))

def heat(title, key, fmt):
    print(f"HEATMAP {title} rows=lower cols=upper")
    print("HEATMAP lower\\upper " + " ".join(f"{hi:.3f}" for hi in UPPERS))
    for lo in LOWERS:
        cells = []
        for hi in UPPERS:
            cells.append(fmt(res[(lo, hi)][key]) if (lo, hi) in res else "  .  ")
        print(f"HEATMAP {lo:.3f} " + " ".join(cells))

heat("signals", "signals", lambda v: f"{v:5d}")
heat("ntr_med(filled median trades)", "ntr_med", lambda v: f"{v:5.0f}")
heat("event_mean gross", "ev_mean", lambda v: f"{v:+.4f}")
heat("term_med cost0.25%", "term_med", lambda v: f"{v[0]:.4f}")
# term_med is a list; redo 0.5/1% via derived keys
for (lo, hi), r_ in res.items():
    r_["term05"] = r_["term_med"][1]; r_["term1"] = r_["term_med"][2]
    r_["ratio05_vs_orig"] = r_["term05"] / res[ORIG]["term_med"][1]
heat("term_med cost0.5%", "term05", lambda v: f"{v:.4f}")
heat("term_med cost1%", "term1", lambda v: f"{v:.4f}")
heat("term05 ratio vs original [0.960,0.970]", "ratio05_vs_orig", lambda v: f"{v:.3f}")
heat("MDDmed cost0.5%", "mdd_med", lambda v: f"{v:.4f}")

o_ = res[ORIG]
print(f"ANCHOR original [0.960,0.970] signals={o_['signals']} ntr_med={o_['ntr_med']:.0f} "
      f"term_med 0.25/0.5/1%={o_['term_med'][0]:.4f}/{o_['term_med'][1]:.4f}/{o_['term_med'][2]:.4f} "
      f"event_mean={o_['ev_mean']:.4f} | 377 anchor 247 sig,150 tr,5.1703/3.6645/1.8366,event 0.0126; "
      f"359 anchor(10000 draws) 5.1714/3.6649/1.8365")
# one-step neighbours of the original band (shift one bound by 0.005)
NB = [("lo-0.005", (0.955, 0.97)), ("lo+0.005", (0.965, 0.97)),
      ("hi-0.005", (0.96, 0.965)), ("hi+0.005", (0.96, 0.975))]
for name, cell in NB:
    r_ = res[cell]
    print(f"NEIGHBOUR {name} {r_['lab']} signals={r_['signals']} ntr_med={r_['ntr_med']:.0f} "
          f"event_mean={r_['ev_mean']:.4f} (diff_vs_orig={r_['ev_mean']-o_['ev_mean']:+.4f}) "
          f"term05={r_['term05']:.4f} ratio_vs_orig={r_['ratio05_vs_orig']:.3f} "
          f"log_ratio={math.log(r_['ratio05_vs_orig']):+.3f}")
ratios = [res[c]["ratio05_vs_orig"] for _, c in NB]
evdiffs = [res[c]["ev_mean"] - o_["ev_mean"] for _, c in NB]
# mechanical plateau rule, stated in code before reading flags into report:
# plateau iff every one-step neighbour keeps >=50% of original term05 AND
# event mean within 0.5pp of original; spike-leaning if any neighbour <50%.
print(f"PLATEAU_RULE all4_neighbours term05_ratio>=0.50 and |event_mean_diff|<=0.005 -> "
      f"min_ratio={min(ratios):.3f} max_abs_evdiff={max(abs(x) for x in evdiffs):.4f} "
      f"plateau={all(r >= 0.5 for r in ratios) and all(abs(x) <= 0.005 for x in evdiffs)}")
best = max(res.items(), key=lambda kv: kv[1]["term05"])
worst = min(res.items(), key=lambda kv: kv[1]["term05"])
print(f"EXTREME_CELLS best_term05 {best[1]['lab']}={best[1]['term05']:.4f} (signals={best[1]['signals']},ntr={best[1]['ntr_med']:.0f}) "
      f"worst_term05 {worst[1]['lab']}={worst[1]['term05']:.4f} (signals={worst[1]['signals']},ntr={worst[1]['ntr_med']:.0f}) "
      f"NOTE best cell is ex-post selection among 15, not a recommendation; band change prohibited")
srt = sorted(o_["rows"], key=lambda x: x[3])
print("WORST10 original " + " | ".join(f"{syms[i]} {days[en]} gap={g:.3f} r={r:.3f}" for en, i, g, r in srt[:10]))
print("BEST10 original " + " | ".join(f"{syms[i]} {days[en]} gap={g:.3f} r={r:.3f}" for en, i, g, r in srt[-10:][::-1]))
print("MULTITEST 15 nested cells; Bonferroni alpha=0.05/15=0.00333 for cell-wise claims; cells share "
      "signals/days (nested) so Bonferroni is conservative, but best-cell/neighbour picking is still "
      "ex-post selection on the sample that chose W4. Cumulative trials incl. W4 discovery and 377 "
      "8 cells: larger, exact count 未核实.")
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE No true rolling OOS: heatmap is full-sample neighbourhood of full-sample-chosen W4; "
      "segments/rolling/yearly are within-sample splits. Auction fill/queue/slippage 未核实 (377: "
      "VWAP5 delay collapses terminal). Uniform-pick terminal != live pick rule. Paper only.")
