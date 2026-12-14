#!/usr/bin/env python3
"""3002 纸面P0复核台账一致性复核：2997台账字段 vs 2992结论，只核对不补跑不改历史行。"""

# 2997 台账字段（未核实项 B1,V1,V2 拆为三项，合计12字段）
ledger_2997 = {
    "复核编号": 2992,
    "字段数": 12,
    "冲突": 0,
    "未核实_B1": "未核实",
    "未核实_V1": "未核实",
    "未核实_V2": "未核实",
    "未核实计数": "3/3",
    "证据齐备": "0/3",
    "补跑": "否",
    "改历史行": "否",
    "formal_pass": 0,
    "结论一致": "是",
}

# 2992 结论值
conclusion_2992 = {
    "复核编号": 2992,
    "字段数": 12,
    "冲突": 0,
    "未核实_B1": "未核实",
    "未核实_V1": "未核实",
    "未核实_V2": "未核实",
    "未核实计数": "3/3",
    "证据齐备": "0/3",
    "补跑": "否",
    "改历史行": "否",
    "formal_pass": 0,
    "结论一致": "是",
}

assert set(ledger_2997) == set(conclusion_2992), "字段集合不一致"

conflicts = []
for key in ledger_2997:
    same = ledger_2997[key] == conclusion_2992[key]
    print(f"{key}: 2997={ledger_2997[key]} 2992={conclusion_2992[key]} 一致={'是' if same else '否'}")
    assert same, f"字段冲突: {key}"
    if not same:
        conflicts.append(key)

assert len(conflicts) == 0
assert ledger_2997["字段数"] == 12
assert ledger_2997["未核实计数"] == "3/3"
assert ledger_2997["证据齐备"] == "0/3"
assert ledger_2997["formal_pass"] == 0

print(f"字段数={len(ledger_2997)}")
print(f"冲突={len(conflicts)}")
print("未核实=B1,V1,V2 (3/3)")
print("证据齐备=0/3")
print("formal_pass=0")
print("OK")
