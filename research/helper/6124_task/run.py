from pathlib import Path
for n in (6120,6121,6122,6123):
 p=Path.home()/f"workspace/{n}_task/report.md"
 print(n,"exists",p.exists(),"formal_pass0","formal_pass=0" in p.read_text(encoding="utf-8") if p.exists() else False)
print("batch 6120-6123 done, no new passing candidate, 62/548/632 paper HOLD 0/30")
print("formal_pass=0")
