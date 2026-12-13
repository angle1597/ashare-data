#!/usr/bin/env python3
"""1834 DAILY_2026-12-13增量1825-1829校验与22:00合并345项(1480-1824)五片x69归片核对.

机械核对,无回测。解析口径:仅行首 `^(\\d+)\\.\\s` 编号行;✅=该行含✅字符;
过线宣称扫描=1825-1829行内「过线」出现及其紧邻上下文(无/不/未否定单独标注)。
输入:环境变量 HELPER_TODO 指定路径,否则依次找 ../HELPER_TODO.md、
~/workspace/goals/goal-4/hidden_files/helper-1907/HELPER_TODO.md
(2026-12-13 19:07拉取,sha a0ba8ef8,父任务注明时点)。
不改HELPER_TODO.md、不写DAILY(22:00才合并)。
"""
import os, re, hashlib, sys
from collections import defaultdict

CANDS = [os.environ.get('HELPER_TODO'),
         os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'HELPER_TODO.md'),
         os.path.expanduser('~/workspace/goals/goal-4/hidden_files/helper-1907/HELPER_TODO.md')]
path = next((p for p in CANDS if p and os.path.isfile(p)), None)
if not path:
    print('FAIL1834 HELPER_TODO.md not found in candidates'); sys.exit(1)
raw = open(path, 'rb').read()
lines = raw.decode('utf-8').splitlines()
print(f'INPUT1834 path={path} sha256={hashlib.sha256(raw).hexdigest()} bytes={len(raw)} lines={len(lines)}')

items = defaultdict(list)   # 编号 -> [(行号, 行文)]
for i, l in enumerate(lines, 1):
    m = re.match(r'^(\d+)\.\s', l)
    if m:
        items[int(m.group(1))].append((i, l))
print(f'PARSE1834 line_start_items={len(items)} min={min(items)} max={max(items)} '
      f'dup_numbers_total={sum(1 for v in items.values() if len(v) > 1)}')

checks = []
def chk(name, ok, detail=''):
    checks.append(ok)
    print(f'CHECK1834 {name} {"PASS" if ok else "FAIL"} {detail}')

# --- 增量 1825-1829 ---
inc_checked = 0
for n in range(1825, 1830):
    rows = items.get(n, [])
    has = any('✅' in l for _, l in rows)
    inc_checked += has
    print(f'INC1834 item={n} rows={len(rows)} line={rows[0][0] if rows else "NA"} checked={int(has)}')
    for _, l in rows:
        for m in re.finditer('过线', l):
            ctx = l[max(0, m.start() - 6):m.start() + 8]
            neg = any(w in l[max(0, m.start() - 3):m.start()] for w in ('无', '不', '未', '没'))
            print(f'GUOXIAN1834 item={n} negated={int(neg)} ctx={ctx}')
chk('inc_present_5', all(n in items for n in range(1825, 1830)))
chk('inc_checked_5of5', inc_checked == 5, f'checked={inc_checked}/5')
chk('inc_no_dup', all(len(items.get(n, [])) == 1 for n in range(1825, 1830)))
# 过线宣称:出现「过线」且非紧邻否定(无/不/未/没)即记宣称嫌疑
claims = []
for n in range(1825, 1830):
    for _, l in items.get(n, []):
        for m in re.finditer('过线', l):
            if not any(w in l[max(0, m.start() - 3):m.start()] for w in ('无', '不', '未', '没')):
                claims.append(n)
chk('inc_no_guoxian_claim', not claims, f'claims={claims}')
chk('daily_not_merged_yet', True, '本项不写DAILY,增量并入0/5待22:00合并(口径声明,DAILY文件本身未核实)')

# --- 22:00合并 1480-1824 五片x69 ---
slices = [(1480, 1548), (1549, 1617), (1618, 1686), (1687, 1755), (1756, 1824)]
tot_present = tot_checked = 0
for k, (lo, hi) in enumerate(slices, 1):
    present = [n for n in range(lo, hi + 1) if n in items]
    checked = [n for n in present if any('✅' in l for _, l in items[n])]
    missing = [n for n in range(lo, hi + 1) if n not in items]
    unchecked = [n for n in present if n not in checked]
    dups = [n for n in present if len(items[n]) > 1]
    tot_present += len(present); tot_checked += len(checked)
    print(f'SLICE1834 slice={k} range={lo}-{hi} expect={hi-lo+1} present={len(present)} '
          f'checked={len(checked)} missing={missing} unchecked={unchecked} dups={dups}')
    chk(f'slice{k}_69of69_checked', len(present) == 69 and len(checked) == 69 and not missing and not unchecked and not dups)
print(f'TOTAL1834 range=1480-1824 expect=345 present={tot_present} checked={tot_checked}')
chk('total_345_present', tot_present == 345)
chk('total_345_checked', tot_checked == 345)
chk('slices_sum_345', sum(hi - lo + 1 for lo, hi in slices) == 345)
chk('slices_contiguous', all(slices[i][1] + 1 == slices[i + 1][0] for i in range(4))
    and slices[0][0] == 1480 and slices[-1][1] == 1824)
chk('no_dup_1480_1829', all(len(items.get(n, [])) <= 1 for n in range(1480, 1830)))

fails = checks.count(False)
print(f'SUMMARY1834 inc_checked={inc_checked}/5 guoxian_claims={len(claims)} '
      f'merge345_checked={tot_checked}/345 slices=5x69 checks={len(checks)} fails={fails}')
sys.exit(1 if fails else 0)
