# 5829 summary: assert sub-reports exist and contain anchors
import pathlib
base=pathlib.Path.home()/"workspace"
checks={5825:"96.30",5826:"1.0005",5827:"formal_pass=0",5828:"0/30"}
for n,s in checks.items():
    t=(base/f"{n}_task"/"report.md").read_text()
    assert s in t, (n,s)
    assert "formal_pass=0" in t
    assert (base/f"{n}_task"/"output.txt").stat().st_size>0
    assert (base/f"{n}_task"/"run.py").stat().st_size>0
    print(n,"ok",s)
print("5825-5828 all done, no new formal pass, paper HOLD 0/30")
