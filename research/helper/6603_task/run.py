#!/usr/bin/env python3
"""
6603 冲突登记与归因行衔接合成校验
机制: 6598登记须与6586归因行一致, 防登记归因双账;
合成校验登记lines与归因等分/仓位/去重键一致性, 任一不一致合并INVALID, 只打印不跑收益。

背景引用(勿编新数):
- 6586 conflict-attr-v1 字段 date/code/lines/归因分/仓位, 等分和=1, 仓位1.0不叠加, 去重date+code
- 6598 conflict-registry-v1 登记去重date+code、登记缺失合并INVALID、补登记回填拒绝
- 6581 三线各计1冲突留痕仓位不叠加归因等分
无真实冲突样本, 纯合成校验, 不跑收益。
"""
import math

EPS = 1e-9


def dedup_key(row):
    return (row["date"], row["code"])


def validate(registry, attr):
    """registry/attr: dict or None. 返回 (VALID/INVALID, reason)"""
    # 登记缺失 / 归因行缺失 (6598: 登记缺失合并INVALID)
    if registry is None:
        return "INVALID", "登记缺失"
    if attr is None:
        return "INVALID", "归因行缺失"
    # 去重键一致性: date+code (6586/6598)
    if dedup_key(registry) != dedup_key(attr):
        return "INVALID", f"去重键不一致 registry={dedup_key(registry)} attr={dedup_key(attr)}"
    # lines 一致性
    reg_lines = list(registry["lines"])
    attr_lines = list(attr["lines"])
    if sorted(reg_lines) != sorted(attr_lines):
        return "INVALID", f"lines不一致 registry={reg_lines} attr={attr_lines}"
    if len(reg_lines) == 0:
        return "INVALID", "lines为空"
    if len(set(reg_lines)) != len(reg_lines):
        return "INVALID", "lines重复"
    # 归因分: 键须与lines一致
    shares = attr["shares"]  # dict line -> fraction
    if sorted(shares.keys()) != sorted(attr_lines):
        return "INVALID", f"归因分键与lines不一致 shares={sorted(shares.keys())} lines={attr_lines}"
    # 归因和 = 1 (6586)
    total = sum(shares.values())
    if not math.isclose(total, 1.0, rel_tol=0, abs_tol=EPS):
        return "INVALID", f"归因和!=1 sum={total}"
    # 等分: 每线 1/n (6581/6586)
    expected = 1.0 / len(attr_lines)
    for line, v in shares.items():
        if not math.isclose(v, expected, rel_tol=0, abs_tol=EPS):
            return "INVALID", f"归因分非等分 line={line} share={v} expected={expected}"
    # 仓位 1.0 不叠加 (6581/6586)
    if not math.isclose(attr["position"], 1.0, rel_tol=0, abs_tol=EPS):
        return "INVALID", f"仓位!=1.0 position={attr['position']}"
    return "VALID", "登记与归因全一致"


def base_registry():
    return {"date": "2026-12-18", "code": "000001", "lines": ["A", "B", "C"]}


def base_attr():
    return {
        "date": "2026-12-18",
        "code": "000001",
        "lines": ["A", "B", "C"],
        "shares": {"A": 1 / 3, "B": 1 / 3, "C": 1 / 3},
        "position": 1.0,
    }


def scenarios():
    cases = []

    # 1 登记与归因全一致 -> VALID
    cases.append(("登记与归因全一致合并VALID", base_registry(), base_attr(), "VALID"))

    # 2 lines不一致 -> INVALID (登记三线, 归因两线且其自身等分/和/仓位均合法, 隔离lines差异)
    attr = base_attr()
    attr["lines"] = ["A", "B"]
    attr["shares"] = {"A": 0.5, "B": 0.5}
    cases.append(("lines不一致INVALID", base_registry(), attr, "INVALID"))

    # 3 归因分非等分 -> INVALID (和=1但非等分)
    attr = base_attr()
    attr["shares"] = {"A": 0.5, "B": 0.3, "C": 0.2}
    cases.append(("归因分非等分INVALID", base_registry(), attr, "INVALID"))

    # 4 归因和!=1 -> INVALID (等分但每份0.3, 和0.9)
    attr = base_attr()
    attr["shares"] = {"A": 0.3, "B": 0.3, "C": 0.3}
    cases.append(("归因和!=1 INVALID", base_registry(), attr, "INVALID"))

    # 5 仓位!=1.0 -> INVALID (叠加仓位3.0, 其余全一致)
    attr = base_attr()
    attr["position"] = 3.0
    cases.append(("仓位!=1.0 INVALID", base_registry(), attr, "INVALID"))

    # 6 去重键不一致 -> INVALID (code不同, 其余全一致)
    attr = base_attr()
    attr["code"] = "000002"
    cases.append(("去重键不一致INVALID", base_registry(), attr, "INVALID"))

    # 7 登记缺失 -> INVALID (6598)
    cases.append(("登记缺失INVALID", None, base_attr(), "INVALID"))

    # 8 归因行缺失 -> INVALID
    cases.append(("归因行缺失INVALID", base_registry(), None, "INVALID"))

    return cases


def main():
    cases = scenarios()
    passed = 0
    for i, (name, registry, attr, expected) in enumerate(cases, 1):
        result, reason = validate(registry, attr)
        ok = result == expected
        passed += int(ok)
        verdict = "PASS" if ok else "REJECT"
        print(f"[{i}] {name}: result={result} expected={expected} reason={reason} -> {verdict}")
    total = len(cases)
    print(f"SUMMARY: {passed}/{total} PASS" if passed == total else f"SUMMARY: {passed}/{total} REJECT")
    print("只打印不跑收益; 无真实冲突样本(未核实); formal_pass=0")
    assert passed == total, f"合成校验未全过: {passed}/{total}"
    assert total >= 7


if __name__ == "__main__":
    main()
