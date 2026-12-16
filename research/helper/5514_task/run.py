import pathlib
base=pathlib.Path(__file__).resolve().parent.parent
for n in range(5510,5514):
    for f in ("report.md","run.py","output.txt"):
        p=base/f"{n}_task"/f
        assert p.exists() and p.stat().st_size>0, p
        print(n,f,p.stat().st_size)
print("5510-5513 files ok, no new pass, 62/548/632 paper HOLD 0/30, formal_pass=0")
