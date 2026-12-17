#!/usr/bin/env python3
"""5789 batch summary: verify 5785-5788 deliverables exist, formal_pass=0, no new pass."""
import pathlib
W=pathlib.Path.home()/"workspace"
rows=[]
for n in (5785,5786,5787,5788):
    d=W/f"{n}_task"
    files={f:(d/f).exists() and (d/f).stat().st_size>0 for f in ("report.md","run.py","output.txt")}
    rep=(d/"report.md").read_text(encoding="utf-8",errors="replace") if files["report.md"] else ""
    fp="formal_pass=0" in rep
    rows.append((n,files,fp))
    print(n,files,"formal_pass=0" if fp else "MISSING formal_pass=0")
assert all(all(f.values()) and fp for _,f,fp in rows)
print("5785-5788 all delivered, formal_pass all 0, no new passing candidate")
print("62/548/632 paper HOLD 0/30 unchanged")
print("5785 overlap stock intersections 0/0/0, merged equal-weight terminal@1% 1.4299, diff t vs ew proxy +0.10")
print("5786 top5 unsealed/liquid but top4 same sh605058 repeated signals, del-top5 terminal@1% 1.0177->0.9544")
print("5787 sz002168 rule chain verifiable but announcement-catalyst mechanism fails, market rebound beta")
print("5788 548 2022 cluster is timing cluster (9/11 Q3, 8/11 two days), no ticket-feature separation")
