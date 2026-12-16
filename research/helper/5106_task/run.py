import os
base=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for n in (5102,5103,5104,5105):
    for f in ("report.md","run.py","output.txt"):
        p=os.path.join(base,f"{n}_task",f)
        print(n,f,os.path.getsize(p) if os.path.exists(p) else "MISSING")
print("batch=5102-5105 all formal_pass=0, no new passing candidate")
print("candidates 62/548/632 paper HOLD 0/30, W4 observation, unchanged")
print("formal_pass=0 DONE")
