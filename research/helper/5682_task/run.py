import pathlib,hashlib
base=pathlib.Path(__file__).resolve().parent.parent
for n in (5678,5679,5680,5681):
    d=base/f"{n}_task"
    for f in ("report.md","run.py","output.txt"):
        p=d/f; assert p.exists() and p.stat().st_size>0,(n,f)
    print(n,"three_files_ok","report_sha="+hashlib.sha256((d/"report.md").read_bytes()).hexdigest()[:12])
print("5682 summary formal_pass=0 paper=0/30 HOLD=maintained")
