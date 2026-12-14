import re, pathlib
todo = pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/helper-loop/HELPER_TODO_20261215_0007.md"
text = todo.read_text()
lines = text.splitlines()
def ticked(date):
    s=set()
    for ln in lines:
        m=re.match(r"^(\d+)\.",ln)
        if m and f"✅ {date}" in ln: s.add(int(m.group(1)))
    return s
t14, t15 = ticked("2026-12-14"), ticked("2026-12-15")
print(f"ticked_2026-12-14_unique={len(t14)} range={min(t14)}-{max(t14)}")
print(f"ticked_2026-12-15_before_2910_batch={len(t15)} {sorted(t15)}")
print(f"batch_2906_2909_delivered=4 formal_pass=0 paper=0/30")
print("2906 TO断供止12-08 BLOCKED; 2907 MID靠2025(95.98%)剔后全1/5奇1/5降级; 2908 P0=3/P1=13/P2=32; 2909 躲跌门关占83.3%")
print("OK")
