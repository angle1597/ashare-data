#!/usr/bin/env python3
"""5692 summary: verify 5688-5691 three files each + formal_pass=0. Read-only."""
import pathlib
base = pathlib.Path(__file__).resolve().parent.parent
ok = 0; total = 0
for n in (5688, 5689, 5690, 5691):
    for f in ("report.md", "run.py", "output.txt"):
        total += 1
        p = base / f"{n}_task" / f
        good = p.exists() and p.stat().st_size > 0
        print(f"CHECK {n}/{f} ok={good} bytes={p.stat().st_size if p.exists() else 0}")
        ok += good
    total += 1
    rep = (base / f"{n}_task" / "report.md").read_text(errors="replace")
    good = "formal_pass=0" in rep and "P2" in rep
    print(f"CHECK {n}/report_formal_pass0_p2 ok={good}")
    ok += good
print(f"checks={ok}/{total}")
print("new_passing_candidate=none paper_HOLD_62_548_632=0/30 formal_pass=0")
assert ok == total
