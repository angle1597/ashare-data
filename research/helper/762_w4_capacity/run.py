#!/usr/bin/env python3
"""762 W4 capacity: single-stock position capped at 1/3/5% of entry-day amount.
W4 frozen (44_w4_executability.py): prev-day limit-up, none in prior 2d,
rp60<=0.5, main-board, PIT non-ST, prev close>=3; buy next open if open/prev
close in [0.96,0.97], sell next close (defer suspension/limit-down close).
Capacity caliber: equity compounds in yuan from initial capital K0; desired
spend = full equity (single stock); spend capped at cap% * entry-day amount
(daily_bs.parquet amount, via bs_aligned_v2.npz amt aligned on same grid;
local env has no pyarrow, parquet footer schema probed separately), then
rounded down to 100-share lots at entry open; unfilled part stays cash (0%).
Cost charged on filled fraction only: equity *= 1 + f*(r-cost).
Entry-day amount is full-day ex-post amount (known only EOD): optimistic
capacity proxy, not knowable at open. Exit-day cap not in primary; sensitivity
CAP762X caps spend also by exit-day amount converted to entry spend.
Trade selection: two-pass verbatim from 44 (30 seeds, busy timeline consumed
even if lot/cap fill is zero). Paper only, no network, no parameter search:
grid 4 capitals x 3 caps x 3 costs is descriptive decay, W4 rule frozen.
"""
import hashlib, json, os
import numpy as np
import pandas as pd
from collections import defaultdict

WORK = os.path.expanduser('~/workspace/18w-work')
DATA = WORK + '/data'

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

for name, p, exp in [
    ('cache_full5_v2.npz', f'{DATA}/cache_full5_v2.npz',
     'd302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'),
    ('bs_aligned_v2.npz', f'{WORK}/bs_aligned_v2.npz',
     '9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'),
    ('daily_bs.parquet', f'{DATA}/daily_bs.parquet', None)]:
    got = sha(p)
    print(f'MANIFEST762 {name} bytes={os.path.getsize(p)} sha256={got} '
          f'expected_match={got == exp if exp else "未核实(no frozen hash in 44)"}', flush=True)
    if exp:
        assert got == exp, f'{name} SHA mismatch — STOP'

d = np.load(f'{DATA}/cache_full5_v2.npz', allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]
syms = [str(s) for s in d['syms']]
T, N = C.shape
assert (T, N) == (1500, 3446)
b = np.load(f'{WORK}/bs_aligned_v2.npz', allow_pickle=False)
ISST = b['isST'].astype(bool)
AMT = b['amt'].astype(float)  # yuan/day, daily_bs amount aligned (03_align_bs.py)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600', '601', '603', '605', '000', '001', '002', '003')
                 for x in syms])
assert main.all()
print(f'FIELDS762 cache keys={list(d.files)} bs keys={list(b.files)} '
      f'amt_finite_frac={np.isfinite(AMT).mean():.4f} grid={T}x{N} {days[0]}..{days[-1]}', flush=True)
print('FIELDS762 daily_bs.parquet footer schema: date,code,open,high,low,close,preclose,'
      'volume,amount,turn,tradestatus,isST,pctChg (amount present; no pyarrow locally, '
      'amount read via bs_aligned_v2.amt)', flush=True)

Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t - 1, m]
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & ~(np.abs(R) > 0.25)
LU = valid & (R >= 0.095)
yrs = np.array([int(x[:4]) for x in days])
didx = {x: i for i, x in enumerate(days)}
s = didx['2021-01-04']; e = didx['2026-11-30']

H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid='ignore', divide='ignore'):
    rp60 = (Cf - L60) / (H60 - L60)

def exit_next_close(en, i):
    x = en + 1
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

# W4 signals verbatim from 44
sig = {}; n_cand = 0
for t in range(s + 1, e):
    cand = np.where(LU[t - 1] & ~LU[t - 2] & main & valid[t - 1] & ~ISST[t - 1]
                    & (Cf[t - 1] >= 3) & np.isfinite(rp60[t - 1]) & (rp60[t - 1] <= 0.5))[0]
    n_cand += len(cand)
    if len(cand) == 0:
        continue
    op = O[t, cand] / Cf[t - 1, cand]
    keep = cand[(op >= 0.96) & (op <= 0.97)]
    if len(keep):
        sig[t] = [int(i) for i in keep]
n_sig = sum(len(v) for v in sig.values())
print(f'FUNNEL762 candidates={n_cand} band_hit_signals={n_sig} signal_days={len(sig)} '
      f'window={days[s]}..{days[e]}', flush=True)
assert n_sig == 247 and len(sig) == 186, 'signal reproduction mismatch — STOP'
print('GATE762 signal count 247/186 matches 44', flush=True)

# amount distribution on signal entry days (seed-free)
amt_sig = np.array([AMT[en, i] for en, idxs in sig.items() for i in idxs])
amt_exit = []
for en, idxs in sig.items():
    for i in idxs:
        x = exit_next_close(en, i)
        amt_exit.append(AMT[x, i] if x is not None else np.nan)
amt_exit = np.array(amt_exit)
for nm, a in [('entry', amt_sig), ('exit', amt_exit)]:
    fin = a[np.isfinite(a)]
    print(f'AMT762 {nm} n={len(a)} finite={len(fin)} missing={len(a)-len(fin)} '
          f'p10={np.percentile(fin,10)/1e8:.4f}yi median={np.median(fin)/1e8:.4f}yi '
          f'p90={np.percentile(fin,90)/1e8:.4f}yi min={fin.min()/1e8:.4f}yi', flush=True)
for cap in (0.01, 0.03, 0.05):
    print(f'AMT762 cap{cap:.0%} of entry amount yuan: p10={np.percentile(amt_sig[np.isfinite(amt_sig)],10)*cap:.0f} '
          f'median={np.median(amt_sig[np.isfinite(amt_sig)])*cap:.0f} '
          f'p90={np.percentile(amt_sig[np.isfinite(amt_sig)],90)*cap:.0f}', flush=True)

# two-pass trade selection verbatim from 44 (lot check at fixed 10k)
def lot_fraction_10k(p):
    if not np.isfinite(p) or p <= 0:
        return 0.0
    sh = int(10_000.0 // (p * 100)) * 100
    return sh * p / 10_000.0 if sh > 0 else 0.0

def select_trades(seed):
    rng = np.random.default_rng(seed)
    tl = []; free = s
    for en in sorted(sig):
        if en < free or en >= e:
            continue
        idx = [i for i in sig[en] if np.isfinite(O[en, i])]
        if not idx:
            continue
        i = int(rng.choice(idx))
        x = exit_next_close(en, i)
        if x is None or x <= en:
            continue
        tl.append((en, x, i)); free = x + 1
    taken = []; free2 = s
    for en, x, i in tl:
        if en < free2 or lot_fraction_10k(O[en, i]) <= 0:
            continue
        taken.append(dict(en=en, ex=x, i=i, r=float(C[x, i] / O[en, i] - 1),
                          open=float(O[en, i]), close_ex=float(C[x, i]),
                          amt_en=float(AMT[en, i]), amt_ex=float(AMT[x, i]),
                          yr=int(yrs[en]), day=days[en]))
        free2 = x + 1
    return taken

SEED_TRADES = [select_trades(sd) for sd in range(30)]
print(f'TRADES762 per-seed taken median={int(np.median([len(t) for t in SEED_TRADES]))} '
      f'min={min(len(t) for t in SEED_TRADES)} max={max(len(t) for t in SEED_TRADES)}', flush=True)

# reproduction gate: original 44 bookkeeping (f from fixed 10k lot, cost 0.5%)
terms_orig = []
for trs in SEED_TRADES:
    eq = 1.0
    for tr in trs:
        eq *= 1 + lot_fraction_10k(tr['open']) * (tr['r'] - 0.005)
    terms_orig.append(eq)
print(f'REPRO762 orig44_bookkeeping cost0.5% terminal_median={np.median(terms_orig):.4f} '
      f'p10={np.percentile(terms_orig,10):.4f} (44: 3.7996 / 2.8857)', flush=True)
assert abs(np.median(terms_orig) - 3.7996) <= 0.002, 'reproduction mismatch — STOP'

def simulate(K0, cap, cost, exit_cap=False):
    """cap=None => uncapped (lot only). Returns per-seed dicts."""
    runs = []
    for trs in SEED_TRADES:
        eq_yuan = float(K0); curve = [1.0]; facs = []
        n_bind = n_zero = n_amt_miss = 0; fills = []
        for tr in trs:
            desired = eq_yuan
            spend_cap = desired
            if cap is not None:
                if not np.isfinite(tr['amt_en']):
                    n_amt_miss += 1; spend_cap = 0.0
                else:
                    spend_cap = min(spend_cap, cap * tr['amt_en'])
                if exit_cap:
                    if not np.isfinite(tr['amt_ex']):
                        spend_cap = 0.0
                    else:
                        # exit proceeds shares*close_ex <= cap*amt_ex
                        spend_cap = min(spend_cap, cap * tr['amt_ex'] * tr['open'] / tr['close_ex'])
                if spend_cap < desired:
                    n_bind += 1
            sh = int(spend_cap // (tr['open'] * 100)) * 100
            spend = sh * tr['open']
            f = spend / eq_yuan if eq_yuan > 0 else 0.0
            if f <= 0:
                n_zero += 1
            fills.append(f)
            fac = 1 + f * (tr['r'] - cost)
            facs.append((tr, f, fac))
            eq_yuan *= fac
            curve.append(eq_yuan / K0)
        curve = np.array(curve)
        peak = np.maximum.accumulate(curve)
        mdd = float(np.min(curve / peak - 1)) if len(curve) else 0.0
        seg = {}
        for nm, m in [('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)]:
            vals = [fac for tr, f, fac in facs if m(tr['yr'])]
            seg[nm] = float(np.prod(vals)) if vals else float('nan')
        yearly = {}
        for y in range(2021, 2027):
            vals = [fac for tr, f, fac in facs if tr['yr'] == y]
            yearly[y] = float(np.prod(vals)) if vals else float('nan')
        # active-week t: weekly sum of f*(r-cost) by ISO week of entry
        wk = defaultdict(float)
        for tr, f, fac in facs:
            iso = pd.Timestamp(tr['day']).isocalendar()
            wk[(int(iso[0]), int(iso[1]))] += f * (tr['r'] - cost)
        wv = np.array(list(wk.values()))
        wt = float(wv.mean() / (wv.std(ddof=1) / np.sqrt(len(wv)))) if len(wv) > 1 and wv.std(ddof=1) > 0 else float('nan')
        runs.append(dict(terminal=float(eq_yuan / K0), mdd=mdd, seg=seg, yearly=yearly,
                         weekly_t=wt, n_bind=n_bind, n_zero=n_zero, n_amt_miss=n_amt_miss,
                         n=len(trs), fill_median=float(np.median(fills)),
                         fill_mean=float(np.mean(fills))))
    return runs

def summ(runs):
    terms = np.array([r['terminal'] for r in runs])
    return dict(median=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                p90=float(np.percentile(terms, 90)),
                mdd_median=float(np.median([r['mdd'] for r in runs])),
                seg21=float(np.nanmedian([r['seg']['21-23'] for r in runs])),
                seg24=float(np.nanmedian([r['seg']['24-26'] for r in runs])),
                weekly_t_median=float(np.nanmedian([r['weekly_t'] for r in runs])),
                bind_frac_median=float(np.median([r['n_bind'] / r['n'] for r in runs])),
                zero_median=float(np.median([r['n_zero'] for r in runs])),
                amt_miss_median=float(np.median([r['n_amt_miss'] for r in runs])),
                fill_median=float(np.median([r['fill_median'] for r in runs])),
                fill_mean_median=float(np.median([r['fill_mean'] for r in runs])),
                yearly={y: float(np.nanmedian([r['yearly'][y] for r in runs]))
                        for y in range(2021, 2027)})

CAPITALS = [100_000, 500_000, 2_000_000, 10_000_000]
CAPS = [0.01, 0.03, 0.05]
COSTS = [0.0025, 0.005, 0.01]
results = {}
for cost in COSTS:
    for K0 in CAPITALS:
        base_runs = simulate(K0, None, cost)
        base = summ(base_runs)
        results[(cost, K0, None)] = (base, base_runs)
        print(f'CAP762 cost={cost:.4f} K0={K0} cap=none terminal_median={base["median"]:.4f} '
              f'p10={base["p10"]:.4f} p90={base["p90"]:.4f} mdd_med={base["mdd_median"]:.4f} '
              f'seg21-23={base["seg21"]:.4f} seg24-26={base["seg24"]:.4f} '
              f'weekly_t_med={base["weekly_t_median"]:.2f} fill_med={base["fill_median"]:.4f}', flush=True)
        for cap in CAPS:
            runs = simulate(K0, cap, cost)
            sm = summ(runs)
            results[(cost, K0, cap)] = (sm, runs)
            dlog = np.log([r['terminal'] for r in runs]) - np.log([r['terminal'] for r in base_runs])
            paired_t = float(dlog.mean() / (dlog.std(ddof=1) / np.sqrt(len(dlog)))) \
                if dlog.std(ddof=1) > 0 else float('nan')
            print(f'CAP762 cost={cost:.4f} K0={K0} cap={cap:.0%} terminal_median={sm["median"]:.4f} '
                  f'p10={sm["p10"]:.4f} p90={sm["p90"]:.4f} decay_vs_uncapped={sm["median"]/base["median"]-1:+.4f} '
                  f'logdecay_med={np.median(dlog):+.4f} paired_seed_t={paired_t:.2f} '
                  f'mdd_med={sm["mdd_median"]:.4f} seg21-23={sm["seg21"]:.4f} seg24-26={sm["seg24"]:.4f} '
                  f'weekly_t_med={sm["weekly_t_median"]:.2f} bind_frac_med={sm["bind_frac_median"]:.4f} '
                  f'fill_med={sm["fill_median"]:.4f} fill_mean_med={sm["fill_mean_median"]:.4f} '
                  f'zero_fill_med={sm["zero_median"]:.0f} amt_miss_med={sm["amt_miss_median"]:.0f}', flush=True)

# yearly for cost 0.5% (all capitals x caps incl uncapped)
for K0 in CAPITALS:
    for cap in [None] + CAPS:
        sm, _ = results[(0.005, K0, cap)]
        ys = ' '.join(f'{y}={sm["yearly"][y]:.4f}' for y in range(2021, 2027))
        print(f'YEAR762 cost=0.0050 K0={K0} cap={"none" if cap is None else f"{cap:.0%}"} {ys}', flush=True)

# sensitivity: entry+exit both capped, cost 0.5%
for K0 in CAPITALS:
    base = results[(0.005, K0, None)][0]
    for cap in CAPS:
        sm = summ(simulate(K0, cap, 0.005, exit_cap=True))
        print(f'CAP762X entry+exit cost=0.0050 K0={K0} cap={cap:.0%} terminal_median={sm["median"]:.4f} '
              f'p10={sm["p10"]:.4f} decay_vs_uncapped={sm["median"]/base["median"]-1:+.4f} '
              f'bind_frac_med={sm["bind_frac_median"]:.4f} fill_med={sm["fill_median"]:.4f}', flush=True)

# internal checks: scale identity cap/K0 (2M@1% == 10M@5%) and fill monotonicity in cap
a = results[(0.005, 2_000_000, 0.01)][0]['median']
b_ = results[(0.005, 10_000_000, 0.05)][0]['median']
print(f'CHECK762 scale_identity 2M@1%={a:.4f} 10M@5%={b_:.4f} diff={a-b_:+.4f} '
      f'(lot rounding only)', flush=True)
for cost in COSTS:
    for K0 in CAPITALS:
        fills = [results[(cost, K0, cap)][0]['fill_mean_median'] for cap in CAPS]
        print(f'CHECK762 fill_mean_monotone cost={cost:.4f} K0={K0} '
              f'1%={fills[0]:.4f} 3%={fills[1]:.4f} 5%={fills[2]:.4f} '
              f'monotone={fills[0] <= fills[1] <= fills[2]}', flush=True)

print('TRIALS762 W4 frozen, no rule search; capacity grid 4 capitals x 3 caps x 3 costs=36 '
      '+ 12 uncapped baselines + 12 entry+exit sensitivity (cost0.5% only), 30 seeds each; '
      'grid is descriptive decay, not selection', flush=True)
print('NOTE762 entry-day amount is ex-post full-day amount (optimistic, unknowable at open); '
      'open-auction amount/impact/slippage beyond cost 未核实; exit cap only in CAP762X; '
      'drawdown on exit-marked equity (intratrade unmarked); weekly t active weeks only; '
      'paired t is seed variation only, not sampling significance; paper only', flush=True)
print('DONE762')
