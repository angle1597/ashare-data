#!/usr/bin/env python3
"""2934 MID duty checklist mechanical self-check. Only checklist, no revival."""
import os
import sys
from collections import Counter

# 6 prohibitions, wording transcribed via 2929 from 2919
PROHIBITIONS = {
    "P1": "不换分半方式重跑",
    "P2": "不扫阈值救活",
    "P3": "不改规则",
    "P4": "不以剔年结果反推新规则",
    "P5": "不以原窗中位1.5580作锚",
    "P6": "只台账不重跑不救活",
}
# Disposal order from 2929: 1:P6 -> 2:P5 -> 3:P1 -> 4:P2 -> 5:P3 -> 6:P4
ORDER = ["P6", "P5", "P1", "P2", "P3", "P4"]

DUTY_ACTIONS = [
    (1, "P6", "每轮值班开始/任一MID提议出现时", "先冻结全场,只台账不重跑不救活", "提议原文+冻结时间+revival=BLOCKED"),
    (2, "P5", "原窗数字出现时", "标注不作过线依据,不作锚/目标/恢复参照", "出现位置+原文+回退确认"),
    (3, "P1", "换分半提议/结果出现时", "不执行不上报不拼接比较", "来源+拒绝处置+未上报确认"),
    (4, "P2", "扫阈值提议/结果出现时", "不执行,扫出参数作废", "来源+作废处置+未进入后续确认"),
    (5, "P3", "改规则提议出现时", "不改,改后视为新对象不沿用台账", "提议原文+拒绝处置"),
    (6, "P4", "剔年反推/偶半5/5单独议论时", "不反推不单独作立项或过线依据", "引用数字+提议原文+降级观察确认"),
]

STOP_RULES = [
    (1, "P6", "未经裁决解除冻结即重跑/救活", "停全部后续,回退降级观察+只台账"),
    (2, "P5", "以原窗中位1.5580作锚", "停以锚议论及全部后续,回值班序1"),
    (3, "P1", "换分半方式重跑/上报拼接", "停全部后续,结果不作证据"),
    (4, "P2", "扫阈值救活/参数带入后续", "停全部后续,参数作废"),
    (5, "P3", "改规则后仍沿用MID台账", "停全部后续,不沿用台账"),
    (6, "P4", "以剔年结果反推新规则", "停全部后续,维持降级观察"),
]

formal_pass = 0
revival = "BLOCKED"
revival_condition_newly_set = 0


def main():
    checks = []

    duty_codes = [c for _, c, *_ in DUTY_ACTIONS]
    stop_codes = [c for _, c, *_ in STOP_RULES]

    checks.append(("duty_actions=6", len(DUTY_ACTIONS) == 6))
    checks.append(("stop_rules=6", len(STOP_RULES) == 6))
    checks.append(("prohibitions=6", len(PROHIBITIONS) == 6))
    checks.append(("duty_order=P6>P5>P1>P2>P3>P4", duty_codes == ORDER))
    checks.append(("stop_order=P6>P5>P1>P2>P3>P4", stop_codes == ORDER))
    # one-to-one: same code at same position, each prohibition exactly once in each list
    matched = sum(1 for d, s in zip(duty_codes, stop_codes) if d == s)
    checks.append(("matched_one_to_one=6", matched == 6))
    checks.append(("duty_covers_all_prohibitions", set(duty_codes) == set(PROHIBITIONS)))
    checks.append(("stop_covers_all_prohibitions", set(stop_codes) == set(PROHIBITIONS)))
    dup = sum(v - 1 for v in Counter(duty_codes).values() if v > 1) + \
          sum(v - 1 for v in Counter(stop_codes).values() if v > 1)
    checks.append(("duplicates=0", dup == 0))
    gaps = len(set(PROHIBITIONS) - set(duty_codes)) + len(set(PROHIBITIONS) - set(stop_codes))
    checks.append(("gaps=0", gaps == 0))
    checks.append(("formal_pass=0", formal_pass == 0))
    checks.append(("revival=BLOCKED", revival == "BLOCKED"))
    checks.append(("revival_condition_newly_set=0", revival_condition_newly_set == 0))

    # report.md cross-check if present alongside run.py
    report_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "report.md")
    report_ok = False
    if os.path.exists(report_path):
        text = open(report_path, encoding="utf-8").read()
        report_ok = (
            all(f"{code} {wording}" in text for code, wording in PROHIBITIONS.items())
            and "formal_pass=0" in text
            and "值班动作清单" in text
            and "违反即停清单" in text
            and "| 项目 | 全宇宙 | 奇半 | 偶半 |" in text
        )
    checks.append(("report_contains_6_prohibitions_and_formal_pass_0", report_ok))

    for seq, code, trigger, action, evidence in DUTY_ACTIONS:
        print(f"duty {seq}:{code} {PROHIBITIONS[code]} trigger={trigger} action={action} evidence={evidence}")
    for seq, code, violation, stop in STOP_RULES:
        print(f"stop {seq}:{code} {PROHIBITIONS[code]} violation={violation} stop={stop}")

    print(f"duty_actions={len(DUTY_ACTIONS)}")
    print(f"stop_rules={len(STOP_RULES)}")
    print(f"prohibitions={len(PROHIBITIONS)}")
    print(f"matched_one_to_one={matched}")
    print(f"gaps={gaps}")
    print(f"duplicates={dup}")
    print("state=降级观察")
    print(f"revival={revival}")
    print("rerun=BLOCKED")
    print("threshold_scan=BLOCKED")
    print("resplit=BLOCKED")
    print(f"revival_condition_newly_set={revival_condition_newly_set}")
    print(f"formal_pass={formal_pass}")

    print("CHECKS:")
    all_pass = True
    for name, ok in checks:
        print(f"  {name}: {'PASS' if ok else 'FAIL'}")
        all_pass = all_pass and ok
    print(f"result={'PASS' if all_pass else 'FAIL'}")
    return 0 if all_pass else 1


if __name__ == "__main__":
    sys.exit(main())
