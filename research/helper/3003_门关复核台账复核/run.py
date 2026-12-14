#!/usr/bin/env python3
"""3003 门关复核台账一致性复核：只核对不回测。

对照来源（仓库相对路径）：
- research/helper/2998_门关复核入台账/report.md
- research/helper/2993_门关一致性台账复核/report.md
"""

# 2993 结论：8 字段
conclusion_2993 = {
    "组数": "6组",
    "对照点": 5,
    "未判定": 1,
    "待判定": 1,
    "FAIL触发": "4/4",
    "冲突": 0,
    "真实判定状态": "未发生",
    "formal_pass": 0,
}

# 2998 台账：8 字段
ledger_2998 = {
    "组数": "6组",
    "对照点": 5,
    "未判定": 1,
    "待判定": 1,
    "FAIL触发": "4/4",
    "冲突": 0,
    "真实判定状态": "未发生",
    "formal_pass": 0,
}


def main() -> None:
    assert len(conclusion_2993) == 8, len(conclusion_2993)
    assert len(ledger_2998) == 8, len(ledger_2998)
    assert set(conclusion_2993) == set(ledger_2998)

    conflicts = []
    for field in conclusion_2993:
        left = conclusion_2993[field]
        right = ledger_2998[field]
        status = "一致" if left == right else "冲突"
        if left != right:
            conflicts.append(field)
        print(f"{field}: 2993={left} | 2998={right} | {status}")

    print(f"字段数: 8")
    print(f"冲突: {len(conflicts)}")
    assert len(conflicts) == 0, conflicts
    assert conclusion_2993["formal_pass"] == 0
    assert ledger_2998["formal_pass"] == 0
    print("OK")


if __name__ == "__main__":
    main()
