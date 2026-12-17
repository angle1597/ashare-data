from pathlib import Path
for n in range(6100,6104):
 p=Path.home()/f"workspace/{n}_task/output.txt"
 print(n,"exists",p.exists(),"formal_pass0","formal_pass=0" in p.read_text() if p.exists() else False)
print("batch 6100-6103 done, no new passing candidate, 62/548/632 paper HOLD 0/30")
print("formal_pass=0")
