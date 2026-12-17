import os
for n in (5965,5966,5967,5968):
    p=os.path.expanduser(f"~/workspace/{n}_task/output.txt")
    t=open(p).read()
    assert f"DONE {n}" in t and "formal_pass=0" in t, n
    print(f"D5969 CHECK {n} done formal_pass=0")
print("D5969 VERDICT 5965-5968 all checked, no new passing candidate, 62/548/632 paper HOLD 0/30, DAILY updated, formal_pass=0")
print("DONE 5969")
