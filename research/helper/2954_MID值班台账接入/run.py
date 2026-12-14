#!/usr/bin/env python3
"""2954 MID值班台账接入：结构化校验2949源结论已接入值班清单台账核对步骤(S1-S8)，只清单不救活。"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)
SRC_2949 = os.path.join(PARENT, "up_2949_MID台账演练复核.md")

# 2949原文13项台账字段
LEDGER_FIELDS = [
    "台账项", "来源项", "演练日期", "场景数", "违反场景数", "合规场景数",
    "触发判定-违反", "触发判定-合规", "合成标注", "状态", "复活",
    "复活条件", "formal_pass",
]

# 2949原文6禁则
PROHIBITIONS = {
    "P1": "不换分半方式重跑",
    "P2": "不扫阈值救活",
    "P3": "不改规则",
    "P4": "不以剔年结果反推新规则",
    "P5": "不以原窗中位1.5580作锚",
    "P6": "只台账不重跑不救活",
}

# 2949结论期望子串（源文件须含）
EXPECTED_2949 = [
    "13项", "合成12场景", "违反触发6/6", "合规不触发6/6",
    "all_synthetic=1", "降级观察", "revival=BLOCKED",
    "revival_condition_newly_set=0", "formal_pass=0",
    "P6->P5->P1->P2->P3->P4", "2026-12-15", "只核对不救活",
]

# 本清单S1-S8步骤标记（report须含）
STEPS = [f"S{i}" for i in range(1, 9)]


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

    src = read(SRC_2949)
    report = read(os.path.join(HERE, "report.md"))

    check("source_2949_exists", bool(src))
    check("source_2949_conclusion", all(s in src for s in EXPECTED_2949))
    check("source_2949_ledger_fields_13",
          len(LEDGER_FIELDS) == 13 and all(k in src for k in LEDGER_FIELDS))
    check("source_2949_prohibitions_P1_P6",
          all(f"{p} {t}" in src for p, t in PROHIBITIONS.items()))
    check("source_2949_counts_consistent",
          "违反6＋合规6＝场景12" in src and 6 + 6 == 12)

    check("report_exists", bool(report))
    check("report_has_P2_fixed_table",
          "P2固定表" in report and "| 项目 | 全宇宙 | 奇半 | 偶半 |" in report)
    check("report_has_checklist_steps_S1_S8",
          all(f"| {s} " in report for s in STEPS) and "台账核对步骤" in report)
    check("report_has_ledger_fields_13",
          all(k in report for k in LEDGER_FIELDS))
    check("report_has_prohibitions_P1_P6",
          all(f"{p} {t}" in report for p, t in PROHIBITIONS.items()))
    check("report_has_VC_and_stop_order",
          "V-P1～V-P6" in report and "C-P1～C-P6" in report
          and "P6->P5->P1->P2->P3->P4" in report)
    check("report_counts_12_6_6",
          "场景数12" in report and "违反场景数6" in report
          and "合规场景数6" in report and "违反触发6/6" in report
          and "合规不触发6/6" in report)
    check("report_synthetic_label",
          "all_synthetic=1" in report and "合成/DRYRUN" in report
          and "非真实事件" in report)
    check("revival_blocked_both",
          "revival=BLOCKED" in src and "revival=BLOCKED" in report)
    check("revival_condition_not_newly_set_both",
          all("revival_condition_newly_set=0" in t and "未核实" in t
              for t in (src, report)))
    check("formal_pass_0_both",
          all("formal_pass=0" in t and "formal_pass=1" not in t
              for t in (src, report)))
    check("report_only_checklist_no_rescue",
          "只清单不救活" in report and "不新设复活条件" in report
          and "降级观察" in report)

    print("ledger_fields=13 scenarios_total=12 violation=6/6 compliant=6/6 all_synthetic=1 steps=S1-S8")
    print("status=降级观察 revival=BLOCKED revival_condition_newly_set=0 formal_pass=0")
    print("conclusion=2949复核结论已接入MID值班清单台账核对步骤，只清单不救活、不新设复活条件")
    passed = sum(1 for _, ok in checks if ok)
    print(f"CHECKS {passed}/{len(checks)} {'PASS' if passed == len(checks) else 'FAIL'}")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
