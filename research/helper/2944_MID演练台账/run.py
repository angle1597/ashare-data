#!/usr/bin/env python3
"""2944 MID演练结果入台账：自包含校验台账字段齐备与计数一致，只台账不救活。"""
import os
import sys

LEDGER = {
    "item": "2944 MID演练结果入台账",
    "source_item": "2939 MID值班桌面演练",
    "drill_date": "2026-12-15",  # 沿2939打勾日
    "scenarios_total": 12,
    "violation_scenarios": 6,
    "compliant_scenarios": 6,
    "violation_triggered": 6,
    "compliant_not_triggered": 6,
    "all_synthetic": 1,
    "synthetic_label": "全部合成/DRYRUN，非真实事件",
    "status": "降级观察",
    "revival": "BLOCKED",
    "revival_condition": "未核实，未新设",
    "revival_condition_newly_set": 0,
    "formal_pass": 0,
}

PROHIBITIONS = {
    "P1": "不换分半方式重跑",
    "P2": "不扫阈值救活",
    "P3": "不改规则",
    "P4": "不以剔年结果反推新规则",
    "P5": "不以原窗中位1.5580作锚",
    "P6": "只台账不重跑不救活",
}

# 每禁则违反+合规各1，判定沿2939
SCENARIOS = [
    ("V-P6", "P6", "violation", "triggered"),
    ("V-P5", "P5", "violation", "triggered"),
    ("V-P1", "P1", "violation", "triggered"),
    ("V-P2", "P2", "violation", "triggered"),
    ("V-P3", "P3", "violation", "triggered"),
    ("V-P4", "P4", "violation", "triggered"),
    ("C-P6", "P6", "compliant", "not_triggered"),
    ("C-P5", "P5", "compliant", "not_triggered"),
    ("C-P1", "P1", "compliant", "not_triggered"),
    ("C-P2", "P2", "compliant", "not_triggered"),
    ("C-P3", "P3", "compliant", "not_triggered"),
    ("C-P4", "P4", "compliant", "not_triggered"),
]

REQUIRED_FIELDS = [
    "item", "source_item", "drill_date", "scenarios_total",
    "violation_scenarios", "compliant_scenarios", "violation_triggered",
    "compliant_not_triggered", "all_synthetic", "synthetic_label",
    "status", "revival", "revival_condition",
    "revival_condition_newly_set", "formal_pass",
]


def main():
    checks = []

    def check(name, ok):
        checks.append((name, bool(ok)))
        print(f"CHECK {name}={'PASS' if ok else 'FAIL'}")

    # 字段齐备
    check("fields_complete", all(k in LEDGER and LEDGER[k] not in (None, "") for k in REQUIRED_FIELDS))
    check("drill_date_2026_12_15", LEDGER["drill_date"] == "2026-12-15")
    # 计数一致
    check("count_total_12", LEDGER["scenarios_total"] == 12 == len(SCENARIOS))
    check("count_split_6_plus_6",
          LEDGER["violation_scenarios"] + LEDGER["compliant_scenarios"] == LEDGER["scenarios_total"])
    viol = [s for s in SCENARIOS if s[2] == "violation"]
    comp = [s for s in SCENARIOS if s[2] == "compliant"]
    check("violation_count_6", len(viol) == LEDGER["violation_scenarios"] == 6)
    check("compliant_count_6", len(comp) == LEDGER["compliant_scenarios"] == 6)
    check("violation_triggered_6_of_6",
          sum(1 for s in viol if s[3] == "triggered") == LEDGER["violation_triggered"] == 6)
    check("compliant_not_triggered_6_of_6",
          sum(1 for s in comp if s[3] == "not_triggered") == LEDGER["compliant_not_triggered"] == 6)
    # 禁则覆盖 P1-P6 每条违反+合规各1
    coverage_ok = all(
        sum(1 for s in viol if s[1] == p) == 1 and sum(1 for s in comp if s[1] == p) == 1
        for p in PROHIBITIONS
    )
    check("prohibitions_P1_P6_coverage", coverage_ok and len(PROHIBITIONS) == 6)
    # 状态/复活/合成/formal_pass
    check("all_synthetic_1", LEDGER["all_synthetic"] == 1 and "合成/DRYRUN" in LEDGER["synthetic_label"])
    check("status_downgrade_observation", LEDGER["status"] == "降级观察")
    check("revival_blocked", LEDGER["revival"] == "BLOCKED")
    check("revival_condition_not_newly_set",
          LEDGER["revival_condition_newly_set"] == 0 and "未核实" in LEDGER["revival_condition"])
    check("formal_pass_0", LEDGER["formal_pass"] == 0)

    # 核 report.md
    here = os.path.dirname(os.path.abspath(__file__))
    report_path = os.path.join(here, "report.md")
    try:
        with open(report_path, encoding="utf-8") as f:
            report = f.read()
    except OSError:
        report = ""
    check("report_exists", bool(report))
    check("report_has_P2_fixed_table", "P2固定表" in report and "| 项目 | 全宇宙 | 奇半 | 偶半 |" in report)
    check("report_has_ledger_date", "2026-12-15" in report and "演练日期" in report)
    check("report_has_counts",
          "场景数" in report and "违反触发 6/6" in report and "合规不触发 6/6" in report)
    check("report_has_synthetic_label", "合成/DRYRUN" in report and "非真实事件" in report)
    check("report_has_status_revival",
          "降级观察" in report and "revival=BLOCKED" in report and "formal_pass=0" in report)
    check("report_has_prohibitions",
          all(f"{p} {t}" in report for p, t in PROHIBITIONS.items()))

    print(f"drill_date={LEDGER['drill_date']}")
    print(f"scenarios_total={LEDGER['scenarios_total']} violation_scenarios={LEDGER['violation_scenarios']} "
          f"compliant_scenarios={LEDGER['compliant_scenarios']} all_synthetic={LEDGER['all_synthetic']}")
    print(f"violation_triggered={LEDGER['violation_triggered']}/6 "
          f"compliant_not_triggered={LEDGER['compliant_not_triggered']}/6")
    print(f"status={LEDGER['status']} revival={LEDGER['revival']} "
          f"revival_condition_newly_set={LEDGER['revival_condition_newly_set']} formal_pass={LEDGER['formal_pass']}")
    print("conclusion=2939演练结论已入MID观察台账，只台账不救活、不新设复活条件")

    passed = sum(1 for _, ok in checks if ok)
    print(f"CHECKS {passed}/{len(checks)} {'PASS' if passed == len(checks) else 'FAIL'}")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
