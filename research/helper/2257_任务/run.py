# 2257: B1-B8 独立证据互斥判据
# 判据: 每项须有证据, 且证据标识两两互斥(28 对逐对判); 同一证据复用于多项时,
# 复用涉及的全部项降级为缺位(无法证明它独立支持哪一项, 不按先后保留第一项);
# 证据缺失/未核实(None)同样缺位; 任一缺位 -> fail-closed, 不下单。
# 全独立也只是可重新判定, 不是自动 GO。
from itertools import combinations

items = [f"B{i}" for i in range(1, 9)]  # B1..B8
PAIRS = list(combinations(items, 2))     # 28 对

def judge(evidence):
    """evidence: dict B项 -> 证据标识(str) 或 None(缺失/未核实)。
    返回 (verdict, missing降级缺位列表, violating_pairs复用对列表)。"""
    reused = set()
    violating = []
    for a, b in PAIRS:  # 逐对判互斥
        ea, eb = evidence.get(a), evidence.get(b)
        if ea is not None and ea == eb:
            violating.append((a, b))
            reused.update((a, b))
    missing = [i for i in items if evidence.get(i) is None or i in reused]
    if missing:
        verdict = "FAIL_CLOSED_MISSING:" + ",".join(missing)
    else:
        verdict = "ALL_INDEPENDENT_REJUDGE_NOT_AUTO_GO"
    return verdict, missing, violating

def ev(*ids):
    assert len(ids) == 8
    return dict(zip(items, ids))

# 枚举情形: (名称, 证据分配, 期望缺位, 期望复用对数)
cases = [
    ("all_independent",   ev("e1","e2","e3","e4","e5","e6","e7","e8"), [], 0),
    ("one_reused_by_two", ev("e1","e1","e3","e4","e5","e6","e7","e8"), ["B1","B2"], 1),
    ("one_covers_all",    ev("e1","e1","e1","e1","e1","e1","e1","e1"), items[:], 28),
    ("two_reused_pairs",  ev("e1","e1","e3","e3","e5","e6","e7","e8"), ["B1","B2","B3","B4"], 2),
    ("one_reused_by_three", ev("e1","e1","e1","e4","e5","e6","e7","e8"), ["B1","B2","B3"], 3),
    ("reuse_plus_missing", ev("e1","e1","e3","e4","e5","e6","e7",None), ["B1","B2","B8"], 1),
    ("missing_only",      ev("e1","e2","e3","e4","e5","e6","e7",None), ["B8"], 0),
    ("all_missing_unverified", ev(None,None,None,None,None,None,None,None), items[:], 0),
]

checks = []
print("pairs_checked", len(PAIRS))
for name, evidence, want_missing, want_violating in cases:
    verdict, missing, violating = judge(evidence)
    print(name, "violating_pairs", len(violating), verdict)
    checks.append(missing == want_missing)
    checks.append(len(violating) == want_violating)
    checks.append(verdict.startswith("FAIL_CLOSED") == bool(want_missing))

# 附加断言: 复用不按顺序保留第一项(B1 与 B2 同等降级); 全独立不等于自动 GO
_, m, _ = judge(ev("e1","e1","e3","e4","e5","e6","e7","e8"))
checks.append("B1" in m and "B2" in m)
checks.append("NOT_AUTO_GO" in judge(ev(*[f"e{i}" for i in range(1, 9)]))[0])
checks.append(len(PAIRS) == 28)

print("checks", sum(checks), "/", len(checks))
assert all(checks)
print("conclusion: B1-B8同一证据复用于多项不计独立，复用涉及项全部降级缺位、任一缺位维持fail-closed，当前真实证据未核实按缺位、不下单。")
