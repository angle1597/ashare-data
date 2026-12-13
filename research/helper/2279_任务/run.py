#!/usr/bin/env python3
"""2279: 2274共同上游追溯深度判据（只判据不改代码）。

合成判据用例验证规则，明确标注：合成/未核实真实上游。
规则：
- 追溯至根：无上限层数，或至数据源头（根节点显式标记 source_root=True）。
- 任一层重合 = 同源，维持未落地。
- 无重合且追溯完整（两链均达根）才判独立。
- 追溯不完整/层数截断 = 未核实，维持未落地。
"""
# 合成数据：未核实真实上游，仅验证判据逻辑本身。

def trace(chain, max_depth=None):
    """chain: list[dict{id, is_root}]，由近及远（第0层=直接上游）。
    返回 (nodes:set, complete:bool, truncated:bool, depth:int)
    complete = 末端为数据源头根；truncated = 因 max_depth 截断且未达根。
    """
    if max_depth is not None:
        visited = chain[:max_depth]
        truncated = len(chain) > max_depth and not (visited and visited[-1].get("is_root"))
    else:
        visited = chain
        truncated = False
    complete = bool(visited) and bool(visited[-1].get("is_root")) and not truncated
    # 空链：无上游信息，视为不完整
    if not chain:
        complete = False
    return {n["id"] for n in visited}, complete, truncated, len(visited)

def judge(chain_a, chain_b, max_depth=None):
    """返回 (verdict, reason)。verdict ∈ {同源维持未落地, 独立, 未核实维持未落地}"""
    nodes_a, comp_a, trunc_a, depth_a = trace(chain_a, max_depth)
    nodes_b, comp_b, trunc_b, depth_b = trace(chain_b, max_depth)
    overlap = nodes_a & nodes_b
    if overlap:
        return "同源维持未落地", f"任一层重合={sorted(overlap)} depthA={depth_a} depthB={depth_b}"
    if trunc_a or trunc_b or not comp_a or not comp_b:
        return "未核实维持未落地", f"追溯不完整/截断 truncA={trunc_a} truncB={trunc_b} compA={comp_a} compB={comp_b} depthA={depth_a} depthB={depth_b}"
    return "独立", f"无重合且两链追溯至根 depthA={depth_a} depthB={depth_b}"

def n(id_, root=False):
    return {"id": id_, "is_root": root}

def main():
    checks = []
    def check(name, got, want):
        ok = got == want
        checks.append((name, ok, got, want))
        print(f"{'PASS' if ok else 'FAIL'} {name}: got={got} want={want}")

    # 1 直接上游重合（第0层）
    v, r = judge([n("X"), n("R1", True)], [n("X"), n("R2", True)])
    print(" case1", v, r); check("direct_overlap_same_source", v, "同源维持未落地")

    # 2 深层重合（第3层才重合）——浅追溯会漏判，追溯至根才发现
    a = [n("A1"), n("A2"), n("A3"), n("SHARED"), n("R1", True)]
    b = [n("B1"), n("B2"), n("B3"), n("SHARED"), n("R2", True)]
    v, r = judge(a, b)
    print(" case2", v, r); check("deep_overlap_same_source", v, "同源维持未落地")

    # 3 无重合且两链均达根 -> 独立
    v, r = judge([n("A1"), n("R1", True)], [n("B1"), n("R2", True)])
    print(" case3", v, r); check("no_overlap_complete_independent", v, "独立")

    # 4 无重合但一链未达根（末端非根）-> 未核实维持未落地
    v, r = judge([n("A1"), n("A2")], [n("B1"), n("R2", True)])
    print(" case4", v, r); check("incomplete_trace_unverified", v, "未核实维持未落地")

    # 5 层数截断：max_depth=2 截断深链，未达根 -> 未核实（即使可见层无重合）
    v, r = judge(a, b, max_depth=2)
    print(" case5", v, r); check("depth_truncation_unverified", v, "未核实维持未落地")

    # 6 无上限层数：长链（50层）追溯至根、无重合 -> 独立
    long_a = [n(f"A{i}") for i in range(50)] + [n("RA", True)]
    long_b = [n(f"B{i}") for i in range(50)] + [n("RB", True)]
    v, r = judge(long_a, long_b)
    print(" case6", v, r); check("unbounded_depth_to_root_independent", v, "独立")

    # 7 空链（无上游信息）-> 未核实维持未落地
    v, r = judge([], [n("B1"), n("R2", True)])
    print(" case7", v, r); check("empty_chain_unverified", v, "未核实维持未落地")

    # 8 根节点本身重合（同一数据源头）-> 同源
    v, r = judge([n("A1"), n("ROOT", True)], [n("B1"), n("ROOT", True)])
    print(" case8", v, r); check("shared_root_same_source", v, "同源维持未落地")

    # 9 截断但截断内已见重合 -> 同源优先于未核实
    v, r = judge([n("X"), n("A2"), n("R1", True)], [n("X"), n("B2"), n("R2", True)], max_depth=1)
    print(" case9", v, r); check("overlap_before_truncation_same_source", v, "同源维持未落地")

    passed = sum(1 for _, ok, _, _ in checks if ok)
    print(f"checks_passed={passed}/{len(checks)}")
    print("synthetic_cases_only=true real_upstream_verified=false")
    print("formal_pass_candidates=0")
    assert passed == len(checks) and len(checks) >= 6, "checks not all passed"
    print("conclusion=追溯至根无上限层数;任一层重合=同源维持未落地;无重合且完整才独立;不完整/截断=未核实维持未落地")

if __name__ == "__main__":
    main()
