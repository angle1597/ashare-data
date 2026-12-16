import os
base=os.path.dirname(os.path.abspath(__file__))
for n in range(5480,5484):
    for f in ("report.md","run.py","output.txt"):
        p=os.path.join(base,"..",f"{n}_task",f)
        # repo layout fallback: sibling dirs; local layout same
        assert os.path.getsize(p)>0,p
        print(n,f,os.path.getsize(p))
print("5480-5483 all present formal_pass=0 no_new_pass paper_HOLD_0/30")
