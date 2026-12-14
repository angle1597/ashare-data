#!/usr/bin/env python3
"""2929 MID BLOCKED处置复核: 2924顺序与2919禁则逐项对照,只核对不救活.

自包含转录:
- 2919_MID台账复核 report.md「复活禁则执行核」表序 P1..P6(台账在位PASS/复活路径BLOCKED);
- 2924_MID_BLOCKED处置 report.md/output.txt 处置顺序 step1..6 与计数.
只做对照计数校验,不重跑回测、不扫阈值、不换分半、不新设复活条件.
"""
from collections import Counter

# 2919表序禁则(P编号为2924沿用的回溯编号)
PROHIBITIONS_2919 = [
    ("P1", "不换分半方式重跑"),
    ("P2", "不扫阈值救活"),
    ("P3", "不改规则"),
    ("P4", "不以剔年结果反推新规则"),
    ("P5", "不以原窗中位1.5580作锚"),
    ("P6", "只台账不重跑不救活"),
]

# 2924处置顺序: (step, P编号, 禁则原文, 依赖步骤, 每步四字段齐备数)
# 四字段=前置条件/执行顺序依赖/违反即停/与TO源BLOCKED及纸面0笔关系(2924表列)
STEPS_2924 = [
    (1, "P6", "只台账不重跑不救活", [], 4),
    (2, "P5", "不以原窗中位1.5580作锚", [1], 4),
    (3, "P1", "不换分半方式重跑", [1, 2], 4),
    (4, "P2", "不扫阈值救活", [1, 2, 3], 4),
    (5, "P3", "不改规则", [1, 2, 3, 4], 4),
    (6, "P4", "不以剔年结果反推新规则", [1, 2, 3, 4, 5], 4),
]

# 2919/2924共同状态转录
STATE = {
    "status": "降级观察",
    "revival": "BLOCKED",
    "rerun": "BLOCKED",
    "threshold_scan": "BLOCKED",
    "resplit": "BLOCKED",
    "revival_condition": "未核实",
    "revival_condition_newly_set": 0,
    "paper_trades": 0,
    "to_source": "未核实",
    "formal_pass": 0,
}


def main():
    src = dict(PROHIBITIONS_2919)
    step_ids = [p for _, p, _, _, _ in STEPS_2924]
    counts = Counter(step_ids)
    matched = [p for p in step_ids if p in src]
    missing = [p for p in src if p not in counts]
    extra = [p for p in step_ids if p not in src]
    duplicates = [p for p, c in counts.items() if c != 1]
    wording_ok = all(src[p] == text for _, p, text, _, _ in STEPS_2924 if p in src)
    fields_ok = all(f == 4 for *_, f in STEPS_2924)
    # 依赖校验: 每步只依赖更小步号(无环)且恰为全部先行步骤(2924依赖链1->...->6)
    deps_ok = all(deps == list(range(1, step)) for step, _, _, deps, _ in STEPS_2924)
    consistent = sum(
        1 for _, p, text, _, f in STEPS_2924
        if p in src and src[p] == text and counts[p] == 1 and f == 4
    )
    gaps = len(PROHIBITIONS_2919) - consistent

    print(f"prohibitions_2919={len(PROHIBITIONS_2919)}")
    print(f"steps_2924={len(STEPS_2924)}")
    print(f"matched={len(matched)}")
    print(f"consistent={consistent}")
    print(f"gaps={gaps}")
    print(f"missing={len(missing)}")
    print(f"extra={len(extra)}")
    print(f"duplicates={len(duplicates)}")
    print("wording_exact=" + ("PASS" if wording_ok else "FAIL"))
    print("disposal_fields_per_step=4")
    print("disposal_fields=" + ("PASS" if fields_ok else "FAIL"))
    print("disposal_order=" + "->".join(f"{s}:{p}" for s, p, _, _, _ in STEPS_2924))
    print("deps_sequential_acyclic=" + ("PASS" if deps_ok else "FAIL"))
    for step, p, text, deps, _ in STEPS_2924:
        dep_str = ",".join(map(str, deps)) if deps else "none"
        verdict = "一致" if (p in src and src[p] == text and counts[p] == 1) else "缺口"
        print(f"step{step} {p} {text} deps={dep_str} verdict={verdict} revival=BLOCKED")
    for k, v in STATE.items():
        print(f"{k}={v}")
    ok = (
        len(PROHIBITIONS_2919) == 6 and len(STEPS_2924) == 6
        and consistent == 6 and gaps == 0 and not missing and not extra
        and not duplicates and wording_ok and fields_ok and deps_ok
        and STATE["revival"] == "BLOCKED"
        and STATE["revival_condition"] == "未核实"
        and STATE["revival_condition_newly_set"] == 0
        and STATE["formal_pass"] == 0
    )
    print("result=" + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
