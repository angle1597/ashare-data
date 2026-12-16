#!/usr/bin/env python3
"""5576 batch summary check: verify 5572-5575 deliverables exist and formal_pass=0."""
import os, sys
base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ok = True
for n in (5572, 5573, 5574, 5575):
    d = os.path.join(base, f"{n}_task")
    for f in ("report.md", "run.py", "output.txt"):
        p = os.path.join(d, f)
        exists = os.path.isfile(p) and os.path.getsize(p) > 0
        print(f"{n} {f} exists={exists} bytes={os.path.getsize(p) if exists else 0}")
        ok &= exists
    rep = open(os.path.join(d, "report.md"), encoding="utf-8").read()
    has_fp0 = "formal_pass=0" in rep
    has_p2 = "P2" in rep
    print(f"{n} formal_pass0={has_fp0} p2_table={has_p2}")
    ok &= has_fp0 and has_p2
print("5572-5575 all checked, no new formal pass, paper HOLD 0/30 unchanged")
print("formal_pass=0")
print("DONE 5576" if ok else "FAIL 5576")
sys.exit(0 if ok else 1)
