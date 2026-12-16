#!/usr/bin/env python3
"""5402 W4滚动12个月窗口复核:固定冻结参数(rp60<=0.5,开盘/前收[0.96,0.97],
t-1涨停>=9.5%且t-2未涨停,主板PIT非ST价>=3,en开盘买en+1收盘卖顺延,
单只1万100股取整30种子),不重定参不调参。引擎口径同116_deep/run.py。
窗口:自然月起12个月,步长1个月,2019-01起至2025-12起(入场<2026-12-01),
每窗独立重置净值;周t=中位种子交易按入场ISO周汇总log因子对0的t
(无交易周不计,与116 weekly_t同口径)。重叠窗t不独立,仅作衰减观察。
formal_pass=0。"""
import math
import numpy as np
from datetime import date

WORK = '/home/hatch/workspace/18w-work'
CAPITAL = 10000.0
RP, LO, HI = 0.5, 0.96, 0.97  # frozen, do not tune

d = np.load(f'{WORK}/data/cache_full5_9y.npz', allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{WORK}/bs_aligned_9y.npz', allow_pickle=False)
ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
assert (T, N) == (2167, 3446), (T, N)
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
assert main.all()
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
with np.errstate(invalid='ignore', divide='ignore'):
    rp60 = (Cf - L60) / (H60 - L60)
print(f'data 9y T={T} N={N} {days[0]}..{days[-1]} frozen rp<={RP} band[{LO},{HI}]')

# signals once, entry day t
sig = {}
for t in range(2, T):
    cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                    & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= RP))[0]
    if len(cand) == 0:
        continue
    op = O[t, cand] / Cf[t-1, cand]
    keep = cand[(op >= LO) & (op <= HI)]
    if len(keep):
        sig[t] = [int(i) for i in keep]
print('signals total', sum(len(v) for v in sig.values()), 'days', len(sig))

def exit_day(en, i):
    x = en + 1
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

def lot_f(p):
    if not np.isfinite(p) or p <= 0:
        return 0.0
    sh = int(CAPITAL // (p * 100)) * 100
    return sh * p / CAPITAL if sh > 0 else 0.0

def run_window(t0, t1):
    """30 seeds, equity reset; returns per-seed trade lists [(en,r,f)]."""
    sub = {t: v for t, v in sig.items() if t0 <= t < t1}
    runs = []
    for sd in range(30):
        rng = np.random.default_rng(sd); free = t0; trades = []
        for en in sorted(sub):
            if en < free:
                continue
            idx = [i for i in sub[en] if np.isfinite(O[en, i])]
            if not idx:
                continue
            i = int(rng.choice(idx)); x = exit_day(en, i)
            if x is None or x <= en:
                continue
            f = lot_f(O[en, i])
            if f <= 0:
                continue
            trades.append((en, float(C[x, i] / O[en, i] - 1), float(f)))
            free = x + 1
        runs.append(trades)
    return sub, runs

def terminal(trades, cost):
    eq = 1.0
    for _, r, f in trades:
        eq *= 1 + f * (r - cost)
    return eq

def weekly_t(trades, cost=0.005):
    wk = {}
    for en, r, f in trades:
        y, m, dd = map(int, days[en].split('-'))
        k = date(y, m, dd).isocalendar()[:2]
        wk[k] = wk.get(k, 0.0) + math.log(max(1e-12, 1 + f * (r - cost)))
    vals = np.array(list(wk.values()))
    if len(vals) < 2 or np.std(vals, ddof=1) == 0:
        return len(vals), float('nan')
    return len(vals), float(np.mean(vals) / (np.std(vals, ddof=1) / np.sqrt(len(vals))))

# windows: start month 2019-01 .. 2025-12, 12 calendar months each
starts = [(y, m) for y in range(2019, 2026) for m in range(1, 13)]
assert len(starts) == 84
rows = []
for (y, m) in starts:
    s = f'{y}-{m:02d}-01'; ey, em = (y + 1, m)
    e = f'{ey}-{em:02d}-01'
    t0 = next(i for i, x in enumerate(days) if x >= s)
    t1 = next(i for i, x in enumerate(days) if x >= e)
    sub, runs = run_window(t0, t1)
    med = {}
    for c in (0.0025, 0.005, 0.01):
        med[c] = float(np.median([terminal(tr, c) for tr in runs]))
    terms05 = np.array([terminal(tr, 0.005) for tr in runs])
    med_run = runs[int(np.argsort(terms05)[15])]
    nw, wt = weekly_t(med_run)
    rows.append(dict(start=s[:7], end=e[:7], nsig=sum(len(v) for v in sub.values()),
                     ntr=int(np.median([len(tr) for tr in runs])),
                     med025=med[0.0025], med05=med[0.005], med10=med[0.01],
                     p10=float(np.percentile(terms05, 10)), p90=float(np.percentile(terms05, 90)),
                     weeks=nw, wt=wt))
    assert med[0.0025] >= med[0.005] >= med[0.01]  # cost monotonicity

print('window_start window_end nsig ntr_med med@0.25% med@0.5% med@1% p10@0.5% p90@0.5% weeks weekly_t')
for r in rows:
    print(f"{r['start']} {r['end']} {r['nsig']} {r['ntr']} {r['med025']:.4f} {r['med05']:.4f} "
          f"{r['med10']:.4f} {r['p10']:.4f} {r['p90']:.4f} {r['weeks']} {r['wt']:.2f}")

med05 = np.array([r['med05'] for r in rows]); wt = np.array([r['wt'] for r in rows])
print(f"SUMMARY windows={len(rows)} med05>1: {(med05>1).sum()}/{len(rows)} "
      f"med05>1.44: {(med05>1.44).sum()} med05_min={med05.min():.4f}@{rows[int(med05.argmin())]['start']} "
      f"med05_max={med05.max():.4f}@{rows[int(med05.argmax())]['start']} "
      f"latest12m({rows[-1]['start']}..{rows[-1]['end']})={rows[-1]['med05']:.4f} wt={rows[-1]['wt']:.2f}")
print(f"weekly_t>2: {(wt>2).sum()}/{len(rows)} weekly_t<0: {(wt<0).sum()} "
      f"wt_min={wt.min():.2f}@{rows[int(wt.argmin())]['start']} wt_max={wt.max():.2f}@{rows[int(wt.argmax())]['start']}")
for yr in range(2019, 2026):
    sel = [r for r in rows if r['start'].startswith(str(yr))]
    print(f"start_year {yr}: med05 median-of-windows={np.median([r['med05'] for r in sel]):.4f} "
          f"range {min(r['med05'] for r in sel):.4f}..{max(r['med05'] for r in sel):.4f} "
          f"wt median={np.median([r['wt'] for r in sel]):.2f}")
# non-overlapping calendar-year anchor (same engine) for cross-check vs 116/117
for yr in range(2018, 2027):
    s, e = f'{yr}-01-01', f'{yr+1}-01-01'
    t0 = next(i for i, x in enumerate(days) if x >= s)
    t1 = next((i for i, x in enumerate(days) if x >= e), T)
    if yr == 2026:
        t1 = next(i for i, x in enumerate(days) if x >= '2026-12-01')
    sub, runs = run_window(t0, t1)
    terms = np.array([terminal(tr, 0.005) for tr in runs])
    nw, wtv = weekly_t(runs[int(np.argsort(terms)[15])])
    print(f"CALYEAR {yr} nsig={sum(len(v) for v in sub.values())} "
          f"ntr_med={int(np.median([len(tr) for tr in runs]))} med05={np.median(terms):.4f} "
          f"p10={np.percentile(terms,10):.4f} weeks={nw} weekly_t={wtv:.2f}")
assert rows[-1]['start'] == '2025-12' and rows[0]['start'] == '2019-01'
print('formal_pass=0')
print('DONE 5402')
