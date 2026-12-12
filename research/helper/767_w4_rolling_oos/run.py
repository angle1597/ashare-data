#!/usr/bin/env python3
"""767 W4 rolling 36m-train/6m-test windows. Paper only, no orders.
W4 frozen exactly as 761/44: LU at t-1 (R>=9.5%), no LU at t-2, main board,
point-in-time non-ST at t-1, close>=3, rp60<=0.5; entry day t open in
[0.96,0.97] x prev close; buy at open, sell next trading day close
(deferred past suspension/limit-down close). Single stock, 10k, 100-share
lot, two-pass selection, 30 seeds paired. Costs {0.25,0.5,1}% round-trip,
factor = 1 + f*(r - cost).
Rolling: 36-month train / 6-month test, step 6 months, calendar anchored
2021-01-04. Rule FULLY frozen: NO parameter re-estimation in any train
window (train stats are descriptive对照 only). Parameters were selected
having seen the full sample, so this is NOT true out-of-sample; true OOS
starts at the 2026-12-12 freeze date. Complete test windows only in the
main stitch; trailing partial window reported separately, labelled.
Data: cache_full5_v2.npz + bs_aligned_v2.npz. Env W4_DATA_DIR overrides.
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
print(f'DATA767 cache {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())}')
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

def build():
    sig, pool, n_cand = {}, {}, 0
    for t in range(S+1, E):
        cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                        & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
        n_cand += len(cand)
        if len(cand):
            op = O[t, cand]/Cf[t-1, cand]
            keep = cand[(op >= 0.96) & (op <= 0.97)]
            if len(keep): sig[t] = [int(i) for i in keep]
        pool[t] = [int(i) for i in np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3))[0]]
    return sig, pool, n_cand

def run(sig, cost=0.005, seeds=range(30), seed0=0, lo=None, hi=None, entry_days=None):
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
            f = lot_frac(O[en, i])
            if f <= 0: continue
            r = C[x, i]/O[en, i]-1
            trades.append(dict(en=en, x=x, i=i, r=float(r), f=float(f), yr=int(yrs[en])))
            free2 = x+1
        eq, curve = 1.0, [1.0]
        for tr in trades:
            eq *= 1+tr['f']*(tr['r']-cost); curve.append(eq)
        out.append(dict(term=eq, trades=trades, curve=curve))
    return out

def dd_of(curve):
    c = np.array(curve, dtype=float)
    return float(np.min(c/np.maximum.accumulate(c)-1))

def summ(runs, cost):
    terms = np.array([r['term'] for r in runs])
    med = runs[int(np.argsort(terms)[len(terms)//2])]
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
                p90=float(np.percentile(terms, 90)), dd_medseed=dd_of(med['curve']),
                dd_med=float(np.median([dd_of(r['curve']) for r in runs])),
                seg=seg, yr=yr, ntr=int(np.median([len(r['trades']) for r in runs])),
                ntr_lo=int(np.min([len(r['trades']) for r in runs])),
                ntr_hi=int(np.max([len(r['trades']) for r in runs])), terms=terms)

sig, pool, n_cand = build()
print(f'FUNNEL767 cand={n_cand} signal_days={len(sig)} signals={sum(len(v) for v in sig.values())} window={days[S]}..{days[E]}')
ev = []
for en, idxs in sig.items():
    for i in idxs:
        x = exit_day(en, i)
        if x and x > en: ev.append((en, float(C[x, i]/O[en, i]-1)))
evr = np.array([r for _, r in ev])
print(f'EVENT767 n={len(evr)} mean={evr.mean():.4f} median={np.median(evr):.4f} win={np.mean(evr>0):.3f}')
for cost in (0.0025, 0.005, 0.01):
    wk = {}
    for (en, _), r in zip(ev, evr-cost):
        y, w, _ = date.fromisoformat(days[en]).isocalendar(); wk.setdefault((y, w), []).append(r)
    wm = np.array([np.mean(v) for v in wk.values()])
    tstat = wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm)))
    print(f'EVWEEK767 cost={cost:.3%} net_mean={np.mean(evr-cost):.4f} weekly_n={len(wm)} weekly_mean={wm.mean():.4f} weekly_t={tstat:.2f}')

# full-sample baseline, cost three tiers (anchor: cost0.5 med must = 3.7996)
for cost in (0.0025, 0.005, 0.01):
    s = summ(run(sig, cost), cost)
    print(f"FULL767 cost={cost:.3%} med={s['med']:.4f} p10={s['p10']:.4f} p90={s['p90']:.4f} "
          f"dd_medseed={s['dd_medseed']:.4f} dd_med={s['dd_med']:.4f} seg21-23={s['seg']['21-23']:.4f} "
          f"seg24-26={s['seg']['24-26']:.4f} ntr={s['ntr']} yr={json.dumps(s['yr'])}")

# controls
ew = []
for t in range(S, E):
    m = main & valid[t] & ~ISST[t-1] & (Cf[t-1] >= 3)
    ew.append(float(np.mean(R[t, m])))
ew = np.array(ew); ew_yrs = yrs[S:E]
print(f"EW767 mainboard_eqw_dailyrebal term={np.prod(1+ew):.4f} seg21-23={np.prod(1+ew[ew_yrs<=2023]):.4f} seg24-26={np.prod(1+ew[ew_yrs>=2024]):.4f} "
      f"yr={json.dumps({int(y): round(float(np.prod(1+ew[ew_yrs==y])),4) for y in range(2021,2027)})}")
for cost in (0.0025, 0.005, 0.01):
    w4 = summ(run(sig, cost), cost)
    rc = summ(run(pool, cost, seed0=1000, entry_days=list(sig)), cost)
    diff = w4['terms']-rc['terms']
    tstat = diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff)))
    print(f"CTRL767 cost={cost:.3%} w4_med={w4['med']:.4f} rand_med={rc['med']:.4f} rand_p10={rc['p10']:.4f} diff_med={w4['med']-rc['med']:.4f} paired_seed_diff_t={tstat:.2f} (30 seeds, not independent samples)")

# ---- rolling 36m train / 6m test, step 6m, frozen rule, NO refit ----
def idx_on_or_after(datestr):
    for i in range(S, T):
        if days[i] >= datestr: return i
    return T

def add_months(y, m, k):
    m2 = m-1+k; return y+m2//12, m2%12+1

def ev_stats(lo, hi):
    rr = np.array([r for en, r in ev if lo <= en < hi])
    if len(rr) == 0: return 0, float('nan'), float('nan'), float('nan')
    return len(rr), float(rr.mean()), float(np.median(rr)), float(np.mean(rr > 0))

# anchor train start 2021-01-04; window k: train [anchor+6k, anchor+6k+36m),
# test [anchor+6k+36m, anchor+6k+42m). Complete iff test end date <= 2026-11-30.
windows = []
k = 0
while True:
    ty, tm = add_months(2021, 1, 6*k)          # train start (day=04)
    sy, sm = add_months(2021, 1, 6*k+36)       # test start
    ey, em = add_months(2021, 1, 6*k+42)       # test end (exclusive)
    tr_lo = idx_on_or_after(f'{ty:04d}-{tm:02d}-04')
    te_lo = idx_on_or_after(f'{sy:04d}-{sm:02d}-04')
    te_hi = min(idx_on_or_after(f'{ey:04d}-{em:02d}-04'), E)
    if te_lo >= E: break
    complete = f'{ey:04d}-{em:02d}-04' <= '2026-11-30'
    windows.append(dict(k=k+1, tr_lo=tr_lo, te_lo=te_lo, te_hi=te_hi, complete=complete,
                        tr_label=f'{ty:04d}-{tm:02d}..{sy:04d}-{sm:02d}',
                        te_label=f'{sy:04d}-{sm:02d}..{ey:04d}-{em:02d}'))
    k += 1
n_complete = sum(w['complete'] for w in windows)
print(f'WINDOWS767 total={len(windows)} complete={n_complete} partial={len(windows)-n_complete} '
      f'(36m train/6m test step6m anchor2021-01-04; complete=test end<=2026-11-30)')

test_runs_by_cost = {c: [] for c in (0.0025, 0.005, 0.01)}   # complete windows only
for w in windows:
    n_tr_ev, tr_ev_mean, tr_ev_med, tr_ev_win = ev_stats(w['tr_lo'], w['te_lo'])
    n_te_ev, te_ev_mean, te_ev_med, te_ev_win = ev_stats(w['te_lo'], w['te_hi'])
    tag = 'complete' if w['complete'] else 'PARTIAL_truncated_at_2026-11-30'
    line = (f"WIN767 w{w['k']} {tag} train={days[w['tr_lo']]}..{days[w['te_lo']-1]} "
            f"test={days[w['te_lo']]}..{days[w['te_hi']-1]} "
            f"train_ev_n={n_tr_ev} train_ev_mean={tr_ev_mean:.4f} train_ev_med={tr_ev_med:.4f} train_ev_win={tr_ev_win:.3f} "
            f"test_ev_n={n_te_ev} test_ev_mean={te_ev_mean:.4f} test_ev_med={te_ev_med:.4f} test_ev_win={te_ev_win:.3f}")
    print(line)
    for cost in (0.0025, 0.005, 0.01):
        tr = summ(run(sig, cost, lo=w['tr_lo'], hi=w['te_lo']), cost)
        te_runs = run(sig, cost, lo=w['te_lo'], hi=w['te_hi'])
        te = summ(te_runs, cost)
        if w['complete']: test_runs_by_cost[cost].append(te_runs)
        print(f"  WIN767 w{w['k']} cost={cost:.3%} train_med={tr['med']:.4f} train_p10={tr['p10']:.4f} train_ntr={tr['ntr']} "
              f"| test_med={te['med']:.4f} test_p10={te['p10']:.4f} test_p90={te['p90']:.4f} "
              f"test_ntr={te['ntr']}({te['ntr_lo']}-{te['ntr_hi']}) test_dd_medseed={te['dd_medseed']:.4f} test_dd_med={te['dd_med']:.4f}")

# stitched complete test windows: per seed, chain window curves in order
for cost in (0.0025, 0.005, 0.01):
    per_window = test_runs_by_cost[cost]
    stitched = []
    for sd in range(30):
        eq, curve, ntr = 1.0, [1.0], 0
        for te_runs in per_window:
            r = te_runs[sd]
            for v in r['curve'][1:]:
                curve.append(eq*v)
            eq *= r['term']; ntr += len(r['trades'])
        stitched.append(dict(term=eq, curve=curve, ntr=ntr))
    terms = np.array([s['term'] for s in stitched])
    med = stitched[int(np.argsort(terms)[15])]
    print(f"STITCH767 cost={cost:.3%} windows={len(per_window)} test_span={days[windows[0]['te_lo']]}..{days[windows[n_complete-1]['te_hi']-1]} "
          f"med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} "
          f"dd_medseed={dd_of(med['curve']):.4f} dd_med={np.median([dd_of(s['curve']) for s in stitched]):.4f} "
          f"ntr_med={int(np.median([s['ntr'] for s in stitched]))} "
          f"win_meds={[round(float(np.median([r['term'] for r in pw])),4) for pw in per_window]}")

print('TRIALS767 full3cost + ctrl3 + windows(complete+partial)x(train+test)x3cost + stitch3; '
      'zero parameter search, zero train-window refit, W4 frozen from 44/761')
print('CAVEAT767 parameters were selected having seen the full sample: rolling windows are '
      'pseudo-OOS stability check only, NOT true OOS; true OOS starts 2026-12-12 freeze date')
print('NOTE767 paper only; auction fillability/slippage unverified (see 761)')
print('DONE767')
