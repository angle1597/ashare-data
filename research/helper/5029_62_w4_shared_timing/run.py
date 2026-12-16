#!/usr/bin/env python3
"""5029 62-W4共享50只时点差审计(续5025), 只审计 formal_pass=0.

口径:
- 台账: PAT get-file 只读拉仓库 angle1597/ashare-data
  62 research/helper/5017_62_ledger_export/ledger_62_seed0.csv
     (已平仓913, code带前缀, net_r_05=毛-0.5%)
  W4 research/helper/5012_ledger_rebuild_audit/ledger_W4_events.csv
     (247笔, sym带前缀, r=毛, 净=r-0.005)
  拉取失败时回退5025本地副本 pre/ledgers/{62,W4}.csv 并打印注明.
- 代码统一去前缀补零6位. 共享股=两台账都出现过的代码(不限月).
- 每只共享股最近入场间隔=两台账入场日两两绝对间隔(日历天)最小值;
  最近对=达到该最小值的对(并列时取62入场日最早、再W4入场日最早者, 确定性).
  谁先: 最近对62入场日<W4为62先, >为W4先, =为同日.
  有符号间隔=W4入场日-62入场日(正=62先).
- 净均均为0.5%成本逐笔净收益均值(%). 样本小, 不做显著性主张.
"""
import csv, io, json, os, re, subprocess
from collections import Counter, defaultdict
from datetime import date
import numpy as np

HELPER = '/home/hatch/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py'
LOCAL = os.path.expanduser('~/workspace/goals/goal-4/hidden_files/helper-loop/5025_ledger_overlap/pre/ledgers')
SRC = {'62': 'research/helper/5017_62_ledger_export/ledger_62_seed0.csv',
       'W4': 'research/helper/5012_ledger_rebuild_audit/ledger_W4_events.csv'}
COST = 0.005

def norm(s):
    return re.sub(r'\D', '', str(s)).zfill(6)[-6:]

def fetch(name, path):
    out = subprocess.run(['python3', HELPER, 'get-file', 'angle1597', 'ashare-data', path],
                         capture_output=True, text=True)
    try:
        d = json.loads(out.stdout)
        if d.get('status') == 200:
            return d['content'], 'PAT get-file 仓库版'
    except Exception:
        pass
    p = os.path.join(LOCAL, f'{name}.csv')
    with open(p) as f:
        return f.read(), f'PAT失败回退5025本地副本 {p}'

led = {}
for name, path in SRC.items():
    content, how = fetch(name, path)
    rows = list(csv.DictReader(io.StringIO(content)))
    trades, skipped = [], 0
    for r in rows:
        if name == '62':
            if r.get('status') != 'closed' or not r.get('net_r_05'):
                skipped += 1; continue
            code, dt, net = r['code'], r['entry_date'], float(r['net_r_05'])
        else:
            code, dt, net = r['sym'], r['entry_date'], float(r['r']) - COST
        y, m, d = map(int, dt.split('-'))
        trades.append(dict(code=norm(code), date=dt, ord=date(y, m, d).toordinal(), net=net))
    trades.sort(key=lambda t: (t['date'], t['code']))
    led[name] = trades
    nets = np.array([t['net'] for t in trades])
    print(f'ledger {name}: source={how} rows={len(rows)} used_closed={len(trades)} skipped={skipped} '
          f'entry {trades[0]["date"]}..{trades[-1]["date"]} unique_codes={len({t["code"] for t in trades})} '
          f'net_mean={nets.mean()*100:.3f}% net_med={np.median(nets)*100:.3f}% win={(nets>0).mean():.4f} src={path}')

by = {n: defaultdict(list) for n in led}
for n, ts in led.items():
    for t in ts:
        by[n][t['code']].append(t)
shared = sorted(set(by['62']) & set(by['W4']))
print(f'\nshared_codes={len(shared)} (62 unique={len(by["62"])}, W4 unique={len(by["W4"])})')
print('shared list:', ','.join(shared))

# per-code counts
c62 = Counter(len(by['62'][c]) for c in shared)
cw4 = Counter(len(by['W4'][c]) for c in shared)
tot62 = sum(len(by['62'][c]) for c in shared); totw4 = sum(len(by['W4'][c]) for c in shared)
print(f'per-code trades in 62: total={tot62} dist(count:codes)={dict(sorted(c62.items()))} '
      f'mean={tot62/len(shared):.3f} max={max(len(by["62"][c]) for c in shared)}')
print(f'per-code trades in W4: total={totw4} dist(count:codes)={dict(sorted(cw4.items()))} '
      f'mean={totw4/len(shared):.3f} max={max(len(by["W4"][c]) for c in shared)}')
both1 = sum(1 for c in shared if len(by['62'][c]) == 1 and len(by['W4'][c]) == 1)
print(f'codes with exactly 1 trade in each ledger={both1}/{len(shared)}')

# nearest pair per shared code
recs = []
for c in shared:
    pairs = [(abs(a['ord'] - b['ord']), a['date'], b['date'], a, b)
             for a in by['62'][c] for b in by['W4'][c]]
    pairs.sort(key=lambda x: (x[0], x[1], x[2]))
    gap, _, _, a, b = pairs[0]
    signed = b['ord'] - a['ord']
    who = 'same_day' if signed == 0 else ('62_first' if signed > 0 else 'W4_first')
    recs.append(dict(code=c, n62=len(by['62'][c]), nw4=len(by['W4'][c]), gap=gap,
                     signed=signed, who=who, d62=a['date'], dw4=b['date'],
                     net62=a['net'], netw4=b['net']))
gaps = np.array([r['gap'] for r in recs], dtype=float)
print('\n== nearest entry gap per shared code (calendar days) ==')
for q in (0, 10, 25, 50, 75, 90, 100):
    print(f'gap p{q}={np.percentile(gaps, q):.1f}')
print(f'gap mean={gaps.mean():.1f} median={np.median(gaps):.1f}')
for th in (7, 30, 90, 180, 365):
    k = int((gaps <= th).sum())
    print(f'gap<={th}d: {k}/{len(recs)} ({k/len(recs)*100:.1f}%)')
k = int((gaps > 365).sum()); print(f'gap>365d: {k}/{len(recs)} ({k/len(recs)*100:.1f}%)')
buckets = [(0, 7), (8, 30), (31, 90), (91, 365), (366, 10**9)]
for lo, hi in buckets:
    k = sum(1 for r in recs if lo <= r['gap'] <= hi)
    lab = f'{lo}-{hi}' if hi < 10**9 else f'>{lo-1}'
    print(f'bucket {lab}d: {k} ({k/len(recs)*100:.1f}%)')
who_c = Counter(r['who'] for r in recs)
print(f'who_first(nearest pair): 62_first={who_c.get("62_first",0)} W4_first={who_c.get("W4_first",0)} '
      f'same_day={who_c.get("same_day",0)} (of {len(recs)})')
for w in ('62_first', 'W4_first', 'same_day'):
    sub = [r for r in recs if r['who'] == w]
    if sub:
        print(f'  {w}: n={len(sub)} gap_med={np.median([r["gap"] for r in sub]):.1f} '
              f'net62_mean={np.mean([r["net62"] for r in sub])*100:.3f}% '
              f'netW4_mean={np.mean([r["netw4"] for r in sub])*100:.3f}% '
              f'diff62-W4={np.mean([r["net62"]-r["netw4"] for r in sub])*100:.3f}pp')

def stats(label, sub):
    if not sub:
        print(f'{label}: n_codes=0'); return
    print(f'{label}: n_codes={len(sub)} gap_med={np.median([r["gap"] for r in sub]):.1f} '
          f'who 62first={sum(r["who"]=="62_first" for r in sub)} W4first={sum(r["who"]=="W4_first" for r in sub)} '
          f'same={sum(r["who"]=="same_day" for r in sub)} '
          f'nearestpair net62_mean={np.mean([r["net62"] for r in sub])*100:.3f}% '
          f'netW4_mean={np.mean([r["netw4"] for r in sub])*100:.3f}% '
          f'diff62-W4={np.mean([r["net62"]-r["netw4"] for r in sub])*100:.3f}pp '
          f'later-minus-earlier={np.mean([(r["netw4"]-r["net62"]) if r["signed"]>0 else (r["net62"]-r["netw4"]) if r["signed"]<0 else 0 for r in sub])*100:.3f}pp')

print('\n== nearest-pair returns by gap group vs full ledgers ==')
full62 = np.mean([t['net'] for t in led['62']]) * 100
fullw4 = np.mean([t['net'] for t in led['W4']]) * 100
print(f'full ledger net_mean: 62={full62:.3f}% (n={len(led["62"])}) W4={fullw4:.3f}% (n={len(led["W4"])})')
stats('gap<=7', [r for r in recs if r['gap'] <= 7])
stats('gap<=30', [r for r in recs if r['gap'] <= 30])
stats('gap31-90', [r for r in recs if 31 <= r['gap'] <= 90])
stats('gap91-365', [r for r in recs if 91 <= r['gap'] <= 365])
stats('gap>365', [r for r in recs if r['gap'] > 365])
stats('all50 nearest pairs', recs)
# all trades (not just nearest pair) of codes in each gap group
for lab, sub in [('gap<=30', [r for r in recs if r['gap'] <= 30]),
                 ('gap>365', [r for r in recs if r['gap'] > 365])]:
    codes = {r['code'] for r in sub}
    for n in ('62', 'W4'):
        ts = [t for t in led[n] if t['code'] in codes]
        print(f'all-trades {lab} codes in {n}: n_trades={len(ts)} net_mean={np.mean([t["net"] for t in ts])*100:.3f}%')

print('\n== shared-code trades vs non-shared-code trades (all trades) ==')
sset = set(shared)
for n in ('62', 'W4'):
    sh = [t for t in led[n] if t['code'] in sset]
    non = [t for t in led[n] if t['code'] not in sset]
    print(f'{n}: shared n={len(sh)} ({len(sh)/len(led[n])*100:.2f}% of trades) net_mean={np.mean([t["net"] for t in sh])*100:.3f}% '
          f'net_med={np.median([t["net"] for t in sh])*100:.3f}% win={np.mean([t["net"]>0 for t in sh]):.4f} | '
          f'nonshared n={len(non)} net_mean={np.mean([t["net"] for t in non])*100:.3f}% '
          f'net_med={np.median([t["net"] for t in non])*100:.3f}% win={np.mean([t["net"]>0 for t in non]):.4f} | '
          f'diff_shared-nonshared={(np.mean([t["net"] for t in sh])-np.mean([t["net"] for t in non]))*100:.3f}pp')

print('\n== per-code detail (code n62 nW4 gap signed d62 dW4 net62% netW4%) sorted by gap ==')
for r in sorted(recs, key=lambda x: (x['gap'], x['code'])):
    print(f"{r['code']} n62={r['n62']} nW4={r['nw4']} gap={r['gap']} signed={r['signed']} "
          f"d62={r['d62']} dW4={r['dw4']} net62={r['net62']*100:.3f}% netW4={r['netw4']*100:.3f}%")

print('\n== median diffs / segments (nearest pairs) ==')
for lab, sub in [('all50', recs), ('gap<=30', [r for r in recs if r['gap'] <= 30]),
                 ('gap>365', [r for r in recs if r['gap'] > 365]),
                 ('62_first', [r for r in recs if r['who'] == '62_first']),
                 ('W4_first', [r for r in recs if r['who'] == 'W4_first'])]:
    if sub:
        print(f"{lab}: n={len(sub)} net62_med={np.median([r['net62'] for r in sub])*100:.3f}% "
              f"netW4_med={np.median([r['netw4'] for r in sub])*100:.3f}% "
              f"diff62-W4_med={np.median([r['net62']-r['netw4'] for r in sub])*100:.3f}pp")
earlier_year = Counter(min(r['d62'], r['dw4'])[:4] for r in recs)
print('nearest-pair earlier-entry year:', dict(sorted(earlier_year.items())))
for lab, ys in [('2021-23', ('2021', '2022', '2023')), ('2024-26', ('2024', '2025', '2026'))]:
    sub = [r for r in recs if min(r['d62'], r['dw4'])[:4] in ys]
    print(f'segment earlier-entry {lab}: n_codes={len(sub)} gap_med={np.median([r["gap"] for r in sub]):.1f} '
          f'gap<=30={sum(r["gap"]<=30 for r in sub)} gap>365={sum(r["gap"]>365 for r in sub)}')

# cost columns: net mean shift
print('\n== cost columns (full ledger net mean %) ==')
for n in ('62', 'W4'):
    m = np.mean([t['net'] for t in led[n]]) * 100
    print(f'{n}: cost0.25%={m+0.25:.3f} cost0.5%={m:.3f} cost1%={m-0.50:.3f}')
print('\nformal_pass=0 (timing audit only; small sample, no significance claim)')
