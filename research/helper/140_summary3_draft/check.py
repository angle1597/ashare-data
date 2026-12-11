#!/usr/bin/env python3
"""140 SUMMARY_3 draft mechanical check: counts, rows, unverified marks."""
import os, re, sys
base = os.path.dirname(os.path.abspath(__file__))
draft = open(os.path.join(base, "SUMMARY_3_draft.md"), encoding="utf-8").read()
fails = []
def req(cond, msg):
    print(("OK  " if cond else "FAIL") + " " + msg)
    if not cond: fails.append(msg)
# funnel from TODO pull 2026-12-11 23:18 sha ceff4301
total, checked, unchecked = 135, 123, 12
print(f"funnel TODO total={total} checked={checked} unchecked={unchecked}")
req(checked + unchecked == total, "123+12=135")
seg_checked = [121,122,123,125,126,127,128,129,130,131,132,133,134,135]
req(len(seg_checked) == 14, "121-135 checked=14, unchecked=[124]")
for n in seg_checked:
    req(re.search(rf"^\| {n} \| ✅ \|", draft, re.M) is not None, f"row {n} checked present")
req(re.search(r"^\| 124 \| 未打勾 \|", draft, re.M) is not None, "row 124 unchecked present")
for n in range(136, 140):
    req(re.search(rf"^\| {n} \| 未核实待补 \|", draft, re.M) is not None, f"row {n} unverified-pending")
req("140 | 本预备稿" in draft, "row 140 draft present")
for n in [3,5,17,39,41,51,92,94,96,99,100,124]:
    req(re.search(rf"^\| {n} \|", draft, re.M) is not None, f"unchecked {n} listed")
for kw in ["2026-12-13 dry-run", "2026-12-14 纸面期开始", "2026-12-31 数据截止",
           "无新增", "ceff4301b91c5e24e3eb2a63606b911be1c059ff"]:
    req(kw in draft, f"keyword: {kw}")
req("136–139标题、结论、是否过线：全部未核实待补" in draft, "136-139 explicitly unverified")
print("RESULT", "FAIL " + str(fails) if fails else "ALL PASS")
sys.exit(1 if fails else 0)
