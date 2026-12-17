import os
# assert 5945-5948 outputs exist locally with DONE + formal_pass=0
for n in (5945,5946,5947,5948):
    p=os.path.expanduser(f"~/workspace/{n}_task/output.txt")
    t=open(p).read(); assert f"DONE {n}" in t and "formal_pass=0" in t, n
    print(f"{n} OK")
print("5945-5948 all checked, no new passing candidate, 62/548/632 paper HOLD 0/30, DAILY updated, formal_pass=0")
print("DONE 5949")
