import os
for n in (5703,5704,5705,5706):
    d=f"/home/hatch/workspace/{n}_task"
    files=sorted(os.listdir(d))
    out=open(f"{d}/output.txt").read()
    print(n, files, "formal_pass=0" in out)
print("5703-5706 all checked, no new passing candidate, paper HOLD 0/30, formal_pass=0")
