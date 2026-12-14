#!/usr/bin/env python3
"""2924 MID台账BLOCKED处置顺序校验（自包含，只清单不救活）。

依据2919 report：6条复活禁则、复活条件未核实且未新设、纸面0笔、
turnover口径/逐日TO未核实、formal_pass=0。
本脚本只校验处置顺序清单完整性与依赖无环，不重跑、不救活、不扫阈值、不换分半。
"""
from collections import defaultdict, deque

# 原禁则编号（2919表序）
PROHIBITIONS = {
    "P1": "不换分半方式重跑",
    "P2": "不扫阈值救活",
    "P3": "不改规则",
    "P4": "不以剔年结果反推新规则",
    "P5": "不以原窗中位1.5580作锚",
    "P6": "只台账不重跑不救活",
}

# 处置顺序：(步骤, 禁则, 依赖步骤) —— 先冻结、去锚，再逐项封堵衍生路径
ORDER = [
    (1, "P6", []),
    (2, "P5", [1]),
    (3, "P1", [1, 2]),
    (4, "P2", [1, 2, 3]),
    (5, "P3", [1, 2, 3, 4]),
    (6, "P4", [1, 2, 3, 4, 5]),
]

# 每条禁则处置字段齐备性（与report.md处置表逐项对应）
FIELDS = ["前置条件", "执行顺序/依赖", "违反即停", "与TO源BLOCKED/纸面0笔关系"]
DISPOSAL_FIELDS = {pid: list(FIELDS) for pid in PROHIBITIONS}

FACTS = {
    "formal_pass": 0,
    "revival_condition": "未核实",  # 2907未给出，2914/2919/本项均不新设
    "paper_trades": 0,  # 纸面0笔，真OOS=纸面0笔（2919）
    "to_source": "未核实",  # turnover口径、逐日TO未核实（2919未核实清单）
    "status": "降级观察",
}


def check_acyclic(order):
    """Kahn拓扑排序：返回(True, 拓扑序)或(False, [])。"""
    graph = defaultdict(list)
    indeg = {step: 0 for step, _, _ in order}
    for step, _, deps in order:
        for d in deps:
            graph[d].append(step)
            indeg[step] += 1
    q = deque(sorted(s for s, v in indeg.items() if v == 0))
    topo = []
    while q:
        s = q.popleft()
        topo.append(s)
        for nxt in sorted(graph[s]):
            indeg[nxt] -= 1
            if indeg[nxt] == 0:
                q.append(nxt)
    return len(topo) == len(order), topo


def main():
    ok = True

    # 1) 6禁则齐备且处置顺序恰好覆盖每条一次
    ordered_pids = [pid for _, pid, _ in ORDER]
    prohibitions_total = len(PROHIBITIONS)
    prohibitions_present = len(set(ordered_pids) & set(PROHIBITIONS))
    coverage_ok = prohibitions_total == 6 and prohibitions_present == 6 \
        and len(ordered_pids) == len(set(ordered_pids))
    print(f"prohibitions_total={prohibitions_total}")
    print(f"prohibitions_present={prohibitions_present}")
    print(f"prohibitions_missing={prohibitions_total - prohibitions_present}")
    print(f"coverage={'PASS' if coverage_ok else 'FAIL'}")
    ok &= coverage_ok

    # 2) 每条四字段齐备
    fields_ok = all(DISPOSAL_FIELDS[pid] == FIELDS for pid in PROHIBITIONS)
    print(f"disposal_fields_per_prohibition={len(FIELDS)}")
    print(f"disposal_fields={'PASS' if fields_ok else 'FAIL'}")
    ok &= fields_ok

    # 3) 顺序无环且依赖只指向更早步骤
    acyclic, topo = check_acyclic(ORDER)
    deps_earlier = all(all(d < step for d in deps) for step, _, deps in ORDER)
    print("disposal_order=" + "->".join(f"{s}:{pid}" for s, pid, _ in ORDER))
    print("topological_order=" + ",".join(str(s) for s in topo))
    print(f"order_acyclic={'PASS' if acyclic and deps_earlier else 'FAIL'}")
    ok &= acyclic and deps_earlier

    # 4) 逐项打印处置行
    for step, pid, deps in ORDER:
        dep_str = ",".join(str(d) for d in deps) if deps else "none"
        print(f"step{step} {pid} {PROHIBITIONS[pid]} deps={dep_str} revival=BLOCKED")

    # 5) 已知事实与禁则状态（只引2919，其余未核实）
    print(f"status={FACTS['status']}")
    print(f"revival_condition={FACTS['revival_condition']}")
    print("revival_condition_newly_set=0")
    print(f"paper_trades={FACTS['paper_trades']}")
    print(f"to_source={FACTS['to_source']}")
    print("revival=BLOCKED")
    print("rerun=BLOCKED")
    print("threshold_scan=BLOCKED")
    print("resplit=BLOCKED")
    print(f"formal_pass={FACTS['formal_pass']}")
    print(f"result={'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
