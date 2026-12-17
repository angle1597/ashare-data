# 5824 summary: assert sub-reports exist and contain anchors
import pathlib
base=pathlib.Path.home()/"workspace"
checks={5820:"96.30",5821:"0.9927",5822:"113",5823:"0/30"}
for n,s in checks.items():
    t=(base/f"{n}_task"/"report.md").read_text()
    assert s in t, (n,s)
    assert "formal_pass=0" in t
    assert (base/f"{n}_task"/"output.txt").stat().st_size>0
    print(n,"ok",s)
print("5820-5823 all done, no new formal pass, paper HOLD 0/30")
