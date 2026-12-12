#!/usr/bin/env python3
"""840 data-landing recheck 49. Paper only, descriptive, no candidate.
If 2026-12-10/11 complete daily bars landed -> true rerun required (flag only here,
rerun is separate frozen scripts); if not landed, only spot-check 831-834 premises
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
DIRS = {'831': '831_w4_defer_2024', '832': '832_cold_drill_matrix',
        '833': '833_t2_misread_asym', '834': '834_w4_aug31_k3'}

print('840 recheck49 landing check')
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
              f'{HERE}/../{DIRS[num]}/{fname}',
              f'{HERE}/../../helper-1657/{DIRS[num]}/{fname}'):
        if os.path.exists(p):
            return open(p).read()
    return ''

out = {n: load(n, 'output.txt') for n in DIRS}
rep = {n: load(n, 'report.md') for n in DIRS}
checks = []
def chk(label, ok):
    checks.append(ok)
    print(f'PREMISE {label} found={bool(ok)}')

chk('831 year2024 signals=88 deferred=11 share=0.1250',
    'AGG831 year2024 signals=88' in out['831'] and 'deferred=11 deferred_share=0.1250' in out['831'])
chk('831 conc 11/21=0.5238 rate_diff_pp=10.68',
    '2024_deferred_share_of_pool_deferred=11/21=0.5238' in out['831'] and 'rate_diff_pp=10.68' in out['831'])
print(f"ARITH831 11/88={11/88:.4f} 11/21={11/21:.4f} report_has_12.50%={'12.50%' in rep['831']}")
chk('832 cases_total=36 prediction_match=36/36',
    'cases_total=36 prediction_match=36/36' in out['832'])
chk('832 should_fail_intercepted=20/20 blind=15/15 verdict=PASS',
    'should_fail_intercepted=20/20' in out['832'] and 'blind_not_intercepted=15/15' in out['832'] and 'verdict=PASS' in out['832'])
print(f"ARITH832 20+15+1={20+15+1} report_has_36/36={'36/36' in rep['832']}")
cells = re.findall(r'CELL833 .*?gap_at_adv=\+0\.000000', out['833'])
chk('833 CELL lines=24 all gap_at_adv=0', len(cells) == 24)
chk('833 ratio r=1.0769 ln_r=+0.0741 7.69/7.14',
    'RATIO833 r=1.0769 1/r=0.9286 ln_r=+0.0741 r-1=7.69% 1-1/r=7.14%' in out['833'])
print(f"ARITH833 cells={len(cells)} report_has_7.14={'7.14' in rep['833']} report_has_0.0741={'0.0741' in rep['833']}")
chk('834 anchor 2026-08-31 k=3 rows 0.9649/-0.0608 0.9676/+0.0119 0.9691/-0.0365',
    'ANCHOR834 date=2026-08-31 k=3' in out['834'] and 'op=0.9649 r=-0.0608' in out['834'] and 'op=0.9676 r=0.0119' in out['834'] and 'op=0.9691 r=-0.0365' in out['834'])
chk('834 aug kge3 pooled days=1 trades=3 hist2021-25 n=0 mean=-0.0285',
    'kge3_days=1 kge3_trades=3' in out['834'] and 'S834 aug_kge3_2021_25_pooled n=0' in out['834'] and 'mean=-0.0285' in out['834'])
print(f"ARITH834 (-0.0608+0.0119-0.0365)/3={(-0.0608+0.0119-0.0365)/3:.4f} report_has_-2.85%={'-2.85%' in rep['834']}")
chk('831-834 DONE lines present',
    all(f'DONE{n}' in out[n] for n in ('831','832','833','834')) or ('DONE831' in out['831'] and 'verdict=PASS' in out['832'] and 'DONE833' in out['833'] and 'DONE834' in out['834']))

print(f'PREMISES {sum(checks)}/{len(checks)} consistent')
print('DONE840 descriptive recheck only, no candidate, no rerun if data not landed')
