#!/usr/bin/env python3
"""5008 stop/take-profit neighbourhood. 62/W4 no per-trade ledger -> HOLD;
548 ledger 153 events (hold5: entry open, exit close en+4, defer if limit-down) same-口径 substitute, labelled.
Trigger: close/entry-open <=-8/-10% or >=+15/+20% on en..en+3; execute next day OPEN;
exec open sealed limit-down (<=0.905*prev close) or missing -> defer to next sellable open, counted."""
import csv, json
from datetime import date
from pathlib import Path
import numpy as np
W = Path.home() / "workspace"
rows = list(csv.DictReader(open(W / "18w-work/548b_qturn_events.csv")))
d = np.load(W / "18w-work/data/cache_full5_v2.npz", allow_pickle=False)
O, C = d['O'].astype(float), d['C'].astype(float)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
didx = {x: i for i, x in enumerate(days)}; sidx = {s: i for i, s in enumerate(syms)}
Cf = C.copy()
for t in range(1, len(days)):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]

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
    t = float(means.mean() / (means.std(ddof=1) / np.sqrt(len(means))))
    return [len(means), round(float(means.mean()), 4), round(t, 3)]

def stats(ev, label):
    out = {f'cost{c}': basket(ev, c) for c in (0.0025, 0.005, 0.01)}
    rs = np.array([x['r'] - 0.005 for x in ev])
    out.update(n=len(ev), mean_net=round(float(rs.mean()), 4), med_net=round(float(np.median(rs)), 4),
               hit=round(float((rs > 0).mean()), 4), weekly_weeks_mean_t=weekly_t(ev))
    for seg, cond in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
        sub = [x for x in ev if cond(int(x['date'][:4]))]
        out[seg] = basket(sub, 0.005)['median'] if sub else None
    out['yearly'] = {}
    for y in sorted({x['date'][:4] for x in ev}):
        s = [x for x in ev if x['date'][:4] == y]
        out['yearly'][y] = [len(s), round(float(np.mean([x['r'] - 0.005 for x in s])), 4)]
    print(label, json.dumps(out, ensure_ascii=False))
    return out

print("FUNNEL candidates=62,W4,548substitute per_trade_ledger=1(548) HOLD=2(62,W4) combos=4+baseline")
combos = [(-0.08, 0.15), (-0.08, 0.20), (-0.10, 0.15), (-0.10, 0.20)]
evs = {'baseline': []}
for sl, tp in combos: evs[f'sl{int(-sl*100)}_tp{int(tp*100)}'] = []
trig = {k: 0 for k in evs}; defer_cnt = {k: 0 for k in evs}; defer_days = {k: 0 for k in evs}
mismatch = 0
for r in rows:
    en = didx[r['date']]; i = sidx[r['sym']]; o = float(r['open'])
    assert abs(O[en, i] - o) < 1e-9
    f = int(10000 // (o * 100)) * 100 * o / 10000
    ex = en + 4
    while ex < min(en + 64, len(days) - 1) and (not np.isfinite(C[ex, i]) or C[ex, i] / Cf[ex-1, i] - 1 <= -0.095):
        ex += 1
    rb = float(C[ex, i] / o - 1)
    if abs(rb - float(r['r'])) > 1e-9: mismatch += 1
    evs['baseline'].append(dict(date=r['date'], en=en, ex=ex, r=rb, f=f))
    for sl, tp in combos:
        k = f'sl{int(-sl*100)}_tp{int(tp*100)}'; hit = None
        for t in range(en, en + 4):
            if np.isfinite(C[t, i]) and (C[t, i] / o - 1 <= sl or C[t, i] / o - 1 >= tp):
                hit = t; break
        if hit is None:
            evs[k].append(dict(date=r['date'], en=en, ex=ex, r=rb, f=f)); continue
        trig[k] += 1; xt = hit + 1; dd = 0
        while xt < len(days) - 1 and (not np.isfinite(O[xt, i]) or O[xt, i] <= 0.905 * Cf[xt-1, i]):
            xt += 1; dd += 1
        if dd: defer_cnt[k] += 1; defer_days[k] += dd
        evs[k].append(dict(date=r['date'], en=en, ex=xt, r=float(O[xt, i] / o - 1), f=f))
print(f"baseline_reconstruction_mismatch_vs_ledger_r={mismatch}/153")
for k, ev in evs.items():
    print(f"TRIG {k} triggered={trig[k]} limitdown_defer_events={defer_cnt[k]} defer_days_total={defer_days[k]}")
    stats(ev, k)
print("HOLD 62: no per-trade ledger, stop rules not computable, not reconstructed")
print("HOLD W4: no per-trade ledger, stop rules not computable, not reconstructed")
print("formal_pass=0 (neighbourhood diagnostic on substitute ledger; no five-line claim)")
