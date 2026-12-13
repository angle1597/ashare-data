#!/usr/bin/env python3
"""1835 R1池内分流 最新10个交易日逐日复盘 (paper only, no orders, no tuning).

Frozen R1 definition reused verbatim from 935_r1_p2table/run.py
(helper-loop/stage), identical in 1325_r1-vs-ew and 1393_task headers
(prereg-43/09 main cell S9A):
  Friday close pool S9: main-board, C[t] finite & >=3, PIT non-ST, R[t]<9.5%,
    prior-40d limit-ups>=6 (ST thr 4.8% / else 9.5%), 20d return>=0
    [+ frozen sample gate C[t+10] finite in historical entries];
  split: t+1 limit-up (R>=9.5%, ST>=4.8%) -> buy t+2 open
    (open vs t+1 close in (-9.5%,+9.5%), 100-share lot, 10k single ticket);
  sell en+5 close (missing/limit-down close deferred <=60d).
  Basket 30 seeds, single-ticket rotation, free=ex+1. Costs roundtrip total.
Latest-10d deviation (disclosed, unavoidable): the frozen historical sample
gates t+20<T and C[t+10] finite need future data past the panel end, so for
the last-10d Fridays the pool is computed point-in-time without C[t+10];
all tradable rule components are verbatim. Cohorts whose en+5 exit is past
the panel end are marked incomplete, no mark-to-market substitute.
Data per task: cache_full5_v2.npz + bs_aligned_v2.npz (panel ends 2026-12-08,
earlier than 2026-12-11; 1325/1393 used an extended panel, not used here).
Full-history P2 block recomputed with the 935 code path as anchor context;
the deliverable is the latest-10d daily table. 0 new parameter sets.
"""
import hashlib, math
import numpy as np
from datetime import datetime

WORK = '/home/hatch/workspace/18w-work'; DATA = WORK + '/data'; CAPITAL = 10_000.0
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
print('SHA cache', sha(f'{DATA}/cache_full5_v2.npz'))
print('SHA bs', sha(f'{WORK}/bs_aligned_v2.npz'))
assert sha(f'{DATA}/cache_full5_v2.npz') == 'd302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(f'{WORK}/bs_aligned_v2.npz') == '9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
print('SHA GATE PASSED')

d = np.load(f'{DATA}/cache_full5_v2.npz'); O, C = d['O'].astype(float), d['C'].astype(float)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape; assert (T, N) == (1500, 3446)
b = np.load(f'{WORK}/bs_aligned_v2.npz'); isST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
print(f'panel {T}x{N} {days[0]}..{days[-1]} last10 {days[-10]}..{days[-1]}')
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros((T, N)); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0
yrs = np.array([int(x[:4]) for x in days])
s = days.index('2021-01-04'); e = days.index('2026-11-30'); LAST = T - 1
fri = [t for t, x in enumerate(days) if datetime.strptime(x, '%Y-%m-%d').weekday() == 4]
entries = [t for t in fri if t >= 250 and t + 20 < T]; W = len(entries); ent = np.array(entries)
print(f'hist entries W={W} {days[entries[0]]}..{days[entries[-1]]} window 2021-01-04..2026-11-30')
ret10 = Cf[ent + 10, :] / Cf[ent, :] - 1
lu40 = np.zeros((W, N), dtype=np.int32); ret20 = np.full((W, N), np.nan); buyable = np.zeros((W, N), bool)
for w, f in enumerate(entries):
    thr = np.where(isST[f-40:f], 0.048, 0.095)
    lu40[w] = (R[f-40:f] >= thr).sum(axis=0); ret20[w] = Cf[f] / Cf[f-20] - 1
    buyable[w] = np.isfinite(C[f]) & np.isfinite(C[f+10]) & (C[f] >= 3) & (~isST[f])
BASE = buyable & (R[ent] < 0.095)
S9 = BASE & (lu40 >= 6) & np.isfinite(ret20) & (ret20 >= 0)
t1_lu = R[ent+1] >= np.where(isST[ent+1], 0.048, 0.095)
for nm, sel, en_, eh in (('BASE', BASE, 687993, 1519), ('S9', S9, 7923, 97),
                         ('S9-LU', S9 & np.isfinite(C[ent+1]) & t1_lu, 717, 40)):
    n, h = int(sel.sum()), int((ret10[sel] >= 0.5).sum())
    print(f'REPRO {nm}: n={n} (exp {en_}) hit10={h} (exp {eh})'); assert (n, h) == (en_, eh)
print('REPRODUCTION GATE PASSED')

jdx = np.arange(N)
def defer_close(ex):
    ex = ex.copy()
    for _ in range(60):
        bad = (~np.isfinite(C[ex, jdx])) | (R[ex, jdx] <= -0.095)
        if not bad.any(): break
        ex = np.where(bad, np.minimum(ex + 1, T - 1), ex)
    return ex, np.isfinite(C[ex, jdx]) & (R[ex, jdx] > -0.095)

def build(pool, t1_filter):
    cand = {}; fun = dict(sig=0, noopen=0, limdown=0, limup=0, lot0=0, exitvoid=0)
    for w, t in enumerate(entries):
        en = t + 2
        sig = np.where(pool[w] & np.isfinite(C[t+1]) & t1_lu[w])[0] if t1_filter else np.where(pool[w])[0]
        fun['sig'] += len(sig); lst = []
        if len(sig):
            o = O[en]; rel = o / C[t+1] - 1
            entry_ok = np.isfinite(o) & (rel > -0.095) & (rel < 0.095)
            ex, ok = defer_close(np.full(N, en + 5, dtype=np.int32)); ok &= entry_ok
            if t1_filter:
                fun['noopen'] += int(np.sum(~np.isfinite(o[sig])))
                fun['limdown'] += int(np.sum(np.isfinite(o[sig]) & (rel[sig] <= -0.095)))
                fun['limup'] += int(np.sum(np.isfinite(o[sig]) & (rel[sig] >= 0.095)))
                fun['exitvoid'] += int(np.sum(entry_ok[sig] & ~ok[sig]))
            for i in sig:
                if not ok[i]: continue
                ep = O[en, i]; sh = int(CAPITAL // (ep * 100)) * 100
                if sh <= 0:
                    if t1_filter: fun['lot0'] += 1
                    continue
                lst.append(dict(en=en, ex=int(ex[i]), i=int(i), f=float(sh * ep / CAPITAL),
                                r_entry=float(C[ex[i], i] / ep - 1),
                                r_anchor=float(C[ex[i], i] / C[t+1, i] - 1),
                                yr=int(yrs[t]), fri=t))
        cand[t] = lst
    return cand, fun

def run_basket(cand, seed, cost):
    rng = np.random.default_rng(seed); taken = []; free = entries[0]
    for t in entries:
        if t + 2 < free or t + 2 > LAST: continue
        c = cand.get(t, [])
        if not c: continue
        tr = dict(c[int(rng.integers(len(c)))]); assert tr['ex'] > tr['en']
        taken.append(tr); free = tr['ex'] + 1
    eq = np.ones(LAST - s + 1); cap = 1.0; ti = 0; cur = None
    for tt in range(s, LAST + 1):
        while ti < len(taken) and taken[ti]['en'] == tt:
            cur = (taken[ti], cap); ti += 1
        if cur is not None:
            z, base = cur
            if tt <= z['ex']:
                ep = O[z['en'], z['i']]
                eq[tt-s] = base * (1 - z['f'] + z['f'] * Cf[tt, z['i']] / ep)
                if tt == z['ex']:
                    cap = base * (1 + z['f'] * (z['r_entry'] - cost)); eq[tt-s] = cap; cur = None
            else:
                cur = None; eq[tt-s] = cap
        else:
            eq[tt-s] = cap
    return dict(terminal=float(eq[-1]), eq=eq, trades=taken)

def max_dd(eq):
    return float((eq / np.maximum(np.maximum.accumulate(eq), 1e-12) - 1).min())
def q(a, p): return float(np.percentile(a, p))
def slice_med(runs, cost, mask_fn):
    vals = []
    for r in runs:
        fac = [1 + t['f'] * (t['r_entry'] - cost) for t in r['trades'] if mask_fn(t['yr'])]
        vals.append(float(np.prod(fac)) if fac else np.nan)
    return float(np.nanmedian(vals))
def tstat(a):
    a = np.asarray(a, float); a = a[np.isfinite(a)]
    return len(a), float(a.mean()), float(a.mean() / (a.std(ddof=1) / math.sqrt(len(a)))) if len(a) > 1 and a.std(ddof=1) > 0 else float('nan')

main_cand, fun = build(S9, True); ctrl_cand, _ = build(S9, False)
ev = [tr for v in main_cand.values() for tr in v]
weeks = sorted({tr['fri'] for tr in ev})
print(f"FUNNEL signals={fun['sig']} buyable_events={len(ev)} indep_weeks={len(weeks)} "
      f"skip noopen={fun['noopen']} limdown={fun['limdown']} limup={fun['limup']} lot0={fun['lot0']} exitvoid={fun['exitvoid']} "
      f"skip_rate={(fun['sig']-len(ev))/fun['sig']:.4f}")

COSTS = [0.0025, 0.005, 0.01]
yend = {y: max(i for i, x in enumerate(days) if int(x[:4]) == y) for y in range(2020, 2027)}
def eq_ratio(r, y0, y1):
    a = r['eq'][yend[y0]-s] if yend[y0] >= s else 1.0
    return float(r['eq'][yend[y1]-s] / a)
for cost in COSTS:
    runs = [run_basket(main_cand, sd, cost) for sd in range(30)]
    cruns = [run_basket(ctrl_cand, 1000 + sd, cost) for sd in range(30)]
    terms = np.array([r['terminal'] for r in runs]); cterms = np.array([r['terminal'] for r in cruns])
    print(f"\nCOST {cost:.4f} terminal med={np.median(terms):.4f} p10={q(terms,10):.4f} p90={q(terms,90):.4f} "
          f"maxDD_med={np.median([max_dd(r['eq']) for r in runs]):.4f} n_trades_med={int(np.median([len(r['trades']) for r in runs]))}")
    print(f"  seg_fac med 21-23={slice_med(runs,cost,lambda y:y<=2023):.4f} 24-26={slice_med(runs,cost,lambda y:y>=2024):.4f}")
    print('  yearly_eqslice med ' + ' '.join(f"{y}={np.median([eq_ratio(r,y-1,y) for r in runs]):.4f}" for y in range(2021,2027)))
    print('  rolling3y_eqslice med ' + ' '.join(f"{y}-{y+2}={np.median([eq_ratio(r,y-1,y+2) for r in runs]):.4f}" for y in range(2021,2025)))
    print(f"  RANDOM terminal med={np.median(cterms):.4f} p10={q(cterms,10):.4f} p90={q(cterms,90):.4f} "
          f"maxDD_med={np.median([max_dd(r['eq']) for r in cruns]):.4f} "
          f"seg={slice_med(cruns,cost,lambda y:y<=2023):.4f}/{slice_med(cruns,cost,lambda y:y>=2024):.4f} "
          f"diff_med={np.median(terms)-np.median(cterms):.4f}")
    for key in ('r_entry', 'r_anchor'):
        wk = {t: np.mean([tr[key] - cost for tr in main_cand[t]]) for t in weeks}
        n, mu, tv = tstat(list(wk.values()))
        cwk = {t: np.mean([tr[key] - cost for tr in ctrl_cand[t]]) for t in weeks if ctrl_cand[t]}
        dn, dmu, dtv = tstat([wk[t] - cwk[t] for t in weeks if t in cwk])
        print(f"  WEEKLY {key} n={n} mean={mu:.4f} t={tv:.3f} | paired_diff_vs_random mean={dmu:.4f} t={dtv:.3f} n={dn}")

elig = np.isfinite(C[:-1]) & np.isfinite(C[1:]) & (~isST[1:]) & (C[:-1] >= 3)
dret = np.where(elig, C[1:] / np.where(C[:-1] == 0, np.nan, C[:-1]) - 1, np.nan)
ew_daily = np.nanmean(dret, axis=1)
def ew_prod(t0, t1): return float(np.prod(1 + ew_daily[t0:t1]))
ew_full = ew_prod(s, e); ew_2123 = ew_prod(s, days.index('2023-12-29')); ew_2426 = ew_prod(days.index('2023-12-29'), e)
print(f"\nEW full={ew_full:.4f} seg21-23={ew_2123:.4f} seg24-26={ew_2426:.4f}")
for y in range(2021, 2027):
    idx = [i for i, x in enumerate(days) if int(x[:4]) == y and s <= i <= e]
    base = s if y == 2021 else max(i for i, x in enumerate(days) if int(x[:4]) == y - 1)
    print(f"  EW yearly {y}={ew_prod(base, idx[-1]):.4f} ndays={len(idx)}")
for cost in COSTS:
    diffs = [np.mean([tr['r_anchor'] - cost for tr in main_cand[t]]) - (ew_prod(t, t + 5) - 1) for t in weeks]
    n, mu, tv = tstat(diffs)
    print(f"  WEEKLY_DIFF vs EW cost={cost:.4f} r_anchor n={n} mean={mu:.4f} t={tv:.3f} (anchor differs, reference only)")

# ---------- latest 10 trading days, daily review ----------
print("\n=== LATEST10 DAILY REVIEW (panel end = last day; PIT pool, no C[t+10] gate) ===")
tot = dict(pool=0, sig=0, buy=0, done=0, pending=0, unbuy=0)
done_rets = []
for t in range(T - 10, T):
    wd = datetime.strptime(days[t], '%Y-%m-%d').strftime('%a')
    if wd != 'Fri':
        print(f"DAY {days[t]} {wd} non-pool-day signals=0 (R1 pools Fri close only)")
        continue
    thr = np.where(isST[t-40:t], 0.048, 0.095)
    lu = (R[t-40:t] >= thr).sum(axis=0); r20 = Cf[t] / Cf[t-20] - 1
    pool = np.isfinite(C[t]) & (C[t] >= 3) & (~isST[t]) & (R[t] < 0.095) & (lu >= 6) & np.isfinite(r20) & (r20 >= 0)
    sig = np.where(pool & np.isfinite(C[t+1]) & (R[t+1] >= np.where(isST[t+1], 0.048, 0.095)))[0] if t + 1 < T else np.array([], dtype=int)
    en = t + 2
    print(f"DAY {days[t]} Fri POOL S9_pit={int(pool.sum())} t+1={days[t+1] if t+1<T else 'OUT'} "
          f"signals_t1LU={len(sig)} entry_day={days[en] if en<T else 'OUT'} exit_target_idx=en+5")
    tot['pool'] += int(pool.sum()); tot['sig'] += len(sig)
    nbuy = 0
    for i in sig:
        rel = O[en, i] / C[t+1, i] - 1 if en < T else np.nan
        buyable_i = en < T and np.isfinite(O[en, i]) and (-0.095 < rel < 0.095)
        sh = int(CAPITAL // (O[en, i] * 100)) * 100 if buyable_i else 0
        if not buyable_i or sh <= 0:
            why = 'noopen/suspended' if not np.isfinite(O[en, i]) else ('limup_open' if rel >= 0.095 else ('limdown_open' if rel <= -0.095 else 'lot0'))
            print(f"  SIG {syms[i]} t1close={C[t+1,i]:.4f} entry_open={O[en,i] if en<T else float('nan'):.4f} rel={rel:.4f} buyable=0 why={why}")
            tot['unbuy'] += 1; continue
        nbuy += 1; tot['buy'] += 1
        f_frac = sh * O[en, i] / CAPITAL
        ex = en + 5
        # deferral within panel only; past panel end = incomplete
        while ex < T and ((not np.isfinite(C[ex, i])) or R[ex, i] <= -0.095):
            ex += 1
        if ex >= T:
            print(f"  SIG {syms[i]} t1close={C[t+1,i]:.4f} entry {days[en]} open={O[en,i]:.4f} rel={rel:.4f} "
                  f"buyable=1 shares={sh} f={f_frac:.4f} exit=INCOMPLETE (en+5 past panel end {days[-1]}) net_ret=UNVERIFIED")
            tot['pending'] += 1
        else:
            r = C[ex, i] / O[en, i] - 1; done_rets.append(r)
            print(f"  SIG {syms[i]} t1close={C[t+1,i]:.4f} entry {days[en]} open={O[en,i]:.4f} rel={rel:.4f} "
                  f"buyable=1 shares={sh} f={f_frac:.4f} exit {days[ex]} close={C[ex,i]:.4f} r_entry={r:.4f} "
                  f"net_event_0.25={r-0.0025:.4f} net_event_0.5={r-0.005:.4f} net_event_1={r-0.01:.4f} "
                  f"fac_0.5={1+f_frac*(r-0.005):.4f}")
            tot['done'] += 1
    print(f"  COHORT {days[t]} pool={int(pool.sum())} signals={len(sig)} buyable={nbuy} "
          f"buyable_share={nbuy/len(sig) if len(sig) else float('nan'):.4f}")
print(f"LATEST10 TOTAL pool={tot['pool']} signals={tot['sig']} buyable={tot['buy']} "
      f"buyable_share={tot['buy']/tot['sig'] if tot['sig'] else float('nan'):.4f} "
      f"completed={tot['done']} pending_exit={tot['pending']} unbuyable={tot['unbuy']}")
if done_rets:
    a = np.array(done_rets)
    print(f"COMPLETED n={len(a)} r_entry mean={a.mean():.4f} median={np.median(a):.4f} "
          f"net_mean_0.25={a.mean()-0.0025:.4f} net_mean_0.5={a.mean()-0.005:.4f} net_mean_1={a.mean()-0.01:.4f} "
          f"win_net0.5={int((a-0.005>0).sum())}/{len(a)}")
print("TRIALS: 0 new parameter sets; 1 frozen rule x3 costs + 2 controls; latest10 descriptive only, no scan")
print("DONE 1835")
