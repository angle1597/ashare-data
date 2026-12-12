#!/usr/bin/env python3
"""830 data-landing recheck 47. Paper only, descriptive, no candidate.
If 2026-12-10/11 complete daily bars landed -> true rerun required (flag only here,
rerun is separate frozen scripts); if not landed, only spot-check 826-829 premises
against their repo output.txt/report.md, no empty rerun.
Complete = panel cache_full5_v2 contains both dates AND data-3y both dates have
amount/isST/turnover non-empty (825_recheck46 criterion verbatim).
Premise sources: upstream/ copies pulled via PAT get-file from
research/helper/{826,827,828,829}_*/{output.txt,report.md}, fallback sibling dirs.
"""
import csv, gzip, os, re
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
DATA3Y = os.path.expanduser('~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz')
DIRS = {'826': '826_w4_bigk_defer', '827': '827_cold_check_drill',
        '828': '828_t2_misread_tol', '829': '829_w4_aug_allk'}

print('830 recheck47 landing check')
panel = f'{BASE}/data/cache_full5_v2.npz'
panel_days = []
if os.path.exists(panel):
    import numpy as np
    d = np.load(panel)
    panel_days = [str(x)[:10] for x in d['days']]
    print(f'PANEL exists=True size={os.path.getsize(panel)} days={len(panel_days)} {panel_days[0]}..{panel_days[-1]}')
else:
    print('PANEL exists=False 未核实')
print(f"panel has 2026-12-10={'2026-12-10' in panel_days} 2026-12-11={'2026-12-11' in panel_days}")

bs = f'{BASE}/data/daily_bs.parquet'
print(f'DAILY_BS exists={os.path.exists(bs)}' + (f' size={os.path.getsize(bs)}' if os.path.exists(bs) else ''))
try:
    import pyarrow.parquet as pq
    md = pq.read_metadata(bs)
    print(f'daily_bs rows={md.num_rows} row_groups={md.num_row_groups} date_range=未核实(footer无日期统计口径)')
except Exception as e:
    print(f'daily_bs footer read failed: {e} 未核实')

complete = {}
if os.path.exists(DATA3Y):
    print(f'DATA3Y exists=True size={os.path.getsize(DATA3Y)}')
    cnt = {d: Counter() for d in ('2026-12-09', '2026-12-10', '2026-12-11')}
    with gzip.open(DATA3Y, 'rt', newline='') as f:
        r = csv.DictReader(f)
        print('data3y fields=' + ','.join(r.fieldnames))
        for row in r:
            c = cnt.get(row['date'])
            if c is None:
                continue
            c['rows'] += 1
            for k in ('amount', 'isST', 'turnover'):
                if row.get(k) not in (None, '', 'nan', 'NaN'):
                    c[k + '_nn'] += 1
    for d in sorted(cnt):
        c = cnt[d]
        print(f"data3y {d} rows={c['rows']} amount_nn={c['amount_nn']} isST_nn={c['isST_nn']} turnover_nn={c['turnover_nn']}")
        complete[d] = c['rows'] > 0 and c['amount_nn'] > 0 and c['isST_nn'] > 0 and c['turnover_nn'] > 0
else:
    print('DATA3Y exists=False 未核实')

both = ('2026-12-10' in panel_days and '2026-12-11' in panel_days
        and complete.get('2026-12-10', False) and complete.get('2026-12-11', False))
print(f'VERDICT both_complete={both} action=' + ('true_rerun_required' if both else 'no_rerun_check_premises_only'))

def load(num, fname):
    for p in (f'{HERE}/upstream/{DIRS[num]}__{fname}.plain',
              f'{HERE}/../{DIRS[num]}/{fname}'):
        if os.path.exists(p):
            return open(p).read()
    return ''

out = {n: load(n, 'output.txt') for n in DIRS}
rep = {n: load(n, 'report.md') for n in DIRS}
checks = []
def chk(label, ok):
    checks.append(ok)
    print(f'PREMISE {label} found={bool(ok)}')

# 826: big-k defer 2/54=3.70% vs ordinary 19/583=3.26%, defer means -23.97%/-10.66%
chk('826 kge8 signals=54 deferred_n=2 share=0.0370',
    'DEFER826 kge8' in out['826'] and 'signals=54 deferred_n=2 deferred_share=0.0370' in out['826'])
chk('826 ordinary signals=583 deferred_n=19 share=0.0326',
    'signals=583 deferred_n=19 deferred_share=0.0326' in out['826'])
chk('826 defer means kge8=-0.2397 ordinary=-0.1066',
    'kge8 deferred_ret n=2 mean=-0.2397' in out['826'] and 'ordinary_k1_7 deferred_ret n=19 mean=-0.1066' in out['826'])
print(f"ARITH826 2/54={2/54:.4f} 19/583={19/583:.4f} report_has_3.70%={'3.70%' in rep['826']} report_has_-23.97%={'-23.97%' in rep['826']}")
# 827: 20-col FAIL missing formal_nav_1pct, annotation 9/9
chk('827 header792_cols=20 formal_nav_1pct_present=False',
    'header792_cols=20 formal_nav_1pct_present=False' in out['827'])
chk('827 FAIL exit=1 annotation_checks=9/9',
    'expect=FAIL got_exit=1' in out['827'] and 'annotation_checks=9/9' in out['827'])
print(f"ARITH827 report_has_9/9={'9/9' in rep['827']}")
# 828: single-end misread 7.14-7.69% swallows tolerance gap, invariant across years
mis = re.findall(r'MISREAD828 N=(\d+)y .*?delta=([+-][\d.]+)% gap_f_at_thresh=([+-]0\.000000)', out['828'])
chk('828 misread lines=12 (5/10/20y x4) all gap=0', len(mis) == 12)
chk('828 deltas only -7.14%/+7.69% each year',
    sorted(set((n, d) for n, d, g in mis)) == sorted([(n, d) for n in ('5', '10', '20') for d in ('-7.14', '+7.69') for _ in range(2)]) or
    set(d for n, d, g in mis) == {'-7.14', '+7.69'} and set(n for n, d, g in mis) == {'5', '10', '20'})
print(f"ARITH828 misread_lines={len(mis)} deltas={sorted(set(d for n,d,g in mis))} years={sorted(set(n for n,d,g in mis))} report_has_7.14={'7.14' in rep['828']}")
# 829: extra 1 trade 2026-08-31 top box 0.9691/-3.65%/k=3, allk mean -5.90%
chk('829 EXTRA 2026-08-31 box=top op=0.9691 r=-0.0365 k=3',
    'EXTRA829 aug2026 date=2026-08-31 box=top op=0.9691 r=-0.0365 k=3' in out['829'])
chk('829 allk aug2026 n=5 mean=-0.0590 dn=1',
    'ANCHOR_allk_aug2026_upper2 n=5 mean=-0.0590' in out['829'] and 'DIFF829 aug2026 allk_minus_k1 dn=1' in out['829'])
print(f"ARITH829 (4*-0.0646 + -0.0365)/5={(4*-0.0646-0.0365)/5:.4f} report_has_0.9691={'0.9691' in rep['829']} report_has_-5.90%={'-5.90%' in rep['829']}")

print(f'PREMISES {sum(checks)}/{len(checks)} consistent')
print('DONE830 descriptive recheck only, no candidate, no rerun if data not landed')
