#!/usr/bin/env python3
"""789 W4 peak trade-count correction (equal-n subsampling). Paper only.

Question (768 follow-up): center cell (lo=0.960, hi=0.970, rp60=0.50) terminal
median 3.7996x ranked 106/110 (96.4th pctile) in the +-20% neighborhood grid,
but cells have 34..331 trades (median). How much of the peak percentile is a
trade-count (sample-size) effect, i.e. mechanical compounding over more
trades, vs per-trade edge?

Method, predeclared here, no new parameter scan / no tuning:
  - Rebuild the exact 768 grid: same 110 valid cells, same 30 paired portfolio
    seeds (0..29), cost 0.5% main, center also 0.25%/1%. W4 definition and
    neighborhood levels copied from 768 run.py (761 caliber).
  - For every cell/seed keep the realized trade log-returns
    l_i = log1p(f_i*(r_i-cost)). Terminal = exp(sum l_i).
  - Equal-n subsampling: B=1000 random permutations of each cell/seed trade
    list (fixed RNG seed 789000000+cell_idx*1000+portfolio_seed); cumulative
    sums give nested without-replacement subsample log-terminals for every
    k=1..n from the same B paths (paths are not independent trials).
    Statistic M_c(k) = median over 30 seeds of [median over B subsamples].
  - (a) Common-k: k = min trade count over all 110 cells x 30 seeds
    (data-determined feasibility bound, not chosen/tuned); rank center M(k)
    among all 110 M_c(k).
  - (b) Pairwise equal-n vs center: for each other cell, per seed
    k_s = min(n_center_s, n_cell_s); compare median-over-seeds subsample
    medians of center vs cell at that same k_s. Win share over 109 cells.
  - (c) Per-trade edge g_c = median over seeds of mean(l_i); rank center.
    This is the k->1 analytic limit of equal-n comparison.
  - Descriptive only: corr/Spearman of log terminal vs trade count, OLS
    log-med ~ ntr across 110 cells, approximate count/per-trade decomposition
    vs grid-median cell. Cells overlap heavily, not independent samples.
Trials accounting: 110 grid cells rerun (768 grid, not a new search) +
110*30*1000=3,300,000 nested subsample paths + 109 pairwise comparisons +
center cost tiers 0.25%/1% (2) + 1 random control. No parameter is selected;
best equal-n cell is reported for scale only and must not become a rule.
Data: cache_full5_v2.npz + bs_aligned_v2.npz (768/761 caliber, derived panel).
Env W4_DATA_DIR overrides dir.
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
print(f'DATA789 cache {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())}')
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
print(f'LEVELS789 factors={FACTORS} lo={LO_LEVELS} hi={HI_LEVELS} rp={RP_LEVELS} B_sub={B_SUB}')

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
print(f'FUNNEL789 center signal_days={len(sig_c)} signals={nsig_c} window={days[S]}..{days[E]}')
for cost in (0.0025, 0.005, 0.01):
    s = summ(run(sig_c, cost), cost)
    print(f"CENTER789 cost={cost:.3%} med={s['med']:.4f} p10={s['p10']:.4f} p90={s['p90']:.4f} "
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
print(f'EVENT789 center n={len(evr)} mean={evr.mean():.4f} median={np.median(evr):.4f} win={np.mean(evr>0):.3f} '
      f'weekly_n={len(wm)} weekly_mean={wm.mean():.4f} weekly_t={wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm))):.2f}')
ew = []
for t in range(S, E):
    m = main & valid[t] & ~ISST[t-1] & (Cf[t-1] >= 3)
    ew.append(float(np.mean(R[t, m])))
ew = np.array(ew); ew_yrs = yrs[S:E]
print(f"EW789 mainboard_eqw_dailyrebal term={np.prod(1+ew):.4f} seg21-23={np.prod(1+ew[ew_yrs<=2023]):.4f} seg24-26={np.prod(1+ew[ew_yrs>=2024]):.4f}")
w4c = summ(run(sig_c, 0.005), 0.005)
rc = summ(run(pool, 0.005, seed0=1000, entry_days=list(sig_c)), 0.005)
diff = w4c['terms']-rc['terms']
print(f"CTRL789 center cost=0.500% w4_med={w4c['med']:.4f} rand_med={rc['med']:.4f} rand_p10={rc['p10']:.4f} "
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
                       logs=logs, ns=np.array([len(x) for x in logs]),
                       g=float(np.median([x.mean() for x in logs])))
            rows.append(row)
            print(f"GRID789 lo={lo:.3f} hi={hi:.3f} rp={rp:.2f} med={row['med']:.4f} p10={row['p10']:.4f} "
                  f"p90={row['p90']:.4f} ntr={row['ntr']} seg21-23={row['seg2123']:.4f} seg24-26={row['seg2426']:.4f} "
                  f"signals={row['signals']} days={row['signal_days']} dd_medseed={row['dd']:.4f} "
                  f"g_per_trade={row['g']:.5f} n_min={row['ns'].min()} n_max={row['ns'].max()}")
print(f'TRIALS789 combos_total=125 invalid_lo_ge_hi={invalid} valid_cells_run={len(rows)} '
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
print(f"ORIG789 center_med={center['med']:.4f} rank_asc={rank_of(meds, center['med'])}/{len(rows)} "
      f"pctile_le={pctile_of(meds, center['med']):.1f} grid_med_median={np.median(meds):.4f} "
      f"center_ntr={center['ntr']} ntr_rank_asc={rank_of(ntrs, center['ntr'])}/{len(rows)} "
      f"ntr_pctile_le={pctile_of(ntrs, center['ntr']):.1f} grid_ntr_min={int(ntrs.min())} "
      f"grid_ntr_median={np.median(ntrs):.1f} grid_ntr_max={int(ntrs.max())} "
      f"center_signals={center['signals']} signals_pctile_le={pctile_of(nsigs, center['signals']):.1f} "
      f"grid_signals_median={np.median(nsigs):.1f}")
print(f"CORR789 corr_ntr_logmed={np.corrcoef(ntrs, logmeds)[0,1]:.3f} spearman_ntr_logmed={spearman(ntrs, logmeds):.3f} "
      f"corr_signals_logmed={np.corrcoef(nsigs, logmeds)[0,1]:.3f} spearman_signals_logmed={spearman(nsigs, logmeds):.3f} "
      f"corr_ntr_g={np.corrcoef(ntrs, gs)[0,1]:.3f} spearman_ntr_g={spearman(ntrs, gs):.3f} "
      f"corr_width_logmed={np.corrcoef([r['hi']-r['lo'] for r in rows], logmeds)[0,1]:.3f} (110 overlapping cells, descriptive)")
# OLS log-med ~ ntr (descriptive decomposition aid)
X = np.column_stack([np.ones(len(rows)), ntrs])
beta, *_ = np.linalg.lstsq(X, logmeds, rcond=None)
pred = X @ beta; resid = logmeds - pred
r2 = 1 - float(np.sum(resid**2) / np.sum((logmeds - logmeds.mean())**2))
ci_c = center['ci']
print(f"REG789 logmed~ntr intercept={beta[0]:.4f} slope_per_trade={beta[1]:.5f} R2={r2:.3f} "
      f"center_pred_from_ntr_only={np.exp(pred[ci_c]):.4f} center_resid_log={resid[ci_c]:.4f} "
      f"center_resid_rank_asc={rank_of(resid, resid[ci_c])}/{len(rows)} center_resid_pctile_le={pctile_of(resid, resid[ci_c]):.1f}")
print(f"G789 center_g_per_trade_log={center['g']:.5f} center_g_pct={100*(np.exp(center['g'])-1):.3f}% "
      f"g_rank_asc={rank_of(gs, center['g'])}/{len(rows)} g_pctile_le={pctile_of(gs, center['g']):.1f} "
      f"grid_g_median={np.median(gs):.5f} grid_g_min={gs.min():.5f} grid_g_max={gs.max():.5f} "
      f"cells_g_above_center={int(np.sum(gs > center['g']))}")
# approximate decomposition vs grid-median cell (identity approx, medians of diff cells)
height_log = float(np.log(center['med']) - np.median(logmeds))
count_comp = float((center['ntr'] - np.median(ntrs)) * np.median(gs))
pertrade_comp = float(center['ntr'] * (center['g'] - np.median(gs)))
print(f"DECOMP789 log_height_center_vs_gridmedian={height_log:.4f} approx_count_component={count_comp:.4f} "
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
print(f"COMMONK789 k_common={k_common} (min over 110 cells x 30 seeds) B={B_SUB} "
      f"center_Mk={center['Mk']:.4f} center_Mk_p10_seedmed={np.percentile(center['Mk_seedvals'],10):.4f} "
      f"center_Mk_p90_seedmed={np.percentile(center['Mk_seedvals'],90):.4f} "
      f"rank_asc={rank_of(Mks, center['Mk'])}/{len(rows)} pctile_le={pctile_of(Mks, center['Mk']):.1f} "
      f"grid_Mk_min={Mks.min():.4f} grid_Mk_median={np.median(Mks):.4f} grid_Mk_max={Mks.max():.4f} "
      f"share_Mk_gt1={np.mean(Mks>1):.3f} cells_above_center={len(above_k)}")
if above_k:
    print(f"ABOVEK789 cells_above_center_at_commonk n={len(above_k)} "
          f"their_ntr_median={np.median([r['ntr'] for r in above_k]):.1f} "
          f"their_signals_median={np.median([r['signals'] for r in above_k]):.1f} "
          f"their_g_median={np.median([r['g'] for r in above_k]):.5f} "
          f"their_orig_med_median={np.median([r['med'] for r in above_k]):.4f} "
          f"share_of_them_ntr_below_center={np.mean([r['ntr'] < center['ntr'] for r in above_k]):.3f}")
    for r in sorted(above_k, key=lambda x: -x['Mk']):
        print(f"ABOVEK789 lo={r['lo']:.3f} hi={r['hi']:.3f} rp={r['rp']:.2f} Mk={r['Mk']:.4f} "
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
print(f"PAIR789 pairwise_equaln center_wins={wins}/{len(pair)} win_share={wins/len(pair):.3f} "
      f"pctile_analog={(wins+1)/len(rows)*100:.1f} orig_wins={orig_wins}/{len(pair)} "
      f"orig_pctile_analog={(orig_wins+1)/len(rows)*100:.1f} "
      f"median_seed_win_share={np.median([p['seed_win_share'] for p in pair]):.3f}")
for nm, cond in (('ntr_below_center', lambda r: r['ntr'] < center['ntr']),
                 ('ntr_equal_center', lambda r: r['ntr'] == center['ntr']),
                 ('ntr_above_center', lambda r: r['ntr'] > center['ntr'])):
    sub = [p for p in pair if cond(p['r'])]
    if sub:
        print(f"PAIR789 {nm} n_cells={len(sub)} orig_center_win_share={np.mean([p['orig_win'] for p in sub]):.3f} "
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
    print(f"NEIGHBOR789 lo={r['lo']:.3f} hi={r['hi']:.3f} rp={r['rp']:.2f} orig_med={r['med']:.4f} ntr={r['ntr']} "
          f"g={r['g']:.5f} k_pair_median={p['k_med']:.0f} center_eq={p['cagg']:.4f} nbr_eq={p['ragg']:.4f} "
          f"ratio_orig={center['med']/r['med']:.4f} ratio_eq={p['cagg']/p['ragg']:.4f} "
          f"log_ratio_orig={log_ratio_orig:.4f} log_ratio_eq_scaled150={log_ratio_eq150:.4f} "
          f"retained_share_scaled={log_ratio_eq150/log_ratio_orig if log_ratio_orig != 0 else float('nan'):.3f}")
nm_orig = np.median([r['med'] for r in nbrs])
eq_ratios = [pairmap[id(r)]['cagg']/pairmap[id(r)]['ragg'] for r in nbrs]
print(f"NEIGHBOR789 summary nbr_orig_med_median={nm_orig:.4f} center_over_nbrmedian_orig={center['med']/nm_orig:.4f} "
      f"equaln_ratio_median={np.median(eq_ratios):.4f} equaln_ratio_min={np.min(eq_ratios):.4f} "
      f"equaln_ratio_max={np.max(eq_ratios):.4f} center_wins_equaln_vs_nbrs={sum(pairmap[id(r)]['win'] for r in nbrs)}/{len(nbrs)}")

# cells originally above center: what happens at equal-n
orig_above = [p for p in pair if not p['orig_win']]
for p in orig_above:
    r = p['r']
    print(f"ORIGABOVE789 lo={r['lo']:.3f} hi={r['hi']:.3f} rp={r['rp']:.2f} orig_med={r['med']:.4f} ntr={r['ntr']} "
          f"g={r['g']:.5f} k_pair_median={p['k_med']:.0f} center_eq={p['cagg']:.4f} cell_eq={p['ragg']:.4f} "
          f"center_wins_equaln={p['win']}")
topk = sorted(rows, key=lambda x: -x['Mk'])[:12]
for i, r in enumerate(topk, 1):
    print(f"TOPK789 rank_desc={i} lo={r['lo']:.3f} hi={r['hi']:.3f} rp={r['rp']:.2f} Mk={r['Mk']:.4f} "
          f"orig_med={r['med']:.4f} ntr={r['ntr']} g={r['g']:.5f} is_center={r is center}")
retained = []
for r in nbrs:
    p = pairmap[id(r)]
    retained.append(float(np.log(p['cagg']/p['ragg']) * 150.0 / p['k_med'] / np.log(center['med']/r['med'])))
print(f"NEIGHBOR789 retained_share_scaled150 median={np.median(retained):.3f} "
      f"min={np.min(retained):.3f} max={np.max(retained):.3f} "
      f"pctile_drop_pp={pctile_of(meds, center['med'])-pctile_of(Mks, center['Mk']):.1f} "
      f"rank_drop={rank_of(meds, center['med'])-rank_of(Mks, center['Mk'])}")
print('NOTE789 paper only; equal-n correction of 768 peak, no parameter selection, '
      'subsampled medians inherit small-n per-trade estimation noise (not removed)')
print('DONE789')
