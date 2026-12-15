# 4560: verify 4541-4559 checked in local HELPER_TODO copy and DAILY contains sections
import re
todo=open("../HELPER_TODO_latest4.md",encoding="utf-8").read()
for n in range(4541,4560):
    m=re.search(rf"^{n}\..*$",todo,re.M)
    print(n, "checked" if m and "✅" in m.group(0) else "UNCHECKED")
daily=open("DAILY_2026-12-15.md",encoding="utf-8").read()
print("DAILY bytes",len(daily.encode()),"has_4546_4559","4546-4559" in daily)
print("formal_pass=0")
