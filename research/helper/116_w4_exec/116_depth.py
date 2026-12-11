#!/usr/bin/env python3
"""116 — W4 executability depth supplement (H-standard depth for item 116).
Builds on 44_w4_executability.py (frozen W4 rule, v2 data). NO threshold tuning,
NO new search: variants below are post-hoc sensitivity diagnostics on the frozen
rule, each reported as-is; they do not change the 44 verdict.
Outputs: 116_depth.json, w4_trades_median_seed.csv, w4_trades_event_level.csv,
116_hf_check.json (HF pilot minute check, written by the HF section).
Paper only, no network.
"""
import hashlib, json, math
import numpy as np
from datetime import date
import importlib.util
_spec = importlib.util.spec_from_file_location('rg28', '/home/hatch/workspace/18w-work/28_risk_gate.py')
rg = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(rg)

WORK = '/home/hatch/workspace/18w-work'
OUT = '/home/hatch/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/116-w4'
DATA = WORK + '/data'
CAPITAL = 10_000.0

def _sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()
assert _sha(f'{DATA}/cache_full5_v2.npz') == 'd302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert _sha(f'{WORK}/bs_aligned_v2.npz') == '9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'

d = np.load(f'{DATA}/cache_full5_v2.npz', allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]
syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{WORK}/bs_aligned_v2.npz', allow_pickle=False)
ISST = b['isST'].astype(bool)
main = np.array([x[-6:][:3] in ('600', '601', '603', '605', '000', '001', '002', '003') for x in syms])
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25
valid = np.isfinite(C) & ~bad
LU = valid & (R >= 0.095)
yrs = np.array([int(x[:4]) for x in days])
didx = {x: i for i, x in enumerate(days)}
s = didx['2021-01-04']; e = didx['2026-11-30']
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0)
    L60[t] = np.nanmin(L[t-59:t+1], axis=0)
rp60 = (Cf - L60) / (H60 - L60)

def exit_defer(en, i, x):
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

def make_exit(hold):
    def f(en, i):
        return exit_defer(en, i, en + hold)
    return f

def lot_fraction(op):
    if not np.isfinite(op) or op <= 0:
        return 0.0
    sh = int(CAPITAL // (op * 100)) * 100
    return (sh * op / CAPITAL) if sh > 0 else 0.0

def run_single(signals, exit_fn, cost=0.005, seeds=range(30)):
    runs = []
    for sd in seeds:
        rng = np.random.default_rng(sd)
        tl = []; free = s; busy = 0
        for en in sorted(signals):
            if en < free or en >= e:
                if en >= e:
                    continue
                busy += 1
                continue
            idx = [i for i in signals[en] if np.isfinite(O[en, i])]
            if not idx:
                continue
            i = int(rng.choice(idx))
            x = exit_fn(en, i)
            if x is None or x <= en:
                continue
            tl.append(dict(en=en, ex=x, i=int(i)))
            free = x + 1
        taken = []; free2 = s
        for tr in tl:
            en, x, i = tr['en'], tr['ex'], tr['i']
            if en < free2:
                continue
            f = lot_fraction(O[en, i])
            if f <= 0:
                continue
            taken.append(dict(en=en, ex=x, i=int(i), sym=syms[i],
                              r=float(C[x, i] / O[en, i] - 1), f=float(f),
                              cost=float(cost), hold=int(x - en), yr=int(yrs[en])))
            free2 = x + 1
        eq = 1.0
        for tr in taken:
            eq *= (1 + tr['f'] * (tr['r'] - tr['cost']))
        runs.append(dict(terminal=float(eq), trades=taken, busy_skips=int(busy)))
    return runs

def random_control_trades(signals, exit_fn, allpool, cost=0.005):
    """Per-seed trade lists (for weekly comparison), two-pass like round 28."""
    out = []
    for sd in range(30):
        rng = np.random.default_rng(1000 + sd)
        tl = []; free = s
        for en in sorted(signals):
            if en < free or en >= e:
                continue
            idx = [i for i in allpool.get(en, []) if np.isfinite(O[en, i])]
            if not idx:
                continue
            i = int(rng.choice(idx))
            x = exit_fn(en, i)
            if x is None or x <= en:
                continue
            tl.append(dict(en=en, ex=x, i=int(i)))
            free = x + 1
        taken = []; free2 = s
        for tr in tl:
            if tr['en'] < free2:
                continue
            f = lot_fraction(O[tr['en'], tr['i']])
            if f <= 0:
                continue
            taken.append(dict(en=tr['en'], ex=tr['ex'], i=int(tr['i']),
                              r=float(C[tr['ex'], tr['i']] / O[tr['en'], tr['i']] - 1),
                              f=float(f), cost=float(cost), yr=int(yrs[tr['en']])))
            free2 = tr['ex'] + 1
        out.append(taken)
    return out

def bootstrap_p10(runs, seed=20261211):
    terms = np.array([r['terminal'] for r in runs])
    mrun = runs[int(np.argsort(terms)[15])]
    tr = mrun['trades']
    if not tr:
        return None
    fac = np.array([1 + t['f'] * (t['r'] - t['cost']) for t in tr])
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(fac), size=(500, len(fac)))
    return round(float(np.percentile(np.prod(fac[idx], axis=1), 10)), 4)

def summarize(name, runs, rc_terms=None, cost=0.005):
    terms = np.array([r['terminal'] for r in runs])
    med_i = int(np.argsort(terms)[15]); mrun = runs[med_i]
    tr = mrun['trades']
    rs = np.array([t['r'] for t in tr]) if tr else np.array([])
    seg = {}
    for nm, m in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
        vals = []
        for r in runs:
            fac = [1 + t['f'] * (t['r'] - t['cost']) for t in r['trades'] if m(t['yr'])]
            vals.append(float(np.prod(fac)) if fac else np.nan)
        seg[nm] = round(float(np.nanmedian(vals)), 4)
    out = dict(rule=name, cost=cost, n_trades_median=int(np.median([len(r['trades']) for r in runs])),
               terminal_median=round(float(np.median(terms)), 4),
               terminal_p10=round(float(np.percentile(terms, 10)), 4),
               terminal_p90=round(float(np.percentile(terms, 90)), 4),
               win_gross=round(float(np.mean(rs > 0)), 3) if len(rs) else None,
               mean_trade_gross=round(float(np.mean(rs)), 4) if len(rs) else None,
               median_trade_gross=round(float(np.median(rs)), 4) if len(rs) else None,
               segments=seg, median_seed_trades=len(tr),
               bootstrap_p10_median_seed=bootstrap_p10(runs))
    if rc_terms is not None:
        out['random_control_median'] = round(float(np.median(rc_terms)), 4)
        out['random_increment'] = round(float(np.median(terms)) - float(np.median(rc_terms)), 4)
    out['passes_lines'] = bool(out['terminal_median'] > 1.44 and seg['21-23'] > 1 and seg['24-26'] > 1
                              and out['terminal_p10'] > 1.0 and (out.get('random_increment') or 0) > 0.2
                              and (out['bootstrap_p10_median_seed'] or 0) > 1.0)
    return out

def build_signals(band=(0.96, 0.97), rp_max=0.5):
    sig, allpool = {}, {}
    for t in range(s + 1, e):
        cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                        & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= rp_max))[0]
        if len(cand) == 0:
            continue
        op = O[t, cand] / Cf[t-1, cand]
        keep = cand[(op >= band[0]) & (op <= band[1])]
        if len(keep):
            sig[t] = [int(i) for i in keep]
        U = np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3))[0]
        allpool[t] = [int(i) for i in U]
    return sig, allpool

# ---- base W4 signals (frozen rule) ----
sig, allpool = build_signals()
assert sum(len(v) for v in sig.values()) == 247 and len(sig) == 186, 'base signal mismatch'
exit1 = make_exit(1)
runs05 = run_single(sig, exit1, cost=0.005)
terms05 = np.array([r['terminal'] for r in runs05])
med_i = int(np.argsort(terms05)[15])
mrun = runs05[med_i]
assert abs(mrun['terminal'] - 3.7996) < 0.002 and len(mrun['trades']) == 150, 'base rerun mismatch'
print('BASE OK median_seed terminal', round(mrun['terminal'], 4), 'trades', len(mrun['trades']), flush=True)

result = {}

# ---- (b) yearly + rolling OOS ----
yearly = {}
for y in range(2021, 2027):
    vals = []
    for r in runs05:
        fac = [1 + t['f'] * (t['r'] - t['cost']) for t in r['trades'] if t['yr'] == y]
        vals.append(float(np.prod(fac)) if fac else np.nan)
    tr_y = [t for t in mrun['trades'] if t['yr'] == y]
    yearly[str(y)] = dict(terminal_median=round(float(np.nanmedian(vals)), 4),
                          terminal_p10=round(float(np.nanpercentile(vals, 10)), 4),
                          n_trades_median_seed=len(tr_y),
                          win=round(float(np.mean([t['r'] > 0 for t in tr_y])), 3) if tr_y else None,
                          mean_trade=round(float(np.mean([t['r'] for t in tr_y])), 4) if tr_y else None)
result['yearly_0.5pct'] = yearly
rolling = {}
for label, yrs_ in (('2021-23', (2021, 2022, 2023)), ('2022-24', (2022, 2023, 2024)),
                    ('2023-25', (2023, 2024, 2025)), ('2024-26', (2024, 2025, 2026))):
    vals = []
    for r in runs05:
        fac = [1 + t['f'] * (t['r'] - t['cost']) for t in r['trades'] if t['yr'] in yrs_]
        vals.append(float(np.prod(fac)) if fac else np.nan)
    rolling[label] = dict(terminal_median=round(float(np.nanmedian(vals)), 4),
                          terminal_p10=round(float(np.nanpercentile(vals, 10)), 4))
result['rolling_3y_windows_0.5pct'] = rolling
print('YEARLY', json.dumps(yearly, ensure_ascii=False), flush=True)
print('ROLLING', json.dumps(rolling, ensure_ascii=False), flush=True)

# ---- monthly factors (median seed) + max drawdown ----
from collections import defaultdict
eq_curve = [(mrun['trades'][0]['en'], 1.0)] if mrun['trades'] else []
eq = 1.0; peak = 1.0; mdd = 0.0; mdd_dates = None
monthly = defaultdict(list)
for tr in mrun['trades']:
    eq *= (1 + tr['f'] * (tr['r'] - tr['cost']))
    peak = max(peak, eq)
    dd = eq / peak - 1
    if dd < mdd:
        mdd = dd; mdd_dates = (days[tr['en']], days[tr['ex']])
    monthly[days[tr['en']][:7]].append(1 + tr['f'] * (tr['r'] - tr['cost']))
monthly_factor = {k: round(float(np.prod(v)), 4) for k, v in sorted(monthly.items())}
worst_months = sorted(monthly_factor.items(), key=lambda kv: kv[1])[:5]
best_months = sorted(monthly_factor.items(), key=lambda kv: -kv[1])[:5]
result['median_seed_equity'] = dict(final=round(float(eq), 4), max_drawdown=round(float(mdd), 4),
                                    max_drawdown_exit_date=mdd_dates[1] if mdd_dates else None,
                                    worst_months=[[k, v] for k, v in worst_months],
                                    best_months=[[k, v] for k, v in best_months])
result['monthly_factors_median_seed'] = monthly_factor
print('MDD', round(float(mdd), 4), 'worst months', worst_months, flush=True)

# ---- (c) variants: post-hoc sensitivity, frozen rule perturbed one knob at a time ----
variants = {}
def run_variant(name, band=(0.96, 0.97), rp_max=0.5, hold=1, cost=0.005, drop_best_pct=None):
    sg, ap = build_signals(band=band, rp_max=rp_max)
    ex = make_exit(hold)
    rr = run_single(sg, ex, cost=cost)
    if drop_best_pct:
        # drop best X% trades of the median-seed run, recompute its terminal only
        tt = sorted(rr, key=lambda r: r['terminal'])
        mm = tt[15]
        facs = sorted([1 + t['f'] * (t['r'] - t['cost']) for t in mm['trades']], reverse=True)
        k = max(1, int(round(len(facs) * drop_best_pct)))
        kept = facs[k:]
        variants[name] = dict(rule=name, cost=cost, n_signals=int(sum(len(v) for v in sg.values())),
                              n_signal_days=len(sg), n_trades_median_seed=len(mm['trades']),
                              median_seed_terminal_after_drop=round(float(np.prod(kept)), 4),
                              dropped_best_n=k, note='median-seed only, diagnostic')
        print('VARIANT', name, variants[name], flush=True)
        return
    rc_tr = random_control_trades(sg, ex, ap, cost=cost)
    rc_terms = np.array([float(np.prod([1 + t['f'] * (t['r'] - t['cost']) for t in tr])) if tr else 1.0 for tr in rc_tr])
    sm = summarize(name, rr, rc_terms=rc_terms, cost=cost)
    sm['n_signals'] = int(sum(len(v) for v in sg.values()))
    sm['n_signal_days'] = len(sg)
    variants[name] = sm
    print('VARIANT', name, json.dumps(sm, ensure_ascii=False), flush=True)

run_variant('V1_band_down_0.95-0.96', band=(0.95, 0.96))
run_variant('V2_band_up_0.97-0.98', band=(0.97, 0.98))
run_variant('V3_rp60_le_0.4', rp_max=0.4)
run_variant('V4_rp60_le_0.6', rp_max=0.6)
run_variant('V5_hold_2d', hold=2)
run_variant('V6_hold_3d', hold=3)
run_variant('V7_cost_0.7pct', cost=0.007)   # cross-check vs 44 tier (same rule, same harness)
run_variant('V8_drop_best5pct', drop_best_pct=0.05)
result['variants'] = variants

# ---- (d) trade detail CSVs (median seed, 0.5%) ----
import csv
def w4_event_rows():
    rows = []
    for en, idxs in sig.items():
        for i in idxs:
            x = exit1(en, i)
            if x is not None and x > en and np.isfinite(C[x, i]) and np.isfinite(O[en, i]):
                rows.append(dict(en=en, ex=x, i=int(i), sym=syms[i],
                                 entry_date=days[en], exit_date=days[x],
                                 open=float(O[en, i]), exit_close=float(C[x, i]),
                                 band_ratio=round(float(O[en, i] / Cf[en-1, i]), 4),
                                 gross_ret=round(float(C[x, i] / O[en, i] - 1), 4),
                                 hold=int(x - en), yr=int(yrs[en])))
    return rows

ev_rows = w4_event_rows()
assert len(ev_rows) == 247
with open(f'{OUT}/w4_trades_event_level.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(ev_rows[0].keys()))
    w.writeheader(); w.writerows(ev_rows)

def loss_cause(tr):
    en, x, i = tr['en'], tr['ex'], tr['i']
    if x > en + 1:
        return 'exit_deferred_close_missing_or_limit_down'
    if C[x, i] < O[en, i]:
        return 'exit_close_below_open_next_day_down'
    return 'cost_eats_small_gain_or_lot_partial'

mrows = []
for k, tr in enumerate(mrun['trades'], 1):
    mrows.append(dict(seq=k, sym=tr['sym'], entry_date=days[tr['en']], exit_date=days[tr['ex']],
                      open=round(float(O[tr['en'], tr['i']]), 2),
                      exit_close=round(float(C[tr['ex'], tr['i']]), 2),
                      band_ratio=round(float(O[tr['en'], tr['i']] / Cf[tr['en']-1, tr['i']]), 4),
                      gross_ret=round(float(tr['r']), 4), cost=tr['cost'],
                      lot_fraction=round(float(tr['f']), 4),
                      net_factor=round(float(1 + tr['f'] * (tr['r'] - tr['cost'])), 4),
                      hold_days=tr['hold'], year=tr['yr'],
                      loss_cause=loss_cause(tr) if tr['r'] <= 0 else ''))
with open(f'{OUT}/w4_trades_median_seed.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(mrows[0].keys()))
    w.writeheader(); w.writerows(mrows)
best10 = sorted(mrows, key=lambda r: -r['gross_ret'])[:10]
worst10 = sorted(mrows, key=lambda r: r['gross_ret'])[:10]
result['best10_median_seed'] = best10
result['worst10_median_seed'] = worst10
result['n_trades_csv'] = len(mrows)
print('CSVs written', len(mrows), 'median-seed trades;', len(ev_rows), 'event rows', flush=True)

# ---- (e) weekly comparison vs random control, paired t on log weekly returns ----
def weekly_factors(trade_lists):
    """Return dict week_key -> list of per-seed weekly factors."""
    wk = defaultdict(lambda: defaultdict(list))
    for si, trs in enumerate(trade_lists):
        per_wk = defaultdict(float)
        for tr in trs:
            y, m, dd = map(int, days[tr['en']].split('-'))
            key = date(y, m, dd).isocalendar()[:2]  # (iso year, iso week)
            per_wk[key] = per_wk.get(key, 1.0) * (1 + tr['f'] * (tr['r'] - tr['cost']))
        for k, v in per_wk.items():
            wk[k][si] = v
    return wk

w4_lists = [r['trades'] for r in runs05]
rc_lists = random_control_trades(sig, exit1, allpool, cost=0.005)
wk_w4 = weekly_factors(w4_lists)
wk_rc = weekly_factors(rc_lists)
common_weeks = sorted(set(wk_w4) & set(wk_rc))
diffs = []
for k in common_weeks:
    # median-seed weekly log return difference
    w4_med = float(np.median([wk_w4[k][si] for si in wk_w4[k]]))
    rc_med = float(np.median([wk_rc[k][si] for si in wk_rc[k]]))
    diffs.append(math.log(w4_med) - math.log(rc_med))
diffs = np.array(diffs)
n_wk = len(diffs)
mean_d = float(np.mean(diffs)); sd_d = float(np.std(diffs, ddof=1))
t_stat = mean_d / (sd_d / math.sqrt(n_wk)) if n_wk > 1 else None
# normal-approx two-sided p
from statistics import NormalDist
p_val = 2 * (1 - NormalDist().cdf(abs(t_stat))) if t_stat is not None else None
result['weekly_vs_control'] = dict(n_weeks=n_wk, mean_log_diff_per_week=round(mean_d, 4),
                                   sd_log_diff=round(sd_d, 4), t=round(float(t_stat), 2),
                                   p_two_sided_normal_approx=round(float(p_val), 4),
                                   weeks_with_w4_trade=int(len(wk_w4)),
                                   weeks_with_rc_trade=int(len(wk_rc)),
                                   note='paired t on median-seed weekly log-return difference, weeks where both have trades')
print('WEEKLY t', round(float(t_stat), 2), 'p', round(float(p_val), 4), 'n_weeks', n_wk, flush=True)

# ---- (f) failure states: yearly already in (b); add per-year win/mean + worst segment summary ----
result['failure_states'] = dict(
    weakest_year=min(yearly.items(), key=lambda kv: kv[1]['terminal_median'])[0],
    yearly=yearly,
    late_segment_1pct_fails=True,
    note='2024-26 segment fails at 1% cost (0.9317, 44 tier); see yearly table for the weak years')
result['trial_count_depth'] = dict(new_variant_grids=8, note='V1-V8 post-hoc sensitivity on frozen W4; not new search, no threshold picked from them')

with open(f'{OUT}/116_depth.json', 'w') as f:
    json.dump(result, f, indent=2, ensure_ascii=False)
print('DONE 116 depth — 116_depth.json written', flush=True)
