#!/usr/bin/env python3
"""5013 audit: 548 ledger (153 events) minus IPO-age<250d (5001 mine-clearing).

Age proxy (5001 method): entry-day index minus first finite-close index in
panel cache_full5_v2 (2020-09-28..). Approximate listing date; left-truncated:
syms first appearing <=20 trading days after panel start may be old stocks,
so age<250 for them is NOT confirmed young.
  confirmed_young: first>20 and age<250  -> removed in primary filter
  confirmed_old:   age>=250              -> kept (true age >= proxy)
  ambiguous:       first<=20 and age<250 -> kept in primary, removed only in
                                            literal-age sensitivity variant
Basket terminal: identical to 4996 (sequential non-overlap, one pick per
signal day, seeds 0-29, lot fraction f from ledger open on 10000, exit =
entry+4+defer trading days, r from ledger). Full sample must reconcile to
1.9259 @0.5% cost. Weekly t: ISO-week mean of event net returns.
Audit only: does not change 548 candidate status. formal_pass=0.
"""
import csv, datetime as dt, hashlib, json
import numpy as np

W = '/home/hatch/workspace/18w-work'
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()[:16]
print('task 5013 cache sha', sha(f'{W}/data/cache_full5_v2.npz'),
      'bs sha', sha(f'{W}/bs_aligned_v2.npz'),
      'ledger sha', sha(f'{W}/548b_qturn_events.csv'))

d = np.load(f'{W}/data/cache_full5_v2.npz')
C = d['C'].astype(float)
days = [str(x)[:10] for x in d['days']]
syms = [str(x) for x in d['syms']]
day_idx = {x: i for i, x in enumerate(days)}
sym_idx = {x: i for i, x in enumerate(syms)}
b = np.load(f'{W}/bs_aligned_v2.npz')
isST = b['isST'].astype(bool)
fin = np.isfinite(C)
first = np.argmax(fin, axis=0)
print(f'panel {days[0]}..{days[-1]} T={C.shape[0]} N={C.shape[1]} '
      f'first<=20 syms={(first <= 20).sum()}')

rows = list(csv.DictReader(open(f'{W}/548b_qturn_events.csv')))
ev, missing = [], []
for r in rows:
    if r['date'] not in day_idx or r['sym'] not in sym_idx:
        missing.append((r['date'], r['sym'])); continue
    en, j = day_idx[r['date']], sym_idx[r['sym']]
    o = float(r['open']); sh = int(10000 // (o * 100)) * 100
    age = en - int(first[j])
    cat = ('confirmed_young' if (first[j] > 20 and age < 250)
           else 'confirmed_old' if age >= 250 else 'ambiguous_leftcensored')
    ev.append(dict(date=r['date'], sym=r['sym'], en=en,
                   ex=en + 4 + int(r['defer_days']), r=float(r['r']),
                   f=sh * o / 10000.0, age=int(age), first=int(first[j]),
                   first_date=days[int(first[j])], cat=cat,
                   isST_entry=bool(isST[en, j]),
                   isST_prev=bool(isST[en - 1, j]) if en > 0 else None,
                   main_board=r['sym'][:2] in ('sh', 'sz') and
                   r['sym'][2:5] in ('600', '601', '603', '605', '000', '001', '002', '003')))
print(f'ledger rows={len(rows)} matched={len(ev)} missing={missing}')
from collections import Counter
print('age categories:', dict(Counter(e['cat'] for e in ev)))
print('age percentiles:', {q: float(np.percentile([e['age'] for e in ev], q))
                           for q in (0, 10, 25, 50, 75, 100)})
print('age buckets:', {'<60': sum(e['age'] < 60 for e in ev),
                       '60-119': sum(60 <= e['age'] < 120 for e in ev),
                       '120-249': sum(120 <= e['age'] < 250 for e in ev),
                       '>=250': sum(e['age'] >= 250 for e in ev)})
print(f"isST entry True={sum(e['isST_entry'] for e in ev)} "
      f"prev True={sum(bool(e['isST_prev']) for e in ev)} "
      f"non-main-board={sum(not e['main_board'] for e in ev)} "
      f"defer>0={sum(e['ex'] - e['en'] > 4 for e in ev)}")
for e in sorted([e for e in ev if e['cat'] != 'confirmed_old'],
                key=lambda x: x['age']):
    print('young/ambig event:', json.dumps(
        {k: e[k] for k in ('date', 'sym', 'age', 'first_date', 'cat')},
        ensure_ascii=False), 'r_pct=', round(e['r'] * 100, 3))

def basket(events, cost):
    if not events: return None
    by = {}
    for e in events: by.setdefault(e['en'], []).append(e)
    terms, dds, ntr = [], [], []
    for seed in range(30):
        rng = np.random.default_rng(seed); free = -1; cap = 1.0
        path = [1.0]; n = 0
        for t in sorted(by):
            if t <= free: continue
            e = by[t][int(rng.integers(len(by[t])))]
            free = e['ex']; cap *= 1 + e['f'] * (e['r'] - cost)
            path.append(cap); n += 1
        p = np.array(path); terms.append(cap); ntr.append(n)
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
    if len(wk) < 3: return (len(wk), None, None)
    means = np.array([np.mean(v) for _, v in sorted(wk.items())])
    t = means.mean() / (means.std(ddof=1) / np.sqrt(len(means)))
    return len(means), round(float(t), 2), round(float(means.mean()) * 100, 3)

def summarize(name, events):
    out = {'set': name, 'events': len(events),
           'event_mean_net_pct@0.5': round(float(np.mean([e['r'] - 0.005 for e in events])) * 100, 3) if events else None,
           'event_median_net_pct@0.5': round(float(np.median([e['r'] - 0.005 for e in events])) * 100, 3) if events else None,
           'win_net@0.5': round(float(np.mean([e['r'] > 0.005 for e in events])), 4) if events else None,
           'weekly_weeks_t_meanpct@0.5': weekly(events, 0.005) if events else None}
    for c in (0.0025, 0.005, 0.01):
        out[f'cost{c}'] = basket(events, c)
    print(json.dumps(out, ensure_ascii=False))
    return out

full = summarize('548_full_control', ev)
assert full['cost0.005']['term_median'] == 1.9259, 'reconciliation vs 4996 failed'
print('reconciliation OK: full-sample basket median @0.5% = 1.9259 (4996)')

primary = [e for e in ev if e['cat'] != 'confirmed_young']
literal = [e for e in ev if e['age'] >= 250]
removed = [e for e in ev if e['cat'] == 'confirmed_young']
ambig = [e for e in ev if e['cat'] == 'ambiguous_leftcensored']
summarize('548_primary_excl_confirmed_young(<250,first>20)', primary)
summarize('548_sensitivity_literal_age>=250(also drops ambiguous)', literal)
summarize('removed_confirmed_young_only', removed)
summarize('ambiguous_leftcensored_only', ambig)
for label, evs in [('full', ev), ('primary', primary), ('literal', literal)]:
    summarize(f'{label}_seg_2021-2023', [e for e in evs if e['date'] <= '2023-12-31'])
    summarize(f'{label}_seg_2024-2026', [e for e in evs if e['date'] >= '2024-01-01'])
    yr = {}
    for e in evs: yr.setdefault(e['date'][:4], []).append(e['r'] - 0.005)
    print(label, 'yearly events/mean_net_pct@0.5:',
          {y: (len(v), round(float(np.mean(v)) * 100, 2)) for y, v in sorted(yr.items())})
print('note: age proxy = panel first-appearance, approx listing date, '
      'left-truncation handled via ambiguous category; true IPO dates unverified')
print('formal_pass=0 (audit only; 548 candidate status unchanged, no five-line/split-half claim)')
