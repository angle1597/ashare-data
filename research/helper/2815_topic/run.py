#!/usr/bin/env python3
# 2815 DAILY十更计数复核: 读本地fresh TODO计数
import pathlib,re
p=pathlib.Path.home()/'workspace/goals/goal-4/hidden_files/helper-2117-1214/HELPER_TODO_fresh.md'
lines=p.read_text().splitlines()
today=sorted(set(int(re.match(r'(\d+)\.',l).group(1)) for l in lines if re.match(r'\d+\.',l) and '✅ 2026-12-14' in l))
print(f'today_checked_unique={len(today)} max={max(today)}')
print('formal_pass=0 paper=0/30 fail_closed=1')
