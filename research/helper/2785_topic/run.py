#!/usr/bin/env python3
"""2785 DAILY夜间八更: count today's ticks in HELPER_TODO.md (repo layout ../../HELPER_TODO.md)."""
import os, re
cands=[os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','HELPER_TODO.md'),
       os.path.expanduser('~/workspace/goals/goal-4/hidden_files/helper-2057-1214/HELPER_TODO.md')]
path=next((p for p in cands if os.path.exists(p)),None)
print('todo_path',path)
if path:
    lines=open(path,encoding='utf-8').read().splitlines()
    today={int(m.group(1)) for l in lines if (m:=re.match(r'^(\d+)\..*✅ 2026-12-14',l))}
    print('today_ticked_unique_before_2781_2785_tick',len(today),'max',max(today) if today else None)
    print('projected_after_EH_batch',len(today)+5)
print('formal_pass=0 paper=0/30 fail_closed=HALT')
print('2781量比中层两半同过仅事后分层未校正 formal_pass=0; 2782/2783/2784无一层两半同过')
