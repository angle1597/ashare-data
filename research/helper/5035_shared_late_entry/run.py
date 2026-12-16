#!/usr/bin/env python3
"""5035 62-W4共享股后入场负增益分段审计(续5029), 只审计 formal_pass=0.

问题: 5029 最近对后入场-先入场均 -4.379pp; 该负增益是否只在近间隔?
口径(复用5029最近对构造, 不重筛):
- 台账 PAT get-file 只读拉仓库 angle1597/ashare-data
  62 research/helper/5017_62_ledger_export/ledger_62_seed0.csv
     (已平仓, net_r_05=毛-0.5%)
  W4 research/helper/5012_ledger_rebuild_audit/ledger_W4_events.csv
     (r=毛, 净=r-0.005)
  拉取非200即 HOLD 退出(403/429停, 不回退本地副本冒充仓库版).
- 共享股=两台账都出现过的代码(不限月); 最近对=两台账入场日两两
  绝对间隔(日历天)最小者(并列取62入场日最早、再W4入场日最早).
- 先/后入场按最近对入场日先后; 同日单列(后=先口径不定义, 若出现剔除并计数).
- 分段: 间隔 <=90 / 91-365 / >365 天 x 先后方向(62先=>后=W4; W4先=>后=62).
- 净均均为0.5%成本逐笔净收益均值(%); 成本列为平移(0.25%:+0.25pp, 1%:-0.50pp).
- 小样本只描述, 不做显著性主张, 不算t/p.
"""
import csv, io, json, re, subprocess, sys
from collections import Counter, defaultdict
from datetime import date
import numpy as np

HELPER = '/home/hatch/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py'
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
    except Exception:
        print(f'HOLD ledger {name}: PAT get-file 输出不可解析, 缺数据不继续')
        sys.exit(2)
    if d.get('status') != 200:
        print(f'HOLD ledger {name}: PAT get-file status={d.get("status")} '
              f'(403/429停, 其余缺数据HOLD), src={path}')
        sys.exit(2)
    return d['content']

led = {}
for name, path in SRC.items():
    content = fetch(name, path)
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
    if not trades:
        print(f'HOLD ledger {name}: 无可用已平仓笔, 缺数据不继续'); sys.exit(2)
    trades.sort(key=lambda t: (t['date'], t['code']))
    led[name] = trades
    nets = np.array([t['net'] for t in trades])
    print(f'ledger {name}: source=PAT get-file 仓库版 rows={len(rows)} used_closed={len(trades)} skipped={skipped} '
          f'entry {trades[0]["date"]}..{trades[-1]["date"]} unique_codes={len({t["code"] for t in trades})} '
          f'net_mean={nets.mean()*100:.3f}% net_med={np.median(nets)*100:.3f}% win={(nets>0).mean():.4f} src={path}')

by = {n: defaultdict(list) for n in led}
for n, ts in led.items():
    for t in ts:
        by[n][t['code']].append(t)
shared = sorted(set(by['62']) & set(by['W4']))
print(f'\nshared_codes={len(shared)} (62 unique={len(by["62"])}, W4 unique={len(by["W4"])})')

# nearest pair per shared code (5029 construction, verbatim logic)
recs = []
for c in shared:
    pairs = [(abs(a['ord'] - b['ord']), a['date'], b['date'], a, b)
             for a in by['62'][c] for b in by['W4'][c]]
    pairs.sort(key=lambda x: (x[0], x[1], x[2]))
    gap, _, _, a, b = pairs[0]
    signed = b['ord'] - a['ord']
    who = 'same_day' if signed == 0 else ('62_first' if signed > 0 else 'W4_first')
    if who == '62_first':
        earlier, later, later_who = a['net'], b['net'], 'W4'
    elif who == 'W4_first':
        earlier, later, later_who = b['net'], a['net'], '62'
    else:
        earlier = later = np.nan; later_who = 'same_day'
    recs.append(dict(code=c, gap=gap, signed=signed, who=who, d62=a['date'], dw4=b['date'],
                     net62=a['net'], netw4=b['net'], earlier=earlier, later=later,
                     later_who=later_who, diff=(later - earlier) if who != 'same_day' else np.nan,
                     earlier_year=min(a['date'], b['date'])[:4]))
same = [r for r in recs if r['who'] == 'same_day']
print(f'nearest_pairs={len(recs)} same_day={len(same)} (同日后/先不定义, 下文剔除)')
recs = [r for r in recs if r['who'] != 'same_day']

def bucket(gap):
    return '<=90' if gap <= 90 else ('91-365' if gap <= 365 else '>365')
for r in recs:
    r['bucket'] = bucket(r['gap'])

def loo_range(vals):
    """leave-one-out mean range; n<2 -> nan."""
    v = np.array(vals, dtype=float)
    if len(v) < 2:
        return (np.nan, np.nan)
    loo = [(v.sum() - x) / (len(v) - 1) for x in v]
    return (min(loo), max(loo))

def stats(label, sub):
    if not sub:
        print(f'{label}: n=0'); return None
    later = np.array([r['later'] for r in sub]); earlier = np.array([r['earlier'] for r in sub])
    diff = np.array([r['diff'] for r in sub])
    loo_l = loo_range(later); loo_d = loo_range(diff)
    print(f'{label}: n={len(sub)} gap_med={np.median([r["gap"] for r in sub]):.1f} '
          f'62first={sum(r["who"]=="62_first" for r in sub)} W4first={sum(r["who"]=="W4_first" for r in sub)} '
          f'later_mean={later.mean()*100:.3f}% later_med={np.median(later)*100:.3f}% later_win={(later>0).mean():.4f} '
          f'earlier_mean={earlier.mean()*100:.3f}% earlier_med={np.median(earlier)*100:.3f}% '
          f'later-earlier_mean={diff.mean()*100:.3f}pp later-earlier_med={np.median(diff)*100:.3f}pp '
          f'diff_neg={int((diff<0).sum())}/{len(sub)} '
          f'later_cost0.25/0.5/1%={later.mean()*100+0.25:.3f}/{later.mean()*100:.3f}/{later.mean()*100-0.50:.3f} '
          f'loo_later_mean_range=[{loo_l[0]*100:.3f},{loo_l[1]*100:.3f}]% '
          f'loo_diff_mean_range=[{loo_d[0]*100:.3f},{loo_d[1]*100:.3f}]pp')
    return dict(n=len(sub), later=later.mean()*100, earlier=earlier.mean()*100, diff=diff.mean()*100)

print('\n== reproduction check vs 5029 ==')
allr = stats('all nearest pairs', recs)
print(f'check 5029: shared=50 later-earlier_mean=-4.379pp (本轮 n={allr["n"]} '
      f'later-earlier_mean={allr["diff"]:.3f}pp)')

print('\n== later-entry by gap bucket (marginal) ==')
res = {}
for b in ('<=90', '91-365', '>365'):
    res[b] = stats(f'gap{b}', [r for r in recs if r['bucket'] == b])

print('\n== later-entry by direction (marginal) ==')
for w, lab in [('62_first', '62_first(later=W4)'), ('W4_first', 'W4_first(later=62)')]:
    stats(lab, [r for r in recs if r['who'] == w])

print('\n== gap bucket x direction (6 cells) ==')
for b in ('<=90', '91-365', '>365'):
    for w, lab in [('62_first', '62first->laterW4'), ('W4_first', 'W4first->later62')]:
        stats(f'gap{b} {lab}', [r for r in recs if r['bucket'] == b and r['who'] == w])

print('\n== near vs far descriptive contrasts (no t/p, small sample) ==')
if res['<=90'] and res['>365']:
    print(f'later_mean <=90 minus >365 = {res["<=90"]["later"]-res[">365"]["later"]:.3f}pp '
          f'(n={res["<=90"]["n"]} vs {res[">365"]["n"]})')
    print(f'later-earlier_mean <=90 minus >365 = {res["<=90"]["diff"]-res[">365"]["diff"]:.3f}pp')
    print(f'later_mean 91-365 minus >365 = {res["91-365"]["later"]-res[">365"]["later"]:.3f}pp '
          f'(n={res["91-365"]["n"]} vs {res[">365"]["n"]})')
    print(f'later-earlier_mean 91-365 minus >365 = {res["91-365"]["diff"]-res[">365"]["diff"]:.3f}pp')

print('\n== segments / years (earlier-entry year) ==')
print('earlier-entry year:', dict(sorted(Counter(r['earlier_year'] for r in recs).items())))
for lab, ys in [('2021-23', ('2021', '2022', '2023')), ('2024-26', ('2024', '2025', '2026'))]:
    sub = [r for r in recs if r['earlier_year'] in ys]
    stats(f'segment {lab}', sub)
    print(f'  segment {lab} buckets: ' + ' '.join(
        f'{b}={sum(r["bucket"]==b for r in sub)}' for b in ('<=90', '91-365', '>365')))

print('\n== per-pair detail sorted by gap (code gap who earlier later diff %) ==')
for r in sorted(recs, key=lambda x: (x['gap'], x['code'])):
    print(f"{r['code']} gap={r['gap']} bucket={r['bucket']} who={r['who']} d62={r['d62']} dW4={r['dw4']} "
          f"earlier={r['earlier']*100:.3f}% later({r['later_who']})={r['later']*100:.3f}% diff={r['diff']*100:.3f}pp")

print('\n== cost columns (full ledger net mean %) ==')
for n in ('62', 'W4'):
    m = np.mean([t['net'] for t in led[n]]) * 100
    print(f'{n}: cost0.25%={m+0.25:.3f} cost0.5%={m:.3f} cost1%={m-0.50:.3f}')
print('\nformal_pass=0 (late-entry segment audit only; small sample, no significance claim)')
