#!/usr/bin/env python3
"""4832 本批汇总: 核4828-4831文件存在与结论行, 无新回测。"""
import pathlib
base=pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/helper-0617-1216"
for n in (4828,4829,4830,4831):
    d=base/f"{n}_item"
    print(n, {f:(d/f).stat().st_size if (d/f).exists() else 0 for f in ("report.md","run.py","output.txt")})
    out=(d/"output.txt").read_text(errors='ignore')
    print(" formal_pass0=", "formal_pass=0" in out)
print("4689_4703_4828=PENDING_0900_0925_WINDOW ledger_rows=0")
print("passing_candidates_new=0 paper_62_548_632=0/30_each")
print("formal_pass=0")
