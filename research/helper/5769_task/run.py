import os
base=os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-loop")
c=t=0
for n in range(5765,5769):
 for f in ["report.md","run.py","output.txt"]:
  p=f"{base}/{n}_task/{f}"; t+=1; ok=os.path.isfile(p) and os.path.getsize(p)>0; c+=ok; print(n,f,ok,os.path.getsize(p) if ok else 0)
print(f"summary_checks={c}/{t}"); print("new_passing_candidate=none paper_62_548_632=HOLD_0/30 formal_pass=0")
