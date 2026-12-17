# 5834 summary: assert sub-reports exist and contain anchors
import pathlib
base=pathlib.Path.home()/"workspace"
checks={5830:"98.40",5831:"50.80",5832:"1.0195",5833:"0/30"}
for n,s in checks.items():
    t=(base/f"{n}_task"/"report.md").read_text()
    assert s in t, (n,s)
    assert "formal_pass=0" in t
    assert (base/f"{n}_task"/"output.txt").stat().st_size>0
    assert (base/f"{n}_task"/"run.py").stat().st_size>0
    print(n,"ok",s)
print("5830-5833 all done, no new formal pass, paper HOLD 0/30")
