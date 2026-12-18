#!/usr/bin/env python3
"""6627 冲突合并统计对账INVALID处置合成演练：纯合成守卫，只打印不跑收益。"""
import copy

CONCLUSION = "合成8/8通过，INVALID只留痕不改数，次日新行合法，重放回填改判拒绝，不跑收益"


def reconcile(left_n, right_n):
    """单边多出（两边计数不一致）判 INVALID，一致判 VALID。"""
    return "VALID" if left_n == right_n else "INVALID"


def apply_invalid(counts, log, date, left_n, right_n):
    """INVALID 只留痕不改数：原计数原样保留，仅追加日志。"""
    status = reconcile(left_n, right_n)
    assert status == "INVALID"
    log.append(f"{date} INVALID left={left_n} right={right_n} 只留痕不改数")
    return counts  # 不改数


def add_row(ledger, date, row):
    """次日新行合法：日期严格大于已有最大日期且不存在时允许新增。"""
    if date in ledger:
        return False
    if ledger and date <= max(ledger):
        return False
    ledger[date] = dict(row)
    return True


def replay_reconcile(reconciled_dates, date):
    """重放对账拒绝：已对账日期再次对账拒绝。"""
    if date in reconciled_dates:
        return False
    reconciled_dates.add(date)
    return True


def backfill_rejudge(ledger, date, new_status, today):
    """回填改判拒绝：历史日期已判 INVALID 不得回填改判为 VALID。"""
    if date < today and ledger.get(date, {}).get("status") == "INVALID" and new_status != "INVALID":
        return False
    return True


def manual_edit_valid_n(record, new_valid_n, source):
    """手工改 valid_n 拒绝：非系统对账来源不得改 valid_n。"""
    if source == "manual":
        return False
    record["valid_n"] = new_valid_n
    return True


def merge_stats(days):
    """INVALID 日统计不计入合并：只合并 VALID 日的 valid_n。"""
    return sum(d["valid_n"] for d in days if d["status"] == "VALID")


def main():
    results = []

    # 1 单边多出判INVALID
    ok = reconcile(10, 11) == "INVALID" and reconcile(11, 10) == "INVALID"
    assert ok
    results.append(("单边多出判INVALID", ok))

    # 2 INVALID只留痕不改数
    counts = {"valid_n": 10, "left_n": 10, "right_n": 11}
    before = copy.deepcopy(counts)
    log = []
    after = apply_invalid(counts, log, "2026-12-17", 10, 11)
    ok = after == before and len(log) == 1 and "INVALID" in log[0]
    assert ok
    results.append(("INVALID只留痕不改数", ok))

    # 3 次日新行合法
    ledger = {"2026-12-17": {"status": "INVALID", "valid_n": 10}}
    ok = add_row(ledger, "2026-12-18", {"status": "VALID", "valid_n": 12}) is True \
        and ledger["2026-12-18"]["valid_n"] == 12 \
        and add_row(ledger, "2026-12-18", {"status": "VALID", "valid_n": 99}) is False
    assert ok
    results.append(("次日新行合法", ok))

    # 4 重放对账拒绝
    reconciled = {"2026-12-17"}
    ok = replay_reconcile(reconciled, "2026-12-17") is False \
        and replay_reconcile(reconciled, "2026-12-18") is True
    assert ok
    results.append(("重放对账拒绝", ok))

    # 5 回填改判拒绝
    ledger2 = {"2026-12-17": {"status": "INVALID", "valid_n": 10}}
    ok = backfill_rejudge(ledger2, "2026-12-17", "VALID", today="2026-12-18") is False \
        and ledger2["2026-12-17"]["status"] == "INVALID"
    assert ok
    results.append(("回填改判拒绝", ok))

    # 6 手工改valid_n拒绝
    record = {"valid_n": 10}
    ok = manual_edit_valid_n(record, 11, source="manual") is False and record["valid_n"] == 10
    assert ok
    results.append(("手工改valid_n拒绝", ok))

    # 7 对账一致VALID
    ok = reconcile(12, 12) == "VALID"
    assert ok
    results.append(("对账一致VALID", ok))

    # 8 INVALID日统计不计入合并
    days = [
        {"date": "2026-12-16", "status": "VALID", "valid_n": 8},
        {"date": "2026-12-17", "status": "INVALID", "valid_n": 10},
        {"date": "2026-12-18", "status": "VALID", "valid_n": 12},
    ]
    ok = merge_stats(days) == 20
    assert ok
    results.append(("INVALID日统计不计入合并", ok))

    for i, (name, ok) in enumerate(results, 1):
        print(f"{'PASS' if ok else 'FAIL'} {i}/8 {name}")
    passed = sum(1 for _, ok in results if ok)
    print(f"{passed}/8")
    assert passed == 8
    print(f"6627|checked|{CONCLUSION}|formal_pass=0")


if __name__ == "__main__":
    main()
