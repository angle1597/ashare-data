#!/usr/bin/env python3
"""842 W4 rolling out-of-sample: each test year, parameters chosen ONLY from
prior data. Paper only.

Panel/definitions verbatim from 831 (cache_full5_v2 + bs_aligned_v2, entry loop
t in [2021-01-05, 2026-11-30), main board, point-in-time isST at t-1,
prior close>=3, prior-day limit-up R>=9.5%, no limit-up at t-2, rp60 at t-1,
buy entry open if open/prior-close in [lo,hi], sell next-day close T+1 with
deferred exit past suspension/limit-down close, 1-lot-of-100 rounding on
10k capital, two-pass single-stock engine, 30 seeds).

Panel starts 2020-09-28, so the first test year with a full prior-3-year
training window inside the panel is 2024: train 2021-23 -> test 2024,
train 2022-24 -> test 2025, train 2023-25 -> test 2026 (entries to
2026-11-27). This differs from item 117 (9y panel, test 2021-2026).

PRE-FIXED SMALL GRID (written before running, 9 cells/window):
  rp60 threshold in {0.40, 0.50, 0.60}
  band (lo,hi) in {(0.962,0.968) narrow, (0.960,0.970) center,
                    (0.952,0.976) wide1}
Selection: highest training terminal median at 0.5% cost over 30 seeds;
tie -> cell closest to center (0.50, 0.960-0.970), then grid order.
Anti-lookahead: training entries only in the 3 prior calendar years AND
training trades whose exit day falls in/after the test year are dropped
from the training evaluation; signals use t-1/t-2 and rp60[t-1] only.
Fixed-center (0.50, 0.960-0.970) run on the same test years as control.
Random control: on the selected cell's signal days, random pick from the
same-day base pool (limit-up/no-limit-up/main/nonST/price>=3/rp60<=0.50,
any open ratio), same engine/cost. EW control: main-board equal weight
daily rebalance (831 formula). W4_DATA_DIR overrides base dir.
"""
import os, json, warnings, hashlib
from collections import Counter
from datetime import date
warnings.filterwarnings('ignore')
import numpy as np

BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
for rel in ('data/cache_full5_v2.npz', 'bs_aligned_v2.npz'):
    p = f'{BASE}/{rel}'
    print(f'INPUT842 {rel} sha256={hashlib.sha256(open(p,"rb").read()).hexdigest()[:16]} bytes={os.path.getsize(p)}')
d = np.load(f'{BASE}/data/cache_full5_v2.npz')
O, C, H, L = (d[k].astype(float) for k in 'OCHL')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{BASE}/bs_aligned_v2.npz'); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
print(f'DATA842 cache {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())}')
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & ~(np.abs(R) > 0.25)
LU = valid & (R >= 0.095)
yrs = np.array([int(x[:4]) for x in days]); didx = {x: i for i, x in enumerate(days)}
S, E = didx['2021-01-04'], didx['2026-11-30']
print(f'WINDOW842 entry_loop t in [{S+1},{E}) first={days[S+1]} last={days[E-1]} trading_days={E-S-1} (831 loop verbatim)')
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
rp60 = (Cf-L60)/(H60-L60)
CAP = 10_000.0

_exit = {}
def exit_day(en, i):
    key = (en, i)
    if key in _exit: return _exit[key]
    x = en+1
    while x < T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i] <= -0.095)):
        x += 1
    res = x if x < T and np.isfinite(C[x,i]) else None
    _exit[key] = res; return res

def lot_frac(price):
    if not np.isfinite(price) or price <= 0: return 0.0
    sh = int(CAP//(price*100))*100
    return sh*price/CAP if sh > 0 else 0.0

# candidate pool per entry day: base conditions, keep rp60 and open ratio
cand = {}; funnel = dict(base=0)
for t in range(S+1, E):
    base = LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1])
    idx = np.where(base)[0]; funnel['base'] += len(idx)
    if len(idx):
        cand[t] = (idx, O[t, idx]/Cf[t-1, idx], rp60[t-1, idx])
print(f'FUNNEL842 prior_LU_noLU_t2_main_nonST_price3={funnel["base"]} cand_days={len(cand)}')

GRID = [(rp, lo, hi) for rp in (0.40, 0.50, 0.60)
        for (lo, hi) in ((0.962, 0.968), (0.960, 0.970), (0.952, 0.976))]
CENTER = (0.50, 0.960, 0.970)
def dist_center(cell):
    rp, lo, hi = cell
    return abs(rp-0.50) + abs(lo-0.960)*10 + abs(hi-0.970)*10

def build(cell, years):
    rp_thr, lo, hi = cell
    sig = {}
    for t, (idx, op, rp) in cand.items():
        if yrs[t] not in years: continue
        keep = idx[(rp <= rp_thr) & (op >= lo) & (op <= hi)]
        if len(keep): sig[t] = [int(i) for i in keep]
    return sig

def run(sig, cost, seeds=range(30), exit_before=None):
    """831 two-pass engine. exit_before: drop trades with exit>=that index
    (training anti-lookahead). Returns per-seed dicts."""
    out = []
    for sd in seeds:
        rng = np.random.default_rng(sd); tl = []; free = S
        for en in sorted(sig):
            if en < free: continue
            idx = [i for i in sig[en] if np.isfinite(O[en,i])]
            if not idx: continue
            i = int(rng.choice(idx)); x = exit_day(en, i)
            if x is None or x <= en: continue
            if exit_before is not None and x >= exit_before: continue
            tl.append((en, x, i)); free = x+1
        trades, free2 = [], S
        for en, x, i in tl:
            if en < free2: continue
            bp = O[en,i]; f = lot_frac(bp)
            if f <= 0: continue
            trades.append(dict(en=en, x=x, i=i, r=float(C[x,i]/bp-1), f=float(f),
                               yr=int(yrs[en]), deferred=int(x>en+1)))
            free2 = x+1
        eq, curve = 1.0, [1.0]
        for tr in trades:
            eq *= 1+tr['f']*(tr['r']-cost); curve.append(eq)
        out.append(dict(term=eq, trades=trades, curve=curve))
    return out

def med_term(runs):
    return float(np.median([r['term'] for r in runs]))

# ---- rolling windows ----
TEST_YEARS = [2024, 2025, 2026]
selected = {}   # year -> cell
train_rows = []
for ty in TEST_YEARS:
    train_years = {ty-3, ty-2, ty-1}
    # first index of test year (exit must be before this in training eval)
    exit_before = int(np.where(yrs >= ty)[0][0])
    scored = []
    for cell in GRID:
        sig = build(cell, train_years)
        runs = run(sig, 0.005, exit_before=exit_before)
        nsig = sum(len(v) for v in sig.values())
        scored.append((cell, med_term(runs), nsig, len(sig),
                       int(np.median([len(r['trades']) for r in runs]))))
    # select: max train median, tie -> closest to center, then grid order
    best = max(scored, key=lambda z: (round(z[1], 12), -dist_center(z[0]),
                                      -GRID.index(z[0])))
    ranked = sorted(scored, key=lambda z: -z[1])
    center_rank = [z[0] for z in ranked].index(CENTER) + 1
    selected[ty] = best[0]
    print(f'TRAIN842 test={ty} train={ty-3}-{ty-1} exit_before={days[exit_before]} '
          f'selected rp={best[0][0]:.2f} band=[{best[0][1]:.3f},{best[0][2]:.3f}] '
          f'train_med={best[1]:.4f} train_signals={best[2]} train_days={best[3]} '
          f'train_trades_med={best[4]} center_rank={center_rank}/9 '
          f'center_train_med={[z[1] for z in scored if z[0]==CENTER][0]:.4f}')
    for cell, med, nsig, ndays, ntr in scored:
        print(f'  GRID842 test={ty} rp={cell[0]:.2f} band=[{cell[1]:.3f},{cell[2]:.3f}] '
              f'train_med={med:.4f} signals={nsig} days={ndays} trades_med={ntr}'
              f'{" SELECTED" if cell==best[0] else ""}{" CENTER" if cell==CENTER else ""}')
        train_rows.append((ty, cell, med))

# ---- test years: selected vs fixed center vs random, 3 costs ----
def random_sig(sel_sig):
    sig = {}
    for t in sel_sig:
        idx, op, rp = cand[t]
        keep = idx[rp <= 0.50]
        if len(keep): sig[t] = [int(i) for i in keep]
    return sig

ew = np.array([float(np.mean(R[t, main & valid[t] & ~ISST[t-1] & (Cf[t-1] >= 3)])) for t in range(S, E)])
ewy = yrs[S:E]
print(f'EW842 mainboard_eqw term={np.prod(1+ew):.4f} seg21-23={np.prod(1+ew[ewy<=2023]):.4f} seg24-26={np.prod(1+ew[ewy>=2024]):.4f}')

results = {}  # (kind, cost) -> {year: runs}
for ty in TEST_YEARS:
    sel_sig = build(selected[ty], {ty})
    fix_sig = build(CENTER, {ty})
    rnd_sig = random_sig(sel_sig)
    print(f'TEST842 year={ty} selected_signals={sum(len(v) for v in sel_sig.values())} '
          f'selected_days={len(sel_sig)} fixed_signals={sum(len(v) for v in fix_sig.values())} '
          f'fixed_days={len(fix_sig)} ew_year={np.prod(1+ew[ewy==ty]):.4f}')
    for kind, sig in (('selected', sel_sig), ('fixed', fix_sig), ('random', rnd_sig)):
        for cost in (0.0025, 0.005, 0.01):
            runs = run(sig, cost)
            results.setdefault((kind, cost), {})[ty] = runs
            terms = np.array([r['term'] for r in runs])
            print(f'TEST842 year={ty} kind={kind} cost={cost:.3%} med={np.median(terms):.4f} '
                  f'p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} '
                  f'trades_med={int(np.median([len(r["trades"]) for r in runs]))} '
                  f'deferred_med={float(np.median([sum(t["deferred"] for t in r["trades"]) for r in runs])):.1f}')

# spliced OOS (same seed index multiplied across test years)
for kind in ('selected', 'fixed', 'random'):
    for cost in (0.0025, 0.005, 0.01):
        spliced = np.array([np.prod([results[(kind, cost)][ty][sd]['term']
                                      for ty in TEST_YEARS]) for sd in range(30)])
        print(f'SPLICE842 kind={kind} cost={cost:.3%} med={np.median(spliced):.4f} '
              f'p10={np.percentile(spliced,10):.4f} p90={np.percentile(spliced,90):.4f} '
              f'seeds_gt1={int((spliced>1).sum())}/30')
# spliced max drawdown, median seed (by spliced terminal at 0.5%), selected+fixed
for kind in ('selected', 'fixed'):
    spliced = np.array([np.prod([results[(kind, 0.005)][ty][sd]['term']
                                  for ty in TEST_YEARS]) for sd in range(30)])
    msd = int(np.argsort(spliced)[15])
    curve = [1.0]; eq = 1.0; ntr = 0
    for ty in TEST_YEARS:
        for tr in results[(kind, 0.005)][ty][msd]['trades']:
            eq *= 1+tr['f']*(tr['r']-0.005); curve.append(eq); ntr += 1
    cv = np.array(curve); dd = float(np.min(cv/np.maximum.accumulate(cv)-1))
    print(f'DD842 kind={kind} median_seed={msd} spliced_term={spliced[msd]:.4f} '
          f'maxdd={dd:.4f} trades={ntr}')
    # yearly terminals of median seed + weekly log factors
    for ty in TEST_YEARS:
        print(f'  MEDSEED842 kind={kind} year={ty} term={results[(kind,0.005)][ty][msd]["term"]:.4f} '
              f'trades={len(results[(kind,0.005)][ty][msd]["trades"])}')

# event layer selected OOS pooled + weekly t; fixed center full-period anchor
def event_stats(sig_by_year, label):
    evs = []
    for ty, sig in sig_by_year.items():
        for t in sorted(sig):
            for i in sig[t]:
                x = exit_day(t, i)
                if x and x > t and np.isfinite(O[t,i]):
                    evs.append((t, float(C[x,i]/O[t,i]-1)))
    r = np.array([v for _, v in evs]); wk = {}
    for t, v in evs:
        y, w, _ = date.fromisoformat(days[t]).isocalendar(); wk.setdefault((y, w), []).append(v)
    wm = np.array([np.mean(v) for v in wk.values()])
    print(f'EVENT842 {label} n={len(r)} mean={r.mean():.4f} median={np.median(r):.4f} '
          f'win={np.mean(r>0):.3f} weekly_n={len(wm)} '
          f'weekly_t={wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm))):.2f}')
    return evs

event_stats({ty: build(selected[ty], {ty}) for ty in TEST_YEARS}, 'selected_OOS_2024-26')
event_stats({ty: build(CENTER, {ty}) for ty in TEST_YEARS}, 'fixed_OOS_2024-26')
for ty in TEST_YEARS:
    event_stats({ty: build(selected[ty], {ty})}, f'selected_{ty}')
    event_stats({ty: build(CENTER, {ty})}, f'fixed_{ty}')

# fixed center full period anchors (831 reproduction) + two segments
fix_all = build(CENTER, set(range(2021, 2027)))
for cost in (0.0025, 0.005, 0.01):
    runs = run(fix_all, cost)
    terms = np.array([r['term'] for r in runs])
    seg = {}
    for nm, m in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
        seg[nm] = float(np.nanmedian([float(np.prod(
            [1+t['f']*(t['r']-cost) for t in r['trades'] if m(t['yr'])] or [np.nan]))
            for r in runs]))
    dds = []
    for r in runs:
        cv = np.array(r['curve']); dds.append(float(np.min(cv/np.maximum.accumulate(cv)-1)))
    yr = {y: round(float(np.nanmedian([float(np.prod(
        [1+t['f']*(t['r']-cost) for t in r['trades'] if t['yr'] == y] or [np.nan]))
        for r in runs])), 4) for y in range(2021, 2027)}
    print(f'ANCHOR842 fixed_center_full cost={cost:.3%} med={np.median(terms):.4f} '
          f'p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} '
          f'dd_median30={np.median(dds):.4f} seg21-23={seg["21-23"]:.4f} seg24-26={seg["24-26"]:.4f} '
          f'yr={json.dumps(yr)}')

# weekly diff t: selected median-seed weekly log factor vs random median-seed
# and vs EW weekly log, paired on weeks where selected traded (OOS pooled)
def weekly_log(trades_by_year, cost=0.005):
    wk = {}
    for ty, trades in trades_by_year.items():
        for tr in trades:
            y, w, _ = date.fromisoformat(days[tr['en']]).isocalendar()
            wk[(y, w)] = wk.get((y, w), 0.0) + np.log(1+tr['f']*(tr['r']-cost))
    return wk

spliced = np.array([np.prod([results[('selected', 0.005)][ty][sd]['term']
                              for ty in TEST_YEARS]) for sd in range(30)])
msd_sel = int(np.argsort(spliced)[15])
spliced_r = np.array([np.prod([results[('random', 0.005)][ty][sd]['term']
                                for ty in TEST_YEARS]) for sd in range(30)])
msd_rnd = int(np.argsort(spliced_r)[15])
wk_sel = weekly_log({ty: results[('selected', 0.005)][ty][msd_sel]['trades'] for ty in TEST_YEARS})
wk_rnd = weekly_log({ty: results[('random', 0.005)][ty][msd_rnd]['trades'] for ty in TEST_YEARS})
ew_wk = {}
for j, t in enumerate(range(S, E)):
    if yrs[t] in TEST_YEARS:
        y, w, _ = date.fromisoformat(days[t]).isocalendar()
        ew_wk[(y, w)] = ew_wk.get((y, w), 0.0) + np.log(1+ew[j])
for label, other in (('random', wk_rnd), ('ew', ew_wk)):
    keys = sorted(wk_sel)
    diff = np.array([wk_sel[k] - other.get(k, 0.0) for k in keys])
    tstat = diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))) if len(diff) > 1 else float('nan')
    print(f'DIFF842 selected_vs_{label} weeks={len(keys)} mean_weekly_logdiff={diff.mean():.4f} t={tstat:.2f} '
          f'(median seeds sel={msd_sel} rnd={msd_rnd}, paired on selected-traded weeks)')

print('TRIALS842 grid_prefixed=9cells_per_window windows=3 train_evals=27 '
      'test_evals=3years_x3kinds_x3costs=27 anchor_evals=3 total_evals=57 '
      'selection=train_terminal_median_0.5pct no_grid_change_after_run=1')
print('NOTE842 paper only; rolling OOS on v2 panel, first test year 2024 (panel starts 2020-09-28); '
      'differs from item117 9y panel test 2021-2026')
print('DONE842')
