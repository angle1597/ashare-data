import re
todo=open('/home/hatch/workspace/goals/goal-4/hidden_files/helper-loop-20261215-0557/HELPER_TODO.md').read().splitlines()
today=[l for l in todo if re.match(r'^\d+\.',l) and '✅ 2026-12-15' in l]
nums=sorted({int(re.match(r'^(\d+)\.',l).group(1)) for l in today})
print(f"today_checked_before_4021={len(nums)} range={nums[0]}-{nums[-1]}")
print(f"today_checked_after_4021_4025={len(nums)+5}")
for n in range(4016,4021):
    l=[x for x in todo if x.startswith(f'{n}.')][0]
    print(n, 'checked' if '✅' in l else 'UNCHECKED')
print("formal_pass=0")
print("paper=0/30 fail-closed isST missing")
