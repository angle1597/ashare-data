import pathlib
base=pathlib.Path(__file__).parent.parent
for n in [5648,5649,5650,5651]:
    d=base/f"{n}_task"
    files=sorted(p.name for p in d.iterdir())
    print(n, files, "formal_pass=0" in (d/"report.md").read_text())
print("batch 5648-5651 done, no passing candidate, paper HOLD 0/30, formal_pass=0")
