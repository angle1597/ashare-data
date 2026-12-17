import pathlib
base=pathlib.Path.home()/"workspace"
checks={5835:"98.20",5836:"87.60",5837:"74.60",5838:"1.7616"}
for n,s in checks.items():
    t=(base/f"{n}_task"/"report.md").read_text(); assert s in t and "formal_pass=0" in t
    assert (base/f"{n}_task"/"output.txt").stat().st_size>0
    print(n,"ok",s)
print("5835-5838 all done, no new formal pass, paper HOLD 0/30")
