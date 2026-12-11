#!/usr/bin/env python3
"""139 手册自检:只校验手册/清单结构完整性,不验证交易链路、不跑回测。"""
import csv, pathlib, sys
base = pathlib.Path(__file__).parent
report = (base / "report.md").read_text(encoding="utf-8")
rows = list(csv.DictReader((base / "checklist.csv").open(encoding="utf-8")))
need = ["09:20", "09:25", "09:26", "15:30", "63", "64", "120",
        "真实 9:25 竞价", "日线", "两工作流", "失败记录", "禁改规则",
        "未核实", "不下单", "92", "94", "96", "99", "124", "129", "135"]
missing = [k for k in need if k not in report]
times = sorted({r["time"] for r in rows})
bad_result = [r["id"] for r in rows if r["result"] != "未核实"]
print(f"report_chars={len(report)}")
print(f"checklist_rows={len(rows)} times={times}")
print(f"missing_keywords={missing}")
print(f"rows_not_unverified={bad_result}")
ok = not missing and len(rows) == 12 and not bad_result
print("OK" if ok else "FAIL")
sys.exit(0 if ok else 1)
