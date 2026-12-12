#!/usr/bin/env python3
"""934 suspension-handling audit on frozen W4 (766 engine verbatim prefix). Paper only, no orders, zero new parameters.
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
cand_rows=[]  # (t,i,open_ratio,rp60,prev_close,prev_R)
for t in range(S+1, E):
    cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                    & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
    n_cand += len(cand)
    if len(cand):
        op = O[t, cand]/Cf[t-1, cand]
        for j,i in enumerate(cand):
            if np.isfinite(op[j]): cand_rows.append((t,int(i),float(op[j]),float(rp60[t-1,i]),float(Cf[t-1,i]),float(R[t-1,i])))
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

# ===== 934 suspension-handling audit (descriptive, zero new parameters) =====
# Frozen W4 from 766/821. Questions: (A) how suspension is represented in the
# local panels; (B) panel-wide interior-NaN episodes + resumption-day limits;
# (C) W4 holding-period suspension incidence / deferral days, split by reason
# (suspension NaN vs limit-down close, which exit_day() conflates);
# (D) frozen-mark valuation during suspension vs eventual exit;
# (E) terminal value with vs without deferral (counterfactuals are infeasible
# diagnostics, not tradable rules). Limit = frozen 9.5% convention of 766.
print('---934---')
V = d['V'].astype(float)
finC = np.isfinite(C)
print(f"REPR934 cache shape={C.shape} days={days[0]}..{days[-1]} "
      f"C_nan_share={np.mean(~finC):.4f} O_nan_eq_C_nan={bool(np.array_equal(np.isfinite(O), finC))} "
      f"H_nan_eq_C_nan={bool(np.array_equal(np.isfinite(d['H'].astype(float)), finC))} "
      f"L_nan_eq_C_nan={bool(np.array_equal(np.isfinite(d['L'].astype(float)), finC))} "
      f"Cnan_Vnan={int(np.sum(~finC & ~np.isfinite(V)))} Cnan_Vzero={int(np.sum(~finC & (V == 0)))} "
      f"Cfin_Vzero={int(np.sum(finC & (V == 0)))} Cfin_Vnan={int(np.sum(finC & ~np.isfinite(V)))} "
      f"all_nan_cols={int(np.sum(~finC.any(axis=0)))}")
cb = b['close_bs'].astype(float); amt = b['amt'].astype(float)
print(f"REPR934 bs_aligned close_bs_nan_share={np.mean(~np.isfinite(cb)):.4f} "
      f"close_bs_nan_eq_cache_nan={bool(np.array_equal(np.isfinite(cb), finC))} "
      f"amt_nan_share={np.mean(~np.isfinite(amt)):.4f} amt_zero_Cfin={int(np.sum(finC & (amt == 0)))} "
      f"amt_nan_Cfin={int(np.sum(finC & ~np.isfinite(amt)))} "
      f"close_bs_fin_cache_nan={int(np.sum(np.isfinite(cb) & ~finC))} close_bs_nan_cache_fin={int(np.sum(~np.isfinite(cb) & finC))}")
try:
    import pyarrow  # noqa
    print('REPR934 daily_bs_parquet pyarrow=available')
except Exception as e:
    print(f'REPR934 daily_bs_parquet pyarrow=unavailable ({type(e).__name__}); '
          'missing-row vs NaN representation in daily_bs.parquet unverified')

# --- B. panel interior-NaN episodes in entry window [S,E] ---
# Episode = maximal NaN run flanked by finite closes on both sides (so the
# stock traded before and after); leading/trailing NaN (pre-listing /
# post-delisting / never-traded) excluded. Long episodes may mix true
# suspension with delist-relist; panels carry no suspension flag (unverified).
eps = []  # (start,end_excl,col)
for j in range(N):
    a = ~finC[:, j]
    idx = np.flatnonzero(np.diff(np.r_[0, a.view(np.int8), 0]))
    for s0, e0 in zip(idx[::2], idx[1::2]):
        if s0 > 0 and e0 < T and S <= s0 <= E:
            eps.append((int(s0), int(e0), j))
lens = np.array([e0 - s0 for s0, e0, _ in eps], dtype=float)
print(f"PANEL934 interior_nan_episodes_starting_in_window={len(eps)} "
      f"cols_affected={len({j for _, _, j in eps})} nan_cells_in_episodes={int(lens.sum())} "
      f"len_med={np.median(lens):.1f} len_mean={lens.mean():.2f} len_p90={np.percentile(lens, 90):.1f} len_max={int(lens.max())} "
      f"share_len1={np.mean(lens == 1):.4f} share_len2_5={np.mean((lens >= 2) & (lens <= 5)):.4f} "
      f"share_len6_20={np.mean((lens >= 6) & (lens <= 20)):.4f} share_len_gt20={np.mean(lens > 20):.4f}")
def resume_stats(rows, label):
    if not rows:
        print(f'RESUME934 {label} n=0'); return
    rr = np.array([Cf[e0, j] / Cf[s0 - 1, j] - 1 for s0, e0, j in rows])
    # next-day same-direction limit (连板) after resumption day
    nxt = []
    for (s0, e0, j), r0 in zip(rows, rr):
        if e0 + 1 < T and finC[e0 + 1, j]:
            r1 = Cf[e0 + 1, j] / Cf[e0, j] - 1
            nxt.append((r0, r1))
    lu = rr >= 0.095; ld = rr <= -0.095
    lu2 = [r1 >= 0.095 for r0, r1 in nxt if r0 >= 0.095]
    ld2 = [r1 <= -0.095 for r0, r1 in nxt if r0 <= -0.095]
    print(f"RESUME934 {label} n={len(rr)} mean={rr.mean():.4f} med={np.median(rr):.4f} "
          f"limit_up_share={np.mean(lu):.4f} limit_down_share={np.mean(ld):.4f} "
          f"either_limit_share={np.mean(lu | ld):.4f} zero_share={np.mean(rr == 0):.4f} "
          f"lu_then_lu_nextday={np.mean(lu2) if lu2 else float('nan'):.4f}(n={len(lu2)}) "
          f"ld_then_ld_nextday={np.mean(ld2) if ld2 else float('nan'):.4f}(n={len(ld2)})")
resume_stats(eps, 'all_episodes')
resume_stats([e for e in eps if e[1] - e[0] <= 20], 'len_le20')
resume_stats([e for e in eps if e[1] - e[0] > 20], 'len_gt20')
for y in range(2021, 2027):
    ey = [e for e in eps if yrs[e[0]] == y]
    if ey:
        ly = np.array([e[1] - e[0] for e in ey], dtype=float)
        print(f"PANELYR934 year={y} episodes={len(ey)} len_med={np.median(ly):.1f} share_gt20={np.mean(ly > 20):.4f}")

# --- C. W4 event layer: scheduled exit en+1, deferral split by reason ---
def defer_detail(en, i):
    """(exit_x, susp_days, ld_days) under frozen exit_day; days counted in
    [en+1, x) i.e. each deferred scheduled day attributed to its reason."""
    x = exit_day(en, i)
    if x is None: return None
    sd = ld = 0
    for t in range(en + 1, x):
        if not finC[t, i]: sd += 1
        elif valid[t, i] and R[t, i] <= -0.095: ld += 1
        else: sd += 0  # unreachable under exit_day logic
    return x, sd, ld
evd = []
for en, idxs in sig.items():
    for i in idxs:
        dd = defer_detail(en, i)
        if dd and dd[0] > en:
            x, sd, ld = dd
            evd.append(dict(en=en, i=i, x=x, sd=sd, ld=ld, defer=x - (en + 1),
                            r=float(C[x, i] / O[en, i] - 1), yr=int(yrs[en])))
nev = len(evd)
for lab, f in [('any_defer', lambda z: z['defer'] > 0),
               ('susp_only', lambda z: z['sd'] > 0 and z['ld'] == 0),
               ('ld_only', lambda z: z['ld'] > 0 and z['sd'] == 0),
               ('both', lambda z: z['sd'] > 0 and z['ld'] > 0),
               ('any_susp', lambda z: z['sd'] > 0),
               ('any_ld', lambda z: z['ld'] > 0)]:
    rows = [z for z in evd if f(z)]
    print(f"EVENT934 {lab} n={len(rows)} share={len(rows) / nev:.4f} "
          + (f"defer_med={np.median([z['defer'] for z in rows]):.1f} defer_max={max(z['defer'] for z in rows)} "
             f"r_mean={np.mean([z['r'] for z in rows]):.4f} r_med={np.median([z['r'] for z in rows]):.4f}" if rows else ''))
print(f"EVENT934 total n={nev} defer_days_sum={sum(z['defer'] for z in evd)} "
      f"susp_days_sum={sum(z['sd'] for z in evd)} ld_days_sum={sum(z['ld'] for z in evd)} "
      f"hold_days_sum={sum(z['x'] - z['en'] for z in evd)}")
for z in sorted([z for z in evd if z['defer'] > 0], key=lambda z: z['en']):
    # resumption = first finite close after a NaN stretch inside holding
    print(f"DEFER934 entry={days[z['en']]} sym={syms[z['i']]} sched_exit={days[z['en'] + 1]} "
          f"actual_exit={days[z['x']]} defer={z['defer']} susp_days={z['sd']} ld_days={z['ld']} r={z['r']:.4f}")
# entry-day suspension among pre-band candidates (open NaN: band unknowable)
ncand_tot = ncand_nan = 0
for t in range(S + 1, E):
    cand = np.where(LU[t - 1] & ~LU[t - 2] & main & valid[t - 1] & ~ISST[t - 1]
                    & (Cf[t - 1] >= 3) & np.isfinite(rp60[t - 1]) & (rp60[t - 1] <= 0.5))[0]
    ncand_tot += len(cand); ncand_nan += int(np.sum(~np.isfinite(O[t, cand])))
print(f"ENTRY934 preband_candidates={ncand_tot} entry_open_nan={ncand_nan} share={ncand_nan / ncand_tot:.4f} "
      f"(whether they would have landed in [0.96,0.97] unverified)")

# --- D. frozen-mark valuation for suspension-deferred events ---
for z in [z for z in evd if z['sd'] > 0]:
    en, i, x = z['en'], z['i'], z['x']
    # first NaN day in holding and its resumption
    t0 = next(t for t in range(en + 1, x + 1) if not finC[t, i])
    t1 = next(t for t in range(t0, T) if finC[t, i])
    gap = Cf[t1, i] / Cf[t0 - 1, i] - 1
    print(f"FROZEN934 entry={days[en]} sym={syms[i]} susp_start={days[t0]} resume={days[t1]} "
          f"susp_len={t1 - t0} frozen_close={Cf[t0 - 1, i]:.4f} resume_close={Cf[t1, i]:.4f} "
          f"resume_gap={gap:.4f} resume_limit={'up' if gap >= 0.095 else 'down' if gap <= -0.095 else 'none'} "
          f"exit={days[x]} r_actual={z['r']:.4f} r_if_frozen_sched={Cf[en + 1, i] / O[en, i] - 1:.4f}")

# --- E. terminal value with vs without deferral ---
# Variants: base=frozen exit_day (defer susp+LD). frozen_same=same selected
# trades, exit price = Cf[en+1] (frozen last close if suspended, actual close
# if limit-down). susp_only_defer=same trades, defer suspension only, sell at
# limit-down close. frozen_rerun=full rerun forcing exit en+1 at Cf (capital
# freed earlier; infeasible diagnostic). Same-trade variants use base 30-seed
# selections per cost (selection cost-independent; verify via trades lists).
def variant_terms(cost, mode):
    terms, dds = [], []
    for r0 in runs_by_cost[cost]:
        facs = []
        for tr in r0['trades']:
            en, i, f = tr['en'], tr['i'], tr['f']
            if mode == 'base':
                px = C[tr['x'], i]
            elif mode == 'frozen_same':
                px = Cf[en + 1, i]
            elif mode == 'susp_only_defer':
                x = en + 1
                while x < T and not finC[x, i]: x += 1
                px = C[x, i] if x < T else Cf[en + 1, i]
            facs.append(1 + f * (px / O[en, i] - 1 - cost))
        terms.append(float(np.prod(facs))); dds.append(dd_of(facs))
    return np.array(terms), np.array(dds)
# portfolio-layer incidence (base selections, cost 0.5% list)
ptr = [tr for r0 in runs_by_cost[0.005] for tr in r0['trades']]
pdef = [defer_detail(tr['en'], tr['i']) for tr in ptr]
print(f"PORT934 seed_trades_total={len(ptr)} per_seed_med={int(np.median([len(r0['trades']) for r0 in runs_by_cost[0.005]]))} "
      f"any_defer={sum(1 for x, sd, ld in pdef if x is not None and sd + ld > 0)} "
      f"any_susp={sum(1 for x, sd, ld in pdef if sd > 0)} any_ld={sum(1 for x, sd, ld in pdef if ld > 0)} "
      f"share_any_defer={np.mean([sd + ld > 0 for x, sd, ld in pdef]):.4f}")
for cost in COSTS:
    bt, bd = variant_terms(cost, 'base')
    for mode in ('frozen_same', 'susp_only_defer'):
        vt, vd = variant_terms(cost, mode)
        print(f"TERM934 cost={cost:.3%} mode={mode} med={np.median(vt):.4f} p10={pct(vt, 10):.4f} p90={pct(vt, 90):.4f} "
              f"dd_med={np.median(vd):.4f} base_med={np.median(bt):.4f} med_diff={np.median(vt) - np.median(bt):.4f} "
              f"paired_med_ratio={np.median(vt / bt):.4f}")
    # frozen rerun: replicate run() selection with exit forced to en+1 priced
    # at Cf (run() itself prices at C[x], NaN when suspended, so cannot reuse)
    terms_r, dds_r = [], []
    for sd_ in range(30):
        rng = np.random.default_rng(sd_); eq = 1.0; facs = []; free = S
        for en in sorted(sig):
            if en < free or en >= E: continue
            idx = [i for i in sig[en] if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng.choice(idx)); f = lot_frac(O[en, i])
            if f <= 0: continue
            fac = 1 + f * (Cf[en + 1, i] / O[en, i] - 1 - cost)
            facs.append(fac); eq *= fac; free = en + 2
        terms_r.append(eq); dds_r.append(dd_of(facs))
    terms_r = np.array(terms_r); dds_r = np.array(dds_r)
    print(f"TERM934 cost={cost:.3%} mode=frozen_rerun med={np.median(terms_r):.4f} p10={pct(terms_r, 10):.4f} "
          f"p90={pct(terms_r, 90):.4f} dd_med={np.median(dds_r):.4f} base_med={np.median(bt):.4f} "
          f"med_diff={np.median(terms_r) - np.median(bt):.4f} (infeasible diagnostic: sells suspended/LD at frozen close, frees capital)")
print('TRIALS934 descriptive audit only: frozen W4 (766) x representation checks + panel interior-NaN episodes + event/portfolio deferral split (suspension vs limit-down) + frozen-mark vs actual + 3 counterfactual exit pricings x 3 costs; zero new parameters, no scan, no filter, no rule change')
print('NOTE934 suspension has no explicit flag in cache/bs_aligned (NaN inferred); daily_bs.parquet representation unverified (no pyarrow); long interior-NaN episodes may mix suspension with delist-relist (unverified); counterfactual no-defer exits are infeasible diagnostics, not tradable; 2026 entry to 2026-11-30.')
print('DONE934')
