#!/usr/bin/env python3
"""2001: 117(W4) main params +-20% neighbourhood. OAT 5 levels x 6 params
+ 2D rp_thr x band-depth-scale 5x5. No optimum selection.
Base (117 fixed / 118 centre): rp60<=0.5, open/prevclose in [0.96,0.97],
signal t-1 limit-up >=9.5% & t-2 not, price>=3, PIT non-ST, main board,
entry t open, exit en+1 close (defer missing/limit-down), 1万 100股 lot,
two-pass, 30 seeds, T+1 executable. Entry 2021-01-04..2026-11-30.
Band params varied via low-open depth (lo depth 4%, hi depth 3%) +-20%,
since +-20% on 0.96 itself is meaningless. Hold=1d discrete: +-20% <1d,
not varied (118 already did hold 1/2/3)."""
import json, math
from datetime import date
import numpy as np
import pandas as pd

CACHE = '/home/hatch/workspace/18w-work/data/cache_full5_v2.npz'
BS = '/home/hatch/workspace/18w-work/bs_aligned_v2.npz'
CAPITAL = 10000.0
COSTS = [0.0025, 0.005, 0.01]
LEVELS = [0.8, 0.9, 1.0, 1.1, 1.2]

d = np.load(CACHE); b = np.load(BS)
O, C, H, L = (d[k].astype(float) for k in 'OCHL')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
T, N = C.shape
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
yrs = np.array([int(x[:4]) for x in days])
t0 = next(i for i, x in enumerate(days) if x >= '2021-01-01')
t1 = next(i for i, x in enumerate(days) if x > '2026-11-30')
print(f'data T={T} N={N} {days[0]}..{days[-1]} main_all={bool(main.all())} '
      f'entry {days[t0]}..{days[t1-1]} t0={t0} t1={t1}')

# rp for each window (rolling H/L incl. t, as engine rp60: H[t-59:t+1])
RP = {}
for w in [48, 54, 60, 66, 72]:
    Hm = pd.DataFrame(H).rolling(w, min_periods=1).max().to_numpy()
    Lm = pd.DataFrame(L).rolling(w, min_periods=1).min().to_numpy()
    with np.errstate(invalid='ignore', divide='ignore'):
        RP[w] = (Cf - Lm) / (Hm - Lm)
        RP[w][:w] = np.nan  # engine: rp defined only t>=w (nanmax over window, suspensions skipped)

def signals(rp_thr=0.5, lo=0.96, hi=0.97, win=60, lu=0.095, pfloor=3.0):
    LU = valid & (R >= lu)
    cand = np.zeros((T, N), bool)
    rp = RP[win]
    cand[2:] = (LU[1:-1] & ~LU[:-2] & valid[1:-1] & ~ISST[1:-1]
                & (Cf[1:-1] >= pfloor) & np.isfinite(rp[1:-1]) & (rp[1:-1] <= rp_thr))
    with np.errstate(invalid='ignore', divide='ignore'):
        op = O / np.vstack([np.full((1, N), np.nan), Cf[:-1]])
    keep = cand & (op >= lo) & (op <= hi)
    sig = {}
    for t in range(t0, t1):
        idx = np.where(keep[t])[0]
        if len(idx): sig[t] = [int(i) for i in idx]
    return sig

def exit_day(en, i):
    x = en + 1
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

def lot_frac(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(CAPITAL // (p*100)) * 100
    return sh*p/CAPITAL if sh > 0 else 0.0

def run(sig, pool=None):
    """30 seeds; pool given -> random control (seed offset 1000)."""
    runs = []
    for sd in range(30):
        rng = np.random.default_rng(sd + (1000 if pool else 0))
        tl, free = [], t0
        for en in sorted(sig):
            if en < free: continue
            src = pool.get(en, []) if pool else sig[en]
            idx = [i for i in src if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng.choice(idx)); x = exit_day(en, i)
            if x is None or x <= en: continue
            tl.append((en, x, i)); free = x + 1
        taken, free2 = [], t0
        for en, x, i in tl:
            if en < free2: continue
            f = lot_frac(O[en, i])
            if f <= 0: continue
            taken.append(dict(en=en, ex=x, i=i, sym=syms[i], entry_date=days[en],
                              exit_date=days[x], r=float(C[x, i]/O[en, i]-1),
                              f=float(f), yr=int(yrs[en])))
            free2 = x + 1
        runs.append(dict(seed=sd, trades=taken))
    return runs

def term(trades, cost):
    eq = 1.0
    for t in trades: eq *= 1 + t['f']*(t['r']-cost)
    return eq

def summarize(runs):
    out = {}
    for cost in COSTS:
        terms = np.array([term(r['trades'], cost) for r in runs])
        out[str(cost)] = dict(median=round(float(np.median(terms)), 4),
                              p10=round(float(np.percentile(terms, 10)), 4),
                              p90=round(float(np.percentile(terms, 90)), 4))
    terms = np.array([term(r['trades'], 0.005) for r in runs])
    mrun = runs[int(np.argsort(terms)[len(terms)//2])]
    eq = peak = 1.0; mdd = 0.0
    for t in mrun['trades']:
        eq *= 1 + t['f']*(t['r']-0.005); peak = max(peak, eq); mdd = min(mdd, eq/peak-1)
    def seg(years):
        vals = []
        for r in runs:
            fac = [1+t['f']*(t['r']-0.005) for t in r['trades'] if t['yr'] in years]
            vals.append(float(np.prod(fac)) if fac else 1.0)
        return round(float(np.median(vals)), 4)
    out.update(n_trades_median=int(np.median([len(r['trades']) for r in runs])),
               median_seed=mrun['seed'], mdd_median_seed=round(float(mdd), 4),
               seg_21_23=seg({2021, 2022, 2023}), seg_24_26=seg({2024, 2025, 2026}),
               per_year={str(y): seg({y}) for y in range(2021, 2027)})
    return out, mrun

def event_stats(sig):
    ev = []
    for en, idxs in sig.items():
        for i in idxs:
            x = exit_day(en, i)
            if x is not None and np.isfinite(O[en, i]):
                ev.append(float(C[x, i]/O[en, i]-1))
    ev = np.array(ev)
    if len(ev) < 2: return dict(n=int(len(ev)))
    return dict(n=int(len(ev)), mean=round(float(ev.mean()), 4),
                t=round(float(ev.mean()/(ev.std(ddof=1)/np.sqrt(len(ev)))), 2))

cache = {}
def cell(**kw):
    key = tuple(sorted(kw.items()))
    if key not in cache:
        sig = signals(**kw); runs = run(sig); s, mrun = summarize(runs)
        s.update(params=kw, n_signals=int(sum(len(v) for v in sig.values())),
                 n_sig_days=len(sig), event=event_stats(sig))
        cache[key] = (s, sig, runs)
    return cache[key]

BASE = dict(rp_thr=0.5, lo=0.96, hi=0.97, win=60, lu=0.095, pfloor=3.0)
base, base_sig, base_runs = cell(**BASE)
print('BASE', json.dumps(base, ensure_ascii=False))

# OAT grids: param -> [(label, kwargs)]
def oat():
    g = {}
    g['rp_thr'] = [(f'{0.5*s:.2f}', dict(BASE, rp_thr=round(0.5*s, 4))) for s in LEVELS]
    g['lo_depth'] = [(f'lo={1-0.04*s:.3f}', dict(BASE, lo=round(1-0.04*s, 4))) for s in LEVELS]
    g['hi_depth'] = [(f'hi={1-0.03*s:.3f}', dict(BASE, hi=round(1-0.03*s, 4))) for s in LEVELS]
    g['rp_window'] = [(f'{int(60*s)}', dict(BASE, win=int(60*s))) for s in LEVELS]
    g['lu_thr'] = [(f'{0.095*s*100:.2f}%', dict(BASE, lu=round(0.095*s, 5))) for s in LEVELS]
    g['price_floor'] = [(f'{3*s:.1f}', dict(BASE, pfloor=round(3*s, 2))) for s in LEVELS]
    return g

print('\n== OAT heat table: terminal median (p10) @0.5%, n_signals, event mean ==')
oat_res = {}
for param, items in oat().items():
    rows = []
    for (lab, kw), s in zip(items, LEVELS):
        c, _, _ = cell(**kw); rows.append((lab, s, c))
        print(f"{param:12s} x{s:.1f} {lab:10s} med={c['0.005']['median']:.4f} "
              f"p10={c['0.005']['p10']:.4f} p90={c['0.005']['p90']:.4f} "
              f"med025={c['0.0025']['median']:.4f} med10={c['0.01']['median']:.4f} "
              f"nsig={c['n_signals']} ntr={c['n_trades_median']} mdd={c['mdd_median_seed']:.4f} "
              f"seg={c['seg_21_23']}/{c['seg_24_26']} ev={c['event']}")
    oat_res[param] = rows
    # stable interval: contiguous around centre with median>=1 (and >=0.5*base)
    for thr_name, thr in [('>=1', 1.0), ('>=0.5*base', 0.5*base['0.005']['median'])]:
        ok = [r[2]['0.005']['median'] >= thr for r in rows]
        lo_i = hi_i = 2
        while lo_i > 0 and ok[lo_i-1]: lo_i -= 1
        while hi_i < 4 and ok[hi_i+1]: hi_i += 1
        print(f'  stable[{param}] thr {thr_name}({thr:.4f}): x{LEVELS[lo_i]:.1f}..x{LEVELS[hi_i]:.1f} '
              f'({rows[lo_i][0]}..{rows[hi_i][0]}) ok={ok}')

print('\n== 2D heat: rp_thr(rows) x band-depth-scale(cols), median@0.5% ==')
print('rp\\scale ' + ' '.join(f'x{s:.1f}(lo={1-0.04*s:.3f},hi={1-0.03*s:.3f})' for s in LEVELS))
grid2d = []
for rp in [0.4, 0.45, 0.5, 0.55, 0.6]:
    row = []
    for s in LEVELS:
        c, _, _ = cell(**dict(BASE, rp_thr=rp, lo=round(1-0.04*s, 4), hi=round(1-0.03*s, 4)))
        row.append(c)
    grid2d.append(row)
    print(f'rp={rp:.2f} ' + ' '.join(f"{c['0.005']['median']:.4f}(n{c['n_signals']})" for c in row))
flat = [c for row in grid2d for c in row]
meds = np.array([c['0.005']['median'] for c in flat])
print(f"2D cells={len(flat)} median_of_cells={np.median(meds):.4f} cells>=1:{int((meds>=1).sum())}/25 "
      f"cells>=0.5*base:{int((meds>=0.5*base['0.005']['median']).sum())}/25 "
      f"min={meds.min():.4f} max={meds.max():.4f} (max NOT selected)")

# controls for base: EW + random
pool = {}
for t in range(t0, t1):
    U = np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3))[0]
    pool[t] = [int(i) for i in U]
rand_runs = run(base_sig, pool=pool); rand_s, _ = summarize(rand_runs)
ew_fac, ew_daily = 1.0, {}
for t in range(t0, t1):
    m = main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) & valid[t]
    r = float(np.mean(R[t, m])) if m.sum() else 0.0
    ew_daily[t] = r; ew_fac *= 1 + r
print(f"\nCONTROL base random@0.5% median={rand_s['0.005']['median']} EW(no cost)={ew_fac:.4f}")

def weekly(trades):
    out = {}
    for t in trades:
        y, m, dd = map(int, t['entry_date'].split('-'))
        k = date(y, m, dd).isocalendar()[:2]
        out[k] = out.get(k, 0.0) + math.log(max(1e-12, 1+t['f']*(t['r']-0.005)))
    return out
def med_run(runs):
    terms = np.array([term(r['trades'], 0.005) for r in runs])
    return runs[int(np.argsort(terms)[len(terms)//2])]
A = weekly(med_run(base_runs)['trades']); B = weekly(med_run(rand_runs)['trades'])
E = {}
for t, r in ew_daily.items():
    y, m, dd = map(int, days[t].split('-')); k = date(y, m, dd).isocalendar()[:2]
    E[k] = E.get(k, 0.0) + math.log1p(r)
for name, X in [('vs_random', B), ('vs_EW', E)]:
    ks = sorted(set(A) & set(X)); diff = np.array([A[k]-X[k] for k in ks])
    print(f'weekly {name}: weeks={len(ks)} mean_diff={diff.mean():.4f} '
          f't={diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))):.2f}')
print(f'base weeks={len(A)}')

n_unique = len(cache)
print(f'\nTRIALS unique_grid_cells={n_unique} (OAT 6x5=30 incl base repeated, 2D 5x5=25, dedup) '
      f'x3 costs derived from same trades; +1 random control; seeds=30/cell')
print('checks: base reproduces 118 centre? med 3.7996 p10 2.8857 nsig 247 seg 2.6825/1.3892')
