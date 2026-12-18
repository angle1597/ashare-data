#!/usr/bin/env python3
"""6628 评分榜次版判定登记与复核行去重合成校验：纯合成，只打印，不采集、不碰真账。"""

CONCLUSION = "合成8/8全过，登记键date次版单行、双登记拒绝、trigger与次版状态一致才放行、副本只打印不采集，真账未碰"

# 次版状态 -> 合法 trigger 映射（合成定义）
VALID_TRIGGER = {
    "present": "in_register",   # 次版在册
    "missing": "missing_edition",  # 次版缺版
}


class Registry:
    """登记簿：键=date，每 date 只允许一行次版判定。"""

    def __init__(self):
        self.rows = {}  # date -> status

    def register(self, date, status):
        if date in self.rows:
            return False  # 双登记拒绝
        if status not in VALID_TRIGGER:
            return False
        self.rows[date] = status
        return True

    def check_review(self, date, review_row):
        """复核行校验：须存在且 trigger 与次版状态一致。"""
        if review_row is None:
            return False  # 缺复核行拒绝
        if date not in self.rows:
            return False
        return review_row.get("trigger") == VALID_TRIGGER[self.rows[date]]


def scenario1():
    # 登记键date次版单行合法
    r = Registry()
    ok = r.register("2026-12-18", "present")
    return ok and list(r.rows.items()) == [("2026-12-18", "present")]


def scenario2():
    # 双登记拒绝：同 date 第二行（无论状态）拒绝且原行不变
    r = Registry()
    assert r.register("2026-12-18", "present")
    second = r.register("2026-12-18", "missing")
    return (second is False) and r.rows == {"2026-12-18": "present"}


def scenario3():
    # 复核行trigger与在册一致
    r = Registry()
    r.register("2026-12-18", "present")
    return r.check_review("2026-12-18", {"trigger": "in_register"}) is True


def scenario4():
    # trigger与缺版一致
    r = Registry()
    r.register("2026-12-17", "missing")
    return r.check_review("2026-12-17", {"trigger": "missing_edition"}) is True


def scenario5():
    # trigger与状态不一致拒绝（在册却报缺版、缺版却报在册均拒绝）
    r = Registry()
    r.register("2026-12-18", "present")
    r.register("2026-12-17", "missing")
    a = r.check_review("2026-12-18", {"trigger": "missing_edition"})
    b = r.check_review("2026-12-17", {"trigger": "in_register"})
    return a is False and b is False


def scenario6():
    # 缺复核行拒绝
    r = Registry()
    r.register("2026-12-18", "present")
    return r.check_review("2026-12-18", None) is False


def scenario7():
    # 不同date登记不冲突
    r = Registry()
    ok1 = r.register("2026-12-17", "missing")
    ok2 = r.register("2026-12-18", "present")
    return ok1 and ok2 and len(r.rows) == 2


def scenario8():
    # 副本只打印不采集真账未碰：副本为深拷贝打印，改副本不影响原登记簿，无外部采集
    r = Registry()
    r.register("2026-12-18", "present")
    snapshot_before = dict(r.rows)
    copy_rows = dict(r.rows)  # 副本
    print(f"副本只打印: {copy_rows}")
    copy_rows["2026-12-18"] = "missing"  # 改副本
    copy_rows["2099-01-01"] = "present"
    return r.rows == snapshot_before == {"2026-12-18": "present"}


SCENARIOS = [
    ("登记键date次版单行合法", scenario1),
    ("双登记拒绝", scenario2),
    ("复核行trigger与在册一致", scenario3),
    ("trigger与缺版一致", scenario4),
    ("trigger与状态不一致拒绝", scenario5),
    ("缺复核行拒绝", scenario6),
    ("不同date登记不冲突", scenario7),
    ("副本只打印不采集真账未碰", scenario8),
]


def main():
    passed = 0
    for i, (name, fn) in enumerate(SCENARIOS, 1):
        try:
            ok = bool(fn())
        except Exception as e:  # noqa: BLE001
            ok = False
            print(f"场景{i} {name}: 异常 {e!r}")
        print(f"{'PASS' if ok else 'FAIL'} 场景{i} {name}")
        passed += int(ok)
    print(f"{passed}/8")
    assert passed == 8, f"合成校验未全过: {passed}/8"
    print(f"6628|checked|{CONCLUSION}|formal_pass=0")


if __name__ == "__main__":
    main()
