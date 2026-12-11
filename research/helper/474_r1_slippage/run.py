#!/usr/bin/env python3
"""474 — R1 (S9A, item 09/104, frozen 43) entry-slippage stress test.
Buy price = t+2 open * (1+slip), slip in {0, 0.3%, 0.5%, 1.0%}, plus flat 0.5% roundtrip cost.
r_entry' = (1+r_entry)/(1+slip)-1 ; lot shares recomputed at slipped price (100-share lots, 10k capital).
No parameter tuning: R1 already falsified at slip=0 (median 0.0037x); this only measures how much worse.
Imports the FROZEN 43 module (deterministic re-run; JSON hash verified unchanged). Paper only, no network.
"""
import hashlib, importlib.util, json, os
import numpy as np
from scipy import stats

PKG = '/home/hatch/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/09-r1/pkg/09_pool_split_tradable'
WORK = '/home/hatch/workspace/18w-work'
COST = 0.005
SLIPS = [0.0, 0.003, 0.005, 0.01]

def _sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

jb = _sha(f'{WORK}/43_pool_split_tradable.json')
spec = importlib.util.spec_from_file_location('m43', os.path.join(PKG, 'run.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
ja = _sha(f'{WORK}/43_pool_split_tradable.json')
print(f'JSON-BEFORE {jb}\nJSON-AFTER {ja} identical={jb == ja}', flush=True)
assert jb == ja, 'frozen 43 re-run changed JSON — STOP'

O, C, isST, days, entries = m.O, m.C, m.isST, m.days, m.entries

def slipped(trades_by_day, slip):
    out = {}
    for t, v in trades_by_day.items():
        nv = []
        for tr in v:
            ep = O[tr['en'], tr['i']] * (1 + slip)
            sh = int(m.CAPITAL // (ep * 100)) * 100
            if sh <= 0:
                continue
            d = dict(tr)
            d['f'] = float(sh * ep / m.CAPITAL)
            d['r_entry'] = float((1 + tr['r_entry']) / (1 + slip) - 1)
            nv.append(d)
        out[t] = nv
    return out

def basket(trades_by_day, cost=COST, seeds=range(30)):
    """Same selection as frozen m.run_basket (seed rng, free=ex+1); terminal/seg/yearly by compounding.
    maxDD from trade-exit equity points (daily mark-to-market not rebuilt; slip=0 cross-checked vs frozen)."""
    runs = []
    for sd in seeds:
        rng = np.random.default_rng(sd)
        taken, free = [], entries[0]
        for t in entries:
            if t + 2 < free or t + 2 > m.LAST:
                continue
            cands = trades_by_day.get(t, [])
            if not cands:
                continue
            tr = dict(cands[int(rng.integers(len(cands)))])
            taken.append(tr)
            free = tr['ex'] + 1
        fac = np.array([1 + t['f'] * (t['r_entry'] - cost) for t in taken])
        eq = np.concatenate([[1.0], np.cumprod(fac)])
        peak = np.maximum.accumulate(eq)
        runs.append(dict(terminal=float(eq[-1]), trades=taken, fac=fac,
                         max_dd=float((eq / np.maximum(peak, 1e-12) - 1).min())))
    terms = np.array([r['terminal'] for r in runs])
    def slice_med(mask_fn):
        vals = []
        for r in runs:
            f = [fc for fc, t in zip(r['fac'], r['trades']) if mask_fn(t['yr'])]
            vals.append(float(np.prod(f)) if f else np.nan)
        return round(float(np.nanmedian(vals)), 4)
    ev = [t for v in trades_by_day.values() for t in v]
    re_ = np.array([t['r_entry'] - cost for t in ev])
    return dict(
        n_trades=len(ev), n_basket_median=int(np.median([len(r['trades']) for r in runs])),
        terminal_median=round(float(np.median(terms)), 4),
        terminal_p10=round(float(np.percentile(terms, 10)), 4),
        terminal_p90=round(float(np.percentile(terms, 90)), 4),
        max_dd_median_exitpoints=round(float(np.median([r['max_dd'] for r in runs])), 4),
        seg_21_23=slice_med(lambda y: y <= 2023), seg_24_26=slice_med(lambda y: y >= 2024),
        yearly={str(y): slice_med(lambda yy, y=y: yy == y) for y in range(2021, 2027)},
        rolling3={f'{y}-{y+2}': slice_med(lambda yy, y=y: y <= yy <= y + 2) for y in range(2021, 2025)},
        event_entry_mean=round(float(np.mean(re_)), 4),
        event_entry_med=round(float(np.median(re_)), 4),
        event_hit=round(float(np.mean(re_ > 0)), 3)), runs

def weekly_means(trades_by_day):
    return {t: float(np.mean([tr['r_entry'] - COST for tr in v]))
            for t, v in trades_by_day.items() if v}

def t1(x):
    a = np.array(x); t, p = stats.ttest_1samp(a, 0.0)
    return dict(n=len(a), mean=round(float(np.mean(a)), 4), t=round(float(t), 3), p=round(float(p), 4))

def tp(x, y):
    a, b = np.array(x), np.array(y); t, p = stats.ttest_rel(a, b)
    return dict(n=len(a), mean_diff=round(float(np.mean(a - b)), 4), t=round(float(t), 3), p=round(float(p), 4))

# main grid S9A (must match frozen: 647 buyable)
gA = m.build_grid(m.S9, 'A')
assert sum(len(v) for v in gA['trades'].values()) == 647
# controls: same-pool random (no t+1 filter) + non-LU group (depth.py build_grid2 logic, minimal copy)
ctrl = m.build_control(m.S9)
def build_nonlu():
    SIG = m.S9 & m.t1_finite & (~m.t1_lu)
    out = {}
    for w, t in enumerate(entries):
        sig = np.where(SIG[w])[0]
        en = t + 2
        if len(sig) == 0:
            out[t] = []; continue
        ep_arr = O[en]
        rel = ep_arr / C[t + 1] - 1
        entry_ok = np.isfinite(ep_arr) & (rel < 0.095) & (rel > -0.095)
        ex, ok = m.defer_close(np.full(m.N, en + 5, dtype=np.int32))
        ok &= entry_ok
        day = []
        for i in sig:
            if not ok[i]:
                continue
            ep = ep_arr[i]
            if not np.isfinite(ep) or ep <= 0:
                continue
            sh = int(m.CAPITAL // (ep * 100)) * 100
            if sh <= 0:
                continue
            xp = C[ex[i], i]
            day.append(dict(en=int(en), ex=int(ex[i]), i=int(i), sym=m.syms[i],
                            f=float(sh * ep / m.CAPITAL), r_entry=float(xp / ep - 1),
                            yr=int(m.yrs[t]), date=days[t]))
        out[t] = day
    return out
gNL = build_nonlu()
print(f"controls: random_cands={sum(len(v) for v in ctrl.values())} nonlu={sum(len(v) for v in gNL.values())} (frozen: 7568 / 6921)", flush=True)

results = {}
for slip in SLIPS:
    sm, _ = basket(slipped(gA['trades'], slip))
    wA = weekly_means(slipped(gA['trades'], slip))
    wC = weekly_means(slipped(ctrl, slip))
    wNL = weekly_means(slipped(gNL, slip))
    c1, c2 = sorted(set(wA) & set(wC)), sorted(set(wA) & set(wNL))
    sm['weekly_t_entry'] = t1([wA[t] for t in sorted(wA)])
    sm['paired_t_vs_random'] = tp([wA[t] for t in c1], [wC[t] for t in c1])
    sm['paired_t_vs_nonlu'] = tp([wA[t] for t in c2], [wNL[t] for t in c2])
    # control basket medians at same slip (random seeds 1000+sd as frozen)
    sm['random_ctrl_median'] = basket(slipped(ctrl, slip), seeds=range(1000, 1030))[0]['terminal_median']
    sm['nonlu_ctrl_median'] = basket(slipped(gNL, slip))[0]['terminal_median']
    results[str(slip)] = sm
    print(f"SLIP {slip:.3%} + cost 0.5%: " + json.dumps(sm, ensure_ascii=False), flush=True)

# validation vs frozen published numbers at slip=0
v = results['0.0']
print('VALIDATION slip=0 vs frozen 09: median exp 0.0037 got', v['terminal_median'],
      '| p10 exp 0.0016 got', v['terminal_p10'], '| p90 exp 0.0141 got', v['terminal_p90'],
      '| seg exp 0.0396/0.0954 got', v['seg_21_23'], v['seg_24_26'],
      '| event_entry exp -0.0283/-0.0541 got', v['event_entry_mean'], v['event_entry_med'],
      '| random exp 0.1394 got', v['random_ctrl_median'],
      '| nonlu exp 0.1138 got', v['nonlu_ctrl_median'], flush=True)
print('NOTE yearly/rolling here = trade-compounding slice by Friday year; frozen yearly = equity-curve slice (slightly different, both <<1). maxDD here = exit-points only.', flush=True)
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results.json'), 'w') as f:
    json.dump(results, f, indent=2, ensure_ascii=False)
print('DONE 474 — results.json written', flush=True)
