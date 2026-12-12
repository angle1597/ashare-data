#!/usr/bin/env python3
"""841 W4 parameter neighbourhood grid. Paper only, no orders.

FROZEN GRID (written before running, no post-hoc tuning):
- Centre cell: entry open/prior-close band [0.960,0.970], rp60<=0.50, hold=1
  (buy entry-day open, sell next-day close; 831/826 centre verbatim).
- Entry-threshold axis +-2 gears: band shifted by 0.005 per gear, width 0.010
  fixed: [0.950,0.960] [0.955,0.965] [0.960,0.970] [0.965,0.975] [0.970,0.980].
- Holding axis +-2 gears around hold=1: hold in {1,2,3} trading days; the
  -1/-2 gears (hold<=0) are infeasible under T+1 (same-day close bookkeeping
  is void), so the lower side is truncated at hold=1 (118 precedent 1/2/3).
  Sell at close of entry+hold, deferred past suspension (close missing) /
  limit-down close (R<=-9.5%) to first sellable close (831 exit_day generalised).
- Grid = 5 bands x 3 holds = 15 cells; costs 0.25%/0.5%/1% => 45 combos;
  30 seeds (0-29) per combo, single-stock random pick among same-day signals,
  10000 CNY lot rounding, occupancy until exit (831 engine verbatim).
- Signal otherwise frozen: prior-day limit-up R>=9.5%, no limit-up at t-2,
  main board, point-in-time isST excluded at t-1, prior close>=3, rp60<=0.50.
- Pass bar (frozen): a cell passes single-cell lines iff 0.5% terminal median
  >=2 AND p10>1 AND both segments (2021-23, 2024-26) >1 AND event weekly t>2.
  Neighbourhood pass additionally requires median-of-medians of the centre's
  5 one-step neighbours (band+-1 x hold1/2, centre band hold2) >=2 at 0.5%
  (514 plateau rule). Best cell is never selected as a new candidate.
Data cache_full5_v2+bs_aligned_v2; W4_DATA_DIR overrides base dir.
"""
import os, json, warnings, hashlib
from collections import defaultdict
warnings.filterwarnings('ignore')
import numpy as np
from datetime import date

BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
for rel in ('data/cache_full5_v2.npz', 'bs_aligned_v2.npz'):
    p = f'{BASE}/{rel}'
    print(f'INPUT841 {rel} sha256={hashlib.sha256(open(p,"rb").read()).hexdigest()[:16]} bytes={os.path.getsize(p)}')
d = np.load(f'{BASE}/data/cache_full5_v2.npz')
O, C, H, L = (d[k].astype(float) for k in 'OCHL')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{BASE}/bs_aligned_v2.npz'); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
print(f'DATA841 cache {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())}')
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & ~(np.abs(R) > 0.25)
LU = valid & (R >= 0.095)
yrs = np.array([int(x[:4]) for x in days]); didx = {x: i for i, x in enumerate(days)}
S, E = didx['2021-01-04'], didx['2026-11-30']
print(f'WINDOW841 entry_loop t in [{S+1},{E}) first={days[S+1]} last={days[E-1]} trading_days={E-S-1}')
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
rp60 = (Cf-L60)/(H60-L60)
CAP = 10_000.0

_exit = {}
def exit_day(en, i, hold):
    key = (en, i, hold)
    if key in _exit: return _exit[key]
    x = en+hold
    while x < T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i] <= -0.095)):
        x += 1
    res = x if x < T and np.isfinite(C[x,i]) else None
    _exit[key] = res; return res

def lot_frac(price):
    if not np.isfinite(price) or price <= 0: return 0.0
    sh = int(CAP//(price*100))*100
    return sh*price/CAP if sh > 0 else 0.0

cand = {}; funnel = dict(base=0, rp50=0)
for t in range(S+1, E):
    base = LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1])
    idx = np.where(base)[0]; funnel['base'] += len(idx)
    if len(idx):
        op = O[t, idx]/Cf[t-1, idx]
        m = rp60[t-1, idx] <= 0.50
        funnel['rp50'] += int(m.sum())
        if m.any(): cand[t] = (idx[m], op[m])
print(f'FUNNEL841 prior_LU_noLU_t2_main_nonST_price3={funnel["base"]} rp60<=0.50={funnel["rp50"]}')

BANDS = [(0.950,0.960),(0.955,0.965),(0.960,0.970),(0.965,0.975),(0.970,0.980)]
HOLDS = [1,2,3]
COSTS = [0.0025,0.005,0.01]
print(f'GRID841 bands={BANDS} holds={HOLDS} costs={COSTS} cells={len(BANDS)*len(HOLDS)} combos={len(BANDS)*len(HOLDS)*len(COSTS)} seeds=30 centre=band[0.960,0.970]_hold1')

def build(lo, hi):
    sig = {}
    for t, (idx, op) in cand.items():
        keep = idx[(op >= lo) & (op <= hi)]
        if len(keep): sig[t] = [int(i) for i in keep]
    return sig

def run(sig, hold, cost, seeds=range(30)):
    out = []
    for sd in seeds:
        rng = np.random.default_rng(sd); tl = []; free = S
        for en in sorted(sig):
            if en < S or en >= E or en < free: continue
            idx = [i for i in sig[en] if np.isfinite(O[en,i])]
            if not idx: continue
            i = int(rng.choice(idx)); x = exit_day(en, i, hold)
            if x is None or x <= en: continue
            tl.append((en, x, i)); free = x+1
        trades, free2 = [], S
        for en, x, i in tl:
            if en < free2: continue
            bp = O[en,i]; f = lot_frac(bp)
            if f <= 0: continue
            trades.append(dict(en=en, r=float(C[x,i]/bp-1), f=float(f), yr=int(yrs[en])))
            free2 = x+1
        eq, curve = 1.0, [1.0]
        for tr in trades:
            eq *= 1+tr['f']*(tr['r']-cost); curve.append(eq)
        out.append(dict(term=eq, trades=trades, curve=curve))
    return out

def summ(runs, cost):
    terms = np.array([r['term'] for r in runs]); dds = []
    for r in runs:
        cv = np.array(r['curve']); dds.append(float(np.min(cv/np.maximum.accumulate(cv)-1)))
    seg = {}
    for nm, m in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
        seg[nm] = float(np.nanmedian([float(np.prod([1+t['f']*(t['r']-cost) for t in r['trades'] if m(t['yr'])] or [np.nan])) for r in runs]))
    yr = {}
    for y in range(2021, 2027):
        vals = [float(np.prod([1+t['f']*(t['r']-cost) for t in r['trades'] if t['yr'] == y] or [np.nan])) for r in runs]
        yr[y] = None if np.all(np.isnan(vals)) else round(float(np.nanmedian(vals)), 4)
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms,10)),
                p90=float(np.percentile(terms,90)), dd_med=float(np.median(dds)),
                seg=seg, yr=yr, ntr=int(np.median([len(r['trades']) for r in runs])))

def event_stats(sig, hold):
    ev = []
    for t in sorted(sig):
        for i in sig[t]:
            x = exit_day(t, i, hold)
            if x and x > t and np.isfinite(O[t,i]):
                ev.append((t, float(C[x,i]/O[t,i]-1)))
    r = np.array([v for _, v in ev]); wk = defaultdict(list)
    for t, v in ev:
        y, w, _ = date.fromisoformat(days[t]).isocalendar(); wk[(y,w)].append(v)
    wm = np.array([np.mean(v) for v in wk.values()])
    tstat = float(wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm)))) if len(wm) > 1 else float('nan')
    return dict(n=len(r), mean=float(r.mean()) if len(r) else float('nan'),
                median=float(np.median(r)) if len(r) else float('nan'),
                win=float(np.mean(r>0)) if len(r) else float('nan'),
                weeks=len(wm), weekly_t=tstat)

results = {}  # (bi,hold,cost) -> summ ; event (bi,hold)
for bi,(lo,hi) in enumerate(BANDS):
    sig = build(lo,hi)
    ks = np.array([len(v) for v in sig.values()]) if sig else np.array([0])
    print(f'SIG841 band=[{lo:.3f},{hi:.3f}] signals={int(ks.sum())} signal_days={len(sig)} max_k={int(ks.max())}')
    for hold in HOLDS:
        ev = event_stats(sig, hold); results[('ev',bi,hold)] = ev
        print(f"EVENT841 band=[{lo:.3f},{hi:.3f}] hold={hold} n={ev['n']} mean={ev['mean']:.4f} median={ev['median']:.4f} win={ev['win']:.3f} weeks={ev['weeks']} weekly_t={ev['weekly_t']:.2f}")
        for cost in COSTS:
            s = summ(run(sig, hold, cost), cost); results[(bi,hold,cost)] = s
            print(f"CELL841 band=[{lo:.3f},{hi:.3f}] hold={hold} cost={cost:.3%} med={s['med']:.4f} p10={s['p10']:.4f} p90={s['p90']:.4f} "
                  f"dd_median30={s['dd_med']:.4f} seg21-23={s['seg']['21-23']:.4f} seg24-26={s['seg']['24-26']:.4f} ntr={s['ntr']} yr={json.dumps(s['yr'])}")

# heatmaps at each cost (median terminal)
for cost in COSTS:
    print(f'HEAT841 cost={cost:.3%} rows=band cols=hold1/2/3 median_terminal')
    for bi,(lo,hi) in enumerate(BANDS):
        print(f"  HEAT841 [{lo:.3f},{hi:.3f}] " + ' '.join(f"{results[(bi,h,cost)]['med']:.4f}" for h in HOLDS))

# pass evaluation at 0.5%
print('PASS841 single_cell_lines: med>=2 p10>1 seg21-23>1 seg24-26>1 weekly_t>2 (cost=0.5%)')
npass = 0
for bi,(lo,hi) in enumerate(BANDS):
    for hold in HOLDS:
        s = results[(bi,hold,0.005)]; ev = results[('ev',bi,hold)]
        ok = s['med']>=2 and s['p10']>1 and s['seg']['21-23']>1 and s['seg']['24-26']>1 and ev['weekly_t']>2
        npass += int(ok)
        print(f"PASS841 band=[{lo:.3f},{hi:.3f}] hold={hold} med={s['med']:.4f} p10={s['p10']:.4f} seg={s['seg']['21-23']:.4f}/{s['seg']['24-26']:.4f} weekly_t={ev['weekly_t']:.2f} pass={int(ok)}")
print(f'PASS841 cells_passing_single_cell_lines={npass}/15')
centre = results[(2,1,0.005)]
neigh = [(1,1),(3,1),(2,2),(1,2),(3,2)]
nmeds = [results[(bi,h,0.005)]['med'] for bi,h in neigh]
print(f"NEIGH841 centre_med={centre['med']:.4f} neighbours={[(BANDS[bi],h,round(results[(bi,h,0.005)]['med'],4)) for bi,h in neigh]} "
      f"neighbour_median_of_medians={float(np.median(nmeds)):.4f} neighbour_min={min(nmeds):.4f} neighbour_max={max(nmeds):.4f} "
      f"plateau_ge2={int(float(np.median(nmeds))>=2)}")
allmed = sorted(((results[(bi,h,0.005)]['med'], BANDS[bi], h) for bi in range(5) for h in HOLDS), reverse=True)
print(f'RANK841 cost0.5% best={allmed[0]} centre_rank={1+[i for i,m in enumerate(allmed) if m[1]==(0.960,0.970) and m[2]==1][0]}/15 '
      f'cells_med_ge2={sum(1 for m in allmed if m[0]>=2)}/15 cells_med_gt1={sum(1 for m in allmed if m[0]>1)}/15 worst={allmed[-1]}')
# yearly centre + neighbour range at 0.5%
for y in range(2021,2027):
    vals = [results[(bi,h,0.005)]['yr'][y] for bi in range(5) for h in HOLDS]
    print(f"YEAR841 {y} centre={centre['yr'][y]} grid_min={min(v for v in vals if v is not None)} grid_max={max(v for v in vals if v is not None)} cells_gt1={sum(1 for v in vals if v and v>1)}/15")

ew = np.array([float(np.mean(R[t, main & valid[t] & ~ISST[t-1] & (Cf[t-1] >= 3)])) for t in range(S,E)])
ewy = yrs[S:E]
print(f'EW841 mainboard_eqw term={np.prod(1+ew):.4f} seg21-23={np.prod(1+ew[ewy<=2023]):.4f} seg24-26={np.prod(1+ew[ewy>=2024]):.4f}')
print('TRIALS841 grid_cells=15 costs_x3=45_combos seeds=30 band_step=0.005_frozen hold={1,2,3}_T1_truncated no_cell_selected=1')
print('NOTE841 paper only; neighbourhood robustness check, best cell must not be adopted as new candidate')
print('DONE841')
