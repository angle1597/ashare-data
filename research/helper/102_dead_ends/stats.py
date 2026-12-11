#!/usr/bin/env python3
"""102 dead-ends statistics: count DEAD_ENDS rows by section, check fields,
and print the HELPER_TODO falsification funnel. No backtest, no new numbers.
Usage: python research/helper/102_dead_ends/stats.py [DEAD_ENDS.md] [HELPER_TODO.md]
"""
import re, sys, collections, pathlib
dead = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "research/helper/DEAD_ENDS.md")
todo = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else "research/HELPER_TODO.md")
rows, section, sec_count = [], None, collections.Counter()
for line in dead.read_text(encoding="utf-8").splitlines():
    if line.startswith("## ") and "使用规则" not in line:
        section = line[3:].strip()
    m = re.match(r"\| (D\d+) \| (.+?) \| (.+?) \| (.+?) \| (.+?) \|", line)
    if m:
        rows.append(m.groups()); sec_count[section] += 1
ids = [r[0] for r in rows]
assert len(ids) == len(set(ids)), "duplicate D id"
assert all(all(c.strip() for c in r) for r in rows), "empty field in a row"
print(f"DEAD_ENDS rows: {len(rows)}  ids {ids[0]}..{ids[-1]}")
for s, c in sec_count.items():
    print(f"  {s}: {c}")
print("rows mentioning 未核实:", sum("未核实" in r[2] for r in rows))
print("rows with retest condition != 无:", sum(not r[4].startswith("无") for r in rows))
if todo.exists():
    lines = todo.read_text(encoding="utf-8").splitlines()
    done = [l for l in lines if "✅" in l]
    fals = [l for l in done if "证伪" in l]
    obs = [l for l in done if "观察" in l]
    blocked = [l for l in lines if "卡点" in l and "✅" not in l]
    print(f"HELPER_TODO funnel: checked lines={len(done)} containing 证伪={len(fals)} "
          f"containing 观察={len(obs)} blocked lines={len(blocked)}")
    print("(funnel counts lines, not directions; DEAD_ENDS merges duplicates "
          "and splits mixed tickets, so counts differ by design)")
else:
    print("HELPER_TODO not found, funnel skipped (未核实)")
