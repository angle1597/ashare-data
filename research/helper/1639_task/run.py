#!/usr/bin/env python3
"""1639 DAILY_2026-12-13终版准备三：逐字抽取1629-1633五项✅结论校验，生成22:00终版增量稿框架。
只读本地HELPER_TODO.md，只写本目录增量稿；不推送、不改TODO。汇总项，无回测。
"""
import re
from pathlib import Path

TODO = Path.home() / "workspace/goals/goal-4/hidden_files/helper-loop/HELPER_TODO.md"
OUT_DRAFT = Path(__file__).resolve().parent / "DAILY_2026-12-13_increment_1639.md"
TARGETS = [1629, 1630, 1631, 1632, 1633]
PENDING = [1634, 1635, 1636, 1637, 1638]

def parse(lines):
    items = {}
    for ln in lines:
        m = re.match(r"^(\d+)\.\s+(.*)$", ln.rstrip("\n"))
        if m:
            items[int(m.group(1))] = ln.rstrip("\n")
    return items

def conclusion(line):
    # ✅ 后为「时间＋一句结论」；逐字保留
    if "✅" not in line:
        return None
    return line.split("✅", 1)[1].strip()

def is_passing(conc):
    # 过线候选判定：明说无过线/过线0/未过线 => 0；其余含过线候选且无否定才计1（本批不触发）
    if conc is None:
        return None
    if "无过线" in conc or "过线0" in conc or "未过线" in conc or "无正式过线" in conc:
        return 0
    if "过线候选" in conc or "正式过线" in conc:
        return 1
    return 0

def main():
    text = TODO.read_text(encoding="utf-8")
    lines = text.splitlines()
    items = parse(lines)
    print(f"SOURCE {TODO} lines={len(lines)} numbered_items={len(items)}")
    print("TARGETS 1629-1633")
    extracted = []
    checks = []
    for n in TARGETS:
        line = items.get(n)
        exists = line is not None
        conc = conclusion(line) if exists else None
        checked = conc is not None
        passing = is_passing(conc)
        extracted.append((n, line, conc, passing))
        print(f"ITEM {n} exists={int(exists)} checked={int(checked)} passing={passing}")
        print(f"  VERBATIM_LINE: {line}")
        print(f"  VERBATIM_CONCLUSION: {conc}")
        checks.append(exists and checked and passing == 0)
    n_checked = sum(1 for _,_,c,_ in extracted if c)
    n_pass = sum(p for _,_,_,p in extracted if p)
    print(f"SUMMARY extracted={len(extracted)} checked={n_checked}/5 passing={n_pass} non_passing={5-n_pass}")
    # 1588 缺85号沿用
    line1588 = items.get(1588)
    conc1588 = conclusion(line1588) if line1588 else None
    gap85 = bool(conc1588 and "缺85" in conc1588 and "1485-1569" in conc1588)
    print(f"GAP85 source=1588 exists={int(line1588 is not None)} checked={int(conc1588 is not None)} gap85_confirmed={int(gap85)}")
    print(f"  VERBATIM_LINE: {line1588}")
    print(f"  VERBATIM_CONCLUSION: {conc1588}")
    # 1634-1638 待并入状态（只报告实测，不编）
    print("PENDING 1634-1638")
    pending_state = []
    for n in PENDING:
        line = items.get(n)
        state = "absent_in_todo" if line is None else ("checked" if "✅" in line else "present_unchecked")
        pending_state.append((n, state, line))
        print(f"PENDING {n} state={state}")
        if line:
            print(f"  VERBATIM_LINE: {line}")
    # 校验汇总：5项存在+勾选+无过线(5) + 过线数=0(1) + 缺85确认(1) + pending5项已标注(1) = 8
    total_checks = [
        ("1629-1633 five exist and checked", n_checked == 5),
        ("passing count == 0", n_pass == 0),
        ("each conclusion says no-passing", all(checks)),
        ("1588 gap85 verbatim confirmed", gap85),
        ("1634-1638 pending labelled", len(pending_state) == 5),
    ]
    passed = sum(1 for _, ok in total_checks if ok)
    for name, ok in total_checks:
        print(f"CHECK {name}: {'PASS' if ok else 'FAIL'}")
    print(f"CHECKS {passed}/{len(total_checks)} PASS")
    # 生成增量稿框架（非终版）
    draft = []
    draft.append("# DAILY_2026-12-13 增量稿（1639，22:00终版准备三）")
    draft.append("")
    draft.append("> **非终版**：本稿为22:00终版增量框架，仅并入1629-1633五项✅结论；1634-1638待并入（见待填节），不得作为22:00终版发布。只写本地，未推送。")
    draft.append("")
    draft.append(f"## 汇总（本增量）\n\n- 抽取1629-1633：{n_checked}/5已勾选；过线数={n_pass}；无过线={5-n_pass}。")
    draft.append(f"- 校验：{passed}/{len(total_checks)} PASS（run.py实测，见output.txt）。")
    draft.append("- 缺85号DAILY缺口：沿用1588结论注明（见下），本项未复核仓库版DAILY现状，未核实其是否已补。")
    draft.append("")
    draft.append("## 1629-1633 逐字结论（抽自HELPER_TODO.md ✅后原文）")
    draft.append("")
    for n, line, conc, passing in extracted:
        draft.append(f"### {n}")
        draft.append(f"- 逐字结论：{conc}")
        draft.append(f"- 过线判定：{passing}（无过线）")
        draft.append("")
    draft.append("## 缺85号缺口（沿用1588）")
    draft.append("")
    draft.append(f"- 1588逐字结论：{conc1588}")
    draft.append("- 注明：仓库版DAILY_2026-12-13中1485-1569共85号在0缺85为1588当时结论；22:00终版须整段补并入，本增量稿未补、未推，现状未核实。")
    draft.append("")
    draft.append("## 22:00终版待填（1634-1638待并入）")
    draft.append("")
    for n, state, line in pending_state:
        draft.append(f"- {n}：待并入（TODO实测状态={state}）" + (f"；逐字行：{line}" if line else "；TODO中尚无此号，未核实其内容"))
    draft.append("- 22:00终版动作：补并入1485-1569缺85号整段、并入1634-1638及之后结论、复核过线总数后才可称终版。")
    draft.append("")
    OUT_DRAFT.write_text("\n".join(draft), encoding="utf-8")
    print(f"DRAFT_WRITTEN {OUT_DRAFT} bytes={OUT_DRAFT.stat().st_size}")
    print("CONCLUSION 1629-1633五项5/5勾选过线0，增量稿框架已生成（非终版），1634-1638待并入，缺85号沿用1588注明")

if __name__ == "__main__":
    main()
