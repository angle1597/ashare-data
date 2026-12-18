#!/usr/bin/env python3
"""6626 STOP对账INVALID次查复核行衔接合成校验: 纯合成, 只打印, 未到16:45不实查."""
from datetime import datetime, time, timedelta

CONCLUSION = "合成8/8通过，复核行trigger/顺延与次查变厚未变厚一致，缺复核行拒绝，未到16:45不实查"
CHECK_TIME = time(16, 45)

def at_1645(d):
    return datetime.combine(d, CHECK_TIME)

def next_trading_day(d):
    # 合成: 跳过周末
    nd = d + timedelta(days=1)
    while nd.weekday() >= 5:
        nd += timedelta(days=1)
    return nd

def validate_review(invalid_day, review_row, next_check_day, next_check_thickened, now):
    """
    review_row: dict or None, keys: trigger (bool/None), deferred_to (datetime/None), silent_defer (bool)
    返回 (ok, action) action in {trigger, defer, reject, wait}
    规则:
    - 缺复核行而静默顺延 -> reject
    - INVALID日复核行trigger须标记 (trigger is not None)
    - 顺延时点须为次查16:45 (首次顺延) ; 未变厚再顺延下个交易日16:45
    - 次查变厚: trigger须True且不顺延; 次查未变厚: trigger须False且顺延
    - trigger与次查状态不一致 -> reject
    - 顺延时点非未来 (<= now, 且已到次查判定后) -> reject
    - 未到16:45不实查 -> wait (不判定变厚)
    """
    if review_row is None:
        return False, "reject"  # 缺复核行静默顺延拒绝
    trigger = review_row.get("trigger")
    deferred_to = review_row.get("deferred_to")
    if trigger is None:
        return False, "reject"  # trigger未标记
    # 未到次查16:45: 不实查, 只等待; 此时顺延时点应等于次查16:45
    next_check_dt = at_1645(next_check_day)
    if now < next_check_dt:
        if deferred_to != next_check_dt:
            return False, "reject"
        return True, "wait"
    # 已到次查时点: 判定变厚/未变厚与trigger一致性
    if next_check_thickened:
        if trigger is not True:
            return False, "reject"  # 不一致
        if deferred_to is not None:
            return False, "reject"  # 变厚触发不顺延
        return True, "trigger"
    else:
        if trigger is not False:
            return False, "reject"  # 不一致
        expected = at_1645(next_trading_day(next_check_day))
        if deferred_to != expected:
            return False, "reject"
        if deferred_to <= now:
            return False, "reject"  # 非未来
        return True, "defer"

def main():
    from datetime import date
    invalid = date(2026, 12, 17)      # 周四 INVALID日 (合成)
    next_check = date(2026, 12, 18)   # 周五 次查
    after_next = next_trading_day(next_check)  # 周一 2026-12-21
    now_before = datetime(2026, 12, 18, 13, 7)   # 未到16:45
    now_after = datetime(2026, 12, 18, 16, 46)   # 已过次查

    scenarios = []

    # 1 INVALID日复核行trigger须标记: trigger=None 应拒绝, 标记后等待态通过
    ok_bad, _ = validate_review(invalid, {"trigger": None, "deferred_to": at_1645(next_check)}, next_check, False, now_before)
    ok_good, act = validate_review(invalid, {"trigger": False, "deferred_to": at_1645(next_check)}, next_check, False, now_before)
    scenarios.append(("1 INVALID日复核行trigger须标记", (not ok_bad) and ok_good and act == "wait"))

    # 2 顺延时点须为次查16:45: 错时点拒绝, 正时点通过
    ok_bad, _ = validate_review(invalid, {"trigger": False, "deferred_to": datetime(2026, 12, 18, 15, 0)}, next_check, False, now_before)
    ok_good, _ = validate_review(invalid, {"trigger": False, "deferred_to": at_1645(next_check)}, next_check, False, now_before)
    scenarios.append(("2 顺延时点须为次查16:45", (not ok_bad) and ok_good))

    # 3 次查变厚trigger触发不顺延
    ok, act = validate_review(invalid, {"trigger": True, "deferred_to": None}, next_check, True, now_after)
    ok_bad, _ = validate_review(invalid, {"trigger": True, "deferred_to": at_1645(after_next)}, next_check, True, now_after)
    scenarios.append(("3 次查变厚trigger触发不顺延", ok and act == "trigger" and not ok_bad))

    # 4 次查未变厚顺延下个交易日16:45
    ok, act = validate_review(invalid, {"trigger": False, "deferred_to": at_1645(after_next)}, next_check, False, now_after)
    scenarios.append(("4 次查未变厚顺延下个交易日16:45", ok and act == "defer" and after_next.weekday() < 5))

    # 5 缺复核行静默顺延拒绝
    ok, act = validate_review(invalid, None, next_check, False, now_after)
    scenarios.append(("5 缺复核行静默顺延拒绝", (not ok) and act == "reject"))

    # 6 trigger与次查状态不一致拒绝 (变厚却trigger=False / 未变厚却trigger=True)
    ok1, _ = validate_review(invalid, {"trigger": False, "deferred_to": at_1645(after_next)}, next_check, True, now_after)
    ok2, _ = validate_review(invalid, {"trigger": True, "deferred_to": None}, next_check, False, now_after)
    scenarios.append(("6 trigger与次查状态不一致拒绝", (not ok1) and (not ok2)))

    # 7 顺延时点非未来拒绝 (未变厚顺延到过去/当前时点)
    ok_bad, _ = validate_review(invalid, {"trigger": False, "deferred_to": at_1645(next_check)}, next_check, False, now_after)
    # deferred_to == 次查16:45 <= now_after, 且 != 期望的下个交易日16:45
    scenarios.append(("7 顺延时点非未来拒绝", not ok_bad and at_1645(next_check) <= now_after))

    # 8 未到16:45不实查: 即使声称变厚, 也只 wait 不 trigger
    ok, act = validate_review(invalid, {"trigger": False, "deferred_to": at_1645(next_check)}, next_check, True, now_before)
    scenarios.append(("8 未到16:45不实查", ok and act == "wait" and now_before < at_1645(next_check)))

    passed = 0
    for name, ok in scenarios:
        print(f"{'PASS' if ok else 'FAIL'} {name}")
        passed += int(ok)
    print(f"{passed}/8")
    assert passed == 8, f"only {passed}/8 passed"
    print(f"6626|checked|{CONCLUSION}|formal_pass=0")

if __name__ == "__main__":
    main()
