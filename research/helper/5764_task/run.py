import os
base=os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-loop")
checks=total=0
for n in range(5743,5764):
    for f in ["report.md","run.py","output.txt"]:
        p=f"{base}/{n}_task/{f}"; total+=1; ok=os.path.isfile(p) and os.path.getsize(p)>0; checks+=ok
        print(n,f,ok,os.path.getsize(p) if ok else 0)
print(f"summary_checks={checks}/{total}")
print("new_passing_candidate=none paper_62_548_632=HOLD_0/30 formal_pass=0")
