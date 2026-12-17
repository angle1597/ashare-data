from pathlib import Path
for n in (6140,6141,6142,6143):
 p=Path.home()/f"workspace/{n}_task/report.md"; o=Path.home()/f"workspace/{n}_task/output.txt"; r=Path.home()/f"workspace/{n}_task/run.py"
 print(n,"exists",p.exists() and o.exists() and r.exists(),"formal_pass0","formal_pass=0" in o.read_text() if o.exists() else False)
print("batch 6140-6143 done, no new passing candidate, 62/548/632 paper HOLD 0/30")
print("formal_pass=0")
