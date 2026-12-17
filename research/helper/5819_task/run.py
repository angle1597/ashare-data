# 5819 summary: assert sub-reports exist and contain anchors
import pathlib
base=pathlib.Path.home()/"workspace"
checks={5815:"1.6427",5816:"formal_pass=0",5817:"67.80",5818:"0/30"}
for n,s in checks.items():
    t=(base/f"{n}_task"/"report.md").read_text()
    assert s in t, (n,s)
    assert (base/f"{n}_task"/"output.txt").stat().st_size>0
    print(n,"ok",s)
print("5815-5818 all done, no new formal pass, paper HOLD 0/30")
