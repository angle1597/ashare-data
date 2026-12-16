#!/usr/bin/env python3
"""5672 汇总验收:5668-5671 三文件齐 + formal_pass=0 字样。只读。"""
import pathlib
base = pathlib.Path.home() / "workspace"
ok = True
for n in (5668, 5669, 5670, 5671):
    for f in ("report.md", "run.py", "output.txt"):
        p = base / f"{n}_task" / f
        exists = p.is_file() and p.stat().st_size > 0
        print(n, f, "OK" if exists else "MISSING", p.stat().st_size if exists else 0)
        ok &= exists
    rep = (base / f"{n}_task" / "report.md").read_text()
    has = "formal_pass=0" in rep
    print(n, "formal_pass=0", "OK" if has else "MISSING")
    ok &= has
print("5672 summary check", "PASS" if ok else "FAIL")
print("formal_pass=0")
