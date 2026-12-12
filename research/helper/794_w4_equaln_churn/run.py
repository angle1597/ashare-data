#!/usr/bin/env python3
"""794 W4 equal-n leaderboard churn composition (noise vs structure). Paper only.

789 found: equal-n (common k=34) leaderboard churns completely - the 4 wide-band
cells originally above center (lo=0.960,hi=0.970,rp60=0.50) all fall below at
equal-n, and 6 narrow-band high-g cells overtake center, zero overlap.
794 only describes the churn cells (trade count / per-trade g / bandwidth) and
judges whether the churn is small-sample noise or structure. The overtaking
cells must NOT be picked as a new rule/candidate (explicit ban).

Method, predeclared, no new parameter scan: rerun exact 768/789 grid (110 cells,
30 paired seeds 0..29, cost 0.5% main, center 0.25%/1%, subsample B=1000 with
789 RNG seed base 789000000 kept verbatim so Mk reproduces 789), then descriptive
diagnostics on the churn sets defined by 789 rules:
  - composition: ntr/signals/g/width/lo/hi/rp, segment g, concentration (top3)
  - noise yardsticks: per-trade sd & approx SE(g), z vs center; empirical-Bayes
    shrinkage of g; independent-cell null simulation (seed 794000, 20000 sims,
    overlap ignored -> tail overstated, descriptive only)
  - structure checks: width strata & lo/hi/rp margins over all 110 cells,
    signal-set Jaccard/nesting of churn cells, segment persistence
Trials: 110 grid cells rerun (768 grid) + 3.3M nested subsample paths + 109
pairwise + 20000 null sims (descriptive). No parameter selected.
Data: cache_full5_v2.npz + bs_aligned_v2.npz (768/789 caliber). W4_DATA_DIR overrides.
"""
import os, json, warnings
warnings.filterwarnings('ignore')
import numpy as np
from datetime import date

BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
d = np.load(f'{BASE}/data/cache_full5_v2.npz')
O, C, H, L = (d[k].astype(float) for k in 'OCHL')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{BASE}/bs_aligned_v2.npz'); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
print(f'DATA794 cache {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())}')
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & ~(np.abs(R) > 0.25)
LU = valid & (R >= 0.095)
yrs = np.array([int(x[:4]) for x in days]); didx = {x: i for i, x in enumerate(days)}
S, E = didx['2021-01-04'], didx['2026-11-30']
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
rp60 = (Cf-L60)/(H60-L60)
CAP = 10_000.0
FACTORS = (0.8, 0.9, 1.0, 1.1, 1.2)
LO_LEVELS = [round(1-0.04*f, 6) for f in FACTORS]
HI_LEVELS = [round(1-0.03*f, 6) for f in FACTORS]
RP_LEVELS = [round(0.5*f, 6) for f in FACTORS]
B_SUB = 1000
print(f'LEVELS794 factors={FACTORS} lo={LO_LEVELS} hi={HI_LEVELS} rp={RP_LEVELS} B_sub={B_SUB}')

_exit_cache = {}
def exit_day(en, i):
    key = (en, i)
    if key in _exit_cache: return _exit_cache[key]
    x = en+1
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    res = x if x < T and np.isfinite(C[x, i]) else None
    _exit_cache[key] = res
    return res

def lot_frac(price):
    if not np.isfinite(price) or price <= 0: return 0.0
    sh = int(CAP//(price*100))*100
    return sh*price/CAP if sh > 0 else 0.0

cand_by_rp, pool = {}, {}
for rp in RP_LEVELS:
    cand_by_rp[rp] = {}
for t in range(S+1, E):
    base = LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1])
    idx_all = np.where(base)[0]
    if len(idx_all):
        op_all = O[t, idx_all]/Cf[t-1, idx_all]
        for rp in RP_LEVELS:
            m = rp60[t-1, idx_all] <= rp
            if m.any(): cand_by_rp[rp][t] = (idx_all[m], op_all[m])
    pool[t] = [int(i) for i in np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3))[0]]

def build(lo, hi, rp):
    sig = {}
    for t, (idx, op) in cand_by_rp[rp].items():
        keep = idx[(op >= lo) & (op <= hi)]
        if len(keep): sig[t] = [int(i) for i in keep]
    return sig

def run(sig, cost=0.005, seeds=range(30), seed0=0, entry_days=None):
    out = []
    for sd in seeds:
        rng = np.random.default_rng(seed0+sd); tl = []; free = S
        for en in sorted(entry_days if entry_days is not None else sig):
            if en < S or en >= E or en < free: continue
            idx = [i for i in sig[en] if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng.choice(idx)); x = exit_day(en, i)
            if x is None or x <= en: continue
            tl.append((en, x, i)); free = x+1
        trades, free2 = [], S
        for en, x, i in tl:
            if en < free2: continue
            bp = O[en, i]; f = lot_frac(bp)
            if f <= 0: continue
            trades.append(dict(en=en, x=x, i=i, r=float(C[x, i]/bp-1), f=float(f), yr=int(yrs[en])))
            free2 = x+1
        eq, curve = 1.0, [1.0]
        for tr in trades:
            eq *= 1+tr['f']*(tr['r']-cost); curve.append(eq)
        out.append(dict(term=eq, trades=trades, curve=curve))
    return out

def summ(runs, cost):
    terms = np.array([r['term'] for r in runs])
    med = runs[int(np.argsort(terms)[len(terms)//2])]
    curve = np.array(med['curve']); dd = float(np.min(curve/np.maximum.accumulate(curve)-1))
    seg = {}
    for nm, m in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
        vals = [float(np.prod([1+t['f']*(t['r']-cost) for t in r['trades'] if m(t['yr'])] or [np.nan]))
                for r in runs]
        seg[nm] = float(np.nanmedian(vals))
    yr = {}
    for y in range(2021, 2027):
        vals = [float(np.prod([1+t['f']*(t['r']-cost) for t in r['trades'] if t['yr'] == y] or [np.nan]))
                for r in runs]
        yr[y] = None if np.all(np.isnan(vals)) else round(float(np.nanmedian(vals)), 4)
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                p90=float(np.percentile(terms, 90)), dd_medseed=dd, seg=seg, yr=yr,
                ntr=int(np.median([len(r['trades']) for r in runs])), terms=terms)

def rankdata(a):
    a = np.asarray(a, dtype=float); order = np.argsort(a, kind='mergesort')
    ranks = np.empty(len(a), dtype=float); i = 0
    while i < len(a):
        j = i
        while j+1 < len(a) and a[order[j+1]] == a[order[i]]: j += 1
        ranks[order[i:j+1]] = (i+j)/2 + 1; i = j+1
    return ranks

def spearman(x, y):
    return float(np.corrcoef(rankdata(x), rankdata(y))[0, 1])

# ---- center cell + cost tiers + diagnostics (768 replication) ----
sig_c = build(0.96, 0.97, 0.5)
nsig_c = sum(len(v) for v in sig_c.values())
print(f'FUNNEL794 center signal_days={len(sig_c)} signals={nsig_c} window={days[S]}..{days[E]}')
for cost in (0.0025, 0.005, 0.01):
    s = summ(run(sig_c, cost), cost)
    print(f"CENTER794 cost={cost:.3%} med={s['med']:.4f} p10={s['p10']:.4f} p90={s['p90']:.4f} "
          f"dd_medseed={s['dd_medseed']:.4f} seg21-23={s['seg']['21-23']:.4f} seg24-26={s['seg']['24-26']:.4f} "
          f"ntr={s['ntr']} yr={json.dumps(s['yr'])}")
ev = []
for en, idxs in sig_c.items():
    for i in idxs:
        x = exit_day(en, i)
        if x and x > en: ev.append((en, float(C[x, i]/O[en, i]-1)))
evr = np.array([r for _, r in ev])
wk = {}
for en, r in ev:
    y, w, _ = date.fromisoformat(days[en]).isocalendar(); wk.setdefault((y, w), []).append(r)
wm = np.array([np.mean(v) for v in wk.values()])
print(f'EVENT794 center n={len(evr)} mean={evr.mean():.4f} median={np.median(evr):.4f} win={np.mean(evr>0):.3f} '
      f'weekly_n={len(wm)} weekly_mean={wm.mean():.4f} weekly_t={wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm))):.2f}')
ew = []
for t in range(S, E):
    m = main & valid[t] & ~ISST[t-1] & (Cf[t-1] >= 3)
    ew.append(float(np.mean(R[t, m])))
ew = np.array(ew); ew_yrs = yrs[S:E]
print(f"EW794 mainboard_eqw_dailyrebal term={np.prod(1+ew):.4f} seg21-23={np.prod(1+ew[ew_yrs<=2023]):.4f} seg24-26={np.prod(1+ew[ew_yrs>=2024]):.4f}")
w4c = summ(run(sig_c, 0.005), 0.005)
rc = summ(run(pool, 0.005, seed0=1000, entry_days=list(sig_c)), 0.005)
diff = w4c['terms']-rc['terms']
print(f"CTRL794 center cost=0.500% w4_med={w4c['med']:.4f} rand_med={rc['med']:.4f} rand_p10={rc['p10']:.4f} "
      f"diff_med={w4c['med']-rc['med']:.4f} paired_seed_diff_t={diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))):.2f} (30 seeds, not independent samples)")

# ---- full 768 grid, keep trade log-returns per cell/seed ----
rows, invalid = [], 0
for li, lo in enumerate(LO_LEVELS):
    for hi_i, hi in enumerate(HI_LEVELS):
        for ri, rp in enumerate(RP_LEVELS):
            if lo >= hi:
                invalid += 1
                continue
            sig = build(lo, hi, rp)
            runs = run(sig, 0.005)
            s = summ(runs, 0.005)
            logs = [np.array([np.log1p(t['f']*(t['r']-0.005)) for t in r['trades']]) for r in runs]
            row = dict(ci=len(rows), li=li, hi_i=hi_i, ri=ri, lo=lo, hi=hi, rp=rp,
                       signals=sum(len(v) for v in sig.values()), signal_days=len(sig),
                       med=s['med'], p10=s['p10'], p90=s['p90'], ntr=s['ntr'],
                       seg2123=s['seg']['21-23'], seg2426=s['seg']['24-26'], dd=s['dd_medseed'],
                       logs=logs, sig=sig, runs_trades=[r['trades'] for r in runs], ns=np.array([len(x) for x in logs]),
                       g=float(np.median([x.mean() for x in logs])))
            rows.append(row)
            print(f"GRID794 lo={lo:.3f} hi={hi:.3f} rp={rp:.2f} med={row['med']:.4f} p10={row['p10']:.4f} "
                  f"p90={row['p90']:.4f} ntr={row['ntr']} seg21-23={row['seg2123']:.4f} seg24-26={row['seg2426']:.4f} "
                  f"signals={row['signals']} days={row['signal_days']} dd_medseed={row['dd']:.4f} "
                  f"g_per_trade={row['g']:.5f} n_min={row['ns'].min()} n_max={row['ns'].max()}")
print(f'TRIALS794 combos_total=125 invalid_lo_ge_hi={invalid} valid_cells_run={len(rows)} '
      f'subsample_paths={len(rows)*30*B_SUB} pairwise_vs_center={len(rows)-1} '
      f'(+center cost tiers 0.25%/1% 2 extra runs, +1 random control; no new parameter scan)')

center = [r for r in rows if (r['li'], r['hi_i'], r['ri']) == (2, 2, 2)][0]
meds = np.array([r['med'] for r in rows]); logmeds = np.log(meds)
ntrs = np.array([r['ntr'] for r in rows], dtype=float)
gs = np.array([r['g'] for r in rows])
nsigs = np.array([r['signals'] for r in rows], dtype=float)
def pctile_of(vals, v):
    return float(np.mean(np.asarray(vals) <= v) * 100)
def rank_of(vals, v):
    return int(np.sum(np.asarray(vals) < v)) + 1
print(f"ORIG794 center_med={center['med']:.4f} rank_asc={rank_of(meds, center['med'])}/{len(rows)} "
      f"pctile_le={pctile_of(meds, center['med']):.1f} grid_med_median={np.median(meds):.4f} "
      f"center_ntr={center['ntr']} ntr_rank_asc={rank_of(ntrs, center['ntr'])}/{len(rows)} "
      f"ntr_pctile_le={pctile_of(ntrs, center['ntr']):.1f} grid_ntr_min={int(ntrs.min())} "
      f"grid_ntr_median={np.median(ntrs):.1f} grid_ntr_max={int(ntrs.max())} "
      f"center_signals={center['signals']} signals_pctile_le={pctile_of(nsigs, center['signals']):.1f} "
      f"grid_signals_median={np.median(nsigs):.1f}")
print(f"CORR794 corr_ntr_logmed={np.corrcoef(ntrs, logmeds)[0,1]:.3f} spearman_ntr_logmed={spearman(ntrs, logmeds):.3f} "
      f"corr_signals_logmed={np.corrcoef(nsigs, logmeds)[0,1]:.3f} spearman_signals_logmed={spearman(nsigs, logmeds):.3f} "
      f"corr_ntr_g={np.corrcoef(ntrs, gs)[0,1]:.3f} spearman_ntr_g={spearman(ntrs, gs):.3f} "
      f"corr_width_logmed={np.corrcoef([r['hi']-r['lo'] for r in rows], logmeds)[0,1]:.3f} (110 overlapping cells, descriptive)")
# OLS log-med ~ ntr (descriptive decomposition aid)
X = np.column_stack([np.ones(len(rows)), ntrs])
beta, *_ = np.linalg.lstsq(X, logmeds, rcond=None)
pred = X @ beta; resid = logmeds - pred
r2 = 1 - float(np.sum(resid**2) / np.sum((logmeds - logmeds.mean())**2))
ci_c = center['ci']
print(f"REG794 logmed~ntr intercept={beta[0]:.4f} slope_per_trade={beta[1]:.5f} R2={r2:.3f} "
      f"center_pred_from_ntr_only={np.exp(pred[ci_c]):.4f} center_resid_log={resid[ci_c]:.4f} "
      f"center_resid_rank_asc={rank_of(resid, resid[ci_c])}/{len(rows)} center_resid_pctile_le={pctile_of(resid, resid[ci_c]):.1f}")
print(f"G794 center_g_per_trade_log={center['g']:.5f} center_g_pct={100*(np.exp(center['g'])-1):.3f}% "
      f"g_rank_asc={rank_of(gs, center['g'])}/{len(rows)} g_pctile_le={pctile_of(gs, center['g']):.1f} "
      f"grid_g_median={np.median(gs):.5f} grid_g_min={gs.min():.5f} grid_g_max={gs.max():.5f} "
      f"cells_g_above_center={int(np.sum(gs > center['g']))}")
# approximate decomposition vs grid-median cell (identity approx, medians of diff cells)
height_log = float(np.log(center['med']) - np.median(logmeds))
count_comp = float((center['ntr'] - np.median(ntrs)) * np.median(gs))
pertrade_comp = float(center['ntr'] * (center['g'] - np.median(gs)))
print(f"DECOMP794 log_height_center_vs_gridmedian={height_log:.4f} approx_count_component={count_comp:.4f} "
      f"approx_pertrade_component={pertrade_comp:.4f} approx_sum={count_comp+pertrade_comp:.4f} "
      f"residual_approx={height_log-count_comp-pertrade_comp:.4f} "
      f"(approx: logmed~ntr*g, grid medians from different cells, median-vs-mean gap in residual)")

# ---- equal-n subsampling curves: median-over-B cumulative log per k ----
for r in rows:
    curves = []
    for s_idx, lg in enumerate(r['logs']):
        rng = np.random.default_rng(789_000_000 + r['ci']*1000 + s_idx)
        perm = rng.permuted(np.tile(lg, (B_SUB, 1)), axis=1)
        curves.append(np.median(np.cumsum(perm, axis=1), axis=0))
    r['curve'] = curves  # curves[s][k-1] = median subsample log-terminal at k trades

k_common = int(min(r['ns'].min() for r in rows))
for r in rows:
    seed_vals = np.array([np.exp(r['curve'][s][k_common-1]) for s in range(30)])
    r['Mk'] = float(np.median(seed_vals)); r['Mk_seedvals'] = seed_vals
Mks = np.array([r['Mk'] for r in rows])
above_k = [r for r in rows if r['Mk'] > center['Mk']]
print(f"COMMONK794 k_common={k_common} (min over 110 cells x 30 seeds) B={B_SUB} "
      f"center_Mk={center['Mk']:.4f} center_Mk_p10_seedmed={np.percentile(center['Mk_seedvals'],10):.4f} "
      f"center_Mk_p90_seedmed={np.percentile(center['Mk_seedvals'],90):.4f} "
      f"rank_asc={rank_of(Mks, center['Mk'])}/{len(rows)} pctile_le={pctile_of(Mks, center['Mk']):.1f} "
      f"grid_Mk_min={Mks.min():.4f} grid_Mk_median={np.median(Mks):.4f} grid_Mk_max={Mks.max():.4f} "
      f"share_Mk_gt1={np.mean(Mks>1):.3f} cells_above_center={len(above_k)}")
if above_k:
    print(f"ABOVEK794 cells_above_center_at_commonk n={len(above_k)} "
          f"their_ntr_median={np.median([r['ntr'] for r in above_k]):.1f} "
          f"their_signals_median={np.median([r['signals'] for r in above_k]):.1f} "
          f"their_g_median={np.median([r['g'] for r in above_k]):.5f} "
          f"their_orig_med_median={np.median([r['med'] for r in above_k]):.4f} "
          f"share_of_them_ntr_below_center={np.mean([r['ntr'] < center['ntr'] for r in above_k]):.3f}")
    for r in sorted(above_k, key=lambda x: -x['Mk']):
        print(f"ABOVEK794 lo={r['lo']:.3f} hi={r['hi']:.3f} rp={r['rp']:.2f} Mk={r['Mk']:.4f} "
              f"orig_med={r['med']:.4f} ntr={r['ntr']} signals={r['signals']} g={r['g']:.5f} "
              f"(scale only, NOT a selected rule)")

# ---- pairwise equal-n vs center ----
pair = []
for r in rows:
    if r is center: continue
    ks = np.minimum(center['ns'], r['ns'])
    cvals = np.array([np.exp(center['curve'][s][ks[s]-1]) for s in range(30)])
    rvals = np.array([np.exp(r['curve'][s][ks[s]-1]) for s in range(30)])
    cagg, ragg = float(np.median(cvals)), float(np.median(rvals))
    pair.append(dict(r=r, k_med=float(np.median(ks)), cagg=cagg, ragg=ragg,
                     win=bool(cagg > ragg), orig_win=bool(center['med'] > r['med']),
                     seed_win_share=float(np.mean(cvals > rvals))))
wins = sum(p['win'] for p in pair); orig_wins = sum(p['orig_win'] for p in pair)
print(f"PAIR794 pairwise_equaln center_wins={wins}/{len(pair)} win_share={wins/len(pair):.3f} "
      f"pctile_analog={(wins+1)/len(rows)*100:.1f} orig_wins={orig_wins}/{len(pair)} "
      f"orig_pctile_analog={(orig_wins+1)/len(rows)*100:.1f} "
      f"median_seed_win_share={np.median([p['seed_win_share'] for p in pair]):.3f}")
for nm, cond in (('ntr_below_center', lambda r: r['ntr'] < center['ntr']),
                 ('ntr_equal_center', lambda r: r['ntr'] == center['ntr']),
                 ('ntr_above_center', lambda r: r['ntr'] > center['ntr'])):
    sub = [p for p in pair if cond(p['r'])]
    if sub:
        print(f"PAIR794 {nm} n_cells={len(sub)} orig_center_win_share={np.mean([p['orig_win'] for p in sub]):.3f} "
              f"equaln_center_win_share={np.mean([p['win'] for p in sub]):.3f}")

# one-step neighbors detail
cellmap = {(r['li'], r['hi_i'], r['ri']): r for r in rows}
pairmap = {id(p['r']): p for p in pair}
nbrs = []
for dli, dhi, dri in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)):
    r = cellmap.get((2+dli, 2+dhi, 2+dri))
    if r: nbrs.append(r)
for r in nbrs:
    p = pairmap[id(r)]
    log_ratio_orig = float(np.log(center['med']/r['med']))
    log_ratio_eq = float(np.log(p['cagg']/p['ragg']))
    log_ratio_eq150 = log_ratio_eq * 150.0 / p['k_med']
    print(f"NEIGHBOR794 lo={r['lo']:.3f} hi={r['hi']:.3f} rp={r['rp']:.2f} orig_med={r['med']:.4f} ntr={r['ntr']} "
          f"g={r['g']:.5f} k_pair_median={p['k_med']:.0f} center_eq={p['cagg']:.4f} nbr_eq={p['ragg']:.4f} "
          f"ratio_orig={center['med']/r['med']:.4f} ratio_eq={p['cagg']/p['ragg']:.4f} "
          f"log_ratio_orig={log_ratio_orig:.4f} log_ratio_eq_scaled150={log_ratio_eq150:.4f} "
          f"retained_share_scaled={log_ratio_eq150/log_ratio_orig if log_ratio_orig != 0 else float('nan'):.3f}")
nm_orig = np.median([r['med'] for r in nbrs])
eq_ratios = [pairmap[id(r)]['cagg']/pairmap[id(r)]['ragg'] for r in nbrs]
print(f"NEIGHBOR794 summary nbr_orig_med_median={nm_orig:.4f} center_over_nbrmedian_orig={center['med']/nm_orig:.4f} "
      f"equaln_ratio_median={np.median(eq_ratios):.4f} equaln_ratio_min={np.min(eq_ratios):.4f} "
      f"equaln_ratio_max={np.max(eq_ratios):.4f} center_wins_equaln_vs_nbrs={sum(pairmap[id(r)]['win'] for r in nbrs)}/{len(nbrs)}")

# cells originally above center: what happens at equal-n
orig_above = [p for p in pair if not p['orig_win']]
for p in orig_above:
    r = p['r']
    print(f"ORIGABOVE794 lo={r['lo']:.3f} hi={r['hi']:.3f} rp={r['rp']:.2f} orig_med={r['med']:.4f} ntr={r['ntr']} "
          f"g={r['g']:.5f} k_pair_median={p['k_med']:.0f} center_eq={p['cagg']:.4f} cell_eq={p['ragg']:.4f} "
          f"center_wins_equaln={p['win']}")
topk = sorted(rows, key=lambda x: -x['Mk'])[:12]
for i, r in enumerate(topk, 1):
    print(f"TOPK794 rank_desc={i} lo={r['lo']:.3f} hi={r['hi']:.3f} rp={r['rp']:.2f} Mk={r['Mk']:.4f} "
          f"orig_med={r['med']:.4f} ntr={r['ntr']} g={r['g']:.5f} is_center={r is center}")
retained = []
for r in nbrs:
    p = pairmap[id(r)]
    retained.append(float(np.log(p['cagg']/p['ragg']) * 150.0 / p['k_med'] / np.log(center['med']/r['med'])))
print(f"NEIGHBOR794 retained_share_scaled150 median={np.median(retained):.3f} "
      f"min={np.min(retained):.3f} max={np.max(retained):.3f} "
      f"pctile_drop_pp={pctile_of(meds, center['med'])-pctile_of(Mks, center['Mk']):.1f} "
      f"rank_drop={rank_of(meds, center['med'])-rank_of(Mks, center['Mk'])}")

# ---- 794 churn composition: noise vs structure (predeclared, descriptive) ----
# Churn-in = Mk(k=34) above center (789 definition); churn-out = orig med above
# center but Mk below. No new parameters; best cell must NOT become a rule.
for r in rows:
    r['width'] = round(r['hi'] - r['lo'], 6)
    # per-trade log sd (median over seeds) and approx SE of g
    r['sd_l'] = float(np.median([x.std(ddof=1) for x in r['logs']]))
    r['se_g'] = r['sd_l'] / np.sqrt(r['ntr'])
    # segment per-trade g (median over seeds of mean log in segment)
    for nm, cond in (('g2123', lambda y: y <= 2023), ('g2426', lambda y: y >= 2024)):
        vals = []
        for trs in r['runs_trades']:
            lg = [np.log1p(t['f'] * (t['r'] - 0.005)) for t in trs if cond(t['yr'])]
            if lg: vals.append(np.mean(lg))
        r[nm] = float(np.median(vals)) if vals else float('nan')
        r[nm + '_n'] = int(np.median([sum(1 for t in trs if cond(t['yr'])) for trs in r['runs_trades']]))
    # concentration: top-3 share of log sum, g after dropping top 1/3 (median seed)
    top3, g_drop1, g_drop3 = [], [], []
    for lg in r['logs']:
        srt = np.sort(lg)[::-1]
        top3.append(srt[:3].sum() / lg.sum() if lg.sum() > 0 else np.nan)
        g_drop1.append(srt[1:].mean()); g_drop3.append(srt[3:].mean())
    r['top3_share'] = float(np.nanmedian(top3))
    r['g_drop1'] = float(np.median(g_drop1)); r['g_drop3'] = float(np.median(g_drop3))
    r['sigset'] = {(t, i) for t, idxs in r['sig'].items() for i in idxs}

churn_in = sorted([r for r in rows if r['Mk'] > center['Mk']], key=lambda x: -x['Mk'])
churn_out = sorted([p['r'] for p in pair if not p['orig_win']], key=lambda x: -x['med'])
print(f"CHURN794 churn_in_n={len(churn_in)} churn_out_n={len(churn_out)} "
      f"overlap={len({id(r) for r in churn_in} & {id(r) for r in churn_out})} "
      f"center_Mk={center['Mk']:.4f} center_med={center['med']:.4f} center_g={center['g']:.5f} "
      f"center_ntr={center['ntr']} center_width={center['width']:.3f}")
pairmap794 = {id(p['r']): p for p in pair}
def cell_line(tag, r):
    p = pairmap794.get(id(r))
    z = (r['g'] - center['g']) / np.sqrt(r['se_g']**2 + center['se_g']**2)
    print(f"{tag} lo={r['lo']:.3f} hi={r['hi']:.3f} rp={r['rp']:.2f} width={r['width']:.3f} "
          f"ntr={r['ntr']} signals={r['signals']} days={r['signal_days']} g={r['g']:.5f} "
          f"sd_l={r['sd_l']:.4f} se_g={r['se_g']:.5f} z_vs_center={z:.2f} "
          f"Mk34={r['Mk']:.4f} orig_med={r['med']:.4f} seg21-23={r['seg2123']:.4f} seg24-26={r['seg2426']:.4f} "
          f"g2123={r['g2123']:.5f}(n~{r['g2123_n']}) g2426={r['g2426']:.5f}(n~{r['g2426_n']}) "
          f"top3_share={r['top3_share']:.3f} g_drop1={r['g_drop1']:.5f} g_drop3={r['g_drop3']:.5f} "
          f"dd={r['dd']:.4f} pair_seed_center_win_share={p['seed_win_share']:.3f}" if p else
          f"{tag} lo={r['lo']:.3f} hi={r['hi']:.3f} rp={r['rp']:.2f} width={r['width']:.3f} "
          f"ntr={r['ntr']} signals={r['signals']} g={r['g']:.5f} sd_l={r['sd_l']:.4f} se_g={r['se_g']:.5f} "
          f"Mk34={r['Mk']:.4f} orig_med={r['med']:.4f} seg21-23={r['seg2123']:.4f} seg24-26={r['seg2426']:.4f} "
          f"g2123={r['g2123']:.5f}(n~{r['g2123_n']}) g2426={r['g2426']:.5f}(n~{r['g2426_n']}) "
          f"top3_share={r['top3_share']:.3f} g_drop1={r['g_drop1']:.5f} g_drop3={r['g_drop3']:.5f} dd={r['dd']:.4f}")
for r in churn_in: cell_line('CHURNIN794', r)
for r in churn_out: cell_line('CHURNOUT794', r)
cell_line('CENTER794', center)

def grp(tag, grp_rows):
    if not grp_rows: return
    f = lambda k: float(np.nanmedian([r[k] for r in grp_rows]))
    print(f"GROUP794 {tag} n={len(grp_rows)} ntr_med={f('ntr'):.1f} ntr_range={min(r['ntr'] for r in grp_rows)}-{max(r['ntr'] for r in grp_rows)} "
          f"signals_med={f('signals'):.1f} g_med={f('g'):.5f} g_range={min(r['g'] for r in grp_rows):.5f}..{max(r['g'] for r in grp_rows):.5f} "
          f"width_med={f('width'):.3f} width_range={min(r['width'] for r in grp_rows):.3f}..{max(r['width'] for r in grp_rows):.3f} "
          f"orig_med_med={f('med'):.4f} Mk34_med={f('Mk'):.4f} se_g_med={f('se_g'):.5f} sd_l_med={f('sd_l'):.4f} "
          f"g2123_med={f('g2123'):.5f} g2426_med={f('g2426'):.5f} top3_share_med={f('top3_share'):.3f}")
grp('churn_in', churn_in); grp('churn_out', churn_out); grp('grid_all', rows)
grp('grid_ntr_le66', [r for r in rows if r['ntr'] <= 66])
grp('grid_width_le004', [r for r in rows if r['width'] <= 0.0045])
grp('grid_width_mid_007_013', [r for r in rows if 0.0065 < r['width'] <= 0.0135])
grp('grid_width_ge016', [r for r in rows if r['width'] >= 0.0155])

# width strata (existing grid widths only) + lo/hi margins: is narrow=>high g systematic?
widths = sorted({r['width'] for r in rows})
for w in widths:
    sub = [r for r in rows if r['width'] == w]
    print(f"WIDTH794 width={w:.3f} n_cells={len(sub)} ntr_med={np.median([r['ntr'] for r in sub]):.1f} "
          f"g_med={np.median([r['g'] for r in sub]):.5f} g_max={max(r['g'] for r in sub):.5f} "
          f"share_g_above_center={np.mean([r['g'] > center['g'] for r in sub]):.3f} "
          f"Mk34_med={np.median([r['Mk'] for r in sub]):.4f}")
for nm, key, levels in (('lo', 'lo', LO_LEVELS), ('hi', 'hi', HI_LEVELS), ('rp', 'rp', RP_LEVELS)):
    for lv in levels:
        sub = [r for r in rows if r[key] == lv]
        print(f"MARGIN794 {nm}={lv:.3f} n_cells={len(sub)} ntr_med={np.median([r['ntr'] for r in sub]):.1f} "
              f"g_med={np.median([r['g'] for r in sub]):.5f} g_max={max(r['g'] for r in sub):.5f} "
              f"share_g_above_center={np.mean([r['g'] > center['g'] for r in sub]):.3f}")
print(f"CORR794 corr_width_ntr={np.corrcoef([r['width'] for r in rows], ntrs)[0,1]:.3f} "
      f"spearman_width_ntr={spearman([r['width'] for r in rows], ntrs):.3f} "
      f"corr_width_g={np.corrcoef([r['width'] for r in rows], gs)[0,1]:.3f} "
      f"spearman_width_g={spearman([r['width'] for r in rows], gs):.3f} "
      f"corr_ntr_abs_g_minus_gridmed={np.corrcoef(ntrs, np.abs(gs-np.median(gs)))[0,1]:.3f} "
      f"spearman_ntr_se_g={spearman(ntrs, [r['se_g'] for r in rows]):.3f} (110 overlapping cells, descriptive)")

# nesting / overlap: how many independent bands are the 6 churn-in cells?
bands_in = sorted({(r['lo'], r['hi']) for r in churn_in})
bands_out = sorted({(r['lo'], r['hi']) for r in churn_out})
print(f"BANDS794 churn_in_distinct_bands={bands_in} churn_out_distinct_bands={bands_out} "
      f"churn_in_rp_values={sorted(r['rp'] for r in churn_in)} churn_out_hi_values={sorted({r['hi'] for r in churn_out})}")
def jac(a, b):
    u = a | b
    return len(a & b) / len(u) if u else float('nan')
for i, r in enumerate(churn_in):
    print(f"OVERLAP794 churn_in[{i}] lo={r['lo']:.3f} hi={r['hi']:.3f} rp={r['rp']:.2f} "
          f"jaccard_vs_center={jac(r['sigset'], center['sigset']):.3f} "
          f"share_signals_also_in_center={len(r['sigset'] & center['sigset'])/len(r['sigset']):.3f}")
js = [jac(churn_in[i]['sigset'], churn_in[j]['sigset'])
      for i in range(len(churn_in)) for j in range(i+1, len(churn_in))]
print(f"OVERLAP794 churn_in_pairwise_jaccard_median={np.median(js):.3f} min={min(js):.3f} max={max(js):.3f} "
      f"same_band_pairs={sum(1 for i in range(len(churn_in)) for j in range(i+1,len(churn_in)) if (churn_in[i]['lo'],churn_in[i]['hi'])==(churn_in[j]['lo'],churn_in[j]['hi']))}/{len(js)}")

# empirical-Bayes shrinkage of g (winner's-curse yardstick, approx: trades not iid)
g_all = gs; se_all = np.array([r['se_g'] for r in rows])
mu = float(np.median(g_all))
tau2 = max(float(np.var(g_all, ddof=1) - np.mean(se_all**2)), 0.0)
for r in rows:
    w = tau2 / (tau2 + r['se_g']**2) if tau2 > 0 else 0.0
    r['g_shrunk'] = mu + w * (r['g'] - mu); r['shrink_w'] = w
shr = np.array([r['g_shrunk'] for r in rows])
print(f"SHRINK794 mu_grid_median_g={mu:.5f} var_g={np.var(g_all, ddof=1):.6f} mean_se2={np.mean(se_all**2):.6f} "
      f"tau2={tau2:.6f} tau={np.sqrt(tau2):.5f} center_g_shrunk={center['g_shrunk']:.5f} center_shrink_w={center['shrink_w']:.3f} "
      f"center_shrunk_rank_asc={rank_of(shr, center['g_shrunk'])}/{len(rows)} "
      f"churn_in_still_above_center_shrunk={sum(1 for r in churn_in if r['g_shrunk'] > center['g_shrunk'])}/{len(churn_in)}")
for r in churn_in:
    print(f"SHRINK794 lo={r['lo']:.3f} hi={r['hi']:.3f} rp={r['rp']:.2f} g={r['g']:.5f} se_g={r['se_g']:.5f} "
          f"shrink_w={r['shrink_w']:.3f} g_shrunk={r['g_shrunk']:.5f} shrunk_rank_asc={rank_of(shr, r['g_shrunk'])}/{len(rows)}")

# null yardstick: all true g equal to grid median, observed g ~ N(mu, se_i), independent
# (independence FALSE due to overlap -> tail overstated; fixed seed, descriptive only)
rng_null = np.random.default_rng(794_000)
NSIM = 20000
sim = rng_null.normal(mu, se_all, size=(NSIM, len(rows)))
cnt_above_center = (sim > center['g']).sum(axis=1)
sim_max = sim.max(axis=1)
small_idx = [i for i, r in enumerate(rows) if r['ntr'] <= 66]
cnt_small_above = (sim[:, small_idx] > center['g']).sum(axis=1)
print(f"NULL794 nsim={NSIM} seed=794000 mu={mu:.5f} center_g={center['g']:.5f} "
      f"expected_cells_above_center_g={cnt_above_center.mean():.2f} "
      f"P(>=6_above)={np.mean(cnt_above_center >= 6):.3f} P(>=1_above)={np.mean(cnt_above_center >= 1):.3f} "
      f"sim_max_g_median={np.median(sim_max):.5f} sim_max_g_p90={np.percentile(sim_max, 90):.5f} "
      f"observed_max_g={g_all.max():.5f} P(sim_max>=observed_max)={np.mean(sim_max >= g_all.max()):.3f} "
      f"n_cells_ntr_le66={len(small_idx)} expected_small_above_center={cnt_small_above.mean():.2f} "
      f"P(>=6_small_above)={np.mean(cnt_small_above >= 6):.3f} "
      f"(independent-cell approx, overlap ignored, descriptive)")
# segment persistence of churn-in vs all small cells
print(f"SEG794 churn_in_g2426_above_center={sum(1 for r in churn_in if r['g2426'] > center['g2426'])}/{len(churn_in)} "
      f"churn_in_g2123_above_center={sum(1 for r in churn_in if r['g2123'] > center['g2123'])}/{len(churn_in)} "
      f"center_g2123={center['g2123']:.5f} center_g2426={center['g2426']:.5f} "
      f"churn_in_g_drop3_still_above_center_g_drop3={sum(1 for r in churn_in if r['g_drop3'] > center['g_drop3'])}/{len(churn_in)} "
      f"center_g_drop1={center['g_drop1']:.5f} center_g_drop3={center['g_drop3']:.5f} center_top3_share={center['top3_share']:.3f}")
print(f"TRIALS794 grid_cells_rerun={len(rows)} subsample_paths={len(rows)*30*B_SUB} pairwise={len(rows)-1} "
      f"null_sims={NSIM} churn_diagnostics=descriptive_only no_new_parameter_scan=1")

print('NOTE794 paper only; equal-n correction of 768 peak, no parameter selection, '
      'subsampled medians inherit small-n per-trade estimation noise (not removed)')
print('NOTE794b churn cells are descriptive only; picking the overtaking/best equal-n cell as a rule is banned')
print('DONE794')
