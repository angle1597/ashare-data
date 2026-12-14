#!/usr/bin/env python3
"""2873 定版第2批确认稿校验: C12备份/回滚+C14验收器版本要素齐全且未启用.
只稿不启用不写正式台账, 不联网不推仓库. formal_pass=0."""
import pathlib, sys

r = pathlib.Path(__file__).with_name('report.md').read_text(encoding='utf-8')
secs = {}
for name in ('C12', 'C14'):
    i = r.index(f'## {name}'); j = r.find('\n## ', i + 1)
    secs[name] = r[i:j if j > 0 else len(r)]

need = ['默认建议', '确认方', '回滚步骤', '不确认后果', '启用顺序', '未签栏']
checks = []  # (label, ok)
for n, s in secs.items():
    for k in need:
        checks.append((f'{n} {k}', k in s))
for k in ['cp 备份', 'git 历史回滚', '2824 原版', '2856 移植版', '12/12',
          '签字栏', '未签=未确认', '只稿不启用', 'enabled=0/6', 'formal_pass=0',
          '未核实', '第 1 批', 'C11', 'C13', '纸面 0/30']:
    checks.append((f'doc {k}', k in r))

# 未启用校验: 签字栏两项均未勾选、无已勾选项
unchecked = r.count('- [ ] C12') + r.count('- [ ] C14')
checked = r.count('- [x]') + r.count('- [X]')
checks.append((f'unsigned_boxes={unchecked}/2', unchecked == 2))
checks.append((f'checked_boxes={checked}', checked == 0))
checks.append(('enabled=0/6 stated', 'enabled=0/6' in r))

n_pass = 0
for label, ok in checks:
    n_pass += ok
    print(label, 'PASS' if ok else 'FAIL')
print(f'SUMMARY checks={len(checks)} PASS={n_pass} FAIL={len(checks) - n_pass}')
print('enabled=0/6 formal_pass=0 paper=0/30 formal_ledger_written=0 draft_only=1')
print('RESULT', 'PASS' if n_pass == len(checks) else 'FAIL')
sys.exit(0 if n_pass == len(checks) else 1)
