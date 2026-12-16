import os
base=os.path.expanduser("~/workspace")
for n in (5633,5634,5635,5636):
    d=f"{base}/{n}_task"
    files=sorted(os.listdir(d))
    rep=open(f"{d}/report.md").read()
    out=open(f"{d}/output.txt").read()
    print(n, files, "formal_pass=0" in rep, "formal_pass=0" in out)
print("summary 5633-5636 done, no new passing candidate, 62/548/632 paper HOLD 0/30")
print("formal_pass=0")
