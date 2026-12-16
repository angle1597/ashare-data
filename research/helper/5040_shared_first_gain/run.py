#!/usr/bin/env python3
"""5040 62-W4共享股先入场收益与后入场关系审计(续5035), 只审计 formal_pass=0.

问题: 5035 最近对50对先入场净均+2.487%中位+0.661%, 后入场净均-1.892%,
后-先均-4.379pp. 先入场大涨后, 后入场是否更差?
口径(复用5035最近对构造, 不重筛):
- 台账 PAT get-file 只读拉仓库 angle1597/ashare-data
  62 research/helper/5017_62_ledger_export/ledger_62_seed0.csv (已平仓, net_r_05=毛-0.5%)
  W4 research/helper/5012_ledger_rebuild_audit/ledger_W4_events.csv (r=毛, 净=r-0.005)
  拉取非200即 HOLD 退出(403/429停, 不回退本地副本).
- 共享股=两台账都出现过的代码; 最近对=入场日两两绝对间隔(日历天)最小者
  (并列取62入场日最早、再W4入场日最早); 先/后按入场日先后, 同日剔除计数.
- 分组: 先入场净收益按秩四分位(Q1最低..Q4最高, n=50 -> 12/12/13/13,
  按 earlier 升序、并列按 code), 三分位作稳健对照(16/17/17).
- 相关: Pearson/Spearman 描述性, 不算 p/t, 不主张显著(n=50小样本).
- 极值检查: Q4 剔先入场最高1笔、剔后入场最高/最低各1笔、LOO 区间.
- 方向交叉: 四分位 x 方向(62先/W4先)小格 + 方向内相关与 Q4-vs-其余.
- 净均均为0.5%成本逐笔净收益均值(%).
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
        print(f'HOLD ledger {name}: PAT get-file 输出不可解析, 缺数据不继续'); sys.exit(2)
    if d.get('status') != 200:
        print(f'HOLD ledger {name}: PAT get-file status={d.get("status")} '
              f'(403/429停, 其余缺数据HOLD), src={path}'); sys.exit(2)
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
    recs.append(dict(code=c, gap=gap, who=who, d62=a['date'], dw4=b['date'],
                     earlier=earlier, later=later, later_who=later_who,
                     diff=(later - earlier) if who != 'same_day' else np.nan,
                     earlier_year=min(a['date'], b['date'])[:4]))
same = [r for r in recs if r['who'] == 'same_day']
print(f'nearest_pairs={len(recs)} same_day={len(same)} (同日剔除)')
recs = [r for r in recs if r['who'] != 'same_day']

def loo_range(vals):
    v = np.array(vals, dtype=float)
    if len(v) < 2: return (np.nan, np.nan)
    loo = [(v.sum() - x) / (len(v) - 1) for x in v]
    return (min(loo), max(loo))

def stats(label, sub):
    if not sub:
        print(f'{label}: n=0'); return None
    e = np.array([r['earlier'] for r in sub]); l = np.array([r['later'] for r in sub])
    d = np.array([r['diff'] for r in sub])
    loo_l = loo_range(l); loo_d = loo_range(d)
    print(f'{label}: n={len(sub)} 62first={sum(r["who"]=="62_first" for r in sub)} '
          f'W4first={sum(r["who"]=="W4_first" for r in sub)} gap_med={np.median([r["gap"] for r in sub]):.1f} '
          f'earlier_range=[{e.min()*100:.3f},{e.max()*100:.3f}]% earlier_mean={e.mean()*100:.3f}% earlier_med={np.median(e)*100:.3f}% '
          f'later_mean={l.mean()*100:.3f}% later_med={np.median(l)*100:.3f}% later_win={(l>0).mean():.4f} '
          f'later-earlier_mean={d.mean()*100:.3f}pp later-earlier_med={np.median(d)*100:.3f}pp diff_neg={int((d<0).sum())}/{len(sub)} '
          f'later_cost0.25/0.5/1%={l.mean()*100+0.25:.3f}/{l.mean()*100:.3f}/{l.mean()*100-0.50:.3f} '
          f'loo_later_mean_range=[{loo_l[0]*100:.3f},{loo_l[1]*100:.3f}]% '
          f'loo_diff_mean_range=[{loo_d[0]*100:.3f},{loo_d[1]*100:.3f}]pp')
    return dict(n=len(sub), earlier=e.mean()*100, later=l.mean()*100, diff=d.mean()*100,
                later_med=np.median(l)*100, win=(l>0).mean())

print('\n== reproduction check vs 5035 ==')
allr = stats('all nearest pairs', recs)
print(f'check 5035: shared=50 earlier_mean=+2.487% earlier_med=+0.661% later_mean=-1.892% '
      f'later-earlier_mean=-4.379pp (本轮 n={allr["n"]} earlier_mean={allr["earlier"]:.3f}% '
      f'later_mean={allr["later"]:.3f}% diff={allr["diff"]:.3f}pp)')

def rank_groups(sub, k, prefix):
    """按 earlier 升序(并列 code)切 k 组, 余数分给靠后组(Q:12/13/12/13? 见下)."""
    s = sorted(sub, key=lambda r: (r['earlier'], r['code']))
    n = len(s); base, rem = divmod(n, k)
    # 余数逐个分给最后 rem 组: n=50,k=4 -> 12,12,13,13; 改为交替更均衡不重要, 固定此口径并打印
    sizes = [base + (1 if i >= k - rem else 0) for i in range(k)]
    groups, i = [], 0
    for j, sz in enumerate(sizes):
        g = s[i:i+sz]; i += sz
        for r in g: r[prefix] = f'{prefix}{j+1}'
        groups.append((f'{prefix}{j+1}', g))
    print(f'{prefix} sizes=' + '/'.join(str(len(g)) for _, g in groups) +
          ' edges(earlier max per group %): ' +
          ' '.join(f'{lab}<={max(r["earlier"] for r in g)*100:.3f}' for lab, g in groups))
    return groups

print('\n== earlier-net quartile groups (Q1 lowest .. Q4 highest) ==')
qgroups = rank_groups(recs, 4, 'Q')
qres = {lab: stats(lab, g) for lab, g in qgroups}
print(f'contrast Q4-Q1 later_mean={qres["Q4"]["later"]-qres["Q1"]["later"]:.3f}pp '
      f'later_med={qres["Q4"]["later_med"]-qres["Q1"]["later_med"]:.3f}pp '
      f'win={qres["Q4"]["win"]-qres["Q1"]["win"]:+.4f} diff_mean={qres["Q4"]["diff"]-qres["Q1"]["diff"]:.3f}pp')
rest = [r for r in recs if r['Q'] != 'Q4']
rres = stats('Q1-Q3 pooled (non-Q4)', rest)
print(f'contrast Q4 minus Q1-Q3: later_mean={qres["Q4"]["later"]-rres["later"]:.3f}pp '
      f'later_med={qres["Q4"]["later_med"]-rres["later_med"]:.3f}pp diff_mean={qres["Q4"]["diff"]-rres["diff"]:.3f}pp')

print('\n== earlier-net tertile groups (robustness) ==')
tgroups = rank_groups(recs, 3, 'T')
tres = {lab: stats(lab, g) for lab, g in tgroups}
print(f'contrast T3-T1 later_mean={tres["T3"]["later"]-tres["T1"]["later"]:.3f}pp '
      f'later_med={tres["T3"]["later_med"]-tres["T1"]["later_med"]:.3f}pp '
      f'diff_mean={tres["T3"]["diff"]-tres["T1"]["diff"]:.3f}pp')

def ranks(v):
    v = np.asarray(v, dtype=float); order = v.argsort(kind='mergesort')
    r = np.empty(len(v), dtype=float); r[order] = np.arange(1, len(v)+1)
    # average ranks for ties
    sv = v[order]; i = 0
    while i < len(v):
        j = i
        while j + 1 < len(v) and sv[j+1] == sv[i]: j += 1
        if j > i: r[order[i:j+1]] = (i + 1 + j + 1) / 2
        i = j + 1
    return r

def corr(label, sub):
    if len(sub) < 3:
        print(f'{label}: n={len(sub)} too small, corr not computed'); return
    e = np.array([r['earlier'] for r in sub]); l = np.array([r['later'] for r in sub])
    d = np.array([r['diff'] for r in sub])
    pe_l = np.corrcoef(e, l)[0, 1]; pe_d = np.corrcoef(e, d)[0, 1]
    sp_l = np.corrcoef(ranks(e), ranks(l))[0, 1]; sp_d = np.corrcoef(ranks(e), ranks(d))[0, 1]
    print(f'{label}: n={len(sub)} pearson(earlier,later)={pe_l:+.4f} spearman(earlier,later)={sp_l:+.4f} '
          f'pearson(earlier,diff)={pe_d:+.4f} spearman(earlier,diff)={sp_d:+.4f} (描述性, 不算p, 不主张显著)')

print('\n== correlations (descriptive only, no p/t) ==')
corr('all', recs)
corr('excl max-earlier pair', [r for r in recs if r is not max(recs, key=lambda x: x['earlier'])])
corr('excl top3-earlier pairs', sorted(recs, key=lambda x: x['earlier'])[:-3])
for w, lab in [('62_first', '62_first(later=W4)'), ('W4_first', 'W4_first(later=62)')]:
    corr(lab, [r for r in recs if r['who'] == w])

print('\n== Q4 extreme-value checks ==')
q4 = dict(qgroups)['Q4']
top_e = max(q4, key=lambda r: r['earlier'])
print(f'Q4 max-earlier pair: {top_e["code"]} who={top_e["who"]} gap={top_e["gap"]} '
      f'earlier={top_e["earlier"]*100:.3f}% later={top_e["later"]*100:.3f}% diff={top_e["diff"]*100:.3f}pp')
stats('Q4 excl max-earlier', [r for r in q4 if r is not top_e])
stats('Q4 excl top2-earlier', sorted(q4, key=lambda x: x['earlier'])[:-2])
hi_l = max(q4, key=lambda r: r['later']); lo_l = min(q4, key=lambda r: r['later'])
print(f'Q4 later extremes: max {hi_l["code"]} earlier={hi_l["earlier"]*100:.3f}% later={hi_l["later"]*100:.3f}%; '
      f'min {lo_l["code"]} earlier={lo_l["earlier"]*100:.3f}% later={lo_l["later"]*100:.3f}%')
stats('Q4 excl later max+min', [r for r in q4 if r is not hi_l and r is not lo_l])
q1 = dict(qgroups)['Q1']
stats('Q1 excl later max+min', [r for r in q1
      if r is not max(q1, key=lambda x: x['later']) and r is not min(q1, key=lambda x: x['later'])])

print('\n== quartile x direction (8 cells, small) ==')
for lab, g in qgroups:
    for w, wl in [('62_first', '62first->laterW4'), ('W4_first', 'W4first->later62')]:
        stats(f'{lab} {wl}', [r for r in g if r['who'] == w])

print('\n== direction marginals + within-direction Q4 vs rest ==')
for w, lab in [('62_first', '62_first(later=W4)'), ('W4_first', 'W4_first(later=62)')]:
    sub = [r for r in recs if r['who'] == w]
    stats(lab, sub)
    a = stats(f'{lab} Q4', [r for r in sub if r['Q'] == 'Q4'])
    b = stats(f'{lab} Q1-Q3', [r for r in sub if r['Q'] != 'Q4'])
    if a and b:
        print(f'  {lab} Q4 minus Q1-Q3 later_mean={a["later"]-b["later"]:.3f}pp diff_mean={a["diff"]-b["diff"]:.3f}pp')

print('\n== segments / years (earlier-entry year) ==')
print('earlier-entry year:', dict(sorted(Counter(r['earlier_year'] for r in recs).items())))
for lab, ys in [('2021-23', ('2021', '2022', '2023')), ('2024-26', ('2024', '2025', '2026'))]:
    sub = [r for r in recs if r['earlier_year'] in ys]
    stats(f'segment {lab}', sub)
    print(f'  segment {lab} quartiles: ' + ' '.join(
        f'Q{i}={sum(r["Q"]==f"Q{i}" for r in sub)}' for i in range(1, 5)))

print('\n== per-pair detail sorted by earlier net (code Q who earlier later diff %) ==')
for r in sorted(recs, key=lambda x: (x['earlier'], x['code'])):
    print(f"{r['code']} {r['Q']} {r['T']} who={r['who']} gap={r['gap']} d62={r['d62']} dW4={r['dw4']} "
          f"earlier={r['earlier']*100:.3f}% later({r['later_who']})={r['later']*100:.3f}% diff={r['diff']*100:.3f}pp")

print('\n== cost columns (full ledger net mean %) ==')
for n in ('62', 'W4'):
    m = np.mean([t['net'] for t in led[n]]) * 100
    print(f'{n}: cost0.25%={m+0.25:.3f} cost0.5%={m:.3f} cost1%={m-0.50:.3f}')
print('\nformal_pass=0 (earlier-gain vs later-entry audit only; n=50 small sample, no significance claim)')
