#!/usr/bin/env python3
"""2987 纸面P0一致性复核入台账：只台账不补跑不改历史行。
依据 TODO 已打勾行 2982/2977/2967 结论，计数断言自检。
只核对计数，不抓取、不回测、不改历史行。
"""
from pathlib import Path

# 台账字段表：(字段名, 值, 来源编号)
LEDGER = [
    ("复核对象", "B1/V1/V2三项规格台账一致性", "2982"),
    ("B1上游重跑状态", "未核实", "2982/2977/2967"),
    ("V1校验器路径状态", "未核实", "2982/2977/2967"),
    ("V2修正视图脚本状态", "未核实", "2982/2977/2967"),
    ("一致项数", "3", "2982"),
    ("冲突数", "0", "2982"),
    ("未核实项", "B1/V1/V2", "2982"),
    ("未核实项数", "3", "2982"),
    ("证据齐备项数", "0/3", "2982"),
    ("是否补跑", "否（不补跑）", "2982"),
    ("是否改历史行", "否（不改历史行）", "2982"),
    ("formal_pass", "0", "2982"),
]

def main():
    d = dict((k, v) for k, v, _ in LEDGER)
    items = 3
    consistent = int(d["一致项数"])
    conflicts = int(d["冲突数"])
    unverified = int(d["未核实项数"])
    evidence_ready = int(d["证据齐备项数"].split("/")[0])
    formal_pass = int(d["formal_pass"])

    assert items == 3, items
    assert consistent == 3, consistent
    assert conflicts == 0, conflicts
    assert unverified == 3, unverified
    assert d["未核实项"] == "B1/V1/V2", d["未核实项"]
    assert all(d[k] == "未核实" for k in
               ("B1上游重跑状态", "V1校验器路径状态", "V2修正视图脚本状态"))
    assert evidence_ready == 0, evidence_ready
    assert consistent + conflicts == items
    assert formal_pass == 0, formal_pass
    assert len(LEDGER) == 12, len(LEDGER)

    lines = [
        "2987 纸面P0一致性复核入台账",
        "台账字段（字段名/值/来源编号）：",
    ]
    lines += [f"  {k}={v}（来源{k_src}）" for k, v, k_src in LEDGER]
    lines += [
        f"计数：项数={items} 一致={consistent} 冲突={conflicts} "
        f"未核实={unverified}（B1/V1/V2） 证据齐备={evidence_ready}/3",
        "只台账不补跑不改历史行",
        f"formal_pass={formal_pass}",
        "断言自检：全部通过",
    ]
    out = "\n".join(lines) + "\n"
    Path(__file__).with_name("output.txt").write_text(out, encoding="utf-8")
    print(out, end="")

if __name__ == "__main__":
    main()
