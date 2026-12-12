#!/usr/bin/env python3
"""766 W4 yearly + worst-year drawdown. Paper only, no orders, no new search.
Exact 761/44 frozen W4: LU t-1, no LU t-2, main board, PIT non-ST t-1,
close>=3, rp60<=0.5; entry t open in [0.96,0.97]xprev close, buy open,
sell next trading day close (defer suspension/limit-down close).
Single stock 10k, 100-share lot, two-pass, 30 seeds paired across costs
0.25/0.5/1%. Yearly terminal = product of that entry-year trades per seed.
Yearly DD = max drawdown of within-year equity (start 1) per seed.
"""
import os, json, warnings
warnings.filterwarnings('ignore')
import numpy as np
from datetime import date
from collections import defaultdict

BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
d = np.load(f'{BASE}/data/cache_full5_v2.npz')
O, C, H, L = (d[k].astype(float) for k in 'OCHL')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{BASE}/bs_aligned_v2.npz'); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
print(f'DATA766 cache {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())}')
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
COSTS = (0.0025, 0.005, 0.01)

def exit_day(en, i):
    x = en+1
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

def lot_frac(price):
    if not np.isfinite(price) or price <= 0: return 0.0
    sh = int(CAP//(price*100))*100
    return sh*price/CAP if sh > 0 else 0.0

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
print(f'FUNNEL766 cand={n_cand} signal_days={len(sig)} signals={sum(len(v) for v in sig.values())} window={days[S]}..{days[E]}')

def run(sigmap, cost, seeds=range(30), seed0=0, lo=None, hi=None, entry_days=None):
    lo = S if lo is None else lo; hi = E if hi is None else hi
    out = []
    for sd in seeds:
        rng = np.random.default_rng(seed0+sd); tl = []; free = lo
        for en in sorted(entry_days if entry_days is not None else sigmap):
            if en < lo or en >= hi or en < free: continue
            idx = [i for i in sigmap[en] if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng.choice(idx)); x = exit_day(en, i)
            if x is None or x <= en: continue
            tl.append((en, x, i)); free = x+1
        trades, free2 = [], lo
        for en, x, i in tl:
            if en < free2: continue
            bp = O[en, i]; f = lot_frac(bp)
            if f <= 0: continue
            r = C[x, i]/bp-1
            trades.append(dict(en=en, x=x, i=i, r=float(r), f=float(f), yr=int(yrs[en]),
                               fac=float(1+f*(r-cost))))
            free2 = x+1
        eq, curve = 1.0, [1.0]
        for tr in trades:
            eq *= tr['fac']; curve.append(eq)
        out.append(dict(term=eq, trades=trades, curve=curve))
    return out

def dd_of(factors):
    eq, peak, mdd = 1.0, 1.0, 0.0
    for f in factors:
        eq *= f; peak = max(peak, eq); mdd = min(mdd, eq/peak-1)
    return mdd

def pct(a, q): return float(np.percentile(a, q))

# event layer
ev = []
for en, idxs in sig.items():
    for i in idxs:
        x = exit_day(en, i)
        if x and x > en: ev.append((en, i, x, float(C[x, i]/O[en, i]-1)))
evr = np.array([r for *_, r in ev])
weeks = sorted({date.fromisoformat(days[en]).isocalendar()[:2] for en, *_ in ev})
print(f'EVENT766 n={len(evr)} indep_weeks={len(weeks)} signal_days={len(sig)} mean={evr.mean():.4f} median={np.median(evr):.4f} win={np.mean(evr>0):.3f}')
for cost in COSTS:
    wk = defaultdict(list)
    for en, i, x, r in ev:
        wk[date.fromisoformat(days[en]).isocalendar()[:2]].append(r-cost)
    wm = np.array([np.mean(v) for v in wk.values()])
    tstat = wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm)))
    print(f'WEEKLY766 cost={cost:.3%} weekly_n={len(wm)} weekly_mean_net={wm.mean():.4f} weekly_t={tstat:.2f}')
# gross weekly too
wk = defaultdict(list)
for en, i, x, r in ev: wk[date.fromisoformat(days[en]).isocalendar()[:2]].append(r)
wm = np.array([np.mean(v) for v in wk.values()])
print(f"WEEKLY766 gross weekly_n={len(wm)} weekly_mean={wm.mean():.4f} weekly_t={wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm))):.2f}")

runs_by_cost = {}
for cost in COSTS:
    runs = run(sig, cost); runs_by_cost[cost] = runs
    terms = np.array([r['term'] for r in runs])
    med_i = int(np.argsort(terms)[len(terms)//2])
    dds = np.array([dd_of([t['fac'] for t in r['trades']]) for r in runs])
    seg = {}
    for nm, m in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
        vals = [float(np.prod([t['fac'] for t in r['trades'] if m(t['yr'])] or [np.nan])) for r in runs]
        seg[nm] = (float(np.nanmedian(vals)), pct(vals, 10), pct(vals, 90))
    print(f"OVERALL766 cost={cost:.3%} med={np.median(terms):.4f} p10={pct(terms,10):.4f} p90={pct(terms,90):.4f} "
          f"dd_medseed={dds[med_i]:.4f} dd_med={np.median(dds):.4f} dd_p10={pct(dds,10):.4f} dd_p90={pct(dds,90):.4f} "
          f"seg21-23_med={seg['21-23'][0]:.4f} p10={seg['21-23'][1]:.4f} p90={seg['21-23'][2]:.4f} "
          f"seg24-26_med={seg['24-26'][0]:.4f} p10={seg['24-26'][1]:.4f} p90={seg['24-26'][2]:.4f} "
          f"ntr_med={int(np.median([len(r['trades']) for r in runs]))} ntr_min={min(len(r['trades']) for r in runs)} ntr_max={max(len(r['trades']) for r in runs)}")

# yearly table: all costs
for y in range(2021, 2027):
    evy = np.array([r for en, i, x, r in ev if yrs[en] == y])
    wky = len({date.fromisoformat(days[en]).isocalendar()[:2] for en, *_ in ev if yrs[en] == y})
    print(f'YEAR_EV766 year={y} events={len(evy)} indep_weeks={wky} mean_gross={evy.mean():.4f} median_gross={np.median(evy):.4f} win_gross={np.mean(evy>0):.3f} '
          + ' '.join(f'win_net_{c:.3%}={np.mean(evy>c):.3f}' for c in COSTS))
    for cost in COSTS:
        runs = runs_by_cost[cost]
        terms_y, dds_y, ns = [], [], []
        for r in runs:
            tr = [t for t in r['trades'] if t['yr'] == y]
            ns.append(len(tr))
            terms_y.append(float(np.prod([t['fac'] for t in tr])) if tr else np.nan)
            dds_y.append(dd_of([t['fac'] for t in tr]) if tr else np.nan)
        terms_all = np.array([r['term'] for r in runs]); med_i = int(np.argsort(terms_all)[15])
        print(f'YEAR766 year={y} cost={cost:.3%} term_med={np.nanmedian(terms_y):.4f} p10={np.nanpercentile(terms_y,10):.4f} p90={np.nanpercentile(terms_y,90):.4f} '
              f'ntr_med={int(np.median(ns))} ntr_min={min(ns)} ntr_max={max(ns)} '
              f'dd_medseed={dds_y[med_i]:.4f} dd_med={np.nanmedian(dds_y):.4f} dd_p10={np.nanpercentile(dds_y,10):.4f} dd_p90={np.nanpercentile(dds_y,90):.4f} dd_worstseed={np.nanmin(dds_y):.4f}')

# worst year identification at 0.5% (check all costs agree?)
for cost in COSTS:
    runs = runs_by_cost[cost]; meds = {}
    for y in range(2021, 2027):
        vals = [float(np.prod([t['fac'] for t in r['trades'] if t['yr'] == y])) for r in runs]
        meds[y] = float(np.median(vals))
    wy = min(meds, key=meds.get)
    print(f'WORSTYEAR766 cost={cost:.3%} worst_year={wy} med={meds[wy]:.4f} all={json.dumps({k: round(v,4) for k,v in meds.items()})}')
    # worst by yearly DD median
    ddmeds = {}
    for y in range(2021, 2027):
        ddmeds[y] = float(np.median([dd_of([t['fac'] for t in r['trades'] if t['yr'] == y]) for r in runs]))
    print(f'WORSTDDYEAR766 cost={cost:.3%} worst_dd_year={min(ddmeds,key=ddmeds.get)} dd_med={min(ddmeds.values()):.4f} all={json.dumps({k: round(v,4) for k,v in ddmeds.items()})}')

# worst-year path composition: median seed (overall, cost 0.5%), worst year by med term
cost = 0.005; runs = runs_by_cost[cost]
terms = np.array([r['term'] for r in runs]); med_i = int(np.argsort(terms)[15]); med = runs[med_i]
meds = {y: float(np.median([np.prod([t['fac'] for t in r['trades'] if t['yr'] == y]) for r in runs])) for y in range(2021, 2027)}
wy = min(meds, key=meds.get)
tr = [t for t in med['trades'] if t['yr'] == wy]
print(f'WORSTPATH766 year={wy} medseed_idx={med_i} medseed_overall_term={med["term"]:.4f} ntr={len(tr)} year_term_medseed={np.prod([t["fac"] for t in tr]):.4f} year_dd_medseed={dd_of([t["fac"] for t in tr]):.4f}')
# peak-to-trough segment
eqs = [1.0]
for t in tr: eqs.append(eqs[-1]*t['fac'])
peak_i = trough_i = 0; best = 0.0; run_peak = 0
for k in range(1, len(eqs)):
    if eqs[k] > eqs[run_peak]: run_peak = k
    dd = eqs[k]/eqs[run_peak]-1
    if dd < best: best, peak_i, trough_i = dd, run_peak, k
print(f'WORSTPATH766 peak_after_trade={peak_i} trough_after_trade={trough_i} peak_eq={eqs[peak_i]:.4f} trough_eq={eqs[trough_i]:.4f} dd={best:.4f} '
      f'peak_date={days[tr[peak_i-1]["x"]] if peak_i>0 else "start"} trough_date={days[tr[trough_i-1]["x"]] if trough_i>0 else "start"} segment_trades={trough_i-peak_i}')
for k in range(peak_i, trough_i):
    t = tr[k]
    print(f'WORSTSEG766 k={k+1} entry={days[t["en"]]} exit={days[t["x"]]} sym={syms[t["i"]]} r_gross={t["r"]:.4f} f={t["f"]:.4f} fac={t["fac"]:.4f} eq={eqs[k+1]:.4f}')
print('WORSTTRADES766 worst 8 by fac (median seed, worst year):')
for t in sorted(tr, key=lambda z: z['fac'])[:8]:
    print(f'WORSTTRADE766 entry={days[t["en"]]} exit={days[t["x"]]} sym={syms[t["i"]]} r_gross={t["r"]:.4f} f={t["f"]:.4f} fac={t["fac"]:.4f}')
print('BESTTRADES766 best 5 by fac (median seed, worst year):')
for t in sorted(tr, key=lambda z: -z['fac'])[:5]:
    print(f'BESTTRADE766 entry={days[t["en"]]} exit={days[t["x"]]} sym={syms[t["i"]]} r_gross={t["r"]:.4f} f={t["f"]:.4f} fac={t["fac"]:.4f}')
bym = defaultdict(list)
for t in tr: bym[days[t['en']][:7]].append(t)
for mo in sorted(bym):
    v = bym[mo]
    print(f'WORSTMONTH766 month={mo} ntr={len(v)} term={np.prod([t["fac"] for t in v]):.4f} mean_r_gross={np.mean([t["r"] for t in v]):.4f} win={np.mean([t["r"]>0 for t in v]):.3f}')
# also event-layer worst trades that year (seed-free)
evw = sorted([(r, en, i, x) for en, i, x, r in ev if yrs[en] == wy])[:8]
for r, en, i, x in evw:
    print(f'WORSTEV766 entry={days[en]} exit={days[x]} sym={syms[i]} r_gross={r:.4f}')
# year-by-year median-seed equity path summary (cost 0.5)
for y in range(2021, 2027):
    try_ = [t for t in med['trades'] if t['yr'] == y]
    print(f'MEDSEEDYEAR766 year={y} ntr={len(try_)} term={np.prod([t["fac"] for t in try_]):.4f} dd={dd_of([t["fac"] for t in try_]):.4f} mean_r_gross={np.mean([t["r"] for t in try_]):.4f} win={np.mean([t["r"]>0 for t in try_]):.3f}')

# controls
ew = []
for t in range(S, E):
    m = main & valid[t] & ~ISST[t-1] & (Cf[t-1] >= 3)
    ew.append(float(np.mean(R[t, m])))
ew = np.array(ew); ew_yrs = yrs[S:E]
print(f"EW766 mainboard_eqw_dailyrebal term={np.prod(1+ew):.4f} seg21-23={np.prod(1+ew[ew_yrs<=2023]):.4f} seg24-26={np.prod(1+ew[ew_yrs>=2024]):.4f} "
      f"yr={json.dumps({int(y): round(float(np.prod(1+ew[ew_yrs==y])),4) for y in range(2021,2027)})}")
for cost in COSTS:
    w4 = runs_by_cost[cost]; rc = run(pool, cost, seed0=1000, entry_days=list(sig))
    wt = np.array([r['term'] for r in w4]); rt = np.array([r['term'] for r in rc])
    diff = wt-rt; tstat = diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff)))
    print(f'CTRL766 cost={cost:.3%} w4_med={np.median(wt):.4f} rand_med={np.median(rt):.4f} rand_p10={pct(rt,10):.4f} rand_p90={pct(rt,90):.4f} diff_med={np.median(wt)-np.median(rt):.4f} paired_seed_diff_t={tstat:.2f} (30 seeds, not independent)')

# rolling 24m step 12m frozen (pseudo-OOS)
for a in range(2021, 2025):
    lo = didx[f'{a}-01-04'] if f'{a}-01-04' in didx else next(i for i in range(S, E) if yrs[i] == a)
    hi = next((i for i in range(S, E) if yrs[i] == a+2), E)
    parts = []
    for cost in COSTS:
        rr = run(sig, cost, lo=lo, hi=hi); tt = np.array([r['term'] for r in rr])
        parts.append(f'cost{cost:.3%} med={np.median(tt):.4f} p10={pct(tt,10):.4f} p90={pct(tt,90):.4f} ntr={int(np.median([len(r["trades"]) for r in rr]))}')
    print(f'ROLL766 {days[lo]}..{days[hi-1]} ' + ' | '.join(parts))
print('TRIALS766 yearly6 x cost3 + overall3 + ctrl3 + roll4x3; no parameter search, W4 frozen from 44/761')
print('NOTE766 paper only; yearly split is entry-year attribution, exit may cross year-end (deferred); 2026 is partial to 2026-11-30 entry')
print('DONE766')
