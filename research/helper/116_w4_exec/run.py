#!/usr/bin/env python3
"""44 — W4 EXECUTABILITY REVIEW (prereg 44_w4_executability_prereg.md, frozen before running).
Replicate W4 exactly as round 28, then audit executability: candidate funnel,
open-band hit rate, skip rate among band hits, R1-R8 full gate, cost tiers
0.5/0.7/1.0% five-line each. No new parameter search. Paper only, no network.
SHA gate: stop on mismatch. Reproduction gate: stop on any mismatch vs 28.
"""
import hashlib, json, sys
import numpy as np
from datetime import date
sys.path.insert(0, '/home/hatch/workspace/18w-work')
import importlib.util
_spec = importlib.util.spec_from_file_location('rg28', '/home/hatch/workspace/18w-work/28_risk_gate.py')
rg = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(rg)

WORK = '/home/hatch/workspace/18w-work'
DATA = WORK + '/data'
CAPITAL = 10_000.0

print('RISK GATE SELFTEST:', json.dumps(rg.selftest(), ensure_ascii=False), flush=True)

def _sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

EXP_CACHE_SHA = 'd302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
EXP_BS_SHA = '9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
got_cache = _sha(f'{DATA}/cache_full5_v2.npz')
got_bs = _sha(f'{WORK}/bs_aligned_v2.npz')
print(f'SHA cache_full5_v2.npz {got_cache}', flush=True)
print(f'SHA bs_aligned_v2.npz {got_bs}', flush=True)
assert got_cache == EXP_CACHE_SHA, 'cache SHA mismatch — STOP'
assert got_bs == EXP_BS_SHA, 'bs SHA mismatch — STOP'
print('SHA GATE PASSED', flush=True)

d = np.load(f'{DATA}/cache_full5_v2.npz', allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]
syms = [str(s) for s in d['syms']]
T, N = C.shape
assert (T, N) == (1500, 3446)
b = np.load(f'{WORK}/bs_aligned_v2.npz', allow_pickle=False)
ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600', '601', '603', '605', '000', '001', '002', '003') for x in syms])
assert main.all(), 'universe not all main-board — STOP'
print(f'v2 universe T={T} N={N} {days[0]}..{days[-1]}', flush=True)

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
YEARS = 5.92

# rp60 exactly as round 28: trailing 60d max High / min Low incl. current day
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t - 59:t + 1], axis=0)
    L60[t] = np.nanmin(L[t - 59:t + 1], axis=0)
rp60 = (Cf - L60) / (H60 - L60)
print('rp60 ready', flush=True)

def exit_defer(en, i, x):
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

def exit_next_close(en, i):
    return exit_defer(en, i, en + 1)

def lot_fraction(open_price):
    if not np.isfinite(open_price) or open_price <= 0:
        return 0.0
    sh = int(CAPITAL // (open_price * 100)) * 100
    return (sh * open_price / CAPITAL) if sh > 0 else 0.0

def run_single(signals, exit_fn, cost=0.005, seeds=range(30)):
    """TWO-PASS, verbatim from round 28 run_single (amendment A): pass 1 picks
    trades and advances `free` (capital busy) even for trades that later fail
    the lot check; pass 2 applies the lot filter. The 29 one-pass variant
    differs exactly here and fails the W4 reproduction gate."""
    runs = []
    for sd in seeds:
        rng = np.random.default_rng(sd)
        tl = []
        free = s; busy = 0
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
        taken = []
        free2 = s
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

def summarize_runs(name, runs, cost=0.005):
    terms = np.array([r['terminal'] for r in runs])
    med_i = int(np.argsort(terms)[15]); mrun = runs[med_i]
    tr = mrun['trades']; rs = np.array([t['r'] for t in tr]) if tr else np.array([])
    seg = {}
    for nm, m in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
        vals = []
        for r in runs:
            fac = [1 + t['f'] * (t['r'] - t['cost']) for t in r['trades'] if m(t['yr'])]
            vals.append(float(np.prod(fac)) if fac else np.nan)
        seg[nm] = round(float(np.nanmedian(vals)), 4)
    return dict(rule=name, cost=cost, n_trades_median=int(np.median([len(r['trades']) for r in runs])),
                terminal_median=round(float(np.median(terms)), 4),
                terminal_p10=round(float(np.percentile(terms, 10)), 4),
                terminal_p90=round(float(np.percentile(terms, 90)), 4),
                win_gross=round(float(np.mean(rs > 0)), 3) if len(rs) else None,
                mean_trade_gross=round(float(np.mean(rs)), 4) if len(rs) else None,
                median_trade_gross=round(float(np.median(rs)), 4) if len(rs) else None,
                segments=seg, median_seed_trades=len(tr),
                busy_skips_median_seed=int(mrun['busy_skips']),
                busy_skips_median=int(np.median([r['busy_skips'] for r in runs])))

def random_control(signals, exit_fn, allpool, cost=0.005):
    """TWO-PASS, verbatim from round 28 random_control_full (amendment A)."""
    terms = []
    for sd in range(30):
        rng = np.random.default_rng(1000 + sd)
        tl = []
        free = s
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
        eq = 1.0
        free2 = s
        for tr in tl:
            if tr['en'] < free2:
                continue
            f = lot_fraction(O[tr['en'], tr['i']])
            if f <= 0:
                continue
            eq *= (1 + f * (float(C[tr['ex'], tr['i']] / O[tr['en'], tr['i']] - 1) - cost))
            free2 = tr['ex'] + 1
        terms.append(eq)
    return dict(terminal_median=round(float(np.median(terms)), 4),
                terminal_p10=round(float(np.percentile(terms, 10)), 4))

def bootstrap_p10(runs, seed=20261211):
    terms = np.array([r['terminal'] for r in runs])
    mrun = runs[int(np.argsort(terms)[15])]
    tr = mrun['trades']
    if not tr:
        return None
    fac = np.array([1 + t['f'] * (t['r'] - t['cost']) for t in tr])
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(fac), size=(500, len(fac)))
    vals = np.prod(fac[idx], axis=1)
    return round(float(np.percentile(vals, 10)), 4)

def passes_lines(summ):
    return bool(summ['terminal_median'] > 1.44 and summ['segments']['21-23'] > 1
                and summ['segments']['24-26'] > 1 and summ['terminal_p10'] > 1.0
                and summ['random_increment'] > 0.2
                and (summ['bootstrap_p10_median_seed'] or 0) > 1.0)

# ---- W4 signals, verbatim from round 28 build_signals('W4') ----
sig, allpool = {}, {}
funnel = dict(n_cand=0, n_band=0, buckets=dict(open_missing=0, lt_0905=0,
             band_low_0905_096=0, band_hit=0, band_high_097_1095=0, sealed_ge_1095=0))
cand_days = set()
for t in range(s + 1, e):
    cand = np.where(LU[t - 1] & ~LU[t - 2] & main & valid[t - 1] & ~ISST[t - 1]
                    & (Cf[t - 1] >= 3) & np.isfinite(rp60[t - 1]) & (rp60[t - 1] <= 0.5))[0]
    if len(cand) == 0:
        continue
    funnel['n_cand'] += len(cand)
    cand_days.add(t)
    op = O[t, cand] / Cf[t - 1, cand]
    for j, i in enumerate(cand):
        r = op[j]
        if not np.isfinite(r):
            funnel['buckets']['open_missing'] += 1
        elif r < 0.905:
            funnel['buckets']['lt_0905'] += 1
        elif r < 0.96:
            funnel['buckets']['band_low_0905_096'] += 1
        elif r <= 0.97:
            funnel['buckets']['band_hit'] += 1
        elif r < 1.095:
            funnel['buckets']['band_high_097_1095'] += 1
        else:
            funnel['buckets']['sealed_ge_1095'] += 1
    keep = cand[(op >= 0.96) & (op <= 0.97)]
    if len(keep):
        sig[t] = [int(i) for i in keep]
    U = np.where(main & valid[t - 1] & ~ISST[t - 1] & (Cf[t - 1] >= 3))[0]
    allpool[t] = [int(i) for i in U]
funnel['n_band'] = funnel['buckets']['band_hit']
funnel['n_cand_days'] = len(cand_days)
funnel['band_hit_rate'] = round(funnel['n_band'] / funnel['n_cand'], 4) if funnel['n_cand'] else None
print('FUNNEL:', json.dumps(funnel, ensure_ascii=False), flush=True)
print('SIGNALS: days', len(sig), 'total', sum(len(v) for v in sig.values()), flush=True)

n_sig_total = int(sum(len(v) for v in sig.values()))
n_sig_days = len(sig)
assert n_sig_total == 247, f'signal total mismatch: {n_sig_total} != 247 — STOP'
assert n_sig_days == 186, f'signal days mismatch: {n_sig_days} != 186 — STOP'
print('SIGNAL COUNT REPRODUCTION GATE PASSED (247 / 186)', flush=True)

# ---- 0.5% replication ----
runs05 = run_single(sig, exit_next_close, cost=0.005)
summ05 = summarize_runs('W4 WAYLON#4 low-open limit-up (adapted)', runs05, cost=0.005)
rc05 = random_control(sig, exit_next_close, allpool, cost=0.005)
summ05['random_control'] = rc05
summ05['random_increment'] = round(summ05['terminal_median'] - rc05['terminal_median'], 4)
summ05['bootstrap_p10_median_seed'] = bootstrap_p10(runs05)
summ05['n_signal_days'] = n_sig_days
summ05['n_signals_total'] = n_sig_total
summ05['passes_lines'] = passes_lines(summ05)
print('W4 0.5%:', json.dumps(summ05, ensure_ascii=False), flush=True)

# ---- reproduction gate on numbers ----
EXP = dict(terminal_median=3.7996, terminal_p10=2.8857, seg21=2.6825, seg24=1.3892,
           rc_median=0.6756, rand_inc=3.124, boot_p10=1.5237,
           ev_mean=0.0126, ev_median=0.0067, ev_win=0.547)
def _close(a, b, tol):
    return abs(a - b) <= tol
# event level seed-free at 0.5%
ev = []
for en, idxs in sig.items():
    for i in idxs:
        x = exit_next_close(en, i)
        if x is not None and x > en and np.isfinite(C[x, i]) and np.isfinite(O[en, i]):
            ev.append(float(C[x, i] / O[en, i] - 1))
ev = np.array(ev)
ev_stats = dict(n=int(len(ev)), mean=round(float(np.mean(ev)), 4),
                median=round(float(np.median(ev)), 4), win=round(float(np.mean(ev > 0)), 3),
                t=round(float(np.mean(ev) / (np.std(ev, ddof=1) / np.sqrt(len(ev)))), 2)) if len(ev) > 1 else None
print('EVENT LEVEL:', json.dumps(ev_stats, ensure_ascii=False), flush=True)
checks = {
    'terminal_median': _close(summ05['terminal_median'], EXP['terminal_median'], 0.002),
    'terminal_p10': _close(summ05['terminal_p10'], EXP['terminal_p10'], 0.002),
    'seg_21-23': _close(summ05['segments']['21-23'], EXP['seg21'], 0.002),
    'seg_24-26': _close(summ05['segments']['24-26'], EXP['seg24'], 0.002),
    'rc_median': _close(rc05['terminal_median'], EXP['rc_median'], 0.002),
    'rand_inc': _close(summ05['random_increment'], EXP['rand_inc'], 0.002),
    'boot_p10': _close(summ05['bootstrap_p10_median_seed'], EXP['boot_p10'], 0.002),
    'ev_mean': _close(ev_stats['mean'], EXP['ev_mean'], 0.002),
    'ev_median': _close(ev_stats['median'], EXP['ev_median'], 0.002),
    'ev_win': _close(ev_stats['win'], EXP['ev_win'], 0.005),
    'n_trades_median': summ05['n_trades_median'] == 150,
}
print('REPRODUCTION CHECKS:', json.dumps(checks, ensure_ascii=False), flush=True)
assert all(checks.values()), f'REPRODUCTION FAILED: {checks} — STOP, no executability verdict'
print('REPRODUCTION GATE PASSED — W4 0.5% numbers identical to round 28', flush=True)

# ---- cost tiers 0.7% / 1.0% ----
tiers = {'cost_0.005': summ05}
for c in (0.007, 0.01):
    r = run_single(sig, exit_next_close, cost=c)
    sm = summarize_runs('W4 cost check', r, cost=c)
    rc = random_control(sig, exit_next_close, allpool, cost=c)
    sm['random_control'] = rc
    sm['random_increment'] = round(sm['terminal_median'] - rc['terminal_median'], 4)
    sm['bootstrap_p10_median_seed'] = bootstrap_p10(r)
    sm['n_signal_days'] = n_sig_days
    sm['n_signals_total'] = n_sig_total
    sm['passes_lines'] = passes_lines(sm)
    tiers[f'cost_{c}'] = sm
    print(f'W4 {c}:', json.dumps(sm, ensure_ascii=False), flush=True)

# ---- executability: skip rate among band hits (seed-free) ----
skip = dict(checked=0, executable=0, skipped=0,
            reasons=dict(open_missing=0, lot_zero=0, no_exit=0))
band_ratio_bins = {'[0.96,0.965)': 0, '[0.965,0.97]': 0}
multi_cand_days = 0
for en, idxs in sig.items():
    if len(idxs) > 1:
        multi_cand_days += 1
    for i in idxs:
        skip['checked'] += 1
        if not np.isfinite(O[en, i]):
            skip['skipped'] += 1; skip['reasons']['open_missing'] += 1
            continue
        ratio = O[en, i] / Cf[en - 1, i]
        band_ratio_bins['[0.96,0.965)' if ratio < 0.965 else '[0.965,0.97]'] += 1
        if lot_fraction(O[en, i]) <= 0:
            skip['skipped'] += 1; skip['reasons']['lot_zero'] += 1
            continue
        x = exit_next_close(en, i)
        if x is None or x <= en:
            skip['skipped'] += 1; skip['reasons']['no_exit'] += 1
            continue
        skip['executable'] += 1
skip['skip_rate'] = round(skip['skipped'] / skip['checked'], 4) if skip['checked'] else None
skip['multi_cand_days'] = multi_cand_days
skip['multi_cand_day_rate'] = round(multi_cand_days / n_sig_days, 4) if n_sig_days else None
skip['band_ratio_bins'] = band_ratio_bins
skip['trades_per_year_median_seed'] = round(summ05['n_trades_median'] / YEARS, 1)
skip['signal_days_per_year'] = round(n_sig_days / YEARS, 1)
print('SKIP:', json.dumps(skip, ensure_ascii=False), flush=True)

# ---- R1-R8 full gate over all band-hit signals ----
veto_by_rule = {}
checked = veto = 0
for en, idxs in sig.items():
    t = en - 1
    for i in idxs:
        x = exit_next_close(en, i)
        c = dict(sym=syms[i], main=bool(main[i]), isST_sig=bool(ISST[t, i]),
                 price_sig=float(Cf[t, i]), suspended_sig=bool(not valid[t, i]),
                 open_en=float(O[en, i]) if np.isfinite(O[en, i]) else float('nan'),
                 close_prev=float(Cf[t, i]), entry_day=en, exit_day=x if x else en,
                 lot_shares=int(CAPITAL // (O[en, i] * 100)) * 100 if np.isfinite(O[en, i]) else 0,
                 free=True)
        ok, failed = rg.gate_candidate(c)
        checked += 1
        if not ok:
            veto += 1
            for r in failed:
                veto_by_rule[r] = veto_by_rule.get(r, 0) + 1
risk_gate = dict(checked=int(checked), vetoed=int(veto), by_rule=veto_by_rule)
print('RISK GATE:', json.dumps(risk_gate, ensure_ascii=False), flush=True)

# ---- executability verdict (frozen gate from queue 34) ----
gate_skip = (skip['skip_rate'] is not None and skip['skip_rate'] < 0.20)
gate_cost1 = (tiers['cost_0.01']['segments']['21-23'] > 1
              and tiers['cost_0.01']['segments']['24-26'] > 1)
verdict = 'STAYS_PAPER_TRACK' if (gate_skip and gate_cost1 and summ05['passes_lines']) else 'DOWNGRADE_OBSERVATION_POOL'
print('GATE skip<20%:', gate_skip, '| GATE 1% both segments>1:', gate_cost1,
      '| 0.5% five-line:', summ05['passes_lines'], '| VERDICT:', verdict, flush=True)

out = dict(
    meta=dict(window=[days[s], days[e]], years=YEARS,
              cache='cache_full5_v2.npz 1500x3446 sha d302e4b9…1f1f605; bs_aligned_v2.npz sha 9da1f181…863acf',
              prereg='44_w4_executability_prereg.md',
              note='W4 replication of round 28 + executability audit (queue 34); no new search'),
    reproduction_gate=checks,
    funnel=funnel,
    tiers=tiers,
    event_level_seedfree=ev_stats,
    skip=skip,
    risk_gate=risk_gate,
    executability_gate=dict(skip_rate_lt_20pct=gate_skip,
                            cost1pct_both_segments_gt_1=gate_cost1,
                            five_line_05pct=summ05['passes_lines']),
    verdict=verdict,
    trial_count=dict(new_strategy_grids=1, cost_tiers_extra=2, random_controls=3,
                     bootstrap_groups=3,
                     note='replication + 2 cost tiers; seeds 30-59 not re-run (round 28 verified 3.7102x)'),
)
with open(f'{WORK}/44_w4_executability.json', 'w') as f:
    json.dump(out, f, indent=2, ensure_ascii=False)
print('\nDONE 44 — verdict', verdict, '— results saved 44_w4_executability.json', flush=True)
