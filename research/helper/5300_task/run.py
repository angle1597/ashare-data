import os
for n in range(5296,5300):
    for f in ("report.md","run.py","output.txt"):
        p=os.path.expanduser(f"~/workspace/{n}_task/{f}")
        print(n,f,os.path.getsize(p) if os.path.exists(p) else "MISSING")
print("formal_pass=0 no_new_pass=1 paper_HOLD_0of30=1")
