#!/usr/bin/env python3
"""2948 门关归档演练入台账：自包含校验台账字段齐备与计数一致，只台账不回测。

依据 2943_门关归档演练/report.md 与 output.txt：
合成演练、空模板未判定/填满待判定/F1-F4停人工核不出信号、CHECKS16/16、formal_pass=0。
"""
import os
import sys

LEDGER = {
    "item": "2948 门关归档演练入台账",
    "source_item": "2943 门关归档接入桌面演练",
    "drill_date": "2026-12-15",
    "scenario_groups": 5,
    "checks_total": 16,
    "checks_passed": 16,
    "template_fields": 12,
    "access_steps": 8,
    "fail_branches": 4,
    "verdict_empty": "未判定",
    "verdict_filled": "模板完整-待判定",
    "verdict_any_unverified": "未判定",
    "fail_action": "停/人工核/不出信号",
    "hash_change_on_edit": 1,
    "all_synthetic": 1,
    "synthetic_label": "全部合成/DRYRUN（SYNTHETIC-DRYRUN），非真实数据",
    "formal_pass": 0,
}

# 场景组 -> (检查项数, 判定登记)，沿2943 output.txt 16项
SCENARIOS = [
    ("S1", "空模板", 3, "未判定"),
    ("S2", "合成填满", 1, "模板完整-待判定"),
    ("S3", "任一字段未核实", 4, "未判定"),
    ("S4", "FAIL分支触发", 5, "停/人工核/不出信号"),
    ("S5", "改一字段哈希", 3, "哈希变"),
]

REQUIRED_FIELDS = [
    "item", "source_item", "drill_date", "scenario_groups",
    "checks_total", "checks_passed", "template_fields", "access_steps",
    "fail_branches", "verdict_empty", "verdict_filled",
    "verdict_any_unverified", "fail_action", "hash_change_on_edit",
    "all_synthetic", "synthetic_label", "formal_pass",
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
    check("scenario_groups_5", LEDGER["scenario_groups"] == 5 == len(SCENARIOS))
    check("checks_total_16", LEDGER["checks_total"] == 16 == sum(s[2] for s in SCENARIOS))
    check("checks_split_3_1_4_5_3", [s[2] for s in SCENARIOS] == [3, 1, 4, 5, 3])
    check("checks_passed_16_of_16", LEDGER["checks_passed"] == LEDGER["checks_total"] == 16)
    check("template_fields_12", LEDGER["template_fields"] == 12)
    check("access_steps_8", LEDGER["access_steps"] == 8)
    check("fail_branches_4", LEDGER["fail_branches"] == 4)
    # 判定登记
    check("verdict_empty_undecided", LEDGER["verdict_empty"] == "未判定")
    check("verdict_filled_pending", LEDGER["verdict_filled"] == "模板完整-待判定")
    check("verdict_any_unverified_undecided", LEDGER["verdict_any_unverified"] == "未判定")
    check("fail_action_stop_manual_no_signal", LEDGER["fail_action"] == "停/人工核/不出信号")
    check("scenario_verdicts_match",
          SCENARIOS[0][3] == LEDGER["verdict_empty"]
          and SCENARIOS[1][3] == LEDGER["verdict_filled"]
          and SCENARIOS[2][3] == LEDGER["verdict_any_unverified"]
          and SCENARIOS[3][3] == LEDGER["fail_action"]
          and LEDGER["hash_change_on_edit"] == 1)
    # 合成标注 / formal_pass
    check("all_synthetic_1", LEDGER["all_synthetic"] == 1 and "合成/DRYRUN" in LEDGER["synthetic_label"]
          and "非真实数据" in LEDGER["synthetic_label"])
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
    check("report_has_counts", "场景组数" in report and "CHECKS 16/16 PASS" in report
          and "模板字段数" in report and "FAIL分支数" in report)
    check("report_has_verdicts", "判定-空模板" in report and "模板完整-待判定" in report
          and "停/人工核/不出信号" in report)
    check("report_has_synthetic_label", "合成/DRYRUN" in report and "非真实数据" in report)
    check("report_has_formal_pass_0", "formal_pass=0" in report)

    print(f"drill_date={LEDGER['drill_date']}")
    print(f"scenario_groups={LEDGER['scenario_groups']} checks={LEDGER['checks_passed']}/{LEDGER['checks_total']} "
          f"template_fields={LEDGER['template_fields']} access_steps={LEDGER['access_steps']} "
          f"fail_branches={LEDGER['fail_branches']} all_synthetic={LEDGER['all_synthetic']}")
    print(f"verdict_empty={LEDGER['verdict_empty']} verdict_filled={LEDGER['verdict_filled']} "
          f"verdict_any_unverified={LEDGER['verdict_any_unverified']} fail_action={LEDGER['fail_action']}")
    print(f"formal_pass={LEDGER['formal_pass']}")
    print("conclusion=2943演练结论已入判据台账，只台账不回测、不新设判据")

    passed = sum(1 for _, ok in checks if ok)
    print(f"CHECKS {passed}/{len(checks)} {'PASS' if passed == len(checks) else 'FAIL'}")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
