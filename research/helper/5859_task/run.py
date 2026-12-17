import pathlib
base=pathlib.Path(__file__).resolve().parent.parent
keys={5855:["1.14","4.09","6/7"],5856:["96.20","1.6774","1.0000"],5857:["0.3799","0.3867","0.1107"],5858:["0/30","HOLD"]}
for n,ks in keys.items():
    r=(base/f"{n}_task"/"report.md").read_text()
    assert "formal_pass=0" in r, n
    assert "P2 固定表" in r, n
    for k in ks: assert k in r, (n,k)
    print(n, r.splitlines()[0][:140])
print("5855-5858 all formal_pass=0, no new pass, paper HOLD 0/30 (5858)")
