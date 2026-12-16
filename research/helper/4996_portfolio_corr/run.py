#!/usr/bin/env python3
"""4996 multi-strategy portfolio correlation: 62/548/632/W4 weekly-return
correlation matrix + equal-weight portfolio terminal/DD/weekly-t.

Ledger re-check in ~/workspace (2026-12-16, same finding as 4995):
- 548: 18w-work/548b_qturn_events.csv, 153 per-trade events -> usable.
- 632: 18w-work/632_bidincseq_lowcold.json is aggregate only
  (keys funnel/grids/split_half), no per-trade ledger -> HOLD.
- W4: no historical per-trade ledger (only 2026-12-14 paper rehearsal
  book, not counted) -> HOLD.
- 62 burst-day: aggregate only, no per-trade ledger -> HOLD.
No reconstruction from aggregates. With one usable strategy the
correlation matrix degenerates to 1x1 and the equal-weight portfolio
is 548 alone; no diversification conclusion is possible. That is the
honest result, reported as such.

548 weekly series: ISO-week mean of event net returns (r-cost),
weeks with >=1 event. Basket: original 548 rule (sequential
non-overlap, one pick per signal day, seeds 0-29, lot fraction f
from ledger open, exit=entry+4+defer trading days). Costs
0.25/0.5/1%, main 0.5%. Two segments by entry date <=2023 / >=2024.
"""
import csv, datetime as dt, json
import numpy as np

W = '/home/hatch/workspace/18w-work'
d = np.load(f'{W}/data/cache_full5_v2.npz')
days = [str(x)[:10] for x in d['days']]
rows = list(csv.DictReader(open(f'{W}/548b_qturn_events.csv')))
ev = []
for r in rows:
    en = days.index(r['date']); o = float(r['open'])
    sh = int(10000 // (o * 100)) * 100
    ev.append(dict(date=r['date'], sym=r['sym'], en=en,
                   ex=en + 4 + int(r['defer_days']), r=float(r['r']),
                   f=sh * o / 10000.0))
print(f'ledgers usable: 548={len(ev)} events {ev[0]["date"]}..{max(e["date"] for e in ev)}; '
      '632=HOLD(aggregate json only); W4=HOLD(no historical ledger); 62=HOLD(aggregate only)')

def basket(events, cost):
    by = {}
    for e in events: by.setdefault(e['en'], []).append(e)
    terms, dds, ntr = [], [], []
    for seed in range(30):
        rng = np.random.default_rng(seed); free = -1; cap = 1.0; path = [1.0]; n = 0
        for t in sorted(by):
            if t <= free: continue
            e = by[t][int(rng.integers(len(by[t])))]
            free = e['ex']; cap *= 1 + e['f'] * (e['r'] - cost); path.append(cap); n += 1
        p = np.array(path)
        terms.append(cap); ntr.append(n)
        dds.append(float(np.min(p / np.maximum.accumulate(p) - 1)))
    return dict(term_median=round(float(np.median(terms)), 4),
                term_p10=round(float(np.percentile(terms, 10)), 4),
                term_p90=round(float(np.percentile(terms, 90)), 4),
                maxdd_median_pct=round(float(np.median(dds)) * 100, 2),
                trades_median=float(np.median(ntr)))

def weekly(events, cost):
    wk = {}
    for e in events:
        y, w, _ = dt.date.fromisoformat(e['date']).isocalendar()
        wk.setdefault((y, w), []).append(e['r'] - cost)
    means = np.array([np.mean(v) for _, v in sorted(wk.items())])
    t = means.mean() / (means.std(ddof=1) / np.sqrt(len(means)))
    return len(means), round(float(t), 2), round(float(means.mean()) * 100, 3)

# correlation matrix: only one series exists -> 1x1 identity, rest HOLD/NaN
print('corr matrix (weekly net, cost0.5%): rows/cols=[62,548,632,W4]')
print('[[nan, nan, nan, nan], [nan, 1.0, nan, nan], [nan, nan, nan, nan], [nan, nan, nan, nan]]'
      '  # nan = no ledger, HOLD, not zero correlation')

for name, events in [('548_all(=equal-weight portfolio, degenerate)', ev),
                     ('548_seg_2021-2023', [e for e in ev if e['date'] <= '2023-12-31']),
                     ('548_seg_2024-2026', [e for e in ev if e['date'] >= '2024-01-01'])]:
    out = {'set': name, 'events': len(events),
           'event_mean_net_pct': round(float(np.mean([e['r'] - 0.005 for e in events])) * 100, 3),
           'weekly_weeks_t_meanpct': weekly(events, 0.005)}
    for c in (0.0025, 0.005, 0.01):
        out[f'cost{c}'] = basket(events, c)
    print(json.dumps(out, ensure_ascii=False))

yr = {}
for e in ev: yr.setdefault(e['date'][:4], []).append(e['r'] - 0.005)
print('yearly events/mean_net_pct:', {y: (len(v), round(float(np.mean(v)) * 100, 2))
                                      for y, v in sorted(yr.items())})
print('diversification verdict: UNTESTABLE - 1 of 4 ledgers; equal-weight portfolio == 548 alone, '
      'no correlation/diversification claim')
print('formal_pass=0 (degenerate single-strategy; no five-line/split-half claim)')
