import pathlib
base=pathlib.Path(__file__).parent.parent
for n in range(4978,4982):
    for f in ("report.md","run.py","output.txt"):
        p=base/str(n)/f
        print(n,f,p.stat().st_size,"exists="+str(p.exists()))
print("formal_pass=0 no_new_candidate=1 paper_62_548_632=0/30")
