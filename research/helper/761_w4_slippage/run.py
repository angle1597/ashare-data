#!/usr/bin/env python3
"""761 W4 slippage sensitivity. Paper only, no orders, no new parameter search.
W4 (44_w4_executability.py exact): LU at t-1, no LU at t-2, main board,
point-in-time non-ST at t-1, close>=3, rp60<=0.5; entry day t open in
[0.96,0.97] x prev close; buy at open, sell at next trading day close
(deferred past suspension/limit-down close, as 44). Single stock, 10k,
100-share lot, two-pass selection, 30 seeds (paired across scenarios).
Slippage: buy price = open*(1+slip), sell price = exit_close*(1-slip),
slip per side in {0,0.2,0.5,1}%; round-trip cost in {0,0.25,0.5,1}%
subtracted as in 44: factor = 1 + f*(r_slipped - cost).
Strict variant: additionally no LU at t-3 (task wording 'prior 2 days').
Data: cache_full5_v2.npz + bs_aligned_v2.npz (44 caliber, derived from
daily_bs.parquet; parquet probe in report). Env W4_DATA_DIR overrides dir.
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
print(f'DATA761 cache {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())}')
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

def exit_day(en, i):
    x = en+1
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

def lot_frac(price):
    if not np.isfinite(price) or price <= 0: return 0.0
    sh = int(CAP//(price*100))*100
    return sh*price/CAP if sh > 0 else 0.0

def build(strict=False):
    sig, pool, n_cand = {}, {}, 0
    for t in range(S+1, E):
        cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                        & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
        if strict:
            cand = cand[~LU[t-3, cand]]
        n_cand += len(cand)
        if len(cand):
            op = O[t, cand]/Cf[t-1, cand]
            keep = cand[(op >= 0.96) & (op <= 0.97)]
            if len(keep): sig[t] = [int(i) for i in keep]
        pool[t] = [int(i) for i in np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3))[0]]
    return sig, pool, n_cand

def run(sig, slip=0.0, cost=0.005, seeds=range(30), seed0=0, lo=None, hi=None, entry_days=None):
    lo = S if lo is None else lo; hi = E if hi is None else hi
    out = []
    for sd in seeds:
        rng = np.random.default_rng(seed0+sd); tl = []; free = lo
        for en in sorted(entry_days if entry_days is not None else sig):
            if en < lo or en >= hi or en < free: continue
            idx = [i for i in sig[en] if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng.choice(idx)); x = exit_day(en, i)
            if x is None or x <= en: continue
            tl.append((en, x, i)); free = x+1
        trades, free2 = [], lo
        for en, x, i in tl:
            if en < free2: continue
            bp = O[en, i]*(1+slip); f = lot_frac(bp)
            if f <= 0: continue
            r = C[x, i]*(1-slip)/bp-1
            trades.append(dict(en=en, x=x, i=i, r=float(r), f=float(f), yr=int(yrs[en])))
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

sig, pool, n_cand = build(False)
print(f'FUNNEL761 cand={n_cand} signal_days={len(sig)} signals={sum(len(v) for v in sig.values())} window={days[S]}..{days[E]}')
# event level (seed-free), gross and slipped
ev = []
for en, idxs in sig.items():
    for i in idxs:
        x = exit_day(en, i)
        if x and x > en: ev.append((en, float(C[x, i]/O[en, i]-1)))
evr = np.array([r for _, r in ev])
print(f'EVENT761 n={len(evr)} mean={evr.mean():.4f} median={np.median(evr):.4f} win={np.mean(evr>0):.3f}')
for slip in (0.0, 0.002, 0.005, 0.01):
    sr = (1+evr)*(1-slip)/(1+slip)-1
    wk = {}
    for (en, _), r in zip(ev, sr):
        y, w, _ = date.fromisoformat(days[en]).isocalendar(); wk.setdefault((y, w), []).append(r)
    wm = np.array([np.mean(v) for v in wk.values()])
    tstat = wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm)))
    print(f'EVSLIP761 slip={slip:.3%} mean={sr.mean():.4f} median={np.median(sr):.4f} win={np.mean(sr>0):.3f} weekly_n={len(wm)} weekly_mean={wm.mean():.4f} weekly_t={tstat:.2f}')
# main grid: slip x cost (paired seeds)
base_terms = None
for slip in (0.0, 0.002, 0.005, 0.01):
    for cost in (0.0, 0.0025, 0.005, 0.01):
        if slip > 0 and cost not in (0.0, 0.005): continue
        s = summ(run(sig, slip, cost), cost)
        if slip == 0 and cost == 0.005: base_terms = s['terms']
        decay = '' if base_terms is None else f" vs_base_med={s['med']/np.median(base_terms):.4f}"
        print(f"GRID761 slip={slip:.3%} cost={cost:.3%} med={s['med']:.4f} p10={s['p10']:.4f} p90={s['p90']:.4f} "
              f"dd_medseed={s['dd_medseed']:.4f} seg21-23={s['seg']['21-23']:.4f} seg24-26={s['seg']['24-26']:.4f} "
              f"ntr={s['ntr']} yr={json.dumps(s['yr'])}{decay}")
# one-side decomposition at event level
for slip in (0.002, 0.005, 0.01):
    buy = (1+evr)/(1+slip)-1; sell = (1+evr)*(1-slip)-1
    print(f'ONESIDE761 slip={slip:.3%} buy_only_mean={buy.mean():.4f} sell_only_mean={sell.mean():.4f} both_mean={((1+evr)*(1-slip)/(1+slip)-1).mean():.4f}')
# controls: main-board equal weight (daily rebal) + random same-days, paired-seed diff t
ew = []
for t in range(S, E):
    m = main & valid[t] & ~ISST[t-1] & (Cf[t-1] >= 3)
    ew.append(float(np.mean(R[t, m])))
ew = np.array(ew); ew_yrs = yrs[S:E]
print(f"EW761 mainboard_eqw_dailyrebal term={np.prod(1+ew):.4f} seg21-23={np.prod(1+ew[ew_yrs<=2023]):.4f} seg24-26={np.prod(1+ew[ew_yrs>=2024]):.4f} "
      f"yr={json.dumps({int(y): round(float(np.prod(1+ew[ew_yrs==y])),4) for y in range(2021,2027)})}")
for slip, cost in ((0.0, 0.005), (0.005, 0.005), (0.01, 0.005)):
    w4 = summ(run(sig, slip, cost), cost)
    rc = summ(run(pool, slip, cost, seed0=1000, entry_days=list(sig)), cost)
    diff = w4['terms']-rc['terms']
    tstat = diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff)))
    print(f"CTRL761 slip={slip:.3%} cost={cost:.3%} w4_med={w4['med']:.4f} rand_med={rc['med']:.4f} rand_p10={rc['p10']:.4f} diff_med={w4['med']-rc['med']:.4f} paired_seed_diff_t={tstat:.2f} (30 seeds, not independent samples)")
# rolling 24m windows step 12m, frozen rule (no refit = pseudo-OOS by construction)
for a in range(2021, 2025):
    lo, hi = didx[f'{a}-01-04'] if f'{a}-01-04' in didx else next(i for i in range(S, E) if yrs[i] == a), \
             next((i for i in range(S, E) if yrs[i] == a+2), E)
    r0 = summ(run(sig, 0.0, 0.005, lo=lo, hi=hi), 0.005)
    r5 = summ(run(sig, 0.005, 0.005, lo=lo, hi=hi), 0.005)
    print(f"ROLL761 {days[lo]}..{days[hi-1]} slip0_cost0.5 med={r0['med']:.4f} p10={r0['p10']:.4f} ntr={r0['ntr']} | slip0.5_cost0.5 med={r5['med']:.4f} p10={r5['p10']:.4f}")
# strict variant (no LU t-2 AND t-3)
sig2, _, nc2 = build(True)
print(f'STRICT761 cand={nc2} signal_days={len(sig2)} signals={sum(len(v) for v in sig2.values())}')
for slip, cost in ((0.0, 0.005), (0.002, 0.005), (0.005, 0.005), (0.01, 0.005)):
    s = summ(run(sig2, slip, cost), cost)
    print(f"STRICT761 slip={slip:.3%} cost={cost:.3%} med={s['med']:.4f} p10={s['p10']:.4f} p90={s['p90']:.4f} seg21-23={s['seg']['21-23']:.4f} seg24-26={s['seg']['24-26']:.4f} ntr={s['ntr']}")
print('TRIALS761 grids: slip4 x cost(0/0.5)+cost_tiers2 extra + strict4 + roll4x2 + ctrl3; no parameter search, W4 frozen from 44')
print('NOTE761 paper only; slippage is assumed deviation, not measured fills; auction fillability unverified')
print('DONE761')
