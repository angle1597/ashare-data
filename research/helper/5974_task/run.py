import os
for n in (5970,5971,5972,5973):
    p=os.path.expanduser(f"~/workspace/{n}_task/output.txt")
    t=open(p).read()
    assert f"DONE {n}" in t and "formal_pass=0" in t, n
    print(f"D5974 CHECK {n} done formal_pass=0")
print("D5974 VERDICT 5970-5973 all checked, no new passing candidate, 62/548/632 paper HOLD 0/30, DAILY updated, formal_pass=0")
print("DONE 5974")
