#!/usr/bin/env python3
"""2998 门关复核入台账: 实读2993 prior报告核对锚点, 只台账不回测."""
from pathlib import Path

PRIOR = Path(__file__).resolve().parent.parent / "prior" / "research_helper_2993_门关一致性台账复核_report.md"

# 判据台账字段: (字段名, 入台账值, prior报告锚点子串)
LEDGER = [
    ("组数", "6组", "6组"),
    ("对照点", "5", "对照点5"),
    ("未判定", "1", "未判定1"),
    ("待判定", "1", "待判定1"),
    ("FAIL触发", "4/4", "FAIL4/4"),
    ("冲突", "0", "冲突0"),
    ("真实判定状态", "未发生", "真实判定未发生"),
    ("formal_pass", "0", "formal_pass=0"),
]

def main():
    text = PRIOR.read_text(encoding="utf-8")
    print(f"prior: {PRIOR.name} bytes={len(text.encode('utf-8'))}")
    ok = 0
    for field, value, anchor in LEDGER:
        hit = anchor in text
        ok += hit
        print(f"{field}={value} anchor={anchor!r} hit={hit}")
    print(f"fields_consistent={ok}/{len(LEDGER)}")
    print("冲突=0" if ok == len(LEDGER) else "冲突=未核实(锚点缺失)")
    print("真实判定状态=未发生")
    print("formal_pass=0")
    print("trial=0 rule=0 backtest=none ledger_only=1")
    assert ok == len(LEDGER), "锚点未全命中, 不得入台账为一致"

if __name__ == "__main__":
    main()
