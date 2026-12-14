#!/usr/bin/env python3
"""2997 纸面P0一致性台账复核入台账：实读2992 prior报告原文核对锚点计数，输出台账字段表断言。
只台账不补跑不改历史行；不抓取、不回测。"""
from pathlib import Path
import re, sys

PRIOR = Path(__file__).resolve().parent.parent / "prior" / "research_helper_2992_纸面P0一致性台账复核_report.md"
text = PRIOR.read_text(encoding="utf-8")
print(f"prior={PRIOR}")
print(f"prior_chars={len(text)}")

# 锚点：(名称, 原文子串, 最少出现次数)
anchors = [
    ("复核编号2992", "# 2992 纸面P0一致性台账复核", 1),
    ("字段数12", "12个台账字段", 1),
    ("冲突0", "冲突0", 1),
    ("未核实项B1/V1/V2", "未核实项=B1/V1/V2", 1),
    ("未核实3/3", "3/3", 1),
    ("证据齐备0/3", "证据齐备0/3", 1),
    ("不补跑不改历史行", "只核对不补跑不改历史行", 1),
    ("formal_pass=0", "formal_pass=0", 1),
    ("试验0规则0", "新增策略试验0、规则0", 1),
]
counts = {}
for name, needle, minimum in anchors:
    c = text.count(needle)
    counts[name] = c
    print(f"anchor {name}: count={c} needle={needle!r}")
    assert c >= minimum, f"锚点缺失 {name}: count={c} < {minimum}"

# 计数交叉核对：一致判定行数、未核实提及
consistent_rows = len(re.findall(r"\|\s*一致\s*\|", text))
print(f"consistent_table_rows={consistent_rows}")
assert consistent_rows >= 7, consistent_rows
assert text.count("B1/V1/V2") >= 3
assert "未核实" in text
# 不得出现过线宣称
assert "formal_pass=1" not in text
assert "过线候选" not in text.split("## P2固定表")[0]

ledger = [
    ("复核编号", "2992"),
    ("字段数", "12"),
    ("冲突", "0"),
    ("未核实项", "B1,V1,V2"),
    ("未核实计数", "3/3"),
    ("证据齐备", "0/3"),
    ("补跑", "否"),
    ("改历史行", "否"),
    ("formal_pass", "0"),
]
print("\n台账字段表:")
print("| 台账字段 | 入账值 |")
print("|---|---|")
for k, v in ledger:
    print(f"| {k} | {v} |")

# 断言入账值与原文锚点一致（非抄结论：由上方实读计数推出）
assert counts["字段数12"] >= 1 and dict(ledger)["字段数"] == "12"
assert counts["冲突0"] >= 1 and dict(ledger)["冲突"] == "0"
assert counts["证据齐备0/3"] >= 1 and dict(ledger)["证据齐备"] == "0/3"
assert counts["formal_pass=0"] >= 1 and dict(ledger)["formal_pass"] == "0"
print("\n结论: 2992复核结论入纸面P0台账字段（冲突0、未核实B1/V1/V2 3/3、证据齐备0/3），只台账不补跑不改历史行，formal_pass=0。")
print("试验0 规则0 未核实:B1,V1,V2")
print("ALL_ASSERTS_PASS")
