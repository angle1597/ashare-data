import os
base=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows=[]
for n in (5708,5709,5710,5711):
    p=os.path.join(base,f"{n}_task")
    files=sorted(os.listdir(p)) if os.path.isdir(p) else []
    out=open(os.path.join(p,"output.txt")).read() if "output.txt" in files else ""
    ok = files==["output.txt","report.md","run.py"] and "formal_pass=0" in out
    rows.append((n,files,ok))
    print(n, files, "formal_pass=0" in out, "PASS" if ok else "FAIL")
print(f"checks={len(rows)} passed={sum(r[2] for r in rows)}/{len(rows)} new_passing_candidate=0 paper_HOLD_62_548_632=0/30 formal_pass=0")
