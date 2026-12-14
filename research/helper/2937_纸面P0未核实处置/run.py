#!/usr/bin/env python3
"""2937 mechanical self-check: 3 items present, all unverified, formal_pass=0.
Reads report.md next to this script; no network, no writes."""
import pathlib, re, sys

report = pathlib.Path(__file__).with_name("report.md").read_text(encoding="utf-8")

items = ["B1", "V1", "V2"]
checks = {}

# 1) 3 items each have a section heading with status 未核实
for it in items:
    checks[f"{it}_section_unverified"] = bool(
        re.search(rf"^### {it} .*状态：未核实", report, re.M)
    )
checks["items_count_3"] = sum(checks[f"{it}_section_unverified"] for it in items) == 3

# 2) each item lists reason / prerequisite / criterion / fail disposition
for it in items:
    sec = re.search(rf"^### {it} .*?(?=^### |^## )", report, re.M | re.S)
    body = sec.group(0) if sec else ""
    for key in ["未核实原因", "补跑前置", "补跑判定线", "不通过处置"]:
        checks[f"{it}_{key}"] = key in body

# 3) summary table rows all 未核实, none claimed passed
for it in items:
    row = re.search(rf"^\| {it} \|.*$", report, re.M)
    checks[f"{it}_summary_unverified"] = bool(row) and "未核实" in row.group(0)

# 4) explicit no-pass claim + formal_pass=0, and no formal_pass>=1 anywhere
checks["explicit_still_unverified"] = "3项仍未核实" in report
checks["explicit_no_pass_claim"] = "不宣称通过" in report
checks["formal_pass_0"] = "formal_pass=0" in report
checks["no_formal_pass_positive"] = not re.search(r"formal_pass=[1-9]", report)

# 5) P2 fixed table present with 2937 column
checks["p2_table"] = "## P2固定表（非回测）" in report and "| 项目 | 2937 |" in report

for k, v in checks.items():
    print(f"{k}={v}")
ok = all(checks.values())
print(f"items=3 all_unverified={checks['items_count_3']} formal_pass=0")
print(f"CHECKS {sum(checks.values())}/{len(checks)} all_true={ok}")
sys.exit(0 if ok else 1)
