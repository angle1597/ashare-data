#!/usr/bin/env python3
"""冷门首记回读校验：812 的 21 列模板（formal_nav_1pct 在 index 16）。

用法: python3 check_first_row.py <首记csv路径>
退出码: 0=PASS, 1=FAIL。
列名顺序据 research/helper/812_cold_template21/cold_shadow_template21.csv
(sha 26136305...) 与 817 output.txt (cols812=21, formal_nav_1pct_index=16) 核实。
不改 792/812 原文件，不改规则。
"""
import csv
import sys

EXPECTED = [
    "entry_date", "signal_date", "signal_gate_open", "entry_gate_open",
    "and_gate_open", "signal_index_level", "signal_ma20",
    "entry_index_level", "entry_ma20", "formal_candidates", "formal_buys",
    "shadow_and_buys", "shadow_entry_buys_descriptive", "blocked_by_and",
    "exits_due_today", "formal_nav_0.5pct", "formal_nav_1pct",
    "shadow_and_nav_0.5pct", "shadow_and_nav_1pct",
    "data_source_and_timestamp", "notes",
]
assert len(EXPECTED) == 21 and EXPECTED.index("formal_nav_1pct") == 16


def check(path):
    """返回 (ok, [消息...])。"""
    msgs = []
    try:
        with open(path, newline="", encoding="utf-8-sig") as f:
            rows = list(csv.reader(f))
    except OSError as e:
        return False, [f"FAIL 无法读取 {path}: {e}"]
    if not rows:
        return False, ["FAIL 文件为空，无表头"]
    header = [c.strip() for c in rows[0]]
    if len(header) == 20:
        msgs.append(
            "FAIL 表头只有20列（疑似误用792旧模板，缺 formal_nav_1pct）。"
            "处置：当日用 mislabel_20col_template.md 标注（写明误用事实与日期），"
            "不得事后补造 formal_nav_1pct、不得事后改表头冒充21列首记；"
            "次日起改用812的21列模板 cold_shadow_template21.csv。")
        return False, msgs
    if len(header) != 21:
        return False, [f"FAIL 表头 {len(header)} 列，须恰21列"]
    if header != EXPECTED:
        for i, (got, exp) in enumerate(zip(header, EXPECTED)):
            if got != exp:
                msgs.append(f"FAIL index{i} 列名 {got!r} != 模板 {exp!r}")
        return False, msgs or ["FAIL 列名顺序与812模板不一致"]
    msgs.append("OK 表头恰21列且列名顺序与812模板一致")
    if header.index("formal_nav_1pct") != 16:
        return False, msgs + ["FAIL formal_nav_1pct 不在 index16"]
    msgs.append("OK formal_nav_1pct 在 index16")

    if len(rows) < 2 or not rows[1] or not rows[1][0].startswith("CONVENTION"):
        return False, msgs + ["FAIL 第2行 CONVENTION 行不存在（须保留模板 CONVENTION_FROZEN 行）"]
    if len(rows[1]) != 21:
        return False, msgs + [f"FAIL CONVENTION 行 {len(rows[1])} 字段，须21字段"]
    msgs.append("OK CONVENTION 行存在且21字段")

    data = [r for r in rows[2:] if any(c.strip() for c in r)]
    if not data:
        return False, msgs + ["FAIL 无首数据行（第3行起逐日一行，首记当日须有行）"]
    first = data[0]
    if len(first) != 21:
        return False, msgs + [f"FAIL 首数据行 {len(first)} 字段，须21字段"]
    msgs.append("OK 首数据行21字段")
    raw = first[16].strip()
    try:
        val = float(raw)
    except ValueError:
        return False, msgs + [f"FAIL 首数据行 formal_nav_1pct={raw!r} 不可解析为浮点"]
    msgs.append(f"OK 首数据行 formal_nav_1pct 可解析为浮点: {val}")
    return True, msgs


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("用法: python3 check_first_row.py <首记csv路径>")
        sys.exit(2)
    ok, msgs = check(sys.argv[1])
    for m in msgs:
        print(m)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)
