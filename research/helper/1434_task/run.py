#!/usr/bin/env python3
"""1434 DAILY_2026-12-13 increment six: verify 1429-1433 merged into prewrite.
Paper only. Checks the DAILY file (repo layout ../../DAILY_2026-12-13.md or
local ../DAILY_2026-12-13.md) contains each item line and the 1434 pending
section; no new backtest, no parameters."""
import os, sys
here = os.path.dirname(os.path.abspath(__file__))
cands = [os.path.join(here, "..", "DAILY_2026-12-13.md"),
         os.path.join(here, "..", "..", "DAILY_2026-12-13.md")]
path = next((c for c in cands if os.path.exists(c)), None)
if path is None:
    print("DAILY1434 file=missing merged=0/5 formal_pass=0 unverified")
    sys.exit(0)
txt = open(path, encoding="utf-8").read()
items = ["1429", "1430", "1431", "1432", "1433"]
checks = []
for i in items:
    ok = f"**{i}**" in txt and f"({i}_task)" in txt
    checks.append(ok)
    print(f"ITEM1434 {i} merged={int(ok)}")
pending = "22:00 终版待填项（1434 更新）" in txt
zero = "正式过线候选仍为 0" in txt
print(f"PENDING1434 section={int(pending)} formal_pass_zero_stated={int(zero)}")
print(f"SUMMARY1434 merged={sum(checks)}/5 pending={int(pending)} formal_pass=0 checks={sum(checks)+int(pending)+int(zero)}/7")
print("NOTE1434 prewrite only, 22:00 final pending; no passing candidate")
