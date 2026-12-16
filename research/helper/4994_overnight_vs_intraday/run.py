#!/usr/bin/env python3
"""4994 overnight vs intraday decomposition, main-board equal weight.
Universe: cache_full5_v2 (1500x3446, 2020-09-28..2026-12-08) + bs_aligned_v2 isST.
Eligible on day t: finite O[t],C[t],C[t-1]>0, not isST[t] (point-in-time),
prev close >=3 (noted filter). Overnight=O[t]/C[t-1]-1, intraday=C[t]/O[t]-1,
full=C[t]/C[t-1]-1. Daily equal-weight means; compound & arithmetic sums;
segments 2021-23 / 2024-26 (plus full window); weekly (ISO week) mean t.
Cost tiers 0.25/0.5/1%: hypothetical daily overnight rotation net = overnight-cost
per day (one round trip/day). T+1 executability judged in report: NOT executable
as a daily rotation (buy at close t-1, sell open t, rebuy close t same day is
allowed for the rebuy, but the shares bought at close t cannot be sold until
t+1 -- actually sell at open t+1 is allowed; the binding issue is buying at
close auction price = C[t] assumed, and full-universe turnover daily).
"""
import hashlib, json
import numpy as np

W = '/home/hatch/workspace/18w-work'
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
print('cache sha', sha(f'{W}/data/cache_full5_v2.npz')[:16], 'bs sha', sha(f'{W}/bs_aligned_v2.npz')[:16])
d = np.load(f'{W}/data/cache_full5_v2.npz'); O, C = d['O'].astype(float), d['C'].astype(float)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
b = np.load(f'{W}/bs_aligned_v2.npz'); isST = b['isST'].astype(bool)
assert list(b['days'].astype(str)) == days and list(b['syms'].astype(str)) == syms
T, N = C.shape
print(f'shape {T}x{N} {days[0]}..{days[-1]} syms sample {syms[:2]} {syms[-2:]}')

on = np.full(T, np.nan); intra = np.full(T, np.nan); full = np.full(T, np.nan); cnt = np.zeros(T, int)
for t in range(1, T):
    m = np.isfinite(O[t]) & np.isfinite(C[t]) & np.isfinite(C[t-1]) & (C[t-1] >= 3) & (~isST[t]) & (O[t] > 0)
    cnt[t] = m.sum()
    if cnt[t] == 0: continue
    on[t] = np.mean(O[t][m] / C[t-1][m] - 1)
    intra[t] = np.mean(C[t][m] / O[t][m] - 1)
    full[t] = np.mean(C[t][m] / C[t-1][m] - 1)

def weekly_t(x, mask):
    import datetime as dt
    wk = {}
    for t in np.where(mask & np.isfinite(x))[0]:
        y, w, _ = dt.date.fromisoformat(days[t]).isocalendar()
        wk.setdefault((y, w), []).append(x[t])
    means = np.array([np.mean(v) for v in wk.values()])
    tt = means.mean() / (means.std(ddof=1) / np.sqrt(len(means))) if len(means) > 1 else np.nan
    return len(means), float(means.mean()), float(tt)

def seg(name, lo, hi):
    mask = np.array([lo <= days[t] <= hi for t in range(T)])
    out = {'seg': name, 'days': int((mask & np.isfinite(on)).sum()),
           'avg_names': round(float(cnt[mask].mean()), 1)}
    for label, x in [('overnight', on), ('intraday', intra), ('full', full)]:
        v = x[mask & np.isfinite(x)]
        nw, wm, wt = weekly_t(x, mask)
        out[label] = dict(daily_mean_pct=round(float(v.mean())*100, 4),
                          arith_sum_pct=round(float(v.sum())*100, 2),
                          compound_x=round(float(np.prod(1+v)), 4),
                          weekly_n=nw, weekly_mean_pct=round(wm*100, 4), weekly_t=round(wt, 2),
                          maxdd_pct=round(float(np.min(np.cumprod(1+v)/np.maximum.accumulate(np.cumprod(1+v))-1))*100, 2))
    for c in (0.0025, 0.005, 0.01):
        v = on[mask & np.isfinite(on)] - c
        out[f'on_net_cost{c}'] = dict(compound_x=round(float(np.prod(1+v)), 6),
                                      arith_sum_pct=round(float(v.sum())*100, 2))
    print(json.dumps(out, ensure_ascii=False))
    return out

res = [seg('full_2020-09-29_2026-12-08', days[1], days[-1]),
       seg('2021-2023', '2021-01-01', '2023-12-31'),
       seg('2024-2026', '2024-01-01', '2026-12-31')]
for y in range(2020, 2027):
    seg(f'year{y}', f'{y}-01-01', f'{y}-12-31')
# identity check: (1+on)(1+intra) vs 1+full at stock level aggregated approx
print('note: daily means do not multiply exactly (cross-sectional covariance); stock-level identity exact by construction')
print('formal_pass=0 (descriptive decomposition; overnight daily rotation not T+1/close-auction executable at universe scale, see report)')
