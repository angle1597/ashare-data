#!/usr/bin/env python3
"""5009 hard time truncation: freeze 2025-12-31, look only at 2026.
548 ledger 2026 events recomputed; 62/W4 existing aggregate 2026 segment (5002);
632 aggregate json has no 2026 split/dates -> HOLD.
CAVEAT: rules selected on full sample incl 2026 -> descriptive truncation, NOT true OOS."""
import csv, json
from datetime import date
from pathlib import Path
import numpy as np
W = Path.home() / "workspace"
rows = list(csv.DictReader(open(W / "18w-work/548b_qturn_events.csv")))
d = np.load(W / "18w-work/data/cache_full5_v2.npz", allow_pickle=False)
days = [str(x)[:10] for x in d['days']]
didx = {x: i for i, x in enumerate(days)}

def basket(ev, cost, seeds=range(30)):
    by = {}
    for x in ev: by.setdefault(x['en'], []).append(x)
    terms, dds, ntr = [], [], []
    for sd in seeds:
        rng = np.random.default_rng(sd); cap = peak = 1.0; dd = 0.0; free = -1; n = 0
        for en in sorted(by):
            if en <= free: continue
            tr = by[en][int(rng.integers(len(by[en])))]; free = tr['ex']; n += 1
            cap *= 1 + tr['f'] * (tr['r'] - cost); peak = max(peak, cap); dd = min(dd, cap/peak - 1)
        terms.append(cap); dds.append(dd); ntr.append(n)
    return dict(median=round(float(np.median(terms)), 4), p10=round(float(np.percentile(terms, 10)), 4),
                p90=round(float(np.percentile(terms, 90)), 4), maxdd_median=round(float(np.median(dds)), 4),
                trades_median=float(np.median(ntr)))

def weekly_t(ev, cost=0.005):
    wk = {}
    for x in ev:
        y, w, _ = date.fromisoformat(x['date']).isocalendar(); wk.setdefault((y, w), []).append(x['r'] - cost)
    means = np.array([np.mean(v) for v in wk.values()])
    t = float(means.mean() / (means.std(ddof=1) / np.sqrt(len(means)))) if len(means) > 1 else float('nan')
    return [len(means), round(float(means.mean()), 4), round(t, 3)]

def stats(ev, label):
    out = {f'cost{c}': basket(ev, c) for c in (0.0025, 0.005, 0.01)}
    rs = np.array([x['r'] - 0.005 for x in ev])
    out.update(n=len(ev), mean_net=round(float(rs.mean()), 4), med_net=round(float(np.median(rs)), 4),
               hit=round(float((rs > 0).mean()), 4), weekly_weeks_mean_t=weekly_t(ev))
    out['yearly'] = {}
    for y in sorted({x['date'][:4] for x in ev}):
        s = [x for x in ev if x['date'][:4] == y]
        out['yearly'][y] = [len(s), round(float(np.mean([x['r'] - 0.005 for x in s])), 4)]
    print(label, json.dumps(out, ensure_ascii=False))
    return out

def mk(r):
    o = float(r['open']); en = didx[r['date']]
    return dict(date=r['date'], sym=r['sym'], en=en, ex=en + 4 + int(r['defer_days']),
                r=float(r['r']), f=int(10000 // (o * 100)) * 100 * o / 10000)

print("FUNNEL candidates=4(62,548,632,W4) ledger_2026=1(548) aggregate_2026=2(62,W4) HOLD=1(632)")
ev = [mk(r) for r in rows if r['date'] >= '2026-01-01']
pre = [mk(r) for r in rows if r['date'] <= '2025-12-31']
print(f"548_2026 events={len(ev)} span={ev[0]['date']}..{ev[-1]['date']} pre2026_events={len(pre)}")
stats(ev, '548_2026')
stats(pre, '548_pre2026_freeze_side')
for par, name in ((1, 'odd'), (0, 'even')):
    stats([x for x in ev if int(x['sym'][-1]) % 2 == par], f'548_2026_parity_{name}')
print("AGGREGATE 62 burst-day 2026 segment terminal=0.8494 (<1 negative) source=5002_decay_monitor (ashare-18w-notes.md) 0.5% basket segment, per-trade unverified")
print("AGGREGATE W4 2026 terminal=0.9913 mean_per_trade=-0.0041 (negative) source=5002_decay_monitor (ashare-18w-notes.md)")
print("HOLD 632: aggregate segments 21-23=1.1941 24-26=1.2830 only, no 2026 split, no event dates; 2026 sign unverified")
print("formal_pass=0 (descriptive truncation; selection used full sample incl 2026, not true OOS; no five-line claim)")
