import os
for n in range(5643,5647):
    d=f"/home/hatch/workspace/{n}_task"
    print(n, sorted(os.listdir(d)))
    rep=open(f"{d}/report.md").read()
    print(n,"formal_pass=0" in rep, "P2" in rep, len(rep))
print("5643-5646 done, no passing candidate, 62/548/632 HOLD 0/30, formal_pass=0")
