# 1001 DAILY夜间终版计数: 输入HELPER_TODO快照(todo_new2.md,含997-1001打勾)
import re,pathlib
base=pathlib.Path(__file__).parent.parent
out=(base/"todo_new2.md").read_text()
nums={int(m.group(1)) for m in re.finditer(r'^(\d+)\. ',out,re.M) if int(m.group(1))<=1001}
checked={int(m.group(1)) for m in re.finditer(r'^(\d+)\. .*✅',out,re.M) if int(m.group(1))<=1001}
today=[int(m.group(1)) for m in re.finditer(r'^(\d+)\. .*✅ 2026-12-12',out,re.M)]
print(f"numbered_le1001={len(nums)} checked={len(checked)} unchecked={sorted(nums-checked)}")
print(f"checked_today_rows={len(today)} formal_pass=0")
