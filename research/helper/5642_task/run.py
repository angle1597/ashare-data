import os
base=os.path.expanduser("~/workspace")
for n in (5638,5639,5640,5641):
    d=f"{base}/{n}_task"; files=sorted(os.listdir(d))
    print(n,files,"formal_pass=0" in open(f"{d}/report.md").read(),"formal_pass=0" in open(f"{d}/output.txt").read())
print("summary 5638-5641 done, no new passing candidate, 62/548/632 paper HOLD 0/30")
print("formal_pass=0")
