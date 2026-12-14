#!/usr/bin/env python3
"""2790 DAILY夜间九更: count today's ticks in HELPER_TODO.md (repo layout ../../HELPER_TODO.md)."""
import os, re
cands=[os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','HELPER_TODO.md'),
       os.path.expanduser('~/workspace/goals/goal-4/hidden_files/helper-2107-1214/HELPER_TODO.md')]
path=next((p for p in cands if os.path.exists(p)),None)
print('todo_path',path)
if path:
    lines=open(path,encoding='utf-8').read().splitlines()
    today={int(m.group(1)) for l in lines if (m:=re.match(r'^(\d+)\..*✅ 2026-12-14',l))}
    print('today_ticked_unique_before_2786_2790_tick',len(today),'max',max(today) if today else None)
    print('projected_after_EI_batch',len(today)+5)
print('formal_pass=0 paper=0/30 fail_closed=HALT')
print('2786 U形无层两半同过; 2787低波动5/5两半各4/5; 2788额比中层奇半1/5; 2789深主板两半同过仅事后拆分 formal_pass=0')
