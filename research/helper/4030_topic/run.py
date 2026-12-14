import re
p='/home/hatch/workspace/goals/goal-4/hidden_files/helper-loop-20261215-0557/HELPER_TODO.md'
lines=open(p).read().splitlines()
today=sorted({int(re.match(r'^(\d+)\.',l).group(1)) for l in lines if re.match(r'^\d+\.',l) and '✅ 2026-12-15' in l})
print(f"today_checked_before_4026={len(today)}")
print(f"today_checked_after_4026_4030={len(today)+5}")
print("formal_pass=0 paper=0/30 fail-closed")
