"""6625 双时点执行记录登记去重守卫合成校验（纯合成，非交易样本）。

机制：6620 顺序执行须单行登记防重复执行串账；冻结登记键 date+step，
重复登记拒绝，缺登记执行无效，未到 16:40 只打印不预判（提前登记拒绝）。
"""

STEPS = ["step1", "step2", "step3"]
EARLIEST = "16:40"
CONCLUSION = "合成8/8通过，登记键date+step唯一，重复登记拒绝，缺登记执行无效，未到16:40不预判"


class Registry:
    """单行登记表：键为 (date, step)，同键只能登记一次。"""

    def __init__(self):
        self.records = set()

    def register(self, date, step, now="16:40"):
        # 未到 16:40：只打印不预判，提前登记拒绝
        if now < EARLIEST:
            return False
        if step not in STEPS:
            return False
        key = (date, step)  # 登记键 date+step
        if key in self.records:  # 重复登记拒绝
            return False
        idx = STEPS.index(step)
        if idx > 0 and (date, STEPS[idx - 1]) not in self.records:
            return False  # 跳步登记拒绝：前一步未登记
        self.records.add(key)
        return True

    def execute(self, date, step):
        # 缺登记执行无效
        if (date, step) not in self.records:
            return "INVALID"
        return "OK"


def scenario_1_key_legal():
    r = Registry()
    ok = r.register("2026-12-18", "step1", now="16:40")
    return ok is True and ("2026-12-18", "step1") in r.records


def scenario_2_duplicate_rejected():
    r = Registry()
    first = r.register("2026-12-18", "step1", now="16:40")
    second = r.register("2026-12-18", "step1", now="16:41")
    return first is True and second is False and len(r.records) == 1


def scenario_3_missing_registration_invalid():
    r = Registry()
    return r.execute("2026-12-18", "step1") == "INVALID"


def scenario_4_three_steps_sequential():
    r = Registry()
    results = [r.register("2026-12-18", s, now="16:40") for s in STEPS]
    execs = [r.execute("2026-12-18", s) for s in STEPS]
    return results == [True, True, True] and execs == ["OK", "OK", "OK"]


def scenario_5_skip_step_rejected():
    r = Registry()
    skip_first = r.register("2026-12-18", "step2", now="16:40")
    r2 = Registry()
    r2.register("2026-12-18", "step1", now="16:40")
    skip_third = r2.register("2026-12-18", "step3", now="16:40")
    return skip_first is False and skip_third is False


def scenario_6_same_day_different_step_no_conflict():
    r = Registry()
    a = r.register("2026-12-18", "step1", now="16:40")
    b = r.register("2026-12-18", "step2", now="16:40")
    return a is True and b is True and len(r.records) == 2


def scenario_7_different_day_same_step_no_conflict():
    r = Registry()
    a = r.register("2026-12-18", "step1", now="16:40")
    b = r.register("2026-12-19", "step1", now="16:40")
    return a is True and b is True and len(r.records) == 2


def scenario_8_before_1640_rejected():
    r = Registry()
    early = r.register("2026-12-18", "step1", now="13:07")
    return early is False and len(r.records) == 0


SCENARIOS = [
    ("登记键date+step合法", scenario_1_key_legal),
    ("重复登记拒绝", scenario_2_duplicate_rejected),
    ("缺登记执行INVALID", scenario_3_missing_registration_invalid),
    ("三步顺序登记合法", scenario_4_three_steps_sequential),
    ("跳步登记拒绝", scenario_5_skip_step_rejected),
    ("同日不同step不冲突", scenario_6_same_day_different_step_no_conflict),
    ("不同日同step不冲突", scenario_7_different_day_same_step_no_conflict),
    ("未到16:40提前登记拒绝", scenario_8_before_1640_rejected),
]


def main():
    passed = 0
    for i, (name, fn) in enumerate(SCENARIOS, 1):
        ok = fn()
        print(f"{'PASS' if ok else 'FAIL'} {i}/8 {name}")
        if ok:
            passed += 1
    print(f"{passed}/8")
    assert passed == 8, f"only {passed}/8 passed"
    print(f"6625|checked|{CONCLUSION}|formal_pass=0")


if __name__ == "__main__":
    main()
