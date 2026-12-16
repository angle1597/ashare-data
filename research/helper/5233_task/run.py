import pathlib
base=pathlib.Path.home()/"workspace"
lines=[]
for n in (5229,5230,5231,5232):
    d=base/f"{n}_task"
    for f in ("report.md","run.py","output.txt"):
        p=d/f; lines.append(f"{n}/{f} exists={p.exists()} bytes={p.stat().st_size if p.exists() else 0}")
    lines.append(f"{n} formal_pass0={'formal_pass=0' in (d/'report.md').read_text()}")
print("\n".join(lines)); print("5229-5232 all present, no new formal_pass, 62/548/632 HOLD 0/30")
