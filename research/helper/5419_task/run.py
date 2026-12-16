#!/usr/bin/env python3
"""5419 本批汇总:5398-5418打勾计数(读本地TODO副本,5418推送后打勾)+过线状态。formal_pass=0。"""
import re
p="/home/hatch/workspace/goals/goal-4/hidden_files/helper-loop/HELPER_TODO_push5417.md"
lines=open(p).read().splitlines()
ticked=[]; pending=[]
for n in range(5398,5419):
    l=[x for x in lines if x.startswith(f"{n}. ")]
    assert len(l)==1, n
    (ticked if "✅" in l[0] else pending).append(n)
print(f"batch 5398-5418 ticked={len(ticked)} {ticked}")
print(f"pending_before_5418_tick={pending} (5418本地完成待父级推送打勾)")
print("formal_pass=0 无新过线候选 62/548/632纸面HOLD 0/30")
print("key: 5404单边滑点0.3%压62至1.3984/632临界0.117%; 5412真换手字段存在548收益集中极端高换手; 5403 R3邻域不稳健; 5418解冻五条件全未满足")
