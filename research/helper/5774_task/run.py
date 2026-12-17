import pathlib
base=pathlib.Path(__file__).resolve().parent.parent
checks=[]
for n in (5770,5771,5772,5773):
    for f in ("report.md","run.py","output.txt"):
        p=base/f"{n}_task"/f
        ok=p.exists() and p.stat().st_size>0
        checks.append(ok)
        print(n,f,ok,p.stat().st_size if p.exists() else 0)
# key numbers present in reports
keys={5770:["2.1157","1.2482","formal_pass=0"],5771:["2.7307","formal_pass=0"],5772:["69.50","formal_pass=0"],5773:["0/30","formal_pass=0"]}
for n,ks in keys.items():
    t=(base/f"{n}_task"/"report.md").read_text()
    for k in ks:
        ok=k in t; checks.append(ok); print(n,"key",k,ok)
print(f"summary_checks={sum(checks)}/{len(checks)}")
print("new_passing_candidate=none paper_62_548_632=HOLD_0/30 formal_pass=0")
assert all(checks)
