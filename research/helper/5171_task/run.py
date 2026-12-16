import os
base=os.path.dirname(os.path.abspath(__file__))
for n in range(5167,5171):
    for f in ("report.md","run.py","output.txt"):
        p=os.path.join(base,"..",f"{n}_task",f)
        assert os.path.getsize(p)>0,p
    assert "formal_pass=0" in open(os.path.join(base,"..",f"{n}_task","report.md")).read()
print("5171 summary OK 5167-5170 formal_pass=0 no_new_pass paper_HOLD_0/30")
