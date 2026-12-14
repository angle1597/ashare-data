#!/usr/bin/env python3
"""2992 纸面P0一致性台账复核：2987台账字段与2982结论一致性复核，只核对不补跑。
解析2987 report.md台账字段表与2982 report.md结论，逐项断言。
不抓取、不回测、不改历史行、不推送、不改TODO。
"""
import re
from pathlib import Path

BASE = Path.home() / "workspace/goals/goal-4/hidden_files"
HERE = Path(__file__).resolve().parent
R2987 = HERE.parent / "2987_纸面P0一致性台账/report.md"
if not R2987.exists(): R2987 = BASE / "helper-20261215-0157/2987_纸面P0一致性台账/report.md"
R2982 = HERE.parent / "2982_纸面P0台账一致性/report.md"
if not R2982.exists(): R2982 = BASE / "helper-0147-1215/2982_纸面P0台账一致性/report.md"

def parse_ledger(text):
    fields = {}
    for line in text.splitlines():
        m = re.match(r"\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|", line)
        if m and m.group(1) not in ("字段名", "---"):
            fields[m.group(1)] = (m.group(2), m.group(3))
    return fields

def main():
    t87 = R2987.read_text(encoding="utf-8")
    t82 = R2982.read_text(encoding="utf-8")
    f = parse_ledger(t87)

    # 2987台账字段期望值（源自2982结论，见下逐项核对）
    expected = {
        "复核对象": "B1/V1/V2三项规格台账一致性",
        "B1上游重跑状态": "未核实",
        "V1校验器路径状态": "未核实",
        "V2修正视图脚本状态": "未核实",
        "一致项数": "3",
        "冲突数": "0",
        "未核实项": "B1/V1/V2",
        "未核实项数": "3",
        "证据齐备项数": "0/3",
        "是否补跑": "否（不补跑）",
        "是否改历史行": "否（不改历史行）",
        "formal_pass": "0",
    }
    checks = []
    for k, v in expected.items():
        ok = k in f and f[k][0] == v
        checks.append((f"2987字段 {k}={v}", ok))
    # 2982结论原文锚点
    anchors82 = [
        ("2982 B1/V1/V2逐项一致", "B1/V1/V2三项" in t82 and "逐项一致" in t82),
        ("2982 冲突0", "冲突0" in t82),
        ("2982 证据齐备0/3", "证据齐备0/3" in t82),
        ("2982 未核实3/3", "未核实3/3" in t82),
        ("2982 只核对不补跑不改历史行", "只核对不补跑不改历史行" in t82),
        ("2982 formal_pass=0", "formal_pass=0" in t82),
        ("2987 冲突0", "冲突0" in t87),
        ("2987 未核实项=B1/V1/V2", "未核实项=B1/V1/V2" in t87),
        ("2987 证据齐备0/3", "证据齐备0/3" in t87),
        ("2987 formal_pass=0", "formal_pass=0" in t87),
    ]
    checks += anchors82
    # 计数一致性：一致3+冲突0=项数3，未核实3，证据0/3
    consistent = int(f["一致项数"][0]); conflicts = int(f["冲突数"][0])
    unverified = int(f["未核实项数"][0]); formal_pass = int(f["formal_pass"][0])
    checks.append(("计数 一致+冲突=3", consistent + conflicts == 3))
    checks.append(("计数 未核实=3且证据0/3", unverified == 3 and f["证据齐备项数"][0] == "0/3"))

    failed = [name for name, ok in checks if not ok]
    assert not failed, failed
    assert conflicts == 0 and formal_pass == 0

    lines = [
        "2992 纸面P0一致性台账复核",
        f"复核：2987台账字段{len(expected)}项 vs 2982结论，核对{len(checks)}项全部一致",
        f"计数：项数=3 一致={consistent} 冲突={conflicts} 未核实={unverified}（B1/V1/V2） 证据齐备=0/3",
        "只核对不补跑不改历史行",
        f"formal_pass={formal_pass}",
        "断言自检：全部通过",
    ]
    out = "\n".join(lines) + "\n"
    Path(__file__).with_name("output.txt").write_text(out, encoding="utf-8")
    print(out, end="")

if __name__ == "__main__":
    main()
