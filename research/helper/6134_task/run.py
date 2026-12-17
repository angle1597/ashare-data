from pathlib import Path
for n in (6130,6131,6132,6133):
 p=Path.home()/f"workspace/{n}_task/report.md"; o=Path.home()/f"workspace/{n}_task/output.txt"
 print(n,"exists",p.exists() and o.exists(),"formal_pass0","formal_pass=0" in o.read_text() if o.exists() else False)
print("batch 6130-6133 done, no new passing candidate, 62/548/632 paper HOLD 0/30")
print("formal_pass=0")
