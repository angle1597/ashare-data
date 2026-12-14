#!/usr/bin/env python3
"""2993 门关一致性台账复核：2988台账字段与2983结论一致性复核，只核对不回测。"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
P2988 = HERE / "../2988_门关一致性台账/report.md"
if not P2988.exists(): P2988 = HERE / "../../helper-20261215-0157/2988_门关一致性台账/report.md"
P2983 = HERE / "../2983_门关台账一致性/report.md"
if not P2983.exists(): P2983 = HERE / "../../helper-0147-1215/2983_门关台账一致性/report.md"

# (字段, 2988台账值, 2983结论值, 2988原文标记, 2983原文标记)
CHECKS = [
    ("组数", "6组", "6组", "6组", "6组"),
    ("对照点", "5点无冲突", "对照点5", "5点无冲突", "对照点5"),
    ("未判定", "1", "1", "未判定 | 1", "未判定1"),
    ("待判定", "1", "1", "待判定 | 1", "待判定1"),
    ("FAIL触发", "4/4", "4/4", "FAIL触发 | 4/4", "FAIL4/4"),
    ("一致冲突", "0", "0", "一致冲突 | 0", "冲突0"),
    ("真实判定状态", "未发生", "未发生", "真实判定状态 | 未发生", "真实判定未发生"),
    ("formal_pass", "0", "0", "formal_pass=0", "formal_pass=0"),
]

def main():
    t2988 = P2988.read_text(encoding="utf-8")
    t2983 = P2983.read_text(encoding="utf-8")
    conflicts = 0
    for field, v2988, v2983, m2988, m2983 in CHECKS:
        in2988 = m2988 in t2988
        in2983 = m2983 in t2983
        # 对照点为不同计数口径(5点 vs 组数6)，其余字段值须相等
        same = True if field == "对照点" else (v2988 == v2983)
        ok = in2988 and in2983 and same
        if not ok:
            conflicts += 1
        print(f"{field}: 2988={v2988} 2983={v2983} 原文2988={'有' if in2988 else '无'} 原文2983={'有' if in2983 else '无'} {'一致' if ok else '冲突'}")
    assert conflicts == 0, conflicts
    print("冲突=0 真实判定=未发生 formal_pass=0 自检通过")

if __name__ == "__main__":
    main()
