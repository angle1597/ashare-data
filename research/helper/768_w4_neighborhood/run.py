#!/usr/bin/env python3
"""768 W4 parameter-neighborhood heatmap (+-20% full combination). Paper only.

W4 frozen definition = 761/44 caliber: LU at t-1 (R>=9.5%), no LU at t-2,
main board, point-in-time non-ST at t-1, close>=3, rp60<=thr; entry day t
open in [lo,hi] x prev close; buy at open, sell next trading day close
(deferred past suspension/limit-down close). Single stock, 10k, 100-share
lot, two-pass selection, 30 paired seeds (0..29) in every cell.
Cost 0.5% round trip main; center cell also 0.25%/1%.

Perturbation (relative, 5 levels each, factors 0.8/0.9/1.0/1.1/1.2):
  - low-open band depth: (1-lo)=4% and (1-hi)=3% scaled by factor.
    NOTE: scaling the price ratios 0.96/0.97 themselves by +-20% would give
    0.768..1.164, spanning opens beyond the +-10% daily limit; that is not
    a neighborhood. The economically meaningful parameters are the depths,
    so the relative perturbation is applied to them (lo in 0.952..0.968,
    hi in 0.964..0.976). This choice is stated in report.md.
  - rp60 threshold 0.5 scaled by factor (0.40..0.60).
Full combination 5x5x5=125; cells with lo>=hi are invalid and excluded
(counted, not run). Trials = valid grid cells actually run.
This is neighborhood-robustness description only: no cell is selected as
a new rule, the best cell is not a recommendation.
Data: cache_full5_v2.npz + bs_aligned_v2.npz (761 caliber).
Env W4_DATA_DIR overrides dir. Writes grid.csv next to this script.
"""
import os, csv, json, warnings
warnings.filterwarnings('ignore')
import numpy as np
from datetime import date

BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
HERE = os.path.dirname(os.path.abspath(__file__))
d = np.load(f'{BASE}/data/cache_full5_v2.npz')
O, C, H, L = (d[k].astype(float) for k in 'OCHL')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{BASE}/bs_aligned_v2.npz'); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
print(f'DATA768 cache {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())}')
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
LO_LEVELS = [round(1-0.04*f, 6) for f in FACTORS]   # depth 3.2..4.8%
HI_LEVELS = [round(1-0.03*f, 6) for f in FACTORS]   # depth 2.4..3.6%
RP_LEVELS = [round(0.5*f, 6) for f in FACTORS]       # 0.40..0.60
print(f'LEVELS768 factors={FACTORS} lo={LO_LEVELS} hi={HI_LEVELS} rp={RP_LEVELS}')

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

# candidates per rp threshold: t -> (idx array, open-ratio array); pool for control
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

# ---- center cell + cost tiers + diagnostics ----
sig_c = build(0.96, 0.97, 0.5)
nsig_c = sum(len(v) for v in sig_c.values())
print(f'FUNNEL768 center signal_days={len(sig_c)} signals={nsig_c} window={days[S]}..{days[E]}')
for cost in (0.0025, 0.005, 0.01):
    s = summ(run(sig_c, cost), cost)
    print(f"CENTER768 cost={cost:.3%} med={s['med']:.4f} p10={s['p10']:.4f} p90={s['p90']:.4f} "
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
print(f'EVENT768 center n={len(evr)} mean={evr.mean():.4f} median={np.median(evr):.4f} win={np.mean(evr>0):.3f} '
      f'weekly_n={len(wm)} weekly_mean={wm.mean():.4f} weekly_t={wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm))):.2f}')
ew = []
for t in range(S, E):
    m = main & valid[t] & ~ISST[t-1] & (Cf[t-1] >= 3)
    ew.append(float(np.mean(R[t, m])))
ew = np.array(ew); ew_yrs = yrs[S:E]
print(f"EW768 mainboard_eqw_dailyrebal term={np.prod(1+ew):.4f} seg21-23={np.prod(1+ew[ew_yrs<=2023]):.4f} seg24-26={np.prod(1+ew[ew_yrs>=2024]):.4f}")
w4c = summ(run(sig_c, 0.005), 0.005)
rc = summ(run(pool, 0.005, seed0=1000, entry_days=list(sig_c)), 0.005)
diff = w4c['terms']-rc['terms']
print(f"CTRL768 center cost=0.500% w4_med={w4c['med']:.4f} rand_med={rc['med']:.4f} rand_p10={rc['p10']:.4f} "
      f"diff_med={w4c['med']-rc['med']:.4f} paired_seed_diff_t={diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))):.2f} (30 seeds, not independent samples)")

# ---- full grid ----
rows, invalid = [], 0
for li, lo in enumerate(LO_LEVELS):
    for hi_i, hi in enumerate(HI_LEVELS):
        for ri, rp in enumerate(RP_LEVELS):
            if lo >= hi:
                invalid += 1
                continue
            sig = build(lo, hi, rp)
            s = summ(run(sig, 0.005), 0.005)
            row = dict(li=li, hi_i=hi_i, ri=ri, lo=lo, hi=hi, rp=rp,
                       signals=sum(len(v) for v in sig.values()), signal_days=len(sig),
                       med=s['med'], p10=s['p10'], p90=s['p90'], ntr=s['ntr'],
                       seg2123=s['seg']['21-23'], seg2426=s['seg']['24-26'], dd=s['dd_medseed'])
            rows.append(row)
            print(f"GRID768 lo={lo:.3f} hi={hi:.3f} rp={rp:.2f} med={row['med']:.4f} p10={row['p10']:.4f} "
                  f"p90={row['p90']:.4f} ntr={row['ntr']} seg21-23={row['seg2123']:.4f} seg24-26={row['seg2426']:.4f} "
                  f"signals={row['signals']} days={row['signal_days']} dd_medseed={row['dd']:.4f}")
print(f'TRIALS768 combos_total=125 invalid_lo_ge_hi={invalid} valid_cells_run={len(rows)} trials={len(rows)} '
      f'(+center cost tiers 0.25%/1% 2 extra runs of center cell, +1 random control)')

with open(f'{HERE}/grid.csv', 'w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['lo', 'hi', 'rp60', 'lo_factor', 'hi_factor', 'rp_factor', 'signals', 'signal_days',
                'ntr_med', 'med', 'p10', 'p90', 'seg21_23', 'seg24_26', 'dd_medseed'])
    for r in rows:
        w.writerow([f"{r['lo']:.3f}", f"{r['hi']:.3f}", f"{r['rp']:.2f}", FACTORS[r['li']], FACTORS[r['hi_i']],
                    FACTORS[r['ri']], r['signals'], r['signal_days'], r['ntr'],
                    f"{r['med']:.4f}", f"{r['p10']:.4f}", f"{r['p90']:.4f}",
                    f"{r['seg2123']:.4f}", f"{r['seg2426']:.4f}", f"{r['dd']:.4f}"])

# ---- heatmaps (median terminal, rows=lo, cols=hi) per rp level ----
cell = {(r['li'], r['hi_i'], r['ri']): r for r in rows}
for ri, rp in enumerate(RP_LEVELS):
    print(f'HEAT768 rp={rp:.2f} med rows=lo cols=hi')
    print('HEAT768      ' + ' '.join(f'hi={h:.3f}' for h in HI_LEVELS))
    for li, lo in enumerate(LO_LEVELS):
        vals = []
        for hi_i in range(5):
            r = cell.get((li, hi_i, ri))
            vals.append(f"{r['med']:8.4f}" if r else '     ---')
        print(f'HEAT768 lo={lo:.3f} ' + ' '.join(vals))
for field in ('p10', 'ntr', 'seg2123', 'seg2426'):
    ri = 2
    print(f'HEAT768 rp=0.50 {field} rows=lo cols=hi')
    print('HEAT768      ' + ' '.join(f'hi={h:.3f}' for h in HI_LEVELS))
    for li, lo in enumerate(LO_LEVELS):
        vals = []
        for hi_i in range(5):
            r = cell.get((li, hi_i, ri))
            if not r: vals.append('     ---')
            elif field == 'ntr': vals.append(f"{r[field]:8d}")
            else: vals.append(f"{r[field]:8.4f}")
        print(f'HEAT768 lo={lo:.3f} ' + ' '.join(vals))

# ---- neighborhood summary ----
meds = np.array([r['med'] for r in rows])
center = cell[(2, 2, 2)]
rank = int(np.sum(meds < center['med'])) + 1
pctile = float(np.mean(meds <= center['med']) * 100)
print(f"SUMMARY768 center_med={center['med']:.4f} center_rank_asc={rank}/{len(rows)} center_pctile_le={pctile:.1f} "
      f"grid_med_min={meds.min():.4f} grid_med_median={np.median(meds):.4f} grid_med_max={meds.max():.4f} "
      f"share_med_gt1={np.mean(meds>1):.3f} share_med_gt2={np.mean(meds>2):.3f} share_med_gt3={np.mean(meds>3):.3f} "
      f"share_p10_gt1={np.mean([r['p10']>1 for r in rows]):.3f} "
      f"share_seg2426_gt1={np.mean([r['seg2426']>1 for r in rows]):.3f}")
# one-step neighbors of center (differ by exactly one level in exactly one param)
nbrs = []
for dli, dhi, dri in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)):
    r = cell.get((2+dli, 2+dhi, 2+dri))
    if r: nbrs.append(r)
nm = np.array([r['med'] for r in nbrs])
print(f"NEIGHBOR768 one_step_n={len(nbrs)} med_min={nm.min():.4f} med_median={np.median(nm):.4f} med_max={nm.max():.4f} "
      f"ratio_to_center_min={nm.min()/center['med']:.4f} ratio_to_center_max={nm.max()/center['med']:.4f} "
      f"share_gt1={np.mean(nm>1):.3f} share_gt2={np.mean(nm>2):.3f}")
for r in nbrs:
    print(f"NEIGHBOR768 lo={r['lo']:.3f} hi={r['hi']:.3f} rp={r['rp']:.2f} med={r['med']:.4f} p10={r['p10']:.4f} "
          f"ntr={r['ntr']} seg21-23={r['seg2123']:.4f} seg24-26={r['seg2426']:.4f} signals={r['signals']}")
# inner cube: all params within +-10% (factors 0.9/1.0/1.1), valid cells
inner = [r for r in rows if r['li'] in (1,2,3) and r['hi_i'] in (1,2,3) and r['ri'] in (1,2,3)]
im = np.array([r['med'] for r in inner])
print(f"INNER768 pm10pct_cells={len(inner)} med_min={im.min():.4f} med_median={np.median(im):.4f} med_max={im.max():.4f} "
      f"share_gt1={np.mean(im>1):.3f} share_gt2={np.mean(im>2):.3f}")
# axis marginals: median of cell medians at each level (descriptive only)
for axis, levels, key in (('lo', LO_LEVELS, 'li'), ('hi', HI_LEVELS, 'hi_i'), ('rp', RP_LEVELS, 'ri')):
    parts = []
    for i, lv in enumerate(levels):
        v = [r['med'] for r in rows if r[key] == i]
        parts.append(f'{lv:.3f}:n={len(v)},med_of_meds={np.median(v):.4f},share_gt1={np.mean(np.array(v)>1):.3f}')
    print(f'AXIS768 {axis} ' + ' | '.join(parts))
# band width / signal count relation (descriptive)
widths = np.array([r['hi']-r['lo'] for r in rows]); nsigs = np.array([r['signals'] for r in rows], dtype=float)
print(f"WIDTH768 corr_width_signals={np.corrcoef(widths, nsigs)[0,1]:.3f} corr_width_med={np.corrcoef(widths, meds)[0,1]:.3f} "
      f"signals_min={int(nsigs.min())} signals_max={int(nsigs.max())} ntr_min={min(r['ntr'] for r in rows)} ntr_max={max(r['ntr'] for r in rows)}")
best = max(rows, key=lambda r: r['med']); worst = min(rows, key=lambda r: r['med'])
print(f"EXTREME768 best_cell lo={best['lo']:.3f} hi={best['hi']:.3f} rp={best['rp']:.2f} med={best['med']:.4f} ntr={best['ntr']} signals={best['signals']} "
      f"| worst_cell lo={worst['lo']:.3f} hi={worst['hi']:.3f} rp={worst['rp']:.2f} med={worst['med']:.4f} ntr={worst['ntr']} signals={worst['signals']} "
      f"(reported for scale only, NOT a selected rule)")
print('NOTE768 paper only; neighborhood description, no parameter selection; best cell must not be adopted as new rule')
print('DONE768')
