#!/usr/bin/env python3
"""4995 timing filter r60>0 (single threshold, no scan) on W4/548/632/62 ledgers.
Ledger search (~/workspace): only 548 has a per-trade ledger
(18w-work/548b_qturn_events.csv, 153 events, date=buy day, r=gross hold5,
open, defer_days). W4: only paper rehearsal book (helper1427, 20 rows,
not counted) -> HOLD. 632: only aggregate json -> HOLD. 62 burst-day:
only aggregate json/topic, no per-trade ledger -> HOLD. No reconstruction.
Market r60: main-board equal-weight daily full return (non-ST point-in-time,
prev close>=3, finite O/C), compounded over 60 trading days ending signal
day-1 (point-in-time, known before buy day open). Filter: keep event iff r60>0.
Basket: original 548 rule replicated from ledger fields only: sequential
non-overlap, one pick per signal day (seeds 0-29), f from open lot rounding
(sh=int(10000//(open*100))*100, f=sh*open/10000), exit=entry+4+defer trading
days, cost 0.5% main, 0.25/1% sensitivity. Compare terminal median/p10,
max drawdown of median-seed equity path (approx: per-seed paths, report median
of per-seed maxDD), trade count, weekly t of event net returns by ISO week.
"""
import csv, datetime as dt, hashlib, json
import numpy as np

W = '/home/hatch/workspace/18w-work'
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
print('cache sha', sha(f'{W}/data/cache_full5_v2.npz')[:16], 'bs sha', sha(f'{W}/bs_aligned_v2.npz')[:16])
d = np.load(f'{W}/data/cache_full5_v2.npz'); O, C = d['O'].astype(float), d['C'].astype(float)
days = [str(x)[:10] for x in d['days']]
b = np.load(f'{W}/bs_aligned_v2.npz'); isST = b['isST'].astype(bool)
T, N = C.shape
full = np.full(T, np.nan)
for t in range(1, T):
    m = np.isfinite(O[t]) & np.isfinite(C[t]) & np.isfinite(C[t-1]) & (C[t-1] >= 3) & (~isST[t])
    if m.sum(): full[t] = np.mean(C[t][m] / C[t-1][m] - 1)
# r60[t] = compounded full[t-60..t-1] (known before day t open)
r60 = np.full(T, np.nan)
for t in range(61, T):
    v = full[t-60:t]
    if np.isfinite(v).all(): r60[t] = np.prod(1 + v) - 1
print(f'market days {days[0]}..{days[-1]} r60 finite {np.isfinite(r60).sum()} frac>0 {np.nanmean(r60>0):.4f}')

rows = list(csv.DictReader(open(f'{W}/548b_qturn_events.csv')))
ev = []
for r in rows:
    en = days.index(r['date']); o = float(r['open'])
    sh = int(10000 // (o * 100)) * 100
    ev.append(dict(date=r['date'], sym=r['sym'], en=en, ex=en + 4 + int(r['defer_days']),
                   r=float(r['r']), f=sh * o / 10000.0, r60=float(r60[en])))
print(f'548 ledger events {len(ev)} r60>0 {sum(e["r60"]>0 for e in ev)} r60<=0 {sum(e["r60"]<=0 for e in ev)}')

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
                maxdd_median_pct=round(float(np.median(dds)) * 100, 2),
                trades_median=float(np.median(ntr)))

def weekly_t(events, cost):
    wk = {}
    for e in events:
        y, w, _ = dt.date.fromisoformat(e['date']).isocalendar()
        wk.setdefault((y, w), []).append(e['r'] - cost)
    means = np.array([np.mean(v) for v in wk.values()])
    t = means.mean() / (means.std(ddof=1) / np.sqrt(len(means))) if len(means) > 1 else np.nan
    return len(means), round(float(t), 2)

for name, events in [('548_all', ev), ('548_r60gt0', [e for e in ev if e['r60'] > 0]),
                     ('548_r60le0_diag', [e for e in ev if e['r60'] <= 0])]:
    out = {'set': name, 'events': len(events),
           'event_mean_net_pct': round(float(np.mean([e['r'] - 0.005 for e in events])) * 100, 3) if events else None,
           'weekly': weekly_t(events, 0.005) if events else None}
    for c in (0.0025, 0.005, 0.01):
        out[f'cost{c}'] = basket(events, c)
    print(json.dumps(out, ensure_ascii=False))
print('W4 HOLD: no historical per-trade ledger (only 2026-12-14 paper rehearsal book, not counted)')
print('632 HOLD: aggregate json only, no per-trade ledger found in ~/workspace')
print('62 HOLD: burst-day aggregate only, no per-trade ledger found in ~/workspace')
print('formal_pass=0 (single-threshold diagnostic on 1 of 4; no five-line/split-half claim)')
