import pathlib
base=pathlib.Path(__file__).resolve().parent.parent
for n in (5850,5851,5852,5853):
    r=(base/f"{n}_task"/"report.md").read_text()
    assert "formal_pass=0" in r, n
    assert "P2 固定表" in r, n
    print(n, r.splitlines()[0][:140])
print("5850-5853 all formal_pass=0, no new pass, paper HOLD 0/30 (5853)")
