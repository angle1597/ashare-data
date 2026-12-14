#!/usr/bin/env python3
"""2780 DAILY夜间七更: count checked items in local HELPER_TODO copy, formal_pass=0."""
import re
p='/home/hatch/workspace/goals/goal-4/hidden_files/helper-2047-1214/HELPER_TODO.md'
lines=open(p,encoding='utf-8').read().splitlines()
today=set(); unchecked=[]
for l in lines:
 m=re.match(r'^(\d+)\.\s',l)
 if not m: continue
 n=int(m.group(1))
 if '✅ 2026-12-14' in l: today.add(n)
 if '✅' not in l: unchecked.append(n)
print(f"today_checked_unique_to2775={len(today)} max={max(today)}")
print(f"unchecked={unchecked}")
print("batch2776_2779 formal_pass=0 each, layers_both_halves_5of5=[] each (see outputs)")
print("formal_pass=0")
