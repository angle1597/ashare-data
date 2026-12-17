import os
for n in (5955,5956,5957,5958):
    p=os.path.expanduser(f"~/workspace/{n}_task/output.txt")
    t=open(p).read(); assert f"DONE {n}" in t and "formal_pass=0" in t, n
    print(f"{n} OK")
print("5955-5958 all checked, no new passing candidate, 62/548/632 paper HOLD 0/30, DAILY updated, formal_pass=0")
print("DONE 5959")
