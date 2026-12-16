#!/usr/bin/env python3
"""5086 inventory: 5062-5085 task dirs file existence + formal_pass/conclusion extraction.
Summary item only; no new backtest. formal_pass=0."""
import pathlib, re

BASE = pathlib.Path(__file__).resolve().parent.parent
rows = []
for n in range(5062, 5086):
    d = BASE / f"{n}_task"
    files = sorted(p.name for p in d.iterdir()) if d.exists() else []
    rep = d / "report.md"
    title = concl = ""
    fp = []
    if rep.exists():
        txt = rep.read_text(errors="ignore")
        for line in txt.splitlines():
            if line.startswith("# ") and not title:
                title = line[2:].strip()
            if "结论一句" in line and "|" in line and not concl:
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                concl = cells[1] if len(cells) > 1 else line.strip()
            fp += re.findall(r"formal_pass\s*=\s*(\d)", line)
    rows.append((n, d.exists(), files, title, sorted(set(fp)), concl))
    print(f"{n}: dir={d.exists()} files={files} formal_pass_values={sorted(set(fp))}")
    if title:
        print(f"  title: {title}")
    if concl:
        print(f"  conclusion: {concl[:300]}")

done = [r for r in rows if "report.md" in r[2] and "run.py" in r[2] and "output.txt" in r[2]]
print(f"\ncomplete(report+run+output)={len(done)}/{len(rows)}: {[r[0] for r in done]}")
print(f"incomplete/absent={[r[0] for r in rows if r not in done]}")
print(f"any formal_pass=1 in 5062-5085 reports: {any('1' in r[4] for r in rows)}")
print("formal_pass=0")
