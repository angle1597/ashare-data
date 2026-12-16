#!/usr/bin/env python3
"""4997 position sizing & drawdown: fixed 1/10 vs 1/20 per-trade sizing
on the only available per-trade ledger (548, 153 events; 62/632/W4
have no per-trade ledger -> HOLD, same re-check as 4995/4996, no
reconstruction). 'Portfolio' here therefore = 548 alone, stated plainly.

Queue rule (fixed ex ante, deterministic): events processed in
(signal/buy date, sym) order; a trade is accepted iff concurrent open
positions < N slots (N=10 for 1/10, N=20 for 1/20) at its entry day;
a position occupies its slot from entry day through exit day inclusive
(exit-day close sale does not free cash for that day's open); excess
signals (incl. same-day excess beyond slots) are skipped and counted,
never queued to a later day. Equity: starts 1.0, each accepted trade
multiplies equity by (1 + frac*(r-cost)) applied at its exit date
(frac=1/N); equity curve is exit-stepped (intra-hold mark-to-market
not in ledger, so maxDD is realized-step DD, a lower bound in
magnitude). Report terminal, maxDD, longest drawdown duration
(peak date -> recovery date on the stepped curve, calendar days;
unrecovered flagged), accepted/skipped, weekly t of per-exit-week
summed frac*(r-cost). Costs 0.25/0.5/1%, main 0.5%. Two segments by
entry date <=2023 / >=2024 run with fresh equity. Control: 548
full-position basket median terminal/DD from 4996 replication.
"""
import csv, datetime as dt, json
import numpy as np

W = '/home/hatch/workspace/18w-work'
d = np.load(f'{W}/data/cache_full5_v2.npz')
days = [str(x)[:10] for x in d['days']]
rows = list(csv.DictReader(open(f'{W}/548b_qturn_events.csv')))
ev = []
for r in rows:
    en = days.index(r['date'])
    ev.append(dict(date=r['date'], sym=r['sym'], en=en,
                   ex=en + 4 + int(r['defer_days']), r=float(r['r'])))
ev.sort(key=lambda e: (e['date'], e['sym']))
print(f'548 ledger {len(ev)} events {ev[0]["date"]}..{max(e["date"] for e in ev)}; '
      '62/632/W4 HOLD (no per-trade ledger)')

def simulate(events, frac, cost):
    slots = round(1 / frac)
    open_exits, accepted, skipped = [], [], 0
    for e in events:
        open_exits = [x for x in open_exits if x >= e['en']]  # occupied thru exit day
        if len(open_exits) < slots:
            open_exits.append(e['ex']); accepted.append(e)
        else:
            skipped += 1
    # equity stepped at exit dates (order: exit day, then entry order)
    curve = [(events[0]['date'], 1.0)] if events else []
    cap = 1.0
    for e in sorted(accepted, key=lambda x: (x['ex'], x['en'], x['sym'])):
        cap *= 1 + frac * (e['r'] - cost)
        curve.append((days[e['ex']], cap))
    vals = np.array([c for _, c in curve]); dates = [dt.date.fromisoformat(x) for x, _ in curve]
    peak = np.maximum.accumulate(vals)
    dd = vals / peak - 1
    maxdd = float(dd.min())
    # longest drawdown: peak index -> first later index recovering that peak
    longest, unrecovered = 0, False
    i = 0
    while i < len(vals):
        if dd[i] < 0:
            pk = i - 1
            j = i
            while j < len(vals) and vals[j] < vals[pk]: j += 1
            if j >= len(vals):
                longest = max(longest, (dates[-1] - dates[pk]).days); unrecovered = True; break
            longest = max(longest, (dates[j] - dates[pk]).days); i = j
        else:
            i += 1
    wk = {}
    for e in accepted:
        y, w, _ = dt.date.fromisoformat(days[e['ex']]).isocalendar()
        wk.setdefault((y, w), 0.0); wk[(y, w)] += frac * (e['r'] - cost)
    wv = np.array(list(wk.values()))
    t = wv.mean() / (wv.std(ddof=1) / np.sqrt(len(wv))) if len(wv) > 1 else float('nan')
    return dict(accepted=len(accepted), skipped=skipped, terminal=round(float(cap), 4),
                maxdd_pct=round(maxdd * 100, 2), longest_dd_days=longest,
                dd_unrecovered=unrecovered, weekly_weeks=len(wv), weekly_t=round(float(t), 2))

for name, events in [('all', ev),
                     ('seg_2021-2023', [e for e in ev if e['date'] <= '2023-12-31']),
                     ('seg_2024-2026', [e for e in ev if e['date'] >= '2024-01-01'])]:
    for frac in (0.1, 0.05):
        out = {'set': name, 'frac': frac, 'events': len(events)}
        for c in (0.0025, 0.005, 0.01):
            out[f'cost{c}'] = simulate(events, frac, c)
        print(json.dumps(out, ensure_ascii=False))

yr = {}
for e in ev: yr.setdefault(e['date'][:4], []).append(e['r'] - 0.005)
print('yearly events/mean_net_pct:', {y: (len(v), round(float(np.mean(v)) * 100, 2))
                                      for y, v in sorted(yr.items())})
print('same-day signal counts: max per day =',
      max(sum(1 for e in ev if e['date'] == x) for x in {e['date'] for e in ev}))
print('formal_pass=0 (sizing diagnostic on single ledger; no five-line/split-half claim)')
