#!/usr/bin/env python3
"""5019 audit only: composition of the 8 failed-limitup (炸板) events inside 548
(found in 5014). Per-trade year/code/entry/net@0.5%, mean ex-top1 / ex-top2,
top1 share of sum. Question: is +12.474% carried by a single trade?
n=8: no reverse rule is adopted, formal_pass=0.

Identification strictly reuses 5014/4999: 548 ledger 18w-work/548b_qturn_events.csv
(153 events, date=entry day, en=days.index(date), ex=en+4+defer_days, lot
fraction f from ledger open on 10k); failed limit-up in pre-entry window
[en-5,en-1] (entry day excluded): LP=floor(prevC*(1+rate)*100+0.5)/100,
EPS=0.005, rate ST 5%/non-ST 10%, 10% for all from 2026-07-06; eligible =
point-in-time non-ST, prev close>=3, finite C/H; failed = H>=LP-EPS and
close not sealed (C<LP-EPS). Net return = ledger r - cost (r is gross).
Basket = 4996 sequential non-overlap, one pick per signal day, seeds 0-29.
Reconcile: failed stock-days 35478, 8 events, mean net@0.5% 12.474%,
full-sample terminal median 1.9259@0.5% before reporting audit numbers.
Main board incl delisted, point-in-time isST, T+1 basket, costs 0.25/0.5/1%,
weekly equal-weight t (ISO-week mean), two segments <=2023/>=2024,
kept group (no failed pre-5d) as control, Welch diff t.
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

rate = np.where(isST, 0.05, 0.10)
for t, day in enumerate(days):
    if day >= '2026-07-06':
        rate[t] = 0.10
LP = np.full((T, N), np.nan); LP[1:] = np.floor(C[:-1] * (1 + rate[1:]) * 100 + 0.5) / 100.0
sealed = np.isfinite(C) & np.isfinite(LP) & (C >= LP - EPS)
elig = np.zeros((T, N), bool)
elig[1:T-3] = (~isST[1:T-3]) & (C[0:T-4] >= 3) & np.isfinite(C[1:T-3]) & np.isfinite(H[1:T-3])
touch = np.isfinite(H) & np.isfinite(LP) & (H >= LP - EPS)
failed = elig & touch & ~sealed
print(f'failed stock-days total={int(failed.sum())} (4999/5014 reported 35478)')

rows = list(csv.DictReader(open(f'{W}/548b_qturn_events.csv')))
ev = []
for r in rows:
    en = days.index(r['date']); o = float(r['open'])
    sh = int(10000 // (o * 100)) * 100
    j = sym_idx[r['sym']]
    win = failed[en-5:en, j]
    ev.append(dict(date=r['date'], sym=r['sym'], en=en,
                   ex=en + 4 + int(r['defer_days']), r=float(r['r']),
                   f=sh * o / 10000.0, nfail=int(win.sum()),
                   fail_days=[days[en-5+k] for k in range(5) if win[k]]))
kept = [e for e in ev if e['nfail'] == 0]
rem = sorted([e for e in ev if e['nfail'] > 0], key=lambda e: e['date'])
print(f'FUNNEL 548 events={len(ev)} -> failed_pre5d={len(rem)} kept={len(kept)}')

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
        p = np.array(path); terms.append(cap); ntr.append(n)
        dds.append(float(np.min(p / np.maximum.accumulate(p) - 1)))
    return dict(term_median=round(float(np.median(terms)), 4),
                term_p10=round(float(np.percentile(terms, 10)), 4),
                term_p90=round(float(np.percentile(terms, 90)), 4),
                maxdd_median_pct=round(float(np.median(dds)) * 100, 2),
                trades_median=float(np.median(ntr)))

def weekly(events, cost=0.005):
    wk = {}
    for e in events:
        y, w, _ = dt.date.fromisoformat(e['date']).isocalendar()
        wk.setdefault((y, w), []).append(e['r'] - cost)
    if len(wk) < 2:
        return len(wk), None, None
    means = np.array([np.mean(v) for _, v in sorted(wk.items())])
    t = means.mean() / (means.std(ddof=1) / np.sqrt(len(means)))
    return len(means), round(float(t), 2), round(float(means.mean()) * 100, 3)

def welch(a, b_):
    a = np.array([e['r'] - 0.005 for e in a]); b_ = np.array([e['r'] - 0.005 for e in b_])
    va, vb = a.var(ddof=1) / len(a), b_.var(ddof=1) / len(b_)
    return round(float((a.mean() - b_.mean()) / np.sqrt(va + vb)), 2)

def stats(name, events):
    net = np.array([e['r'] - 0.005 for e in events]) * 100
    out = {'set': name, 'n': len(events),
           'mean_net_pct@0.5': round(float(net.mean()), 3),
           'median_net_pct@0.5': round(float(np.median(net)), 3),
           'win_pct': round(float(np.mean(net > 0)) * 100, 1),
           'sum_net_pp': round(float(net.sum()), 3),
           'weekly_weeks_t_meanpct@0.5': weekly(events),
           'welch_t_vs_kept@0.5': welch(events, kept) if events is not kept else None}
    for c in (0.0025, 0.005, 0.01):
        out[f'cost{c}'] = basket(events, c)
    print(json.dumps(out, ensure_ascii=False))
    return out

# --- per-trade table (chronological), net@0.5% ---
net8 = np.array([e['r'] - 0.005 for e in rem]) * 100
order = np.argsort(-net8)
rank = {int(i): int(k) + 1 for k, i in enumerate(order)}
print('PER-TRADE chronological: year entry sym fail_day gross% net@0.5% rank share_of_sum% cum_share_topk%')
for i, e in enumerate(rem):
    print(f"  {e['date'][:4]} {e['date']} {e['sym']} fail={e['fail_days']} "
          f"gross={e['r']*100:+.3f}% net@0.5={net8[i]:+.3f}% rank={rank[i]} "
          f"share={net8[i]/net8.sum()*100:.1f}%")
srt = np.sort(net8)[::-1]
print('sorted net@0.5% desc:', [round(float(x), 3) for x in srt])
for k in (1, 2, 3):
    print(f'top{k} sum={srt[:k].sum():.3f}pp share_of_8sum={srt[:k].sum()/net8.sum()*100:.1f}% '
          f'contrib_to_mean={srt[:k].sum()/8:.3f}pp')
print(f'8 sum_net={net8.sum():.3f}pp mean={net8.mean():.3f}% median={np.median(net8):.3f}% '
      f'win={np.mean(net8>0)*100:.1f}% pos_sum={net8[net8>0].sum():.3f}pp neg_sum={net8[net8<0].sum():.3f}pp')
for k in (1, 2, 3):
    rest = srt[k:]
    print(f'ex-top{k}: n={len(rest)} mean_net@0.5={rest.mean():+.3f}% median={np.median(rest):+.3f}% '
          f'win={np.mean(rest>0)*100:.1f}% sum={rest.sum():.3f}pp')
kept_net = np.array([e['r'] - 0.005 for e in kept]) * 100
print(f'kept control n={len(kept)} mean_net@0.5={kept_net.mean():+.3f}% median={np.median(kept_net):+.3f}%')
print(f'ex-top1 mean minus kept mean = {srt[1:].mean()-kept_net.mean():+.3f}pp; '
      f'ex-top2 minus kept = {srt[2:].mean()-kept_net.mean():+.3f}pp; '
      f'full8 minus kept = {net8.mean()-kept_net.mean():+.3f}pp')

rem_by_rank = [rem[int(i)] for i in order]
stats('548_all_RECONCILE(target 1.9259@0.5%)', ev)
stats('failed8_full', rem)
stats('failed8_ex_top1', rem_by_rank[1:])
stats('failed8_ex_top2', rem_by_rank[2:])
stats('kept_no_failed_CONTROL', kept)
for lab, evs in [('failed8_seg_2021-2023', [e for e in rem if e['date'] <= '2023-12-31']),
                 ('failed8_seg_2024-2026', [e for e in rem if e['date'] >= '2024-01-01'])]:
    if evs:
        stats(lab, evs)

yr = {}
for e in rem:
    yr.setdefault(e['date'][:4], []).append(round((e['r'] - 0.005) * 100, 3))
print('yearly failed8 n/net%:', {y: (len(v), v, round(float(np.mean(v)), 3)) for y, v in sorted(yr.items())})
print('formal_pass=0 (audit only, n=8, no reverse rule, no five-line/split-half claim)')
