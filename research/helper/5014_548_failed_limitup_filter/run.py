#!/usr/bin/env python3
"""5014 audit only: 548 events with a failed limit-up (炸板, 4999 definition)
in the 5 trading days before entry [en-5, en-1] removed -> terminal/weekly-t.
No filter is adopted; descriptive audit, formal_pass=0.

548 ledger: 18w-work/548b_qturn_events.csv (153 events; date=entry day per
4996/4997 usage: en=days.index(date), ex=en+4+defer_days, lot fraction f from
ledger open on 10k). Basket = 4996 sequential non-overlap, one pick per signal
day, seeds 0-29, median terminal. Costs 0.25/0.5/1%, main 0.5%. Reconcile
full sample to 1.9259 @0.5% before reporting filtered numbers.

Failed limit-up: strict reuse of 4999 run.py — LP=floor(prevC*(1+rate)*100
+0.5)/100 tick round, EPS=0.005, rate ST 5% / non-ST 10%, 10% for all from
2026-07-06; failed = eligible (point-in-time non-ST, prev close>=3, finite
C/H) & H>=LP-EPS & close not sealed (C<LP-EPS). Window is strictly pre-entry
[en-5,en-1]; entry day itself excluded (no entry-day intraday info). en-1 may
be the disclosure/signal day; its full-day bar is known before entry open, so
including it is point-in-time legitimate — stated as the chosen口径.
Main board incl delisted, point-in-time ST excluded, T+1 basket, weekly
equal-weight t (ISO-week mean of event net returns), two segments
<=2023 / >=2024, removed group as control.
"""
import csv, datetime as dt, hashlib, json
import numpy as np

W = '/home/hatch/workspace/18w-work'
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

d = np.load(f'{W}/data/cache_full5_v2.npz'); b = np.load(f'{W}/bs_aligned_v2.npz')
O, H, L, C = [d[k].astype(float) for k in 'OHLC']; isST = b['isST'].astype(bool)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
sym_idx = {s: i for i, s in enumerate(syms)}
T, N = C.shape; EPS = 0.005
print('cache sha', sha(f'{W}/data/cache_full5_v2.npz')[:16],
      'bs sha', sha(f'{W}/bs_aligned_v2.npz')[:16],
      'ledger sha', sha(f'{W}/548b_qturn_events.csv')[:16])
print(f'days {days[0]}..{days[-1]} T={T} N={N}')

# --- 4999 failed-limit-up mask, verbatim logic ---
rate = np.where(isST, 0.05, 0.10)
for t, day in enumerate(days):
    if day >= '2026-07-06':
        rate[t] = 0.10
def limit_price(prev, rt):
    return np.floor(prev * (1 + rt) * 100 + 0.5) / 100.0
LP = np.full((T, N), np.nan); LP[1:] = limit_price(C[:-1], rate[1:])
sealed = np.isfinite(C) & np.isfinite(LP) & (C >= LP - EPS)
elig = np.zeros((T, N), bool)
elig[1:T-3] = (~isST[1:T-3]) & (C[0:T-4] >= 3) & np.isfinite(C[1:T-3]) & np.isfinite(H[1:T-3])
touch = np.isfinite(H) & np.isfinite(LP) & (H >= LP - EPS)
failed = elig & touch & ~sealed
print(f'failed stock-days total={int(failed.sum())} (4999 reported 35478)')

# --- 548 events (4996 construction) ---
rows = list(csv.DictReader(open(f'{W}/548b_qturn_events.csv')))
ev = []
for r in rows:
    en = days.index(r['date']); o = float(r['open'])
    sh = int(10000 // (o * 100)) * 100
    j = sym_idx[r['sym']]
    win = failed[en-5:en, j]                      # [en-5, en-1], entry day excluded
    ev.append(dict(date=r['date'], sym=r['sym'], en=en,
                   ex=en + 4 + int(r['defer_days']), r=float(r['r']),
                   f=sh * o / 10000.0, nfail=int(win.sum()),
                   fail_days=[days[en-5+k] for k in range(5) if win[k]]))
print(f'548 events={len(ev)} {ev[0]["date"]}..{max(e["date"] for e in ev)}')

def basket(events, cost):
    by = {}
    for e in events:
        by.setdefault(e['en'], []).append(e)
    terms, dds, ntr = [], [], []
    for seed in range(30):
        rng = np.random.default_rng(seed); free = -1; cap = 1.0; path = [1.0]; n = 0
        for t in sorted(by):
            if t <= free:
                continue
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
    if len(wk) < 2:
        return len(wk), None, None
    means = np.array([np.mean(v) for _, v in sorted(wk.items())])
    t = means.mean() / (means.std(ddof=1) / np.sqrt(len(means)))
    return len(means), round(float(t), 2), round(float(means.mean()) * 100, 3)

def report(name, events):
    if not events:
        print(json.dumps({'set': name, 'events': 0})); return
    out = {'set': name, 'events': len(events),
           'event_mean_net_pct@0.5': round(float(np.mean([e['r'] - 0.005 for e in events])) * 100, 3),
           'event_median_net_pct@0.5': round(float(np.median([e['r'] - 0.005 for e in events])) * 100, 3),
           'win_pct': round(float(np.mean([e['r'] - 0.005 > 0 for e in events])) * 100, 1),
           'weekly_weeks_t_meanpct@0.5': weekly(events, 0.005)}
    for c in (0.0025, 0.005, 0.01):
        out[f'cost{c}'] = basket(events, c)
    print(json.dumps(out, ensure_ascii=False))

kept = [e for e in ev if e['nfail'] == 0]
removed = [e for e in ev if e['nfail'] > 0]
print(f'FUNNEL 548 events={len(ev)} -> pre-entry-5d failed-limitup={len(removed)} '
      f'({len(removed)/len(ev)*100:.1f}%) kept={len(kept)}')
print('removed nfail distribution:', {k: sum(1 for e in removed if e['nfail'] == k)
                                      for k in sorted({e['nfail'] for e in removed})})
print('removed events (date sym nfail fail_days r%):')
for e in removed:
    print(f"  {e['date']} {e['sym']} nfail={e['nfail']} {e['fail_days']} r={e['r']*100:+.2f}%")

report('548_all_RECONCILE(target 1.9259@0.5%)', ev)
report('548_kept_no_failed_pre5d', kept)
report('548_removed_failed_pre5d_CONTROL', removed)
for lab, evs in [('kept_seg_2021-2023', [e for e in kept if e['date'] <= '2023-12-31']),
                 ('kept_seg_2024-2026', [e for e in kept if e['date'] >= '2024-01-01']),
                 ('removed_seg_2021-2023', [e for e in removed if e['date'] <= '2023-12-31']),
                 ('removed_seg_2024-2026', [e for e in removed if e['date'] >= '2024-01-01'])]:
    report(lab, evs)

yr = {}
for e in ev:
    yr.setdefault(e['date'][:4], [0, 0])
    yr[e['date'][:4]][0] += 1
    yr[e['date'][:4]][1] += e['nfail'] > 0
print('yearly events/removed:', {y: tuple(v) for y, v in sorted(yr.items())})
print('formal_pass=0 (audit only, no filter adopted, no five-line/split-half claim)')
