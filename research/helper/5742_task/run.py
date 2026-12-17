import os
base=os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-loop")
items={5738:"23/23",5739:"35/35",5740:"23/23",5741:"19/19+neg6/6"}
checks=0; total=0
for n,c in items.items():
    for f in ["report.md","run.py","output.txt"]:
        p=f"{base}/{n}_task/{f}"; total+=1; ok=os.path.isfile(p) and os.path.getsize(p)>0
        checks+=ok; print(f"{n} {f} exists={ok} bytes={os.path.getsize(p) if ok else 0}")
    txt=open(f"{base}/{n}_task/report.md",encoding="utf-8").read()
    total+=1; ok="formal_pass=0" in txt; checks+=ok; print(f"{n} formal_pass0={ok} checks={c}")
print(f"summary_checks={checks}/{total}")
print("new_passing_candidate=none paper_62_548_632=HOLD_0/30 formal_pass=0")
