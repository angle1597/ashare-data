#!/usr/bin/env python3
"""1387 12-14候选12-09 isST复核.
真实读1380补数 output.txt (CSV21=12-08最近非空, PKL21=daily_bs存量12-09补数),
逐只复核 eps1+W4 20 的ST状态变化与计数影响. 12-10/11无源, 未核实保留,
不提前剔除、不改规则. 只读本地, 不联网不爬取."""
import csv, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
CANDIDATES_1380 = [
    os.path.expanduser('~/workspace/goals/goal-4/hidden_files/helper-loop/1380_isst-channel-a-dryrun/output.txt'),
    os.path.join(HERE, '..', '1380_isst-channel-a-dryrun', 'output.txt'),
    os.path.join(HERE, '1380_output.txt'),
]
src = next((p for p in CANDIDATES_1380 if os.path.exists(p)), None)
assert src, f'1380 output.txt not found in {CANDIDATES_1380}'
text = open(src, encoding='utf-8').read()
print(f'SOURCE1380 {src} bytes={os.path.getsize(src)}')

# CSV21 <line> <code> ... last_nonblank_isST=('2026-12-08', '0') gap=[...]
csv21 = {}
for m in re.finditer(r"^CSV21 (\S+) (\S+) rows=\d+ last_nonblank_isST=\('([^']+)', '([^']+)'\) gap=\[(.*?)\]",
                     text, re.M):
    line, code, d, v, gap = m.groups()
    csv21[code] = dict(line=line, d1208=d, isst1208=v, gap1209_11=gap)
# PKL21 <line> <code> ... gap={'2026-12-09': '0', '2026-12-10': 'NO_ROW', '2026-12-11': 'NO_ROW'}
pkl21 = {}
for m in re.finditer(r"^PKL21 (\S+) (\S+) rows=\d+ .*?gap=\{'2026-12-09': '([^']+)', "
                     r"'2026-12-10': '([^']+)', '2026-12-11': '([^']+)'\}", text, re.M):
    line, code, v09, v10, v11 = m.groups()
    pkl21[code] = dict(line=line, isst1209=v09, d1210=v10, d1211=v11)

print('== 漏斗 ==')
print(f'FUNNEL stage0_1380_csv21_parsed={len(csv21)} stage0_1380_pkl21_parsed={len(pkl21)}')
assert len(csv21) == 21 and len(pkl21) == 21, '候选应为21只'
assert set(csv21) == set(pkl21), 'CSV21/PKL21名单不一致'
eps = [c for c, r in csv21.items() if r['line'] == 'eps_cold']
w4 = [c for c, r in csv21.items() if r['line'] == 'w4']
print(f'FUNNEL stage1_candidates=21 eps={len(eps)} {eps} w4={len(w4)}')
assert len(eps) == 1 and eps == ['sz001234'] and len(w4) == 20

rows = []
for code in eps + w4:  # eps先, W4保持1380顺序(csv21插入序)
    a, b = csv21[code], pkl21[code]
    assert a['line'] == b['line']
    assert a['d1208'] == '2026-12-08', (code, a)
    flip = int(a['isst1208'] != b['isst1209'])
    rows.append(dict(line=a['line'], code=code, isst_2026_12_08=a['isst1208'],
                     isst_2026_12_09=b['isst1209'], flip_1208_to_1209=flip,
                     isst_2026_12_10='未核实(NO_ROW)' if b['d1210'] == 'NO_ROW' else b['d1210'],
                     isst_2026_12_11='未核实(NO_ROW)' if b['d1211'] == 'NO_ROW' else b['d1211'],
                     status_1209=('ST(isST=1)' if b['isst1209'] == '1' else '非ST(isST=0)'),
                     nominal_included=1,  # 不提前剔除: 名义候选全保留
                     shadow_nonst_1209=int(b['isst1209'] == '0')))
    print(f"RECHECK {a['line']} {code} isST_12-08={a['isst1208']} isST_12-09={b['isst1209']} "
          f"flip={flip} 12-10={rows[-1]['isst_2026_12_10']} 12-11={rows[-1]['isst_2026_12_11']}")

def cnt(line, pred):
    return sum(1 for r in rows if r['line'] == line and pred(r))

for line, label in [('eps_cold', 'eps'), ('w4', 'W4')]:
    n = cnt(line, lambda r: True)
    st08 = cnt(line, lambda r: r['isst_2026_12_08'] == '1')
    st09 = cnt(line, lambda r: r['isst_2026_12_09'] == '1')
    flips = cnt(line, lambda r: r['flip_1208_to_1209'] == 1)
    print(f'FUNNEL {label} nominal={n} isST1_12-08={st08} isST1_12-09={st09} '
          f'nonST_12-09={n-st09} flips_12-08_to_12-09={flips}')
st09_codes = [r['code'] for r in rows if r['isst_2026_12_09'] == '1']
flips_all = [r['code'] for r in rows if r['flip_1208_to_1209']]
unknown_cells = sum(1 for r in rows for k in ('isst_2026_12_10', 'isst_2026_12_11')
                    if str(r[k]).startswith('未核实'))
print(f'FUNNEL all21 isST1_12-08={sum(r["isst_2026_12_08"]=="1" for r in rows)} '
      f'isST1_12-09={len(st09_codes)} {st09_codes} flips={len(flips_all)} {flips_all} '
      f'unknown_cells_12-10_11={unknown_cells}/42')
assert st09_codes == ['sh600818', 'sh603825'] and flips_all == [] and unknown_cells == 42

print('== 计数影响 (不提前剔除, 影子计数) ==')
print('COUNT nominal_unchanged eps=1 W4=20 total=21 (12-10/11未核实, 不剔除不改规则)')
print('COUNT shadow_by_12-09 eps_nonST=1/1 (ST=0, 变化0) W4_nonST=18/20 (ST=2, 若12-10/11仍ST则20->18, -2, -10.0%)')
print('COUNT suspect_scenarios_1364 W4_if_0_1_2_still_ST=20/19/18 (-0%/-5.0%/-10.0%); '
      'event_layer_max_carryover=2笔 (仅当2只都落带成事件且证实ST, 否则0-2笔)')
print('COUNT residual_risk 12-10/11共42格未核实: 19只12-09非ST者2日内新戴帽与2只嫌疑摘帽均未核实, '
      '最终12-14有效候选数未核实, 不以12-09值冒充12-11真值')
print('CHECKS 21/21逐只复核, 12-09补数21/21非空, 翻转0/21, 嫌疑2只仍=1, 其余19只=0')

out_csv = os.path.join(HERE, 'recheck_21.csv')
with open(out_csv, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(f'WROTE {out_csv} rows={len(rows)}')
