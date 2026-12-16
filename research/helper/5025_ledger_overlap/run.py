#!/usr/bin/env python3
"""5025 台账同股重叠审计: 62/548/632/W4 同代码+同入场月跨台账重叠.

口径(冻结于本项):
- 台账来源(仓库 angle1597/ashare-data, PAT get-file 只读):
  62 : research/helper/5017_62_ledger_export/ledger_62_seed0.csv
       (916行=已平仓913+窗口末未平仓3; code带sh/sz前缀; net_r_05=毛-0.5%,
        未平仓3笔net_r_05为空 -> 本项主口径只用已平仓913笔)
  548: research/helper/4948_ledger_export_62_548/ledger_548.csv
       (153笔; code裸6位; net_ret=毛-0.005, 沿5018口径)
  632: research/helper/5012_ledger_rebuild_audit/ledger_632_events.csv
       (35笔; sym带sh/sz前缀; r=毛收益, 净=r-0.005)
  W4 : research/helper/5012_ledger_rebuild_audit/ledger_W4_events.csv
       (247笔; sym带sh/sz前缀; r=毛收益, 净=r-0.005)
- 代码统一: 去sh/sz/bj前缀、只留数字、补零6位, 防格式假不重叠.
- 重叠定义: 同代码 + 同入场月(entry_date[:7], YYYY-MM) 跨台账.
  两两报: 共享key数; A侧重叠笔数(A中key落在B的笔数, 同key多笔全计)
  及占A比例; B侧同理; 两侧各自重叠笔净均 vs 非重叠笔净均(0.5%成本).
- 另报: 每台账"与任一其他台账重叠"笔数/占比/净均; 敏感性=只同代码
  (不限月)共享代码数.
- 某台账拉取失败: 涉及该台账的对标 HOLD, 不造数, 其余对照常.
- 诊断项, formal_pass=0, 不报过线.
"""
import csv, io, json, re, subprocess, sys
from collections import Counter, defaultdict
from itertools import combinations
import numpy as np

HELPER = '/home/hatch/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py'
SRC = {
    '62': 'research/helper/5017_62_ledger_export/ledger_62_seed0.csv',
    '548': 'research/helper/4948_ledger_export_62_548/ledger_548.csv',
    '632': 'research/helper/5012_ledger_rebuild_audit/ledger_632_events.csv',
    'W4': 'research/helper/5012_ledger_rebuild_audit/ledger_W4_events.csv',
}
NAMES = ['62', '548', '632', 'W4']
COST = 0.005

def norm_code(s):
    digits = re.sub(r'\D', '', str(s))
    return digits.zfill(6)[-6:]

def fetch(path):
    out = subprocess.run(['python3', HELPER, 'get-file', 'angle1597',
                          'ashare-data', path], capture_output=True, text=True)
    try:
        d = json.loads(out.stdout)
    except Exception:
        return None, f'parse_fail rc={out.returncode}'
    if d.get('status') != 200:
        return None, f'status={d.get("status")}'
    return d['content'], 'ok'

ledgers, hold = {}, {}
for name, path in SRC.items():
    content, msg = fetch(path)
    if content is None:
        hold[name] = msg
        print(f'ledger {name}: HOLD fetch fail ({msg}) src={path}')
        continue
    rows = list(csv.DictReader(io.StringIO(content)))
    trades, skipped = [], 0
    for r in rows:
        if name == '62':
            if r.get('status') != 'closed' or not r.get('net_r_05'):
                skipped += 1
                continue
            code, date, net = r['code'], r['entry_date'], float(r['net_r_05'])
        elif name == '548':
            code, date, net = r['code'], r['entry_date'], float(r['net_ret'])
        else:  # 632 / W4, r=gross
            code, date, net = r['sym'], r['entry_date'], float(r['r']) - COST
        trades.append(dict(code=norm_code(code), date=date,
                           month=date[:7], net=net))
    trades.sort(key=lambda t: (t['date'], t['code']))
    ledgers[name] = trades
    nets = np.array([t['net'] for t in trades])
    keys = {(t['code'], t['month']) for t in trades}
    print(f'ledger {name}: rows={len(rows)} used_closed={len(trades)} '
          f'skipped={skipped} entry {trades[0]["date"]}..{trades[-1]["date"]} '
          f'unique_codes={len({t["code"] for t in trades})} '
          f'unique_code_month_keys={len(keys)} '
          f'net_mean={nets.mean()*100:.3f}% net_med={np.median(nets)*100:.3f}% '
          f'win={(nets>0).mean():.4f} src={path}')

def mean_pct(trades):
    if not trades:
        return float('nan')
    return float(np.mean([t['net'] for t in trades])) * 100

print('\n== pairwise overlap: same code + same entry month ==')
for a, b in combinations(NAMES, 2):
    if a in hold or b in hold:
        print(f'pair {a}-{b}: HOLD (missing ledger: '
              f'{[x for x in (a, b) if x in hold]})')
        continue
    ka = {(t['code'], t['month']) for t in ledgers[a]}
    kb = {(t['code'], t['month']) for t in ledgers[b]}
    shared = ka & kb
    for x, other_keys in ((a, kb), (b, ka)):
        ov = [t for t in ledgers[x] if (t['code'], t['month']) in other_keys]
        non = [t for t in ledgers[x] if (t['code'], t['month']) not in other_keys]
        print(f'pair {a}-{b} shared_keys={len(shared)} | side {x}: '
              f'overlap_trades={len(ov)}/{len(ledgers[x])} '
              f'({len(ov)/len(ledgers[x])*100:.2f}%) '
              f'overlap_net_mean={mean_pct(ov):.3f}% '
              f'nonoverlap_n={len(non)} nonoverlap_net_mean={mean_pct(non):.3f}%')
    if shared:
        print(f'  shared keys {a}-{b}: {sorted(shared)}')

print('\n== any-overlap (key appears in >=2 ledgers) ==')
key_owners = defaultdict(set)
for n, trades in ledgers.items():
    for t in trades:
        key_owners[(t['code'], t['month'])].add(n)
multi = {k: v for k, v in key_owners.items() if len(v) >= 2}
print(f'distinct code-month keys total={len(key_owners)} '
      f'multi-ledger keys={len(multi)}')
for n in NAMES:
    if n in hold:
        print(f'any-overlap {n}: HOLD')
        continue
    ov = [t for t in ledgers[n] if (t['code'], t['month']) in multi]
    non = [t for t in ledgers[n] if (t['code'], t['month']) not in multi]
    print(f'any-overlap {n}: {len(ov)}/{len(ledgers[n])} '
          f'({len(ov)/len(ledgers[n])*100:.2f}%) '
          f'overlap_net_mean={mean_pct(ov):.3f}% '
          f'nonoverlap_net_mean={mean_pct(non):.3f}%')
triple = {k: v for k, v in multi.items() if len(v) >= 3}
print(f'keys in >=3 ledgers: {len(triple)} {sorted(triple.items())}')

print('\n== sensitivity: same code only (any month) ==')
for a, b in combinations(NAMES, 2):
    if a in hold or b in hold:
        print(f'code-only {a}-{b}: HOLD')
        continue
    ca = {t['code'] for t in ledgers[a]}
    cb = {t['code'] for t in ledgers[b]}
    print(f'code-only {a}-{b}: shared_codes={len(ca & cb)} '
          f'(of {a} {len(ca)}, {b} {len(cb)})')

print('\n== yearly any-overlap trades ==')
for n in NAMES:
    if n in hold:
        continue
    by_y = Counter(t['date'][:4] for t in ledgers[n]
                   if (t['code'], t['month']) in multi)
    tot_y = Counter(t['date'][:4] for t in ledgers[n])
    print(f'yearly {n}: ' + ' '.join(
        f'{y}:{by_y.get(y,0)}/{tot_y[y]}' for y in sorted(tot_y)))

print('\nformal_pass=0 (overlap diagnostic; no five-line/split-half claim)')
