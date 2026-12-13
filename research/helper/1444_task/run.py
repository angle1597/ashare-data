#!/usr/bin/env python3
"""1444 DAILY_2026-12-13 increment eight: verify 1435-1439 merged.
Paper only. Checks the new 1444 section only (old 1439 section still lists
1435-1438 as pending historically): five items merged with key figures,
formal pass count still 0, 1440-1443 pending, 22:00 pending section present.
No new backtest, no parameters."""
import os, sys
here = os.path.dirname(os.path.abspath(__file__))
cands = [os.path.join(here, "..", "DAILY_2026-12-13.md"),
         os.path.join(here, "..", "..", "DAILY_2026-12-13.md")]
path = next((c for c in cands if os.path.exists(c)), None)
if path is None:
    print("DAILY1444 file=missing merged=0/5 formal_pass=0 unverified")
    sys.exit(0)
txt = open(path, encoding="utf-8").read()
marker = "## 1435–1439 增量（1444 并入"
sec = txt.split(marker, 1)[1] if marker in txt else ""
keys = {
    "1435": ["0.3054", "0.3365", "(1435_task)"],
    "1436": ["2.0990@0.5%", "2.4272", "(1436_task)"],
    "1437": ["7/7", "15/15", "(1437_task)"],
    "1438": ["955/1440", "+0.0185@0.5%", "(1438_task)"],
    "1439": ["校验7/7", "(1439_task)"],
}
checks = []
for i, ks in keys.items():
    ok = f"**{i}**" in sec and all(k in sec for k in ks) and "无过线" in sec
    checks.append(ok)
    print(f"ITEM1444 {i} merged={int(ok)}")
pending_items = []
for i in ["1440", "1441", "1442", "1443"]:
    ok = f"**{i} 待填（进行中，下一增量并入）**" in sec
    pending_items.append(ok)
    print(f"ITEM1444 {i} pending={int(ok)}")
zero = "正式过线候选仍为 0" in sec
pending = "22:00 终版待填项（1444 更新）" in sec
n_pending_lines = sum(1 for ln in sec.splitlines() if ln[:2] in ("1.", "2.", "3.", "4."))
print(f"PENDING1444 section={int(pending)} pending_lines={n_pending_lines} formal_pass_zero_stated={int(zero)}")
total = sum(checks) + sum(pending_items) + int(zero) + int(pending) + int(n_pending_lines == 4)
print(f"SUMMARY1444 merged={sum(checks)}/5 pending_items={sum(pending_items)}/4 pending={int(pending)} formal_pass=0 checks={total}/12")
print("NOTE1444 prewrite only, 1440-1443 pending next increment, 22:00 final pending; no passing candidate")
