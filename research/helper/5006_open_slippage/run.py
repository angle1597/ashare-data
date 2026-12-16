#!/usr/bin/env python3
"""5006 open slippage reality check: auction open price vs 09:35 price on
signal stocks. Signal ledger = 548 events (153 entries, the only per-trade
ledger; W4/62/632 have none, cf. 4995/4996).

Step 1: inventory local minute/auction data under ~/workspace and measure
coverage of the 153 (sym, entry-date) pairs. No external download, no
bypassing limits: if coverage is ~0 the item is HOLD.
Step 2 (only as a magnitude ceiling, explicitly NOT a slippage measure):
daily-bar entry-day close/open-1 and (H-L)/open distribution for the 153
entries from cache_full5_v2. A 09:35 delay drift lives inside the day's
path; the full-day drift/range only bounds its plausible magnitude loosely
(not a strict bound: intraday path can exceed the close drift).
Run: ~/workspace/expert-lane-B/venv/bin/python run.py   (needs pyarrow)
"""
import csv, glob, json, os
import numpy as np

W = '/home/hatch/workspace'
rows = list(csv.DictReader(open(f'{W}/18w-work/548b_qturn_events.csv')))
ev = [(r['sym'][2:], r['date']) for r in rows]
print(f'548 ledger entries {len(ev)} syms {len(set(s for s, _ in ev))} '
      f'dates {min(d for _, d in ev)}..{max(d for _, d in ev)}')

inv = []
def note(path, desc):
    inv.append((path, os.path.getsize(path) if os.path.exists(path) else -1, desc))

note(f'{W}/helper-03-hf-intraday/hf_intraday_daily_pilot.parquet',
     'HF 1min pilot aggregates, open5_ret=close(09:34)/open(09:30)-1')
note(f'{W}/.crawl-tmp/run/hf_backfill/data/hf_m5_s00.parquet', 'HF backfill 5min bars shard s00')
note(f'{W}/.crawl-tmp/run/hf_backfill/data/hf_auc_s00.parquet', 'HF backfill auction shard s00')
note(f'{W}/helper-02-auction/results/auction_2026-12-11_test.parquet', 'auction snapshot test')
exp = sorted(glob.glob(f'{W}/expert-lane-B/hfdata/*.parquet'))
note(f'{W}/expert-lane-B/hfdata/', f'expert-lane-B per-symbol 1min files x{len(exp)}')
for p, sz, desc in inv:
    print(f'inventory {p} bytes={sz} {desc}')

import pyarrow.parquet as pq
pilot = pq.read_table(f'{W}/helper-03-hf-intraday/hf_intraday_daily_pilot.parquet').to_pandas()
pilot['d'] = pilot['date'].astype(str).str[:10]
pk = {(str(c), d): r for c, d, r in zip(pilot.code, pilot.d, pilot.open5_ret)}
hit = [(s, d, pk[(s, d)]) for s, d in ev if (s, d) in pk]
print(f'pilot: codes={pilot.code.nunique()} stock-days={len(pilot)} '
      f'dates {pilot.d.min()}..{pilot.d.max()} 548-entry coverage {len(hit)}/{len(ev)}')
for s, d, v in hit:
    print(f'  covered entry {s} {d} open5_ret={v:.6f} (n=1, anecdote not a distribution)')
m5 = pq.read_table(f'{W}/.crawl-tmp/run/hf_backfill/data/hf_m5_s00.parquet').to_pandas()
auc = pq.read_table(f'{W}/.crawl-tmp/run/hf_backfill/data/hf_auc_s00.parquet').to_pandas()
print(f'hf_m5_s00: codes={sorted(m5.code.unique())} rows={len(m5)} '
      f'548-entry coverage {sum(1 for s, d in ev if s in set(m5.code))}/{len(ev)}')
print(f'hf_auc_s00: codes={sorted(auc.code.unique())} rows={len(auc)} auc_exact_true={int(auc.auc_exact.sum())} '
      f'548-entry coverage {sum(1 for s, d in ev if s in set(auc.code))}/{len(ev)}')
snap = pq.read_table(f'{W}/helper-02-auction/results/auction_2026-12-11_test.parquet').to_pandas()
print(f'auction snapshot: dates={sorted(snap.date.unique())} codes={snap.code.nunique()} '
      f'snapshot_time {snap.snapshot_time.min()}..{snap.snapshot_time.max()} '
      f'(single day, after all 548 entries, not a 09:25 snapshot)')
expsyms = {os.path.basename(x)[:-8] for x in exp}
print(f'expert hfdata syms={sorted(expsyms)} 548-entry sym coverage '
      f'{sum(1 for s, d in ev if s in expsyms)}/{len(ev)}')
print('VERDICT minute/auction coverage ~0 -> HOLD: open-vs-09:35 slippage '
      'distribution is NOT measurable locally; gap = 1min bars (or 09:35 '
      'price) for the 151 signal syms on their entry dates, or a true '
      '09:25 auction snapshot archive covering 2021-2026 (only 2026-12-11 '
      '13:29 test snapshot exists). No external crawl per instructions.')

# Daily-bar magnitude ceiling (NOT slippage, NOT a substitute measure)
d = np.load(f'{W}/18w-work/data/cache_full5_v2.npz')
days = [str(x)[:10] for x in d['days']]; syms = [str(x) for x in d['syms']]
O, C, H, L = d['O'].astype(float), d['C'].astype(float), d['H'].astype(float), d['L'].astype(float)
co, rng, gap = [], [], []
miss = 0
for r in rows:
    t, j = days.index(r['date']), syms.index(r['sym'])
    if not (np.isfinite(O[t, j]) and O[t, j] > 0):
        miss += 1; continue
    co.append(C[t, j] / O[t, j] - 1); rng.append((H[t, j] - L[t, j]) / O[t, j])
    gap.append(float(r['gap']))
co, rng, gap = map(np.array, (co, rng, gap))
def dist(name, x):
    q = np.percentile(x, [10, 25, 50, 75, 90, 95])
    print(json.dumps({'series': name, 'n': int(len(x)),
                      'mean_pct': round(float(x.mean()) * 100, 4),
                      'p10_p25_p50_p75_p90_p95_pct': [round(float(v) * 100, 4) for v in q],
                      'abs_mean_pct': round(float(np.abs(x).mean()) * 100, 4),
                      'abs_p90_pct': round(float(np.percentile(np.abs(x), 90)) * 100, 4)},
                     ensure_ascii=False))
print(f'daily ceiling sample n={len(co)} missing={miss} (entry day, cache_full5_v2)')
dist('entry_day_close_over_open-1 [NOT slippage]', co)
dist('entry_day_range_(H-L)/open [NOT slippage]', rng)
dist('ledger_gap_open_vs_prevclose', gap)
print('reading: delaying entry from auction open to 09:35 exposes the buyer '
      'to the first-5-min drift, whose magnitude is bounded in scale (not '
      'strictly) by the full-day drift/range above; the sign is unknown '
      'without minute data, so no slippage cost can be booked from this.')
print('formal_pass=0 (HOLD: minute data absent for signal entries; daily '
      'ceiling is descriptive only, no five-line/split-half claim)')
