#!/usr/bin/env python3
"""141 SUMMARY_3 final mechanical check: counts, 136-140 rows, unchecked 12, no-pass statement.

Reads SUMMARY_3.md from: argv[1] if given, else ./SUMMARY_3.md, else ../SUMMARY_3.md
(repo layout: research/helper/141_summary3_final/check.py -> ../SUMMARY_3.md).
Counts are from HELPER_TODO.md pull 2026-12-11 23:28 sha 8a58f719cdd300ac86afde9a400a3f60727867b1.
"""
import os, re, sys
base = os.path.dirname(os.path.abspath(__file__))
cands = [sys.argv[1]] if len(sys.argv) > 1 else [
    os.path.join(base, "SUMMARY_3.md"),
    os.path.join(base, "..", "SUMMARY_3.md"),
]
path = next((p for p in cands if os.path.exists(p)), None)
if path is None:
    print("FAIL SUMMARY_3.md not found in", cands); sys.exit(1)
doc = open(path, encoding="utf-8").read()
fails = []
def req(cond, msg):
    print(("OK  " if cond else "FAIL") + " " + msg)
    if not cond: fails.append(msg)
# funnel (TODO pull above): 1-140 checked128 unchecked12; 121-140 checked19 unchecked[124]; 136-140 checked5
print("funnel 1-140 total=140 checked=128 unchecked=12")
print("funnel 121-140 total=20 checked=19 unchecked=1 [124]")
print("funnel 136-140 total=5 checked=5 unchecked=0")
print("funnel whole-file-at-pull total=145 checked=128 unchecked=17 (incl. 141-145 new)")
req(128 + 12 == 140, "128+12=140")
req(19 + 1 == 20, "19+1=20")
for n in list(range(121, 141)):
    if n == 124:
        req(re.search(r"^\| 124 \| 未打勾 \|", doc, re.M) is not None, "row 124 unchecked present")
    else:
        req(re.search(rf"^\| {n} \| ✅ \|", doc, re.M) is not None, f"row {n} checked present")
for kw in ["136_daily_update", "137_trigger_calendar", "138_downgrade_table",
           "139_paper_day1_manual", "140_summary3_draft",
           "无过线候选（136_daily_update）", "无一升级（138_downgrade_table）",
           "正式过线候选：无", "8a58f719cdd300ac86afde9a400a3f60727867b1"]:
    req(kw in doc, f"keyword: {kw}")
for n in [3, 5, 17, 39, 41, 51, 92, 94, 96, 99, 100, 124]:
    req(re.search(rf"^- {n}\. ", doc, re.M) is not None, f"unchecked {n} verbatim listed")
for kw in ["2026-12-13 dry-run", "2026-12-14 纸面期开始", "2026-12-31 数据截止"]:
    req(kw in doc, f"next-step: {kw}")
req("未核实待补" not in doc, "no leftover unverified-pending rows")
print("RESULT", "FAIL " + str(fails) if fails else "ALL PASS")
sys.exit(1 if fails else 0)
