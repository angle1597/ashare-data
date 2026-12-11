#!/usr/bin/env python3
"""148: SUMMARY_3 (141) vs WEEKLY_1 updated draft (145) consistency check.
Inputs are local copies fetched via PAT get-file:
  summary3.md = research/helper/SUMMARY_3.md
  weekly.md   = research/helper/145_weekly1_update/WEEKLY_1_updated.md
  report145.md= research/helper/145_weekly1_update/report.md
  todo.md     = research/HELPER_TODO.md (current, for snapshot-vs-now note)
No backtest; fixed-table rules N/A.
"""
import re, sys
from pathlib import Path
base = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('.')
S = (base/'summary3.md').read_text()
W = (base/'weekly.md').read_text()
R = (base/'report145.md').read_text()
T = (base/'todo.md').read_text()

def has(text, pat):
    m = re.search(pat, text)
    return m.group(0) if m else 'NOT_FOUND'

print('== snapshot basis ==')
for name, txt in [('SUMMARY_3', S), ('WEEKLY_updated', W), ('145_report', R)]:
    print(name, 'todo_sha=', has(txt, r'8a58f719[0-9a-f]*'), 'time23:28=', '23:28' in txt)

print('\n== headline counts in each draft ==')
checks = [
 ('1-140 checked128/unchecked12', r'打勾 ?\**128|打勾128', r'未打勾 ?\**12|未打勾12'),
 ('136 claim 123/12 (1-135)', r'打勾 ?123', r'未打勾 ?12'),
 ('136-140 all checked(5)', r'136–140 共5项：全部打勾|136–140 五项全打勾|136-140.*全打勾', None),
 ('141-145 snapshot 0/5', r'141–145[^\n]*?(?:均未打勾|打勾 0)', None),
 ('formal pass = none', r'正式过线候选：无|正式过线[^\n]*?无', None),
 ('no upgrade 136-140', r'无一升级', None),
]
for label, p1, p2 in checks:
    print(label)
    for name, txt in [('SUMMARY_3', S), ('WEEKLY', W), ('145_report', R)]:
        a = has(txt, p1); b = has(txt, p2) if p2 else '-'
        print(f'  {name}: {a} | {b}')

print('\n== unchecked-12 list extraction ==')
lst = [3,5,17,39,41,51,92,94,96,99,100,124]
for name, txt in [('SUMMARY_3', S), ('WEEKLY', W), ('145_report', R)]:
    forms = ['3/5/17/39/41/51/92/94/96/99/100/124',
             '3、5、17、39、41、51、92、94、96、99、100、124']
    print(name, 'exact_list_present=', any(f in txt for f in forms))
print('arithmetic: 128+12 =', 128+12, '; 19+1 =', 19+1, '; 123+5 =', 123+5,
      '; snapshot full145: 128+0 =', 128, 'checked, 12+5 =', 17, 'unchecked')

print('\n== 121-140 segment (SUMMARY only?) ==')
print('SUMMARY:', has(S, r'121–140 共20项：打勾19，未打勾1（124[^）]*）'))
print('WEEKLY mentions 121-140 count19:', bool(re.search(r'121–140.*19', W)))
print('TODO141 line:', has(T, r'141\..*'))

print('\n== unchecked composition ==')
print('SUMMARY:', has(S, r'卡点6 / 纸面4 / 定期1 / 定时1'))
print('WEEKLY :', has(W, r'数据卡点 6 项.*?纸面等待 4 项.*?定期 1 项.*?定时 1 项'))
print('sum 6+4+1+1 =', 6+4+1+1)

print('\n== 136-140 conclusion verbatim vs current TODO ==')
todo_lines = {}
for line in T.splitlines():
    m = re.match(r'(13[6-9]|140)\.\s', line)
    if m: todo_lines[int(m.group(1))] = line
for n in range(136, 141):
    line = todo_lines.get(n, 'NOT_FOUND')
    concl = line.split('✅ ', 1)[1] if '✅ ' in line else line
    # core after timestamp
    core = re.sub(r'^2026-12-11 23:20 ', '', concl).rstrip('。')
    print(n, 'core_in_SUMMARY=', core in S, 'core_in_WEEKLY=', core in W, '|', core)

print('\n== current TODO mechanical count (now, not snapshot) ==')
items = {}
for line in T.splitlines():
    m = re.match(r'(\d+)\.\s', line)
    if m: items.setdefault(int(m.group(1)), line)
for lo, hi in [(1,140),(121,140),(136,140),(141,145),(146,148)]:
    seg = [n for n in range(lo, hi+1) if n in items]
    chk = [n for n in seg if '✅' in items[n]]
    unc = [n for n in seg if '✅' not in items[n]]
    print(f'{lo}-{hi}: total={len(seg)} checked={len(chk)} unchecked={len(unc)} unchecked_list={unc}')
print('note: 141-145 now checked and 146-148 added after the 23:28 snapshot;')
print('      snapshot claims (0/5) vs now is a time difference, not a draft conflict.')

print('\n== scope/wording differences (not numeric conflicts) ==')
print('WEEKLY defines formal-pass criteria:', has(W, r'扣 0\.5% 终值中位 ≥2、两段都赚、滚动样本外成立'))
print('SUMMARY defines criteria:', bool(re.search(r'终值中位 ≥2', S)))
print('WEEKLY K1/K2 single-listed:', 'K1、K2' in W, '| SUMMARY K1/K2:', 'K1' in S or 'K2' in S)
print('WEEKLY appendix sha truncated 8a58f719 (8 chars):', bool(re.search(r'sha `8a58f719`', W)))
print('SUMMARY full sha:', has(S, r'8a58f719[0-9a-f]{32}'))
print('WEEKLY stale sections retained w/ update notes sec5/sec6:',
      W.count('更新注记（145）'))
print('SUMMARY next dates:', [d for d in ['2026-12-13','2026-12-14','2026-12-31'] if d in S])
print('WEEKLY finalisation date:', has(W, r'2026-12-17 前'))
print('145_report updated filename:', has(R, r'WEEKLY_1_updated\.md'))
