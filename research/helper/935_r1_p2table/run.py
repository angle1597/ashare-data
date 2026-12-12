#!/usr/bin/env python3
"""935 R1池内分流 三档成本x两段x对照组 完整P2固定表.
冻结规则=43号/09报告主格S9A,不新扫参:
 周五收盘定池 S9: 主板, C[t]有限且>=3, 非ST(t时点), R[t]<9.5%, 前40日涨停>=6, 20日收益>=0;
 t+1涨停(R>=9.5%, ST 4.8%) -> t+2开盘买(开盘相对t+1收盘在(-9.5%,+9.5%), 100股整手, 1万单票);
 持至 en+5 收盘卖(缺失/跌停顺延<=60日). 篮子30 seeds(0..29), 单票滚动, free=ex+1.
对照: 同池随机(无t+1过滤, seeds1000..1029, 同入离场) + 主板等权日再平衡(前日收盘>=3/非ST, 无成本).
成本三档 0.25/0.5/1% 均为往返总扣减(同43: fac=1+f*(r_entry-cost)).
两段/逐年/滚动3年: 每seed按入场年(周五年份) fac连乘后取中位(同43 seg_terms口径).
周t: 事件层按周五周等权(周内交易净收益均值)再t检验(同09 depth口径).
锚点对账439/09: 647笔/198周, 终值中位0.0049/0.0037/0.0022, 两段0.5% 0.0396/0.0954,
 随机中位0.1394, 主板等权1.3244, r_entry周t=-2.944.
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
print(f'panel {T}x{N} {days[0]}..{days[-1]} mainboard_prefix_all='
      f"{all(x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms)}")
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros((T, N)); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0
yrs = np.array([int(x[:4]) for x in days])
s = days.index('2021-01-04'); e = days.index('2026-11-30'); LAST = T - 1
fri = [t for t, x in enumerate(days) if datetime.strptime(x, '%Y-%m-%d').weekday() == 4]
entries = [t for t in fri if t >= 250 and t + 20 < T]; W = len(entries); ent = np.array(entries)
print(f'entries W={W} {days[entries[0]]}..{days[entries[-1]]} window 2021-01-04..2026-11-30')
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
    """候选表 by Friday; t1_filter=True为S9A主格, False为同池随机对照候选全集."""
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
        tr = dict(c[int(rng.integers(len(c)))]); assert tr['ex'] > tr['en']  # T+1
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
    return float(np.nanmedian(vals)), q([v for v in vals if np.isfinite(v)], 10), q([v for v in vals if np.isfinite(v)], 90)
def tstat(a):
    a = np.asarray(a, float); a = a[np.isfinite(a)]
    return len(a), float(a.mean()), float(a.mean() / (a.std(ddof=1) / math.sqrt(len(a)))) if len(a) > 1 and a.std(ddof=1) > 0 else float('nan')

main_cand, fun = build(S9, True); ctrl_cand, _ = build(S9, False)
ev = [tr for v in main_cand.values() for tr in v]
weeks = sorted({tr['fri'] for tr in ev})
print(f"FUNNEL signals={fun['sig']} buyable_events={len(ev)} indep_weeks={len(weeks)} "
      f"skip noopen={fun['noopen']} limdown={fun['limdown']} limup={fun['limup']} lot0={fun['lot0']} exitvoid={fun['exitvoid']} "
      f"skip_rate={(fun['sig']-len(ev))/fun['sig']:.4f}")
print(f"event hold ex-en min={min(t['ex']-t['en'] for t in ev)} max={max(t['ex']-t['en'] for t in ev)} "
      f"entry {days[min(t['en'] for t in ev)]}..{days[max(t['en'] for t in ev)]}")
print(f"control candidates={sum(len(v) for v in ctrl_cand.values())} on {sum(1 for v in ctrl_cand.values() if v)} fridays")

COSTS = [0.0025, 0.005, 0.01]
res = {}
for cost in COSTS:
    runs = [run_basket(main_cand, sd, cost) for sd in range(30)]
    cruns = [run_basket(ctrl_cand, 1000 + sd, cost) for sd in range(30)]
    terms = np.array([r['terminal'] for r in runs]); cterms = np.array([r['terminal'] for r in cruns])
    seg = {k: slice_med(runs, cost, f) for k, f in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024))}
    cseg = {k: slice_med(cruns, cost, f) for k, f in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024))}
    yearly = {y: slice_med(runs, cost, lambda yy, y=y: yy == y) for y in range(2021, 2027)}
    roll = {f'{y}-{y+2}': slice_med(runs, cost, lambda yy, y=y: y <= yy <= y + 2) for y in range(2021, 2025)}
    print(f"\nCOST {cost:.4f} main terminal med={np.median(terms):.4f} p10={q(terms,10):.4f} p90={q(terms,90):.4f} "
          f"maxDD_med={np.median([max_dd(r['eq']) for r in runs]):.4f} n_trades_med={int(np.median([len(r['trades']) for r in runs]))}")
    print(f"  seg21-23 med={seg['21-23'][0]:.4f} p10={seg['21-23'][1]:.4f} p90={seg['21-23'][2]:.4f} | "
          f"seg24-26 med={seg['24-26'][0]:.4f} p10={seg['24-26'][1]:.4f} p90={seg['24-26'][2]:.4f}")
    print('  yearly med ' + ' '.join(f"{y}={yearly[y][0]:.4f}" for y in yearly))
    print('  yearly p10 ' + ' '.join(f"{y}={yearly[y][1]:.4f}" for y in yearly))
    print('  yearly p90 ' + ' '.join(f"{y}={yearly[y][2]:.4f}" for y in yearly))
    print('  rolling3y med ' + ' '.join(f"{k}={v[0]:.4f}" for k, v in roll.items()))
    # equity-curve slice version (09 depth yearly/rolling口径): eq at year-end / prior year-end
    yend = {y: max(i for i, x in enumerate(days) if int(x[:4]) == y) for y in range(2020, 2027)}
    def eq_ratio(r, y0, y1):  # eq[end y1]/eq[end y0]; eq starts 2021-01-04=1 (before that=1)
        a = r['eq'][yend[y0]-s] if yend[y0] >= s else 1.0
        return float(r['eq'][yend[y1]-s] / a)
    print('  yearly_eqslice med ' + ' '.join(f"{y}={np.median([eq_ratio(r,y-1,y) for r in runs]):.4f}" for y in range(2021,2027)))
    print('  yearly_eqslice p10 ' + ' '.join(f"{y}={q([eq_ratio(r,y-1,y) for r in runs],10):.4f}" for y in range(2021,2027)))
    print('  yearly_eqslice p90 ' + ' '.join(f"{y}={q([eq_ratio(r,y-1,y) for r in runs],90):.4f}" for y in range(2021,2027)))
    print('  rolling3y_eqslice med ' + ' '.join(f"{y}-{y+2}={np.median([eq_ratio(r,y-1,y+2) for r in runs]):.4f}" for y in range(2021,2025)))
    print(f"  seg_eqslice med 21-23={np.median([eq_ratio(r,2020,2023) for r in runs]):.4f} 24-26={np.median([eq_ratio(r,2023,2026) for r in runs]):.4f} (2026 eq to {days[-1]})")
    print(f"  RANDOM terminal med={np.median(cterms):.4f} p10={q(cterms,10):.4f} p90={q(cterms,90):.4f} "
          f"maxDD_med={np.median([max_dd(r['eq']) for r in cruns]):.4f} seg={cseg['21-23'][0]:.4f}/{cseg['24-26'][0]:.4f} "
          f"diff_med={np.median(terms)-np.median(cterms):.4f} n_trades_med={int(np.median([len(r['trades']) for r in cruns]))}")
    # weekly event t (r_entry / r_anchor) + paired diffs vs random-candidate weekly mean
    for key in ('r_entry', 'r_anchor'):
        wk = {t: np.mean([tr[key] - cost for tr in main_cand[t]]) for t in weeks}
        n, mu, tv = tstat(list(wk.values()))
        cwk = {t: np.mean([tr[key] - cost for tr in ctrl_cand[t]]) for t in weeks if ctrl_cand[t]}
        dn, dmu, dtv = tstat([wk[t] - cwk[t] for t in weeks if t in cwk])
        cmu = float(np.mean(list(cwk.values())))
        print(f"  WEEKLY {key} n={n} mean={mu:.4f} t={tv:.3f} | random_cand_weekly_mean={cmu:.4f} "
              f"paired_diff mean={dmu:.4f} t={dtv:.3f} n={dn}")
    res[cost] = (runs, cruns)

# main-board equal weight, daily rebalance, prev-close filter (09 bench_ew口径), no cost
elig = np.isfinite(C[:-1]) & np.isfinite(C[1:]) & (~isST[1:]) & (C[:-1] >= 3)  # 09 bench口径:当日ST/前日价>=3,基期2021-01-04收盘
dret = np.where(elig, C[1:] / np.where(C[:-1] == 0, np.nan, C[:-1]) - 1, np.nan)
ew_daily = np.nanmean(dret, axis=1)  # index t-1 -> return on day t
def ew_prod(t0, t1):  # product of daily rets on days (t0, t1]
    return float(np.prod(1 + ew_daily[t0:t1]))
ew_full = ew_prod(s, e); ew_2123 = ew_prod(s, days.index('2023-12-29'))
ew_2426 = ew_prod(days.index('2023-12-29'), e)
print(f"\nEW mainboard daily-rebal prevclose>=3 nonST nocost full2021-01-04..2026-11-30={ew_full:.4f} "
      f"seg21-23={ew_2123:.4f} seg24-26={ew_2426:.4f} prod_check={ew_2123*ew_2426:.4f}")
for y in range(2021, 2027):
    idx = [i for i, x in enumerate(days) if int(x[:4]) == y and s <= i <= e]
    base = s if y == 2021 else max(i for i, x in enumerate(days) if int(x[:4]) == y - 1)
    print(f"  EW yearly {y}={ew_prod(base, idx[-1]):.4f} ndays={len(idx)}")
# weekly diff vs EW: S9A r_anchor weekly mean - EW Fri->nextFri (09注:锚不同,仅参考); also r_entry版
for cost in COSTS:
    for key in ('r_anchor', 'r_entry'):
        diffs = []
        for t in weeks:
            wk = np.mean([tr[key] - cost for tr in main_cand[t]])
            diffs.append(wk - (ew_prod(t, t + 5) - 1))
        n, mu, tv = tstat(diffs)
        print(f"  WEEKLY_DIFF vs EW cost={cost:.4f} {key} n={n} mean={mu:.4f} t={tv:.3f} (anchor differs, reference only)")

print("\nANCHOR CHECK vs 439/09: expect events647 weeks198 med0.0049/0.0037/0.0022 "
      "seg0.5 0.0396/0.0954 random0.1394 EW1.3244(1.1856/1.1171) r_entry_wk_t@0.5 -2.944 maxDD@0.5 -0.9968")
print("TRIALS: 0 new parameter sets; 1 frozen rule x3 costs + 2 controls (random/EW); no scan")
print("DONE 935")
