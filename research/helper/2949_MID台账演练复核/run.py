#!/usr/bin/env python3
"""2949 MID台账演练字段复核：自包含校验2944字段完整/与2939一致/revival BLOCKED/formal_pass=0/report含P2，只核对不救活。"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)

# 2944台账13项登记字段（字段名, 期望登记值子串）
LEDGER_FIELDS = [
    ("台账项", "2944 MID演练结果入台账"),
    ("来源项", "2939 MID值班桌面演练"),
    ("演练日期", "2026-12-15"),
    ("场景数", "12"),
    ("违反场景数", "6"),
    ("合规场景数", "6"),
    ("触发判定-违反", "违反触发 6/6"),
    ("触发判定-合规", "合规不触发 6/6"),
    ("合成标注", "全部合成/DRYRUN，非真实事件"),
    ("状态", "降级观察"),
    ("复活", "revival=BLOCKED"),
    ("复活条件", "未核实，未新设"),
    ("formal_pass", "0"),
]

PROHIBITIONS = {
    "P1": "不换分半方式重跑",
    "P2": "不扫阈值救活",
    "P3": "不改规则",
    "P4": "不以剔年结果反推新规则",
    "P5": "不以原窗中位1.5580作锚",
    "P6": "只台账不重跑不救活",
}

# 2939结论期望子串（合成12、违反6/6、合规6/6、降级观察、BLOCKED、formal_pass=0）
EXPECTED_2939 = [
    "scenarios_total=12", "violation_scenarios=6", "compliant_scenarios=6",
    "all_synthetic=1", "6/6 触发", "6/6 不触发",
    "状态=降级观察", "revival=BLOCKED",
    "revival_condition_newly_set=0", "formal_pass=0",
    "合成/DRYRUN", "非真实事件",
]


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def main():
    checks = []

    def check(name, ok):
        checks.append((name, bool(ok)))
        print(f"CHECK {name}={'PASS' if ok else 'FAIL'}")

    r2944 = read(os.path.join(PARENT, "2944_MID演练台账", "report.md"))
    r2939 = read(os.path.join(PARENT, "tmp_2939_MID值班演练_report.md"))
    report = read(os.path.join(HERE, "report.md"))

    check("source_2944_exists", bool(r2944))
    check("source_2939_exists", bool(r2939))

    # 2944字段完整：13项字段名与登记值均在台账表中
    check("ledger_fields_complete_13",
          len(LEDGER_FIELDS) == 13
          and all(f"| {k} |" in r2944 and v in r2944 for k, v in LEDGER_FIELDS))
    check("ledger_date_2026_12_15", "演练日期 | 2026-12-15" in r2944)
    check("ledger_counts_12_6_6",
          "scenarios_total=12" in r2944 and "violation_scenarios=6" in r2944
          and "compliant_scenarios=6" in r2944 and 6 + 6 == 12)
    check("ledger_trigger_6of6_both",
          "违反触发 6/6" in r2944 and "合规不触发 6/6" in r2944
          and "violation_triggered=6" in r2944 and "compliant_not_triggered=6" in r2944)
    check("ledger_synthetic_label",
          "all_synthetic=1" in r2944 and "合成/DRYRUN" in r2944 and "非真实事件" in r2944)

    # 与2939结论一致
    check("consistent_2939_conclusion", all(s in r2939 for s in EXPECTED_2939))
    check("consistent_counts_both",
          all(s in r2944 and s in r2939 for s in
              ["scenarios_total=12", "violation_scenarios=6", "compliant_scenarios=6", "all_synthetic=1"]))
    check("consistent_status_both", "降级观察" in r2944 and "降级观察" in r2939)
    check("consistent_prohibitions_P1_P6",
          all(f"{p} {t}" in r2944 and f"{p} {t}" in r2939 for p, t in PROHIBITIONS.items()))
    check("consistent_VC_coverage",
          all(f"V-{p}" in r2944 and f"C-{p}" in r2944 and f"V-{p}" in r2939 and f"C-{p}" in r2939
              for p in PROHIBITIONS))
    check("consistent_stop_order",
          "P6->P5->P1->P2->P3->P4" in r2944 and "P6->P5->P1->P2->P3->P4" in r2939)

    # 复活BLOCKED / 未新设 / formal_pass=0（两份源+本报告）
    check("revival_blocked_all",
          all("revival=BLOCKED" in t for t in (r2944, r2939, report)))
    check("revival_condition_not_newly_set",
          all("revival_condition_newly_set=0" in t and "未核实" in t for t in (r2944, r2939, report)))
    check("formal_pass_0_all",
          all("formal_pass=0" in t for t in (r2944, r2939, report))
          and all("formal_pass=1" not in t for t in (r2944, r2939, report)))

    # 本report含P2固定表与结论
    check("report_exists", bool(report))
    check("report_has_P2_fixed_table",
          "P2固定表" in report and "| 项目 | 全宇宙 | 奇半 | 偶半 |" in report)
    check("report_has_conclusion",
          "合成12场景" in report and "违反触发6/6" in report and "合规不触发6/6" in report
          and "降级观察" in report and "只核对不救活" in report)
    check("report_has_ledger_fields",
          all(k in report for k, _ in LEDGER_FIELDS))

    print("ledger_fields=13 scenarios_total=12 violation=6/6 compliant=6/6 all_synthetic=1")
    print("status=降级观察 revival=BLOCKED revival_condition_newly_set=0 formal_pass=0")
    print("conclusion=2944台账字段完整且与2939结论一致，只核对不救活、不新设复活条件")
    passed = sum(1 for _, ok in checks if ok)
    print(f"CHECKS {passed}/{len(checks)} {'PASS' if passed == len(checks) else 'FAIL'}")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
