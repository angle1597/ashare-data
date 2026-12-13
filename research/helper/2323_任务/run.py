# 2323 2318新结论与旧结论差异留痕判据 SYNTHETIC 合成验证，只判据不下单
# 启用须：新旧结论差异逐项留痕（字段/旧值/新值/理由）、新复核人独立、判定前出具。
# 差异未留痕/留痕不全维持 NO_GO+STOP（fail-closed）。


def _nonempty(v):
    return v is not None and str(v).strip() != ""


def judge(actual_diffs, traces, old_reviewer, new_reviewer, freezer, recorder, before_judgment):
    """actual_diffs: {字段: (旧值, 新值)}，仅含真差异（旧值 != 新值）。
    traces: [{'field','old_value','new_value','reason'}, ...] 逐项留痕。"""
    # 新复核人独立：异于原复核人、冻结人、记录人
    if not _nonempty(new_reviewer) or new_reviewer == old_reviewer or new_reviewer in (freezer, recorder):
        return False, "REVIEWER_NOT_INDEPENDENT_NO_GO_STOP"
    # 判定前出具
    if not before_judgment:
        return False, "LATE_TRACE_NO_GO_STOP"
    # 有差异却完全未留痕
    if actual_diffs and not traces:
        return False, "DIFF_UNTRACED_NO_GO_STOP"
    # 逐项核留痕：字段/旧值/新值/理由齐全、无重复、无多余、旧新值与实际差异一致
    seen = set()
    for t in traces or []:
        field = t.get("field")
        if not (_nonempty(field) and _nonempty(t.get("old_value"))
                and _nonempty(t.get("new_value")) and _nonempty(t.get("reason"))):
            return False, "DIFF_TRACE_INCOMPLETE_NO_GO_STOP"
        if field in seen or field not in actual_diffs:
            return False, "DIFF_TRACE_INCOMPLETE_NO_GO_STOP"
        old_v, new_v = actual_diffs[field]
        if str(t["old_value"]) != str(old_v) or str(t["new_value"]) != str(new_v):
            return False, "DIFF_TRACE_INCOMPLETE_NO_GO_STOP"
        seen.add(field)
    # 任一实际差异未被留痕覆盖 = 留痕不全
    if seen != set(actual_diffs):
        return False, "DIFF_TRACE_INCOMPLETE_NO_GO_STOP"
    return True, "ENABLED_DIFF_TRACED"


DIFFS = {"verdict": ("NO_GO", "GO"), "tolerance": ("0.5%", "1.0%")}
FULL_TRACE = [
    {"field": "verdict", "old_value": "NO_GO", "new_value": "GO", "reason": "新证据复核"},
    {"field": "tolerance", "old_value": "0.5%", "new_value": "1.0%", "reason": "容差理由事前冻结"},
]
BASE = dict(actual_diffs=DIFFS, traces=FULL_TRACE, old_reviewer="R1",
            new_reviewer="R2", freezer="F", recorder="L", before_judgment=True)


def case(**over):
    kw = dict(BASE)
    kw.update(over)
    return kw


CASES = [
    ("all_ok", case(), True, "ENABLED"),
    ("no_actual_diff", case(actual_diffs={}, traces=[]), True, "ENABLED"),
    ("diff_untraced", case(traces=[]), False, "DIFF_UNTRACED"),
    ("partial_trace", case(traces=FULL_TRACE[:1]), False, "DIFF_TRACE_INCOMPLETE"),
    ("missing_reason", case(traces=[dict(FULL_TRACE[0], reason=""), FULL_TRACE[1]]),
     False, "DIFF_TRACE_INCOMPLETE"),
    ("missing_field", case(traces=[dict(FULL_TRACE[0], field=""), FULL_TRACE[1]]),
     False, "DIFF_TRACE_INCOMPLETE"),
    ("value_mismatch", case(traces=[dict(FULL_TRACE[0], old_value="GO"), FULL_TRACE[1]]),
     False, "DIFF_TRACE_INCOMPLETE"),
    ("extra_trace_field", case(traces=FULL_TRACE + [
        {"field": "scope", "old_value": "A", "new_value": "B", "reason": "无实际差异"}]),
     False, "DIFF_TRACE_INCOMPLETE"),
    ("reviewer_not_independent", case(new_reviewer="R1"), False, "REVIEWER_NOT_INDEPENDENT"),
    ("reviewer_is_freezer", case(new_reviewer="F"), False, "REVIEWER_NOT_INDEPENDENT"),
    ("late_trace", case(before_judgment=False), False, "LATE_TRACE"),
]


def main():
    passed = 0
    for name, kw, exp_enabled, exp_sub in CASES:
        enabled, verdict = judge(**kw)
        ok = (enabled == exp_enabled and exp_sub in verdict)
        passed += ok
        print(f"{name} enabled={enabled} verdict={verdict} "
              f"expected_enabled={exp_enabled} {'OK' if ok else 'FAIL'}")
    print(f"CHECKS {passed}/{len(CASES)} {'PASS' if passed == len(CASES) else 'FAIL'}")
    print("FORMAL_PASS_CANDIDATES 0")


if __name__ == "__main__":
    main()
