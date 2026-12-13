#!/usr/bin/env python3
"""1598: W4 same-holding-period random control, 10000 draws, yearly percentiles.

W4 (P1 frozen, research/helper/P1_frozen_rules/report.md):
  prior day limit-up (close return >=9.5%), no limit-up in prior 2 days
  (t-2 not limit-up; t-1 is the limit-up day), non-ST and close>=3 on t-1,
  rp60[t-1]<=0.5 with rp60=(Cf-L60)/(H60-L60), H60/L60 = trailing 60 trading
  days incl. t-1 (nanmax/nanmin, as in round-28/44 engine), entry day t open
  in [0.96,0.97]*Cf[t-1], single slot, 10000 CNY lot fraction, sell t+1 close,
  deferring past limit-down (return<=-9.5%) / missing-close days; next entry
  only after exit day (free=exit+1). Same-day multi-signal: random 1, seeds 0-29.
  Two-pass occupancy: a picked trade advances `free` even if lot fraction is 0
  (price>100), its factor is then 1.

Primary random control B (same entry days / same holding rule):
  entry dates = taken trades of the W4 median-seed run (seed whose full-period
  terminal is the median of seeds 0-29, argsort[15] as in prior summarize).
  Each of 10000 runs (seed 20261213), at each such entry day draw 1 stock
  uniformly from that day's eligible pool = main-board & valid[t-1] & non-ST[t-1]
  & Cf[t-1]>=3 & finite open[t]; buy open[t], sell next close with the same
  limit-down/missing deferral, same lot fraction, same cost. Occupancy: entry
  dates are inherited from the single-slot W4 path; if a drawn stock's deferred
  exit reaches the next entry day, that next entry is skipped (free=exit+1),
  exactly the single-slot rule. Yearly factor = product of trade factors whose
  entry year is that year. Percentile = 100*mean(random <= W4 median-seed value).

Sensitivity A (prior random_control path): iterate all signal days, each run
  draws from the pool and its own exit path determines occupancy/skips.
Sensitivity extended window: entry days allowed up to data end (t<=2026-12-08).

Data: ~/workspace/18w-work/data/daily_bs.parquet (main-board codes only in file:
  prefixes 600/601/603/605/000/001/002/003; point-in-time isST; delisted names
  retained as present in file). Primary entry window t in (2021-01-04, 2026-11-30)
  to match the frozen replay window; exits may defer past 2026-11-30.
No parameter search in this task: 1 frozen rule, 10000 random draws.
"""
import json
import numpy as np
import pandas as pd
from collections import defaultdict

DATA = '/home/hatch/workspace/18w-work/data/daily_bs.parquet'
CAPITAL = 10_000.0
N_RANDOM = 10_000
SEED_B = 20261213
SEED_A = 20261214
COSTS = (0.0025, 0.005, 0.01)
YEARS = list(range(2021, 2027))

df = pd.read_parquet(DATA, columns=['date', 'code', 'open', 'high', 'low', 'close', 'isST'])
pref = df.code.str.slice(3, 6)
df = df[pref.isin(('600', '601', '603', '605', '000', '001', '002', '003'))].reset_index(drop=True)
dc, dates_idx = pd.factorize(df.date, sort=True)
cc, codes_idx = pd.factorize(df.code, sort=True)
dates = [str(x) for x in dates_idx]
codes = [str(x) for x in codes_idx]
T, N = len(dates), len(codes)
di = {d: i for i, d in enumerate(dates)}


def mat(col):
    m = np.full((T, N), np.nan)
    m[dc, cc] = df[col].values.astype(float)
    return m


O, H, L, C, ISST = (mat(c) for c in ['open', 'high', 'low', 'close', 'isST'])
Cf = pd.DataFrame(C).ffill().values
R = np.zeros_like(C)
R[1:] = Cf[1:] / Cf[:-1] - 1
R[~np.isfinite(R)] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
print(f'panel T={T} N={N} {dates[0]}..{dates[-1]} rows={len(df)}')


def rp60_at(t, idx):
    h = np.nanmax(H[t - 59:t + 1][:, idx], axis=0)
    l = np.nanmin(L[t - 59:t + 1][:, idx], axis=0)
    with np.errstate(invalid='ignore', divide='ignore'):
        return (Cf[t, idx] - l) / (h - l)


def build_signals(end_excl):
    """entry day t -> list of signal stock idx; also funnel counts."""
    s = di['2021-01-04']
    sig, funnel = {}, dict(cand_pre_band=0, band_hit=0)
    for t in range(s + 1, end_excl):
        cand = np.where(LU[t - 1] & ~LU[t - 2] & valid[t - 1] & ~(ISST[t - 1] == 1)
                        & (Cf[t - 1] >= 3))[0]
        if len(cand) == 0:
            continue
        rp = rp60_at(t - 1, cand)
        cand = cand[np.isfinite(rp) & (rp <= 0.5)]
        funnel['cand_pre_band'] += int(len(cand))
        if len(cand) == 0:
            continue
        op = O[t, cand] / Cf[t - 1, cand]
        keep = cand[(op >= 0.96) & (op <= 0.97)]
        funnel['band_hit'] += int(len(keep))
        if len(keep):
            sig[t] = [int(i) for i in keep]
    return sig, funnel


def exit_defer(en, i):
    x = en + 1
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None


def lot_fraction(p):
    if not np.isfinite(p) or p <= 0:
        return 0.0
    sh = int(CAPITAL // (p * 100)) * 100
    return sh * p / CAPITAL if sh > 0 else 0.0


def run_w4(sig, cost=0.005, seeds=range(30)):
    s = di['2021-01-04']
    runs = []
    for sd in seeds:
        rng = np.random.default_rng(sd)
        tl, free = [], s
        for en in sorted(sig):
            if en < free:
                continue
            idx = [i for i in sig[en] if np.isfinite(O[en, i])]
            if not idx:
                continue
            i = int(rng.choice(idx))
            x = exit_defer(en, i)
            if x is None or x <= en:
                continue
            tl.append((en, x, i))
            free = x + 1
        taken, free2 = [], s
        for en, x, i in tl:
            if en < free2:
                continue
            f = lot_fraction(O[en, i])
            if f <= 0:
                continue
            taken.append(dict(en=en, ex=x, i=i, sym=codes[i],
                              r=float(C[x, i] / O[en, i] - 1), f=float(f),
                              yr=int(dates[en][:4])))
            free2 = x + 1
        eq = float(np.prod([1 + t['f'] * (t['r'] - cost) for t in taken])) if taken else 1.0
        runs.append(dict(seed=int(sd), terminal=eq, trades=taken))
    return runs


def pool_day(t):
    """Eligible pool known at t-1 close, buyable at open t. Returns arrays
    idx, exit_x (-1 if no exit), gross r, lot f."""
    idx = np.where(valid[t - 1] & ~(ISST[t - 1] == 1) & (Cf[t - 1] >= 3)
                   & np.isfinite(O[t]) & (O[t] > 0))[0]
    x = np.full(len(idx), t + 1, dtype=int)
    # vectorised deferral past missing close / limit-down
    for _ in range(250):
        alive = x < T
        if not alive.any():
            break
        xa = np.minimum(x, T - 1)
        bad = alive & (~np.isfinite(C[xa, idx]) | (valid[xa, idx] & (R[xa, idx] <= -0.095)))
        if not bad.any():
            break
        x = x + bad.astype(int)
    ok = (x < T) & np.isfinite(C[np.minimum(x, T - 1), idx])
    r = np.where(ok, C[np.minimum(x, T - 1), idx] / O[t, idx] - 1, 0.0)
    p = O[t, idx]
    sh = (CAPITAL // (p * 100)) * 100
    f = np.where(sh > 0, sh * p / CAPITAL, 0.0)
    return idx, np.where(ok, x, -1), r, f


def random_B(trades, seed=SEED_B):
    """10000 runs over fixed W4 entry days. Returns dict of arrays."""
    rng = np.random.default_rng(seed)
    eq_year = {y: np.ones(N_RANDOM) for y in YEARS}
    eq_cost = {c: np.ones(N_RANDOM) for c in COSTS}
    free = np.full(N_RANDOM, -1, dtype=int)
    n_taken = np.zeros(N_RANDOM, dtype=int)
    n_skip_occ = np.zeros(N_RANDOM, dtype=int)
    n_noexit = np.zeros(N_RANDOM, dtype=int)
    n_defer = np.zeros(N_RANDOM, dtype=int)
    pool_sizes = []
    # per-trade random mean factor (for paired diff t), cost 0.5%
    rand_mean_fac = []
    for tr in trades:
        t = tr['en']
        idx, x, r, f = pool_day(t)
        pool_sizes.append(len(idx))
        draw = rng.integers(0, len(idx), size=N_RANDOM)
        dx, dr, df_ = x[draw], r[draw], f[draw]
        active = t >= free
        n_skip_occ += (~active).astype(int)
        has_exit = dx >= 0
        n_noexit += (active & ~has_exit).astype(int)
        take = active & has_exit
        n_taken += take.astype(int)
        n_defer += (take & (dx > t + 1)).astype(int)
        fac05 = 1 + df_ * (dr - 0.005)
        rand_mean_fac.append(float(np.mean(fac05[take])) if take.any() else 1.0)
        eq_year[tr['yr']] *= np.where(take, fac05, 1.0)
        for c in COSTS:
            eq_cost[c] *= np.where(take, 1 + df_ * (dr - c), 1.0)
        free = np.where(take, dx + 1, free)
    return dict(eq_year=eq_year, eq_cost=eq_cost, n_taken=n_taken,
                n_skip_occ=n_skip_occ, n_noexit=n_noexit, n_defer=n_defer,
                pool_sizes=pool_sizes, rand_mean_fac=rand_mean_fac)


def random_A(sig, seed=SEED_A):
    """10000 runs iterating all signal days, own occupancy path (prior control)."""
    rng = np.random.default_rng(seed)
    eq_year = {y: np.ones(N_RANDOM) for y in YEARS}
    eq_total = np.ones(N_RANDOM)
    free = np.full(N_RANDOM, di['2021-01-04'], dtype=int)
    n_taken = np.zeros(N_RANDOM, dtype=int)
    for t in sorted(sig):
        idx, x, r, f = pool_day(t)
        draw = rng.integers(0, len(idx), size=N_RANDOM)
        dx, dr, df_ = x[draw], r[draw], f[draw]
        take = (t >= free) & (dx >= 0)
        fac = 1 + df_ * (dr - 0.005)
        yr = int(dates[t][:4])
        eq_year[yr] *= np.where(take, fac, 1.0)
        eq_total *= np.where(take, fac, 1.0)
        n_taken += take.astype(int)
        free = np.where(take, dx + 1, free)
    return dict(eq_year=eq_year, eq_total=eq_total, n_taken=n_taken)


def pctile(rand_vals, actual):
    return float(100.0 * np.mean(rand_vals <= actual))


def summ_rand(rand_vals, actual):
    return dict(actual=round(float(actual), 4),
                rand_p10=round(float(np.percentile(rand_vals, 10)), 4),
                rand_median=round(float(np.median(rand_vals)), 4),
                rand_p90=round(float(np.percentile(rand_vals, 90)), 4),
                percentile=round(pctile(rand_vals, actual), 2),
                p_ge=round(float((1 + np.sum(rand_vals >= actual)) / (len(rand_vals) + 1)), 5))


def year_factors(trades, cost=0.005):
    return {y: float(np.prod([1 + t['f'] * (t['r'] - cost) for t in trades if t['yr'] == y]))
            if any(t['yr'] == y for t in trades) else 1.0 for y in YEARS}


# ---------- primary window ----------
sig, funnel = build_signals(di['2026-11-30'])
runs = run_w4(sig)
terms = np.array([r['terminal'] for r in runs])
med = runs[int(np.argsort(terms)[15])]
print(f"FUNNEL {funnel} signal_days={len(sig)} signals={sum(len(v) for v in sig.values())} "
      f"first_entry={dates[min(sig)]} last_entry={dates[max(sig)]}")
print(f"W4 seeds0-29 terminal median={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} "
      f"p90={np.percentile(terms,90):.4f} median_seed={med['seed']} "
      f"median_seed_terminal={med['terminal']:.4f} n_trades={len(med['trades'])} "
      f"trades_range=({min(len(r['trades']) for r in runs)},{max(len(r['trades']) for r in runs)})")
for c in COSTS:
    tc = np.array([np.prod([1 + t['f'] * (t['r'] - c) for t in r['trades']]) for r in runs])
    print(f"W4 cost={c:.4f} terminal median={np.median(tc):.4f} p10={np.percentile(tc,10):.4f} "
          f"p90={np.percentile(tc,90):.4f} median_seed_value="
          f"{np.prod([1 + t['f'] * (t['r'] - c) for t in med['trades']]):.4f}")

yf = year_factors(med['trades'])
yf_med30 = {y: float(np.median([year_factors(r['trades'])[y] for r in runs])) for y in YEARS}
seg_actual = {'2021-23': float(np.prod([yf[y] for y in (2021, 2022, 2023)])),
              '2024-26': float(np.prod([yf[y] for y in (2024, 2025, 2026)]))}
# max drawdown, trade-step equity of median seed
eq_curve = np.cumprod([1 + t['f'] * (t['r'] - 0.005) for t in med['trades']])
peak = np.maximum.accumulate(np.concatenate([[1.0], eq_curve]))
dd = float(np.min(np.concatenate([[1.0], eq_curve]) / peak - 1))
print(f"W4 median-seed maxDD(trade-step)={dd:.4f} year_factors="
      f"{ {y: round(yf[y],4) for y in YEARS} } segments="
      f"{ {k: round(v,4) for k,v in seg_actual.items()} }")
print(f"W4 year trades median-seed={ {y: sum(1 for t in med['trades'] if t['yr']==y) for y in YEARS} } "
      f"signals_by_year={ {y: sum(len(v) for t,v in sig.items() if dates[t][:4]==str(y)) for y in YEARS} } "
      f"signal_days_by_year={ {y: sum(1 for t in sig if dates[t][:4]==str(y)) for y in YEARS} }")

# ---------- random B primary ----------
B = random_B(med['trades'])
print(f"RANDOM_B seed={SEED_B} n={N_RANDOM} pool_size median={np.median(B['pool_sizes']):.0f} "
      f"min={min(B['pool_sizes'])} max={max(B['pool_sizes'])} "
      f"taken_mean={B['n_taken'].mean():.2f} skip_occ_mean={B['n_skip_occ'].mean():.3f} "
      f"noexit_mean={B['n_noexit'].mean():.3f} defer_mean={B['n_defer'].mean():.3f} "
      f"(of {len(med['trades'])} entry days)")
resB = {}
for y in YEARS:
    resB[y] = summ_rand(B['eq_year'][y], yf[y])
    resB[y]['pctile_of_year_median30'] = round(pctile(B['eq_year'][y], yf_med30[y]), 2)
    resB[y]['year_median30'] = round(yf_med30[y], 4)
    print(f"YEAR {y} {json.dumps(resB[y])} {'<90' if resB[y]['percentile'] < 90 else ''}")
seg_rand = {'2021-23': B['eq_year'][2021] * B['eq_year'][2022] * B['eq_year'][2023],
            '2024-26': B['eq_year'][2024] * B['eq_year'][2025] * B['eq_year'][2026]}
for k in seg_actual:
    print(f"SEGMENT {k} {json.dumps(summ_rand(seg_rand[k], seg_actual[k]))}")
for c in COSTS:
    actual_c = float(np.prod([1 + t['f'] * (t['r'] - c) for t in med['trades']]))
    print(f"TOTAL cost={c:.4f} {json.dumps(summ_rand(B['eq_cost'][c], actual_c))}")

# ---------- random A sensitivity ----------
A = random_A(sig)
print(f"RANDOM_A seed={SEED_A} n={N_RANDOM} taken_mean={A['n_taken'].mean():.2f} "
      f"total {json.dumps(summ_rand(A['eq_total'], med['terminal']))}")
for y in YEARS:
    print(f"YEAR_A {y} {json.dumps(summ_rand(A['eq_year'][y], yf[y]))} "
          f"{'<90' if pctile(A['eq_year'][y], yf[y]) < 90 else ''}")

# ---------- equal-weight control + weekly t ----------
s_i, e_i = di['2021-01-04'], di['2026-11-30']
ew_daily = {}
for t in range(s_i + 1, e_i):
    m = valid[t - 1] & ~(ISST[t - 1] == 1) & (Cf[t - 1] >= 3) & valid[t]
    ew_daily[t] = float(np.mean(R[t, m])) if m.sum() > 100 else 0.0
ew_total = float(np.prod([1 + v for v in ew_daily.values()]))
ew_year = {y: float(np.prod([1 + v for t, v in ew_daily.items() if dates[t][:4] == str(y)]))
           for y in YEARS}
print(f"EW main-board eligible close-to-close no-cost total={ew_total:.4f} "
      f"year={ {y: round(ew_year[y],4) for y in YEARS} }")

week_keys = sorted(set((d.isocalendar()[0], d.isocalendar()[1])
                       for d in pd.date_range('2021-01-04', '2026-11-29')))
w4_wk, ew_wk = defaultdict(float), defaultdict(float)
for t in med['trades']:
    iso = pd.Timestamp(dates[t['en']]).isocalendar()
    w4_wk[(iso[0], iso[1])] += np.log(1 + t['f'] * (t['r'] - 0.005))
for t, v in ew_daily.items():
    iso = pd.Timestamp(dates[t]).isocalendar()
    ew_wk[(iso[0], iso[1])] += np.log1p(v)
w4_series = np.array([w4_wk.get(k, 0.0) for k in week_keys])
ew_series = np.array([ew_wk.get(k, 0.0) for k in week_keys])


def tstat(v):
    return float(v.mean() / (v.std(ddof=1) / np.sqrt(len(v))))


print(f"WEEKLY n_weeks={len(week_keys)} W4 log-factor t={tstat(w4_series):.3f} "
      f"EW t={tstat(ew_series):.3f} paired diff (W4-EW) t={tstat(w4_series - ew_series):.3f} "
      f"mean_weekly_log W4={w4_series.mean():.5f} EW={ew_series.mean():.5f}")
# paired per-trade diff vs random-B mean factor
w4_fac = np.array([1 + t['f'] * (t['r'] - 0.005) for t in med['trades']])
diff = w4_fac - np.array(B['rand_mean_fac'])
print(f"PAIRED_TRADE_DIFF vs randomB mean factor: n={len(diff)} mean={diff.mean():.5f} "
      f"t={tstat(diff):.3f}")

# ---------- extended window sensitivity ----------
sig_ext, funnel_ext = build_signals(di['2026-12-08'] + 1)
runs_ext = run_w4(sig_ext)
terms_ext = np.array([r['terminal'] for r in runs_ext])
med_ext = runs_ext[int(np.argsort(terms_ext)[15])]
yf_ext = year_factors(med_ext['trades'])
B_ext = random_B(med_ext['trades'])
print(f"EXTENDED entry<={dates[max(sig_ext)]} signal_days={len(sig_ext)} "
      f"signals={sum(len(v) for v in sig_ext.values())} terminal_median={np.median(terms_ext):.4f} "
      f"median_seed={med_ext['seed']} value={med_ext['terminal']:.4f} n_trades={len(med_ext['trades'])}")
for y in YEARS:
    print(f"YEAR_EXT {y} {json.dumps(summ_rand(B_ext['eq_year'][y], yf_ext[y]))} "
          f"{'<90' if pctile(B_ext['eq_year'][y], yf_ext[y]) < 90 else ''}")
print(f"TOTAL_EXT {json.dumps(summ_rand(B_ext['eq_cost'][0.005], med_ext['terminal']))}")
print('DONE')
