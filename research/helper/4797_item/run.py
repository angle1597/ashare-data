#!/usr/bin/env python3
"""4797 财报预增公告次日入场10日净收益.
Frozen: category=earn_up (业绩预增/扭亏) in existing classified yearly CSVs;
entry = first trading day AFTER signal_date, at open (signal_date is already
first tradable day in classified; this is one day conservative, no lookahead);
exit = entry+10 trading days close (defer if sealed limit-down approx, counted);
entry filters point-in-time: isST==0 (missing=fail-closed), prev_close>=3,
open/prev_close-1 < 0.095 (sealed limit-up approx excluded, counted).
Costs 0.25/0.5/1% round-trip deducted from gross return.
Control: same entry day all eligible main-board stocks, equal weight, same
open->+10d close, net of same cost.
Basket for terminal/five-lines: seeds 0..29, non-overlapping, one random event
per entry day (46_ann_narrow precedent); control basket random eligible same days.
Five lines (precedent): terminal median>1.44, both segments>1, p10>1,
random increment vs control>0.2, bootstrap p10>1. Then code-last-digit
odd/even split-half, each half must pass all five, else formal_pass=0.
"""
import glob, hashlib, math
import numpy as np, pandas as pd

ANN_DIR = '/home/hatch/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified'
DAILY = '/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz'
COSTS = [0.0025, 0.005, 0.01]

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

print('INPUT_SHA256', DAILY, sha(DAILY))
ann_files = sorted(glob.glob(f'{ANN_DIR}/ann_classified_20??.csv'))
for f in ann_files:
    print('INPUT_SHA256', f, sha(f))

# ---------- daily matrices ----------
df = pd.read_csv(DAILY, usecols=['date','code','open','high','low','close','prev_close','isST'],
                 dtype={'code': str})
df['code'] = df['code'].str.zfill(6)
dates = sorted(df['date'].unique()); codes = sorted(df['code'].unique())
didx = {d: i for i, d in enumerate(dates)}; cidx = {c: i for i, c in enumerate(codes)}
T, N = len(dates), len(codes)
print(f'DAILY rows={len(df)} dates={dates[0]}..{dates[-1]} ndays={T} codes={N} '
      f'isST_missing={int(df.isST.isna().sum())} isST_missing_range='
      f'{df.loc[df.isST.isna(),"date"].min()}..{df.loc[df.isST.isna(),"date"].max()}')
def mat(col):
    m = np.full((T, N), np.nan)
    m[df['date'].map(didx).values, df['code'].map(cidx).values] = df[col].values.astype(float)
    return m
O, H, L, C, PC, ST = mat('open'), mat('high'), mat('low'), mat('close'), mat('prev_close'), mat('isST')
del df
date_arr = np.array(dates)

def exit_idx(en, i):
    """entry+10 close; defer while sealed limit-down approx (close<=-9.5% vs prev and high==low)."""
    ex = en + 10; deferred = 0
    while ex < T and deferred <= 20:
        c, pc, h, l = C[ex, i], PC[ex, i], H[ex, i], L[ex, i]
        if not np.isfinite(c):
            return None, deferred, 'exit_missing'
        if np.isfinite(pc) and pc > 0 and c / pc - 1 <= -0.095 and np.isfinite(h) and np.isfinite(l) and h == l:
            ex += 1; deferred += 1; continue
        return ex, deferred, None
    return None, deferred, 'exit_beyond_or_defer_limit'

def trade(en, i):
    """Return (gross_ret, exit_idx, deferred) or (None,None,reason)."""
    if en + 10 >= T:
        return None, None, 'window_exit_beyond'
    o, pc, st = O[en, i], PC[en, i], ST[en, i]
    if not np.isfinite(o) or o <= 0:
        return None, None, 'no_open_row'
    if not np.isfinite(st):
        return None, None, 'isST_missing_failclosed'
    if st != 0:
        return None, None, 'isST'
    if not np.isfinite(pc) or pc < 3:
        return None, None, 'prev_close_lt3_or_missing'
    if o / pc - 1 >= 0.095:
        return None, None, 'sealed_limitup_open_approx'
    ex, deferred, why = exit_idx(en, i)
    if ex is None:
        return None, None, why
    return float(C[ex, i] / o - 1), ex, deferred

# ---------- announcements ----------
cls = pd.concat([pd.read_csv(f, dtype=str, usecols=['code','signal_date','category','category_cn','stage','bucket'])
                  for f in ann_files], ignore_index=True)
print('CLASSIFIED rows', len(cls), 'categories', cls.category.value_counts().to_dict())
sub = cls[cls.category == 'earn_up'].copy()
print('FUNNEL earn_up_raw', len(sub), 'category_cn', sub.category_cn.unique().tolist(),
      'stage', sub.stage.value_counts().to_dict(), 'bucket', sub.bucket.value_counts().to_dict(),
      'signal_range', sub.signal_date.min(), sub.signal_date.max())
sub['code'] = sub['code'].str.zfill(6)
sub = sub.dropna(subset=['signal_date'])
print('FUNNEL earn_up_signal_notna', len(sub))
sub = sub.drop_duplicates(['code', 'signal_date'], keep='first')
print('FUNNEL earn_up_dedup_code_signal', len(sub))
inwin = sub[(sub.signal_date >= dates[0]) & (sub.signal_date <= dates[-1])]
print('FUNNEL earn_up_signal_in_daily_window', len(inwin),
      'excluded_before', int((sub.signal_date < dates[0]).sum()),
      'excluded_after', int((sub.signal_date > dates[-1]).sum()))

events, skips = [], {}
for _, r in inwin.iterrows():
    if r.code not in cidx:
        skips['code_not_in_mainboard_universe'] = skips.get('code_not_in_mainboard_universe', 0) + 1; continue
    # entry = first trading day strictly after signal_date
    en = int(np.searchsorted(date_arr, r.signal_date, side='right'))
    if en >= T:
        skips['entry_beyond_calendar'] = skips.get('entry_beyond_calendar', 0) + 1; continue
    i = cidx[r.code]
    g, ex, info = trade(en, i)
    if g is None:
        skips[info] = skips.get(info, 0) + 1; continue
    events.append(dict(code=r.code, signal=r.signal_date, en=en, entry=dates[en], ex=ex,
                       exit=dates[ex], deferred=info, gross=g, yr=int(dates[en][:4]),
                       parity=int(r.code[-1]) % 2))
print('FUNNEL skips', skips)
print('FUNNEL buyable_events', len(events), 'entry_days', len(set(e['en'] for e in events)),
      'exit_deferred_events', sum(1 for e in events if e['deferred'] > 0),
      'entry_range', min(e['entry'] for e in events), max(e['entry'] for e in events))
ev = pd.DataFrame(events)
for c in COSTS:
    ev[f'net{c}'] = ev.gross - c

# ---------- control: same entry day eligible equal weight ----------
ctrl_rows = {}
for en in sorted(ev.en.unique()):
    o, pc, st = O[en], PC[en], ST[en]
    ok = np.isfinite(o) & (o > 0) & np.isfinite(pc) & (pc >= 3) & np.isfinite(st) & (st == 0) \
         & (o / np.where(pc > 0, pc, np.nan) - 1 < 0.095)
    if en + 10 >= T:
        continue
    ex = en + 10
    cex = C[ex]
    ok &= np.isfinite(cex)
    idx = np.where(ok)[0]
    rets = cex[idx] / o[idx] - 1
    # parity-split control pools (for split-half increment)
    par = np.array([int(codes[j][-1]) % 2 for j in idx])
    ctrl_rows[en] = dict(n=len(idx), gross_mean=float(np.mean(rets)),
                         idx=idx, rets=rets, par=par)
ev_day = ev.groupby('en').agg(n=('gross','size'), gross=('gross','mean'),
                              entry=('entry','first')).reset_index()
ev_day['ctrl_gross'] = ev_day.en.map(lambda en: ctrl_rows[en]['gross_mean'])
ev_day['ctrl_n'] = ev_day.en.map(lambda en: ctrl_rows[en]['n'])
print(f"CONTROL entry_days={len(ev_day)} eligible_per_day_mean={ev_day.ctrl_n.mean():.1f} "
      f"min={ev_day.ctrl_n.min()} max={ev_day.ctrl_n.max()}")

def tstat(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    if len(x) < 3 or np.std(x, ddof=1) == 0:
        return len(x), float(np.mean(x)) if len(x) else np.nan, np.nan
    return len(x), float(np.mean(x)), float(np.mean(x) / (np.std(x, ddof=1) / math.sqrt(len(x))))

def weekly(series_dates, values):
    s = pd.DataFrame({'d': pd.to_datetime(series_dates), 'v': values})
    s['wk'] = s.d.dt.strftime('%G-%V')
    return s.groupby('wk').v.mean().values

def stats(label, d):
    if len(d) == 0:
        print(label, 'n=0'); return
    n, wk_mean, wk_t = tstat(weekly(d.entry, d['net0.005'].values))
    print(f"{label} n={len(d)} net@0.5% mean={d['net0.005'].mean():.4f} median={d['net0.005'].median():.4f} "
          f"p10={d['net0.005'].quantile(0.1):.4f} p90={d['net0.005'].quantile(0.9):.4f} "
          f"hit_pos={float((d['net0.005']>0).mean()):.4f} hit_+50%_net={float((d['net0.005']>=0.5).mean()):.4f} "
          f"hit_+50%_gross={float((d.gross>=0.5).mean()):.4f} weekly_n={n} weekly_mean={wk_mean:.4f} weekly_t={wk_t:.3f}")

print('--- EVENT STATS ---')
for c in COSTS:
    print(f"COST {c:.4f} mean_net={ev[f'net{c}'].mean():.4f} median_net={ev[f'net{c}'].median():.4f} "
          f"hit_+50%={float((ev[f'net{c}']>=0.5).mean()):.4f}")
stats('EVENT_ALL', ev)
for y in sorted(ev.yr.unique()):
    stats(f'EVENT_YEAR_{y}', ev[ev.yr == y])
stats('EVENT_SEG_2023-2025', ev[ev.yr <= 2025])
stats('EVENT_SEG_2026', ev[ev.yr >= 2026])
stats('EVENT_PARITY_ODD', ev[ev.parity == 1])
stats('EVENT_PARITY_EVEN', ev[ev.parity == 0])

print('--- CONTROL / DIFF (net@0.5% both) ---')
for label, dd in [('ALL', ev_day),
                  ('SEG_2023-2025', ev_day[ev_day.entry.str[:4].astype(int) <= 2025]),
                  ('SEG_2026', ev_day[ev_day.entry.str[:4].astype(int) >= 2026])] + \
                 [(f'YEAR_{y}', ev_day[ev_day.entry.str[:4].astype(int) == y])
                  for y in sorted(ev_day.entry.str[:4].astype(int).unique())]:
    if len(dd) == 0:
        continue
    diff = (dd.gross - 0.005) - (dd.ctrl_gross - 0.005)
    n, m, t = tstat(diff.values)
    wn, wm, wt = tstat(weekly(dd.entry, diff.values))
    print(f"DIFF_{label} entry_days={len(dd)} event_daymean_net={float((dd.gross-0.005).mean()):.4f} "
          f"ctrl_daymean_net={float((dd.ctrl_gross-0.005).mean()):.4f} diff_mean={m:.4f} diff_day_t={t:.3f} "
          f"diff_weekly_n={wn} diff_weekly_mean={wm:.4f} diff_weekly_t={wt:.3f}")
# event-weighted control (each event vs its day control)
ev['ctrl_gross'] = ev.en.map(lambda en: ctrl_rows[en]['gross_mean'])
print(f"EVENT_WEIGHTED ctrl_net_mean={float((ev.ctrl_gross-0.005).mean()):.4f} "
      f"diff_mean={float((ev.gross-ev.ctrl_gross).mean()):.4f}")

# ---------- basket / terminal / five lines ----------
def basket(event_df, cost, parity=None):
    """seeds 0..29 non-overlap one random event per entry day; returns runs."""
    by_day = {en: g for en, g in event_df.groupby('en')}
    runs = []
    for seed in range(30):
        rng = np.random.default_rng(seed); free = -1; cap = 1.0; eq = [1.0]; trades = []
        for en in sorted(by_day):
            if en <= free:
                continue
            g = by_day[en]; row = g.iloc[int(rng.integers(0, len(g)))]
            cap *= 1 + (row.gross - cost); eq.append(cap); free = int(row.ex)
            trades.append((en, int(row.yr), float(row.gross - cost)))
        runs.append(dict(seed=seed, terminal=cap, eq=np.array(eq), trades=trades))
    return runs

def ctrl_basket(cost, parity=None):
    runs = []
    for seed in range(30):
        rng = np.random.default_rng(seed); free = -1; cap = 1.0
        for en in sorted(ctrl_rows):
            if en <= free:
                continue
            cr = ctrl_rows[en]
            pool = np.where(cr['par'] == parity)[0] if parity is not None else np.arange(len(cr['rets']))
            if len(pool) == 0:
                continue
            j = pool[int(rng.integers(0, len(pool)))]
            cap *= 1 + (float(cr['rets'][j]) - cost); free = en + 10
        runs.append(cap)
    return np.array(runs)

def summarize(label, event_df, parity=None):
    out = {}
    for cost in COSTS:
        runs = basket(event_df, cost, parity)
        terms = np.array([r['terminal'] for r in runs])
        def dd(eq):
            peak = np.maximum.accumulate(eq)
            return float((eq / np.maximum(peak, 1e-12) - 1).min())
        mdd = float(np.median([dd(r['eq']) for r in runs]))
        ntr = int(np.median([len(r['trades']) for r in runs]))
        print(f"BASKET {label} cost={cost:.4f} terminal_med={np.median(terms):.4f} "
              f"p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} "
              f"mdd_med={mdd:.4f} ntrades_med={ntr}")
        out[cost] = (runs, terms, mdd)
    # five lines @0.5%
    runs, terms, mdd = out[0.005]
    seg = {}
    for name, pred in [('2023-2025', lambda y: y <= 2025), ('2026', lambda y: y >= 2026)]:
        vals = []
        for r in runs:
            fac = [1 + t[2] for t in r['trades'] if pred(t[1])]
            vals.append(float(np.prod(fac)) if fac else np.nan)
        seg[name] = float(np.nanmedian(vals))
    ctrl_terms = ctrl_basket(0.005, parity)
    increment = float(np.median(terms) - np.median(ctrl_terms))
    rng = np.random.default_rng(20261216); boot = []
    for r in runs:
        if not r['trades']:
            continue
        fac = np.array([1 + t[2] for t in r['trades']])
        idx = rng.integers(0, len(fac), size=(500, len(fac)))
        boot.extend(np.prod(fac[idx], axis=1).tolist())
    boot_p10 = float(np.percentile(boot, 10)) if boot else np.nan
    lines = dict(median_gt_1_44=bool(np.median(terms) > 1.44),
                 segments_both_gt_1=bool(all(v > 1 for v in seg.values())),
                 p10_gt_1=bool(np.percentile(terms, 10) > 1.0),
                 random_increment_gt_0_2=bool(increment > 0.2),
                 bootstrap_p10_gt_1=bool(boot_p10 > 1.0))
    print(f"FIVE_LINES {label} seg_med={ {k: round(v,4) for k,v in seg.items()} } "
          f"ctrl_terminal_med={np.median(ctrl_terms):.4f} increment={increment:.4f} "
          f"bootstrap_p10={boot_p10:.4f} lines={lines} pass={sum(lines.values())}/5")
    return lines

print('--- BASKET / FIVE LINES ---')
lines_all = summarize('ALL', ev)
lines_odd = summarize('PARITY_ODD', ev[ev.parity == 1], parity=1)
lines_even = summarize('PARITY_EVEN', ev[ev.parity == 0], parity=0)
formal = int(all(lines_all.values()) and all(lines_odd.values()) and all(lines_even.values()))
print(f'formal_pass={formal} (all={sum(lines_all.values())}/5 odd={sum(lines_odd.values())}/5 '
      f'even={sum(lines_even.values())}/5)')
print('TRIALS this_item=1 frozen rule, no parameter search; earn_up category previously '
      'tested in 46_ann_narrow (hold5, different window) so not a fresh hypothesis; '
      'no true rolling OOS, segments are pseudo-OOS only; sealed limit-up is open-gap '
      'approx (no intraday seal data, 未核实); exit sealed limit-down deferral approx likewise.')
print('DONE 4797')
