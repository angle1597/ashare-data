#!/usr/bin/env python3
"""5737 summary check: verify 5733-5736 artifacts exist locally, formal_pass=0."""
import pathlib
root=pathlib.Path.home()/"workspace"
items={5733:"40/40",5734:"17/17",5735:"7/7",5736:"13/13+neg6/6"}
ok=0; tot=0
for n,c in items.items():
    for f in ("report.md","run.py","output.txt"):
        tot+=1; p=root/f"{n}_task"/f; e=p.exists() and p.stat().st_size>0; ok+=e
        print(f"{n} {f} exists={e} bytes={p.stat().st_size if p.exists() else 0}")
    tot+=1; fp="formal_pass=0" in (root/f"{n}_task"/"report.md").read_text(errors="ignore"); ok+=fp
    print(f"{n} formal_pass0={fp} checks={c}")
print(f"summary_checks={ok}/{tot}")
print("new_passing_candidate=none paper_62_548_632=HOLD_0/30 formal_pass=0")
assert ok==tot
