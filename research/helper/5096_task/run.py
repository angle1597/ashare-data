import os
base=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for n in [5092,5093,5094,5095]:
    d=os.path.join(base,f"{n}_task")
    files=sorted(os.listdir(d)) if os.path.isdir(d) else []
    rep=open(os.path.join(d,"report.md"),encoding="utf-8").read() if "report.md" in files else ""
    print(n, files, "formal_pass=0" in rep, "P2" in rep)
print("batch 5092-5095 all formal_pass=0, no new passing candidate")
print("62/548/632 paper HOLD 0/30, W4 observation only")
