#!/usr/bin/env python3
"""933 T+1 / limit-up-down executability audit. Paper only, no orders, no new params.
Population: frozen W4 events (821/816/766): LU t-1 (R>=9.5%), no LU t-2, main board,
PIT non-ST t-1, close>=3, rp60<=0.5; entry t open in [0.96,0.97]x prev close, buy open;
planned exit = next trading day close; defer while exit close missing (suspension)
or limit-down close (R<=-9.5%). Sample: 20 events, rng seed 933, without replacement
from events sorted by (entry_idx, sym_idx); displayed sorted by entry date.
Per-trade checks: entry one-word limit-up / open limit-up / suspension / volume;
planned-exit limit-down close / one-word down / suspension; deferral days+reasons;
T+1 (exit_idx > entry_idx). Also population-level counts over all events.
P2 stats: single-stock 10k, 100-share lot, two-pass, 30 seeds, costs 0.25/0.5/1%.
"""
import os, json, warnings
warnings.filterwarnings('ignore')
import numpy as np
import pandas as pd
from datetime import date
from collections import defaultdict

BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
d = np.load(f'{BASE}/data/cache_full5_v2.npz')
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{BASE}/bs_aligned_v2.npz'); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
print(f'DATA933 cache {T}x{N} {days[0]}..{days[-1]} bs_aligned_v2 aligned=True')
pq = f'{BASE}/data/daily_bs.parquet'
print(f'DATA933 daily_bs.parquet exists={os.path.exists(pq)} size={os.path.getsize(pq) if os.path.exists(pq) else 0} crosscheck=UNVERIFIED(no parquet reader in env)')
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & ~(np.abs(R) > 0.25)
LU = valid & (R >= 0.095)
yrs = np.array([int(x[:4]) for x in days]); didx = {x: i for i, x in enumerate(days)}
S, E = didx['2021-01-04'], didx['2026-11-30']
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().values  # nanmax-equivalent (821)
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().values
H60[:60] = np.nan; L60[:60] = np.nan
rp60 = (Cf-L60)/(H60-L60)
CAP = 10_000.0; COSTS = (0.0025, 0.005, 0.01)

def exit_day(en, i):
    x = en+1
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

def lot_frac(price):
    if not np.isfinite(price) or price <= 0: return 0.0
    sh = int(CAP//(price*100))*100
    return sh*price/CAP if sh > 0 else 0.0

sig, pool = {}, {}
for t in range(S+1, E):
    cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                    & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
    if len(cand):
        op = O[t, cand]/Cf[t-1, cand]
        keep = cand[(op >= 0.96) & (op <= 0.97)]
        if len(keep): sig[t] = [int(i) for i in keep]
    pool[t] = [int(i) for i in np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3))[0]]
ev = []
for en in sorted(sig):
    for i in sorted(sig[en]):
        x = exit_day(en, i)
        if x and x > en: ev.append((en, i, x, float(C[x, i]/O[en, i]-1)))
weeks = sorted({date.fromisoformat(days[en]).isocalendar()[:2] for en, *_ in ev})
print(f'FUNNEL933 signal_days={len(sig)} signals={sum(len(v) for v in sig.values())} events={len(ev)} indep_weeks={len(weeks)} window={days[S]}..{days[E]}')

# ---------- executability audit ----------
def audit(en, i, x):
    pc = Cf[en-1, i]
    one_word_up = bool(np.isfinite(C[en, i]) and O[en, i] == H[en, i] == L[en, i] == C[en, i] and R[en, i] >= 0.095)
    open_lu = bool(np.isfinite(O[en, i]) and O[en, i]/pc - 1 >= 0.095)
    entry_susp = bool(not np.isfinite(O[en, i]) or not np.isfinite(C[en, i]) or not (V[en, i] > 0))
    px = en+1  # planned exit
    plan_ld = bool(valid[px, i] and R[px, i] <= -0.095)
    plan_susp = bool(not np.isfinite(C[px, i]) or not (V[px, i] > 0))
    plan_one_word_dn = bool(np.isfinite(C[px, i]) and O[px, i] == H[px, i] == L[px, i] == C[px, i] and R[px, i] <= -0.095)
    reasons = []
    for y in range(px, x):
        if not np.isfinite(C[y, i]): reasons.append(f'{days[y]}:susp(no_close)')
        elif valid[y, i] and R[y, i] <= -0.095: reasons.append(f'{days[y]}:limit_down_close(R={R[y,i]:.4f})')
        else: reasons.append(f'{days[y]}:other')
    return dict(one_word_up=one_word_up, open_lu=open_lu, entry_susp=entry_susp,
                plan_ld=plan_ld, plan_susp=plan_susp, plan_one_word_dn=plan_one_word_dn,
                defer=x-px, reasons=reasons, t1_ok=bool(x > en))

aud = [audit(en, i, x) for en, i, x, r in ev]
for k in ('one_word_up', 'open_lu', 'entry_susp', 'plan_ld', 'plan_susp', 'plan_one_word_dn', 't1_ok'):
    print(f'POP933 {k}={sum(a[k] for a in aud)}/{len(aud)}')
defers = np.array([a['defer'] for a in aud])
print(f'POP933 defer_gt0={int((defers>0).sum())}/{len(aud)} defer_max={int(defers.max())} defer_hist={ {int(v): int((defers==v).sum()) for v in sorted(set(defers.tolist()))} }')
for (en, i, x, r), a in zip(ev, aud):
    if a['defer'] > 0:
        print(f'DEFER933 {syms[i]} entry={days[en]} planned={days[en+1]} actual={days[x]} defer={a["defer"]} reasons={";".join(a["reasons"])} gross={r:.4f}')

rng = np.random.default_rng(933)
sel = sorted(rng.choice(len(ev), size=20, replace=False).tolist())
print(f'SAMPLE933 seed=933 n=20 indices_in_sorted_events={sel}')
rows = sorted((ev[j] for j in sel), key=lambda z: (z[0], z[1]))
for n, (en, i, x, r) in enumerate(rows, 1):
    a = audit(en, i, x); pc = Cf[en-1, i]
    print(f'TRADE933 #{n} {syms[i]} signal={days[en-1]} entry={days[en]} prev_close={pc:.2f} open={O[en,i]:.2f} '
          f'open_ratio={O[en,i]/pc:.4f} entry_OHLC={O[en,i]:.2f}/{H[en,i]:.2f}/{L[en,i]:.2f}/{C[en,i]:.2f} vol={V[en,i]:.0f} '
          f'one_word_up={a["one_word_up"]} open_lu={a["open_lu"]} entry_susp={a["entry_susp"]} '
          f'planned_exit={days[en+1]} plan_close={C[en+1,i] if np.isfinite(C[en+1,i]) else float("nan"):.2f} plan_R={R[en+1,i]:.4f} '
          f'plan_ld={a["plan_ld"]} plan_susp={a["plan_susp"]} plan_one_word_dn={a["plan_one_word_dn"]} '
          f'actual_exit={days[x]} exit_close={C[x,i]:.2f} hold_td={x-en} defer={a["defer"]} t1_ok={a["t1_ok"]} '
          f'gross={r:.4f} net025={r-0.0025:.4f} net05={r-0.005:.4f} net1={r-0.01:.4f} '
          f'reasons={";".join(a["reasons"]) if a["reasons"] else "-"}')
sa = [audit(en, i, x) for en, i, x, r in rows]
for k in ('one_word_up', 'open_lu', 'entry_susp', 'plan_ld', 'plan_susp', 'plan_one_word_dn', 't1_ok'):
    print(f'SAMPLE933 {k}={sum(a[k] for a in sa)}/20')
print(f'SAMPLE933 defer_gt0={sum(a["defer"]>0 for a in sa)}/20 hold_td_min={min(x-en for en,i,x,r in rows)} hold_td_max={max(x-en for en,i,x,r in rows)} '
      f'gross_mean={np.mean([r for *_,r in rows]):.4f} gross_median={np.median([r for *_,r in rows]):.4f} win={np.mean([r>0 for *_,r in rows]):.3f}')
print(f'SAMPLE933 years={ {int(y): int(sum(1 for en,*_ in rows if yrs[en]==y)) for y in sorted(set(yrs[en] for en,*_ in rows))} }')

# ---------- P2 stats (same engine as 821) ----------
def run(sigmap, cost, seeds=range(30), seed0=0, lo=None, hi=None, entry_days=None):
    lo = S if lo is None else lo; hi = E if hi is None else hi
    out = []
    for sd in seeds:
        rng2 = np.random.default_rng(seed0+sd); tl = []; free = lo
        for en in sorted(entry_days if entry_days is not None else sigmap):
            if en < lo or en >= hi or en < free: continue
            idx = [i for i in sigmap[en] if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng2.choice(idx)); x = exit_day(en, i)
            if x is None or x <= en: continue
            tl.append((en, x, i)); free = x+1
        trades, free2 = [], lo
        for en, x, i in tl:
            if en < free2: continue
            bp = O[en, i]; f = lot_frac(bp)
            if f <= 0: continue
            r = C[x, i]/bp-1
            trades.append(dict(en=en, x=x, i=i, r=float(r), f=float(f), yr=int(yrs[en]), fac=float(1+f*(r-cost))))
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
evr = np.array([r for *_, r in ev])
print(f'EVENT933 n={len(evr)} indep_weeks={len(weeks)} mean={evr.mean():.4f} median={np.median(evr):.4f} win={np.mean(evr>0):.3f}')
for cost in (0.0,) + COSTS:
    wk = defaultdict(list)
    for en, i, x, r in ev:
        wk[date.fromisoformat(days[en]).isocalendar()[:2]].append(r-cost)
    wm = np.array([np.mean(v) for v in wk.values()])
    print(f'WEEKLY933 cost={cost:.3%} weekly_n={len(wm)} weekly_mean={wm.mean():.4f} weekly_t={wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm))):.2f}')
runs_by_cost = {}
for cost in COSTS:
    runs = run(sig, cost); runs_by_cost[cost] = runs
    terms = np.array([r['term'] for r in runs])
    med_i = int(np.argsort(terms)[len(terms)//2])
    dds = np.array([dd_of([t['fac'] for t in r['trades']]) for r in runs])
    seg = {}
    for nm, m in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
        vals = [float(np.prod([t['fac'] for t in r['trades'] if m(t['yr'])] or [np.nan])) for r in runs]
        seg[nm] = float(np.nanmedian(vals))
    print(f'OVERALL933 cost={cost:.3%} med={np.median(terms):.4f} p10={pct(terms,10):.4f} p90={pct(terms,90):.4f} '
          f'dd_medseed={dds[med_i]:.4f} dd_med={np.median(dds):.4f} seg21-23_med={seg["21-23"]:.4f} seg24-26_med={seg["24-26"]:.4f} '
          f'ntr_med={int(np.median([len(r["trades"]) for r in runs]))} ntr_min={min(len(r["trades"]) for r in runs)} ntr_max={max(len(r["trades"]) for r in runs)}')
for y in range(2021, 2027):
    parts = []
    for cost in COSTS:
        terms_y = [float(np.prod([t['fac'] for t in r['trades'] if t['yr'] == y])) if any(t['yr'] == y for t in r['trades']) else np.nan
                   for r in runs_by_cost[cost]]
        parts.append(f'cost{cost:.3%}={np.nanmedian(terms_y):.4f}')
    print(f'YEAR933 year={y} ' + ' '.join(parts) + f' events={int(sum(1 for en,*_ in ev if yrs[en]==y))}')
ew = []
for t in range(S, E):
    m = main & valid[t] & ~ISST[t-1] & (Cf[t-1] >= 3)
    ew.append(float(np.mean(R[t, m])))
ew = np.array(ew); ew_yrs = yrs[S:E]
print(f'EQW933 term={np.prod(1+ew):.4f} seg21-23={np.prod(1+ew[ew_yrs<=2023]):.4f} seg24-26={np.prod(1+ew[ew_yrs>=2024]):.4f} '
      f'yr={json.dumps({int(y): round(float(np.prod(1+ew[ew_yrs==y])),4) for y in range(2021,2027)})}')
for cost in COSTS:
    wt = np.array([r['term'] for r in runs_by_cost[cost]])
    rt = np.array([r['term'] for r in run(pool, cost, seed0=1000, entry_days=list(sig))])
    diff = wt-rt
    print(f'CTRL933 cost={cost:.3%} w4_med={np.median(wt):.4f} rand_med={np.median(rt):.4f} diff_med={np.median(wt)-np.median(rt):.4f} '
          f'paired_seed_diff_t={diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))):.2f} (30 seeds, not independent)')
for a in range(2021, 2025):
    lo = didx[f'{a}-01-04'] if f'{a}-01-04' in didx else next(i for i in range(S, E) if yrs[i] == a)
    hi = next((i for i in range(S, E) if yrs[i] == a+2), E)
    parts = []
    for cost in COSTS:
        tt = np.array([r['term'] for r in run(sig, cost, lo=lo, hi=hi)])
        parts.append(f'cost{cost:.3%} med={np.median(tt):.4f} p10={pct(tt,10):.4f} p90={pct(tt,90):.4f}')
    print(f'ROLL933 {days[lo]}..{days[hi-1]} ' + ' | '.join(parts))
print('TRIALS933 audit only: 1 frozen rule, 1 fixed sample seed 933, zero new parameters, no threshold scan')
print('NOTE933 limit prices approximated by R thresholds +-9.5% (tick rounding / ST 5% limit unverified); '
      'intraday queue fill at open/close unverified (daily bars only); 2026 partial to 2026-11-30 entry; paper only')
print('DONE933')
