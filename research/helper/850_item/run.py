#!/usr/bin/env python3
"""850 R1 pool-split vs EW benchmark by year (extends 777). 777 R1 pool-split before/after: PRE (all S9) vs LU (t+1 limit-up) vs NONLU.
Frozen rule (prereg 43, do not modify): Friday S9 pool = prior-40d limit-ups>=6
& 20d ret>=0, BASE finite C[t],C[t+10], C[t]>=3, non-ST at t, R[t]<0.095;
split by t+1 limit-up R>=0.095 (ST 0.048); ALL groups same tradable timing:
t+2 open buy (skip no-open / sealed +-9.5% open / lot0), en+5 close sell
(defer missing/limit-down close). Basket: 1 stock/Friday, seeds 0-29, 10k, 100-lot.
PRE basket = same-pool random control of item 43. Costs 0.25/0.5/1% flat roundtrip.
"""
import hashlib, os
import numpy as np
from datetime import datetime

WORK = os.environ.get('W4_WORK', '/home/hatch/workspace/18w-work')
DATA = os.environ.get('W4_DATA_DIR', WORK + '/data')
CAP = 10_000.0
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
assert sha(f'{DATA}/cache_full5_v2.npz') == 'd302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(f'{WORK}/bs_aligned_v2.npz') == '9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
print('SHA GATE PASSED cache_full5_v2 + bs_aligned_v2')
d = np.load(f'{DATA}/cache_full5_v2.npz'); O, C = d['O'].astype(float), d['C'].astype(float)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape; assert (T, N) == (1500, 3446)
b = np.load(f'{WORK}/bs_aligned_v2.npz'); isST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros((T, N)); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0
yrs = np.array([int(x[:4]) for x in days]); LAST = T - 1
s_idx = days.index('2021-01-04'); e_idx = days.index('2026-11-30')
entries = [t for t, x in enumerate(days) if datetime.strptime(x, '%Y-%m-%d').weekday() == 4 and t >= 250 and t + 20 < T]
W = len(entries); ent = np.array(entries)
print(f'panel {days[0]}..{days[-1]} T={T} N={N}; Fridays W={W} {days[entries[0]]}..{days[entries[-1]]}')
lu40 = np.zeros((W, N), np.int32); ret20 = np.full((W, N), np.nan)
for w, f in enumerate(entries):
    thr = np.where(isST[f-40:f], 0.048, 0.095)
    lu40[w] = (R[f-40:f] >= thr).sum(0); ret20[w] = Cf[f] / Cf[f-20] - 1
BASE = np.zeros((W, N), bool)
for w, f in enumerate(entries):
    BASE[w] = np.isfinite(C[f]) & np.isfinite(C[f+10]) & (C[f] >= 3) & (~isST[f])
BASE &= R[ent] < 0.095
S9 = BASE & (lu40 >= 6) & np.isfinite(ret20) & (ret20 >= 0)
en1 = ent + 1; t1_fin = np.isfinite(C[en1])
t1_lu = R[en1] >= np.where(isST[en1], 0.048, 0.095)
GROUPS = {'PRE': S9 & t1_fin, 'LU': S9 & t1_fin & t1_lu, 'NONLU': S9 & t1_fin & ~t1_lu}
print(f'FUNNEL S9={int(S9.sum())} t1_missing_excluded={int((S9 & ~t1_fin).sum())} '
      f'PRE={int(GROUPS["PRE"].sum())} LU={int(GROUPS["LU"].sum())} NONLU={int(GROUPS["NONLU"].sum())} '
      f'LU_share={GROUPS["LU"].sum()/GROUPS["PRE"].sum():.4f}')
assert int(GROUPS['PRE'].sum()) == 7923 - int((S9 & ~t1_fin).sum())
assert int(GROUPS['LU'].sum()) == 717, 'LU repro vs 43 mismatch'
print('REPRO LU=717 matches item43; PRE=LU+NONLU by construction')

jdx = np.arange(N)
def build(sel):
    by_day, fun = {}, dict(sig=0, noopen=0, limdn=0, limup=0, lot0=0, exitvoid=0)
    for w, t in enumerate(entries):
        sig = np.where(sel[w])[0]; en = t + 2; fun['sig'] += len(sig)
        o = O[en]; rel = o / C[t+1] - 1
        entry_ok = np.isfinite(o) & (rel > -0.095) & (rel < 0.095)
        ex = np.full(N, en + 5, np.int32)
        for _ in range(60):
            bad = (~np.isfinite(C[ex, jdx])) | (R[ex, jdx] <= -0.095)
            if not bad.any(): break
            ex = np.where(bad, np.minimum(ex + 1, T - 1), ex)
        ok = entry_ok & np.isfinite(C[ex, jdx]) & (R[ex, jdx] > -0.095)
        fun['noopen'] += int((~np.isfinite(o[sig])).sum())
        fun['limdn'] += int((np.isfinite(o[sig]) & (rel[sig] <= -0.095)).sum())
        fun['limup'] += int((np.isfinite(o[sig]) & (rel[sig] >= 0.095)).sum())
        fun['exitvoid'] += int((entry_ok[sig] & ~ok[sig]).sum())
        lst = []
        for i in sig:
            if not ok[i]: continue
            ep = O[en, i]; sh = int(CAP // (ep * 100)) * 100
            if sh <= 0: fun['lot0'] += 1; continue
            lst.append(dict(en=en, ex=int(ex[i]), i=int(i), f=sh * ep / CAP,
                            r=float(C[ex[i], i] / ep - 1), yr=int(yrs[t]), wk=w))
        by_day[t] = lst
    return by_day, fun

def basket(by_day, seed, cost):
    rng = np.random.default_rng(seed); taken = []; free = entries[0]
    for t in entries:
        if t + 2 < free or t + 2 > LAST or not by_day.get(t): continue
        tr = by_day[t][int(rng.integers(len(by_day[t])))]; taken.append(tr); free = tr['ex'] + 1
    eq = np.ones(LAST - s_idx + 1); cap = 1.0; ti = 0; cur = None
    for tt in range(s_idx, LAST + 1):
        while ti < len(taken) and taken[ti]['en'] == tt: cur = (taken[ti], cap); ti += 1
        if cur is not None:
            z, base = cur
            if tt <= z['ex']:
                eq[tt - s_idx] = base * (1 - z['f'] + z['f'] * Cf[tt, z['i']] / O[z['en'], z['i']])
                if tt == z['ex']:
                    cap = base * (1 + z['f'] * (z['r'] - cost)); eq[tt - s_idx] = cap; cur = None
            else: cur = None; eq[tt - s_idx] = cap
        else: eq[tt - s_idx] = cap
    dd = float((eq / np.maximum.accumulate(eq) - 1).min())
    return float(eq[-1]), dd, taken

def tstat(a):
    a = np.asarray(a, float); a = a[np.isfinite(a)]
    if len(a) < 2 or a.std(ddof=1) == 0: return len(a), float('nan'), float('nan')
    return len(a), float(a.mean()), float(a.mean() / (a.std(ddof=1) / np.sqrt(len(a))))

data = {}
for g, sel in GROUPS.items():
    by_day, fun = build(sel); ev = [tr for v in by_day.values() for tr in v]
    data[g] = (by_day, ev)
    print(f'\n== {g} funnel {fun} buyable_events={len(ev)} weeks_with={sum(1 for v in by_day.values() if v)}')
    for cost in (0.0025, 0.005, 0.01):
        rs = np.array([tr['r'] - cost for tr in ev]); yr = np.array([tr['yr'] for tr in ev])
        wk = {}
        for tr, r in zip(ev, rs): wk.setdefault(tr['wk'], []).append(r)
        nw, wm, wt = tstat([np.mean(v) for v in wk.values()])
        runs = [basket(by_day, sd, cost) for sd in range(30)]
        term = np.array([r[0] for r in runs]); dd = np.array([r[1] for r in runs])
        def segterm(mask):
            vals = []
            for _, _, tk in runs:
                fac = [1 + tr['f'] * (tr['r'] - cost) for tr in tk if mask(tr['yr'])]
                vals.append(float(np.prod(fac)) if fac else np.nan)
            return float(np.nanmedian(vals))
        print(f'{g} cost={cost:.4f} event n={len(rs)} mean={rs.mean():.4f} med={np.median(rs):.4f} win={(rs>0).mean():.4f} '
              f'weekly n={nw} wmean={wm:.4f} t={wt:.2f} | basket30 term_med={np.median(term):.4f} p10={np.percentile(term,10):.4f} '
              f'p90={np.percentile(term,90):.4f} maxDD_med={np.median(dd):.4f} ntr_med={int(np.median([len(r[2]) for r in runs]))} '
              f'segterm21-23={segterm(lambda y: y<=2023):.4f} segterm24-26={segterm(lambda y: y>=2024):.4f}')
        for lab, m in (('2021-23', yr <= 2023), ('2024-26', yr >= 2024)):
            print(f'  {g} {lab} cost={cost:.4f} n={int(m.sum())} mean={rs[m].mean():.4f} med={np.median(rs[m]):.4f} win={(rs[m]>0).mean():.4f}')
        if cost == 0.005:
            for y in sorted(set(yr.tolist())):
                m = yr == y
                print(f'  {g} year={y} n={int(m.sum())} mean_net005={rs[m].mean():.4f} med={np.median(rs[m]):.4f} win={(rs[m]>0).mean():.4f}')

print('\n== DIFFS (net 0.5%, event layer; weekly paired on Fridays present in both)')
def wkmeans(g, cost=0.005):
    wk = {}
    for tr in data[g][1]: wk.setdefault(tr['wk'], []).append(tr['r'] - cost)
    return {k: float(np.mean(v)) for k, v in wk.items()}
for a, bb in (('LU', 'NONLU'), ('LU', 'PRE'), ('NONLU', 'PRE')):
    ra = np.array([tr['r'] for tr in data[a][1]]) - 0.005
    rb = np.array([tr['r'] for tr in data[bb][1]]) - 0.005
    wa, wb = wkmeans(a), wkmeans(bb); common = sorted(set(wa) & set(wb))
    nw, wm, wt = tstat([wa[k] - wb[k] for k in common])
    print(f'{a}-{bb}: event_mean_diff={ra.mean()-rb.mean():.4f} med_diff={np.median(ra)-np.median(rb):.4f} '
          f'weekly_paired n={nw} mean_diff={wm:.4f} t={wt:.2f}')

# main-board EW benchmark (own caliber, gross, daily rebalance, prev-day non-ST & >=3)
elig = np.zeros((T, N), bool); elig[1:] = np.isfinite(C[:-1]) & (C[:-1] >= 3) & (~isST[:-1]) & np.isfinite(C[1:])
ew = np.array([R[t][elig[t]].mean() if elig[t].any() else 0.0 for t in range(T)])
daily = ew[s_idx:e_idx+1]
print(f"\nEW_BENCH gross daily-rebalance prev-nonST>=3 {days[s_idx]}..{days[e_idx]} terminal={np.prod(1+daily):.4f} "
      f"days={len(daily)} (own caliber, not K2-verified)")
for y in range(2021, 2027):
    m = (yrs >= y) & (yrs <= y)
    idx = np.where(m)[0]; idx = idx[(idx >= s_idx) & (idx <= e_idx)]
    print(f"EW year={y} days={len(idx)} {days[idx[0]]}..{days[idx[-1]]} terminal={np.prod(1+ew[idx]):.4f} mean_daily={ew[idx].mean():.6f}")
# bench window per event: EW compounded en..ex inclusive (close en-1 anchor vs entry open en; disclosed mismatch)
cum = np.concatenate([[1.0], np.cumprod(1 + ew)])
def bench_win(en, ex): return float(cum[ex+1] / cum[en] - 1)
print("\n== YEARLY vs EW (excess = event net - EW window gross; weekly t on per-Friday mean excess; hold5 overlap, t overstated)")
for g in GROUPS:
    ev = data[g][1]
    for tr in ev: tr['bench'] = bench_win(tr['en'], tr['ex'])
    for cost in (0.0025, 0.005, 0.01):
        exc = np.array([tr['r'] - cost - tr['bench'] for tr in ev])
        wk = {}
        for tr, x in zip(ev, exc): wk.setdefault(tr['wk'], []).append(x)
        nw, wm, wt = tstat([np.mean(v) for v in wk.values()])
        print(f"{g} ALL cost={cost:.4f} n={len(ev)} net_mean={np.mean([tr['r'] for tr in ev])-cost:.4f} "
              f"bench_mean={np.mean([tr['bench'] for tr in ev]):.4f} excess_mean={exc.mean():.4f} excess_med={np.median(exc):.4f} "
              f"excess_win={(exc>0).mean():.4f} weekly n={nw} w_excess={wm:.4f} t={wt:.2f}")
    for y in range(2021, 2027):
        evy = [tr for tr in ev if tr['yr'] == y]
        if not evy: continue
        net = np.array([tr['r'] - 0.005 for tr in evy]); bn = np.array([tr['bench'] for tr in evy]); exc = net - bn
        wk = {}
        for tr, x in zip(evy, exc): wk.setdefault(tr['wk'], []).append(x)
        nw, wm, wt = tstat([np.mean(v) for v in wk.values()])
        en_, em, et = tstat(exc)
        print(f"{g} year={y} n={len(evy)} weeks={nw} net005_mean={net.mean():.4f} bench_mean={bn.mean():.4f} "
              f"excess_mean={exc.mean():.4f} excess_med={np.median(exc):.4f} excess_win={(exc>0).mean():.4f} "
              f"event_t={et:.2f} weekly_w_excess={wm:.4f} weekly_t={wt:.2f}")
    for lab, pred in (('2021-23', lambda y: y <= 2023), ('2024-26', lambda y: y >= 2024)):
        evy = [tr for tr in ev if pred(tr['yr'])]
        exc = np.array([tr['r'] - 0.005 - tr['bench'] for tr in evy])
        wk = {}
        for tr, x in zip(evy, exc): wk.setdefault(tr['wk'], []).append(x)
        nw, wm, wt = tstat([np.mean(v) for v in wk.values()])
        print(f"{g} {lab} n={len(evy)} weeks={nw} excess_mean={exc.mean():.4f} weekly_w_excess={wm:.4f} weekly_t={wt:.2f}")
print('TRIALS: 3 groups x 3 costs x 6 years descriptive, 1 frozen rule, no parameter search; basket seeds 0-29 each')
print('DONE 850')
