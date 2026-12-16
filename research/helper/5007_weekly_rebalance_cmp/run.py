#!/usr/bin/env python3
"""5007 weekly-rebalance comparison: Monday-batch entry, hold 5 trading days,
vs immediate event entry. Original item targets W4/62, but neither has a
per-trade ledger (4995/4996 verified) -> those rows are HOLD. Substitute
(labelled as such): the 548 ledger (153 events), same protocol both arms.

Immediate arm: original 548 rule from ledger fields (entry day open, gross
r, exit=entry+4+defer, lot fraction f from open, sequential non-overlap
basket, one pick per entry day, seeds 0-29) -- must replicate 1.9259x.
Monday arm: entry moved to the first trading day on/after the Monday of
the batch week (entry Mon -> same day; Tue-Fri -> next Monday; holiday
Monday -> first trading day of that week). Return recomputed from
cache_full5_v2 daily bars: buy O[entry_m], sell C[entry_m+4], deferring
while exit day is sealed limit-down (C<=L*1.001 and day drop<=-9.5%).
Entry sealed limit-up (O>=H*0.999 and gap>=9.5%), ST at new entry
(bs_aligned_v2 point-in-time isST), open<3, or missing bars -> event
dropped and counted (fail-closed). Costs 0.25/0.5/1%, main 0.5%.
"""
import csv, datetime as dt, json
import numpy as np

W = '/home/hatch/workspace/18w-work'
d = np.load(f'{W}/data/cache_full5_v2.npz')
days = [str(x)[:10] for x in d['days']]; syms = [str(x) for x in d['syms']]
O, C, H, L = (d[k].astype(float) for k in 'OCHL')
isST = np.load(f'{W}/bs_aligned_v2.npz')['isST'].astype(bool)
dayidx = {x: i for i, x in enumerate(days)}; symidx = {x: i for i, x in enumerate(syms)}
print(f'cache days {days[0]}..{days[-1]} syms {len(syms)}')
print('ledgers: W4=HOLD(no per-trade ledger) 62=HOLD(aggregate only) '
      '548=SUBSTITUTE(153 events, labelled, not W4/62 evidence)')

rows = list(csv.DictReader(open(f'{W}/548b_qturn_events.csv')))
imm, mon, drops = [], [], {}
delays = []
for r in rows:
    en = dayidx[r['date']]; j = symidx[r['sym']]; o = float(r['open'])
    sh = int(10000 // (o * 100)) * 100
    imm.append(dict(date=r['date'], sym=r['sym'], en=en,
                    ex=en + 4 + int(r['defer_days']), r=float(r['r']),
                    f=sh * o / 10000.0))
    # Monday-batch entry
    d0 = dt.date.fromisoformat(r['date'])
    target = d0 + dt.timedelta(days=(7 - d0.weekday()) % 7)
    cand = [t for t in range(en, len(days)) if days[t] >= target.isoformat()]
    if not cand:
        drops['no_trading_day_after_target'] = drops.get('no_trading_day_after_target', 0) + 1
        continue
    em = cand[0]; delays.append(em - en)
    om = O[em, j]
    if not (np.isfinite(om) and om > 0 and np.isfinite(C[em, j])):
        drops['missing_bar'] = drops.get('missing_bar', 0) + 1; continue
    if isST[em, j]:
        drops['ST_at_monday_entry'] = drops.get('ST_at_monday_entry', 0) + 1; continue
    if om < 3:
        drops['open_below_3'] = drops.get('open_below_3', 0) + 1; continue
    gapm = om / C[em - 1, j] - 1 if np.isfinite(C[em - 1, j]) else np.nan
    if np.isfinite(H[em, j]) and om >= H[em, j] * 0.999 and gapm >= 0.095:
        drops['sealed_limit_up_entry'] = drops.get('sealed_limit_up_entry', 0) + 1; continue
    ex = em + 4; defer = 0
    while ex < len(days) and np.isfinite(C[ex, j]) and np.isfinite(L[ex, j]) \
            and C[ex, j] <= L[ex, j] * 1.001 and C[ex - 1, j] > 0 \
            and C[ex, j] / C[ex - 1, j] - 1 <= -0.095:
        ex += 1; defer += 1
    if ex >= len(days) or not np.isfinite(C[ex, j]):
        drops['no_exit_bar'] = drops.get('no_exit_bar', 0) + 1; continue
    shm = int(10000 // (om * 100)) * 100
    if shm == 0:
        drops['lot_unaffordable'] = drops.get('lot_unaffordable', 0) + 1; continue
    mon.append(dict(date=days[em], sym=r['sym'], en=em, ex=ex,
                    r=float(C[ex, j] / om - 1), f=shm * om / 10000.0,
                    defer=defer, src_date=r['date']))
print(f'immediate events {len(imm)}; monday events {len(mon)} drops {drops}')
print(f'entry delay trading days: mean {np.mean(delays):.3f} '
      f'dist { {k: delays.count(k) for k in sorted(set(delays))} } '
      f'monday exit deferrals total {sum(e["defer"] for e in mon)}')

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
        p = np.array(path); terms.append(cap); ntr.append(n)
        dds.append(float(np.min(p / np.maximum.accumulate(p) - 1)))
    return dict(term_median=round(float(np.median(terms)), 4),
                term_p10=round(float(np.percentile(terms, 10)), 4),
                term_p90=round(float(np.percentile(terms, 90)), 4),
                maxdd_median_pct=round(float(np.median(dds)) * 100, 2),
                trades_median=float(np.median(ntr)))

def weekly(events, cost, key='r'):
    wk = {}
    for e in events:
        y, w, _ = dt.date.fromisoformat(e['date']).isocalendar()
        wk.setdefault((y, w), []).append(e[key] - cost if key == 'r' else e[key])
    means = np.array([np.mean(v) for _, v in sorted(wk.items())])
    t = means.mean() / (means.std(ddof=1) / np.sqrt(len(means)))
    return len(means), round(float(t), 2), round(float(means.mean()) * 100, 3)

for name, events in [('immediate_548', imm), ('monday_batch_548_SUBSTITUTE', mon),
                     ('immediate_seg2021-2023', [e for e in imm if e['date'] <= '2023-12-31']),
                     ('monday_seg2021-2023', [e for e in mon if e['date'] <= '2023-12-31']),
                     ('immediate_seg2024-2026', [e for e in imm if e['date'] >= '2024-01-01']),
                     ('monday_seg2024-2026', [e for e in mon if e['date'] >= '2024-01-01'])]:
    out = {'set': name, 'events': len(events),
           'event_mean_net_pct': round(float(np.mean([e['r'] - 0.005 for e in events])) * 100, 3),
           'event_median_net_pct': round(float(np.median([e['r'] - 0.005 for e in events])) * 100, 3),
           'win_rate_net': round(float(np.mean([e['r'] > 0.005 for e in events])), 4),
           'weekly_weeks_t_meanpct': weekly(events, 0.005)}
    for c in (0.0025, 0.005, 0.01):
        out[f'cost{c}'] = basket(events, c)
    print(json.dumps(out, ensure_ascii=False))

# paired event-level diff on surviving monday events (same signal)
src = {(e['src_date'], e['sym']): e for e in mon}
diff = [dict(date=e['date'], sym=e['sym'], diff=src[(e['date'], e['sym'])]['r'] - e['r'])
        for e in imm if (e['date'], e['sym']) in src]
print(f'paired diff monday-immediate gross: n={len(diff)} '
      f'mean_pct={np.mean([x["diff"] for x in diff]) * 100:.4f} '
      f'median_pct={np.median([x["diff"] for x in diff]) * 100:.4f} '
      f'weekly(weeks,t,meanpct)={weekly(diff, 0.0, key="diff")}')
for name, events in [('immediate', imm), ('monday', mon)]:
    yr = {}
    for e in events: yr.setdefault(e['date'][:4], []).append(e['r'] - 0.005)
    print(name, 'yearly events/mean_net_pct:',
          {y: (len(v), round(float(np.mean(v)) * 100, 2)) for y, v in sorted(yr.items())})
print('formal_pass=0 (W4/62 HOLD, 548 substitute diagnostic only; '
      'no five-line/split-half claim, Monday batching not adopted)')
