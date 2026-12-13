#!/usr/bin/env python3
"""
2307 2302迁移条目映射判据：旧条目到新模板映射缺项处置，缺映射维持fail-closed，只判据不下单。
SYNTHETIC 合成用例验证，非回测、非真实数据、正式过线0。
判据：
 1) 旧条目逐项有新模板映射（old -> new 一一对应，无缺、无多对一冲突需显式声明）
 2) 新模板条目齐备（new 模板全部字段被映射覆盖或显式标注新增/可选）
 3) 已迁移才启用（仅 mapping 完整且校验通过的条目 enabled=True）
 4) 缺映射 / 多余未映射 -> fail-closed（整体不启用，不部分放行，不下单）
只判据：本脚本不产生订单、不调用交易接口。
"""
from dataclasses import dataclass

# SYNTHETIC 旧条目（2302迁移源）与新模板
OLD_ENTRIES = ["old_signal", "old_entry", "old_exit", "old_cost", "old_risk"]
NEW_TEMPLATE = ["signal", "entry_rule", "exit_rule", "cost_model", "risk_gate", "audit_tag"]
# audit_tag 为新模板新增字段，须显式标注新增来源，否则视为未覆盖
NEW_ADDED = {"audit_tag": "NEW_TEMPLATE_ADDED"}  # 非旧条目迁移，显式声明

COMPLETE_MAPPING = {
    "old_signal": "signal",
    "old_entry": "entry_rule",
    "old_exit": "exit_rule",
    "old_cost": "cost_model",
    "old_risk": "risk_gate",
}

@dataclass
class Verdict:
    enabled: bool
    reasons: list
    unmapped_old: list
    uncovered_new: list
    extra_mapping_keys: list
    duplicate_targets: list

def judge(old_entries, new_template, mapping, new_added):
    """fail-closed 判据：任一缺项/多余/冲突 -> enabled=False。"""
    reasons = []
    old_set, new_set = set(old_entries), set(new_template)
    map_keys, map_vals = set(mapping.keys()), list(mapping.values())

    unmapped_old = sorted(old_set - map_keys)                      # 旧条目缺映射
    extra_mapping_keys = sorted(map_keys - old_set)                # 多余未映射键（不在旧条目中）
    invalid_targets = sorted({v for v in map_vals if v not in new_set})
    covered_new = set(map_vals) | set(new_added.keys())
    uncovered_new = sorted(new_set - covered_new)                 # 新模板未齐备
    # 新增标注必须确为新模板字段且未被旧映射占用
    bad_added = sorted(k for k in new_added if k not in new_set or k in set(map_vals))
    # 多对一冲突（未显式声明合并时 fail-closed）
    seen, dup = set(), set()
    for v in map_vals:
        if v in seen:
            dup.add(v)
        seen.add(v)
    duplicate_targets = sorted(dup)

    if unmapped_old:
        reasons.append(f"缺映射旧条目:{unmapped_old}")
    if extra_mapping_keys:
        reasons.append(f"多余未映射键:{extra_mapping_keys}")
    if invalid_targets:
        reasons.append(f"映射目标不在新模板:{invalid_targets}")
    if uncovered_new:
        reasons.append(f"新模板未齐备:{uncovered_new}")
    if bad_added:
        reasons.append(f"新增标注不合法:{bad_added}")
    if duplicate_targets:
        reasons.append(f"多对一冲突:{duplicate_targets}")
    if not old_entries or not new_template:
        reasons.append("空旧条目或空新模板")

    enabled = len(reasons) == 0
    if enabled:
        reasons.append("旧条目逐项有映射+新模板齐备->已迁移,可启用(仅判据)")
    else:
        reasons.append("fail-closed:维持不启用,不部分放行,不下单")
    return Verdict(enabled, reasons, unmapped_old, uncovered_new, extra_mapping_keys, duplicate_targets)

def main():
    checks = []
    def check(name, cond, detail=""):
        checks.append((name, bool(cond)))
        print(f"{'PASS' if cond else 'FAIL'} {name} {detail}".rstrip())

    print("SYNTHETIC 2307 迁移条目映射判据 (非回测, 只判据不下单)")
    print(f"old_entries={OLD_ENTRIES}")
    print(f"new_template={NEW_TEMPLATE}")
    print(f"new_added={NEW_ADDED}")
    print(f"complete_mapping={COMPLETE_MAPPING}")

    # 1 完整映射 -> 启用
    v = judge(OLD_ENTRIES, NEW_TEMPLATE, COMPLETE_MAPPING, NEW_ADDED)
    print(f"case_complete enabled={v.enabled} reasons={v.reasons}")
    check("complete_mapping_enabled", v.enabled is True)
    check("complete_no_unmapped_old", v.unmapped_old == [])
    check("complete_new_template_covered", v.uncovered_new == [])

    # 2 缺一项映射 -> fail-closed
    m = {k: val for k, val in COMPLETE_MAPPING.items() if k != "old_risk"}
    v = judge(OLD_ENTRIES, NEW_TEMPLATE, m, NEW_ADDED)
    print(f"case_missing_one enabled={v.enabled} unmapped_old={v.unmapped_old} uncovered_new={v.uncovered_new}")
    check("missing_mapping_fail_closed", v.enabled is False)
    check("missing_mapping_identified", v.unmapped_old == ["old_risk"] and v.uncovered_new == ["risk_gate"])

    # 3 多余未映射键 -> fail-closed（即使旧条目全映射）
    m = dict(COMPLETE_MAPPING, old_ghost="signal")
    v = judge(OLD_ENTRIES, NEW_TEMPLATE, m, NEW_ADDED)
    print(f"case_extra_key enabled={v.enabled} extra={v.extra_mapping_keys} dup={v.duplicate_targets}")
    check("extra_unmapped_key_fail_closed", v.enabled is False and "old_ghost" in v.extra_mapping_keys)

    # 4 新模板新增字段未标注 -> 未齐备 fail-closed
    v = judge(OLD_ENTRIES, NEW_TEMPLATE, COMPLETE_MAPPING, {})
    print(f"case_new_uncovered enabled={v.enabled} uncovered_new={v.uncovered_new}")
    check("new_template_uncovered_fail_closed", v.enabled is False and v.uncovered_new == ["audit_tag"])

    # 5 映射目标不在新模板 -> fail-closed
    m = dict(COMPLETE_MAPPING, old_risk="risk_gate_v9")
    v = judge(OLD_ENTRIES, NEW_TEMPLATE, m, NEW_ADDED)
    print(f"case_invalid_target enabled={v.enabled} reasons={v.reasons}")
    check("invalid_target_fail_closed", v.enabled is False)

    # 6 多对一冲突 -> fail-closed
    m = dict(COMPLETE_MAPPING, old_exit="entry_rule")
    v = judge(OLD_ENTRIES, NEW_TEMPLATE, m, NEW_ADDED)
    print(f"case_duplicate_target enabled={v.enabled} dup={v.duplicate_targets} uncovered={v.uncovered_new}")
    check("duplicate_target_fail_closed", v.enabled is False and v.duplicate_targets == ["entry_rule"])

    # 7 空映射 / 未迁移 -> 不启用（已迁移才启用）
    v = judge(OLD_ENTRIES, NEW_TEMPLATE, {}, NEW_ADDED)
    print(f"case_empty_mapping enabled={v.enabled} unmapped_old={v.unmapped_old}")
    check("empty_mapping_not_enabled", v.enabled is False and len(v.unmapped_old) == len(OLD_ENTRIES))

    # 8 部分迁移不部分放行：4/5 已迁移仍整体不启用
    m = {k: val for k, val in list(COMPLETE_MAPPING.items())[:4]}
    v = judge(OLD_ENTRIES, NEW_TEMPLATE, m, NEW_ADDED)
    print(f"case_partial_4of5 enabled={v.enabled} unmapped_old={v.unmapped_old}")
    check("partial_migration_no_partial_enable", v.enabled is False)

    # 9 只判据不下单：判据函数无订单输出字段
    check("judge_only_no_order", not hasattr(v, "order") and not hasattr(v, "orders"))

    passed = sum(1 for _, ok in checks if ok)
    print(f"CHECKS {passed}/{len(checks)} PASS")
    print("FORMAL_PASS_CANDIDATES 0")
    print("结论: 旧条目逐项映射+新模板齐备才启用;缺映射/多余未映射/未齐备/冲突一律fail-closed维持不启用,只判据不下单。")
    if passed != len(checks):
        raise SystemExit(1)

if __name__ == "__main__":
    main()
