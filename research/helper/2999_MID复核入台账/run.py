#!/usr/bin/env python3
"""2999 MID复核入台账: 实读2994 prior报告, 核对锚点, 列MID观察台账字段. 只台账不救活."""
from pathlib import Path
import re, sys

BASE = Path(__file__).resolve().parent
PRIOR = BASE.parent / "prior" / "research_helper_2994_MID一致性台账二复核_report.md"

def main():
    print("2999 MID一致性台账二复核入台账")
    print(f"prior={PRIOR}")
    if not PRIOR.exists():
        print("FAIL prior missing"); sys.exit(1)
    text = PRIOR.read_text(encoding="utf-8")
    print(f"prior_chars={len(text)}")

    # 锚点核对: (名称, 子串)
    anchors = [
        ("结论冲突0", "冲突=0"),
        ("复活BLOCKED结论", "复活=BLOCKED"),
        ("formal_pass0结论", "formal_pass=0"),
        ("2939批12场景", "12场景、违反6/6、合规6/6不触发"),
        ("2959批9场景", "9场景、违反8/8、合规1/1不触发"),
        ("两批一致", "两批计数一致"),
        ("场景性质合成DRYRUN", "合成演练/DRYRUN、不作证据"),
        ("处置只台账不救活", "只台账不救活"),
        ("复活条件未核实", "复活条件未核实"),
        ("试验0规则0", "新增策略试验0、规则0"),
    ]
    ok = True
    for name, s in anchors:
        hit = s in text
        print(f"anchor {name}: {'HIT' if hit else 'MISS'} [{s}]")
        ok = ok and hit

    # 复核表行数: 表格中冲突列为0的行 (8字段)
    rows = [ln for ln in text.splitlines() if ln.startswith("|") and ln.rstrip().endswith("| 0 |")]
    print(f"复核表冲突0行数={len(rows)} (期望8)")
    for r in rows:
        print("  " + r)
    ok = ok and len(rows) == 8

    # 台账字段 (入MID观察台账, 只台账不救活)
    ledger = [
        ("来源项", "2994 MID一致性台账二复核"),
        ("台账类型", "MID观察台账"),
        ("2939批计数", "12场景、违反6/6、合规6/6不触发"),
        ("2959批计数", "9场景、违反8/8、合规1/1不触发"),
        ("字段一致性", "8字段一致"),
        ("冲突", "0"),
        ("复活状态", "BLOCKED"),
        ("场景性质", "合成演练/DRYRUN、不作证据"),
        ("处置", "只台账不救活"),
        ("formal_pass", "0"),
        ("复活条件", "未核实"),
    ]
    print("\nMID观察台账字段:")
    for k, v in ledger:
        print(f"  {k}={v}")

    print("\n试验数: 新增策略试验0、规则0")
    print("纸面only, 不动真钱、不下单; 只写本地文件, 不推送、不改TODO")
    print("RESULT " + ("PASS" if ok else "FAIL"))
    if not ok:
        sys.exit(1)

if __name__ == "__main__":
    main()
