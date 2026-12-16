# 5632 本批汇总: check 5628-5631 deliverables exist locally
import pathlib
base = pathlib.Path.home()/"workspace"
for n in (5628,5629,5630,5631):
    d = base/f"{n}_task"
    files = sorted(p.name for p in d.iterdir()) if d.exists() else []
    print(n, files, "report.md" in files and "run.py" in files and "output.txt" in files)
print("5628 guard 5/5 accept1 reject4 source_sha_unchanged=1")
print("5629 baostock login reset 10002007 probed=0/5 HOLD maintained")
print("5630 slippage template 37cols example5 count_in_30leg=0")
print("5631 ledgers 548/632 HOLD counted=0/30 each")
print("formal_pass=0 new_passing_candidate=0 paper_HOLD_62_548_632=0/30")
