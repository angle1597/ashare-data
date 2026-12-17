import pathlib
base=pathlib.Path(__file__).resolve().parent.parent
for n in (5845,5846,5847,5848):
    r=(base/f"{n}_task"/"report.md").read_text()
    assert "formal_pass=0" in r, n
    print(n, r.splitlines()[0][:120])
print("5845-5848 all formal_pass=0, no new pass, paper HOLD 0/30 (5848/5843)")
