import pathlib
base=pathlib.Path.home()/"workspace"
checks={5840:"11.33",5841:"1.2325",5842:"1.4322",5843:"0/30"}
for n,s in checks.items():
    t=(base/f"{n}_task"/"report.md").read_text(); assert s in t and "formal_pass=0" in t
    assert (base/f"{n}_task"/"output.txt").stat().st_size>0
    print(n,"ok",s)
print("5840-5843 all done, no new formal pass, paper HOLD 0/30")
