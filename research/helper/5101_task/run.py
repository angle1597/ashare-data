import os, re
base=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for n in [5097,5098,5099,5100]:
    d=os.path.join(base,f"{n}_task")
    for f in ["report.md","run.py","output.txt"]:
        p=os.path.join(d,f); print(n,f,os.path.exists(p),os.path.getsize(p) if os.path.exists(p) else 0)
    rep=open(os.path.join(d,"report.md"),encoding="utf-8").read()
    print(n,"formal_pass=0" in rep, "P2固定表" in rep)
print("new_passing_candidates=0")
print("paper_62_548_632=HOLD 0/30 (沿前批,本批未变)")
