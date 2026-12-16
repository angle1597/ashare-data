import pathlib,hashlib
base=pathlib.Path(__file__).resolve().parent.parent
for n in (5683,5684,5685,5686):
    d=base/f"{n}_task"
    for f in ("report.md","run.py","output.txt"):
        p=d/f; assert p.exists() and p.stat().st_size>0,(n,f)
    print(n,"three_files_ok","report_sha="+hashlib.sha256((d/"report.md").read_bytes()).hexdigest()[:12])
print("5687 summary formal_pass=0 paper=0/30 HOLD=maintained")
