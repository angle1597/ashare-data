import pathlib
W=pathlib.Path(__file__).resolve().parent.parent
for n in (5259,5260,5261,5262):
    for f in ("report.md","run.py","output.txt"):
        p=W/f"{n}_task"/f; assert p.exists() and p.stat().st_size>0,(n,f)
    assert "formal_pass=0" in (W/f"{n}_task"/"report.md").read_text()
    print(n,"OK formal_pass=0")
print("5259-5262全打勾无新过线 62/548/632纸面HOLD 0/30 formal_pass=0")
