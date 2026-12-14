#!/usr/bin/env python3
"""2953 门关台账演练复核: 2948台账字段完整性与2948转述的2943结论一致性. 只核对不回测."""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
UP = HERE.parent / "up_2948_门关演练台账.md"
REPORT = HERE / "report.md"

checks = []
def check(name, ok, detail=""):
    checks.append((name, bool(ok), detail))
    print(f"{'PASS' if ok else 'FAIL'} {name}" + (f" :: {detail}" if detail else ""))

up = UP.read_text(encoding="utf-8")
rep = REPORT.read_text(encoding="utf-8")

def parse_table(text, header):
    """Parse markdown table rows after a header line containing `header`."""
    lines = text.splitlines()
    rows = {}
    order = []
    in_table = False
    for ln in lines:
        if header in ln and ln.strip().startswith("|"):
            in_table = True
            continue
        if in_table:
            if re.match(r"^\|[\s\-\|]+\|$", ln.strip()):
                continue
            if ln.strip().startswith("|"):
                cells = [c.strip() for c in ln.strip().strip("|").split("|")]
                if len(cells) >= 2:
                    rows[cells[0]] = cells[1:]
                    order.append(cells[0])
            else:
                break
    return rows, order

ledger, ledger_order = parse_table(up, "台账字段")
scenes, scene_order = parse_table(up, "场景 | 检查项数")

EXPECTED_FIELDS = ["台账项", "来源项", "演练日期", "场景组数", "检查项数", "检查结果",
                   "模板字段数", "接入步数", "FAIL分支数", "判定-空模板", "判定-合成填满",
                   "判定-任一字段未核实", "判定-F1-F4", "判定-改一字段", "合成标注", "formal_pass"]

# --- 字段完整性 ---
check("ledger_fields_count_16", len(ledger) == 16, f"ledger_fields={len(ledger)}")
check("ledger_fields_exact_set", ledger_order == EXPECTED_FIELDS, ",".join(ledger_order))
check("ledger_values_nonempty", all(v and v[0] for v in ledger.values()))
check("ledger_item_2948", ledger.get("台账项", [""])[0] == "2948 门关归档演练入台账")
check("source_item_2943", ledger.get("来源项", [""])[0] == "2943 门关归档接入桌面演练")
check("drill_date", ledger.get("演练日期", [""])[0] == "2026-12-15")

# --- 计数一致性 (引2948: 5组16项, 12字段, 8步, 4分支) ---
def first_int(s):
    m = re.search(r"\d+", s)
    return int(m.group()) if m else None

groups = first_int(ledger.get("场景组数", [""])[0])
total = first_int(ledger.get("检查项数", [""])[0])
check("scenario_groups_5", groups == 5 and "S1-S5" in ledger["场景组数"][0], f"scenario_groups={groups}")
check("checks_total_16", total == 16, f"checks_total={total}")
check("checks_result_16_16", ledger.get("检查结果", [""])[0] == "CHECKS 16/16 PASS")
check("template_fields_12", first_int(ledger.get("模板字段数", [""])[0]) == 12)
check("access_steps_8", first_int(ledger.get("接入步数", [""])[0]) == 8 and "A1-A8" in ledger["接入步数"][0])
check("fail_branches_4", first_int(ledger.get("FAIL分支数", [""])[0]) == 4 and "F1-F4" in ledger["FAIL分支数"][0])

scene_counts = {}
for k, v in scenes.items():
    m = re.match(r"(S\d)", k)
    if m:
        scene_counts[m.group(1)] = first_int(v[0])
check("scenes_S1_S5_present", sorted(scene_counts) == ["S1", "S2", "S3", "S4", "S5"], str(scene_counts))
check("scene_split_3_1_4_5_3", [scene_counts.get(f"S{i}") for i in range(1, 6)] == [3, 1, 4, 5, 3],
      "+".join(str(scene_counts.get(f"S{i}")) for i in range(1, 6)))
check("scene_sum_eq_total", sum(scene_counts.values()) == total == 16,
      f"sum={sum(scene_counts.values())}")

# --- 判定登记 vs 2948转述的2943结论 ---
check("verdict_empty", ledger.get("判定-空模板", [""])[0] == "未判定" and "S1 空模板 | 3 | 未判定" in up)
check("verdict_filled", ledger.get("判定-合成填满", [""])[0].startswith("模板完整-待判定")
      and "非通过/不出信号" in ledger["判定-合成填满"][0] and "模板完整-待判定（非通过/不出信号）" in up)
check("verdict_any_unverified", ledger.get("判定-任一字段未核实", [""])[0].startswith("未判定（12/12")
      and "12字段逐一未核实均未判定" in up)
check("verdict_fail_action", "停/人工核/不出信号" in ledger.get("判定-F1-F4", [""])[0]
      and all(s in up for s in ["F1符号线FAIL", "F2集中度FAIL", "F3暴露不足",
                                 "F4证据/口径不一致", "F4字段不齐"]))
check("verdict_hash_change", "哈希变" in ledger.get("判定-改一字段", [""])[0]
      and "改judge_date哈希变" in up and "字段顺序不影响" in up and "strip后哈希相同" in up)
check("empty_template_hash_transcribed",
      "9ed30a0353ff240acaef6ac333ebc5644ad8ff4e6c202592299ce7f66a41f32f" in up
      and "空模板哈希与2938一致且可复现" in up)
check("verdict_domain_two_values", "判定取值只有未判定/模板完整-待判定两值" in up
      and "永不判策略通过" in up)
check("access_steps_walkthrough", all(f"A{i}" in up for i in range(1, 9))
      and "A7文件层验算与A8真实台账登记未做、未核实" in up)
check("conclusion_line_consistent",
      "合成场景 5 组 16 项检查全过（CHECKS 16/16 PASS）" in up
      and "空模板未判定、合成填满模板完整-待判定、任一字段未核实未判定" in up)
check("counts_line_consistent",
      "scenario_groups=5，checks_total=16，checks_passed=16（3+1+4+5+3=16）" in up
      and "template_fields=12，access_steps=8，fail_branches=4" in up)

# --- 合成标注 / formal_pass / 未核实 ---
check("synthetic_label", "SYNTHETIC-DRYRUN" in ledger.get("合成标注", [""])[0]
      and "all_synthetic=1" in ledger["合成标注"][0] and "非真实数据" in up)
check("formal_pass_0_ledger", ledger.get("formal_pass", [""])[0] == "0")
check("unverified_items_listed",
      all(s in up for s in ["2027-2029真实判定数据", "30 seeds清单真实sha256",
                             "真实输入文件与判定脚本sha256", "退市覆盖", "真实滑点"]))
check("future_window_unverified", "2027-01-01..2029-12-31未到，未核实" in up)
check("frozen_cost_transcribed", "判定冻结成本0.5%" in up)

# --- 本 report.md ---
check("report_p2_table", "## P2固定表" in rep and "| 结论一句 |" in rep and "| 五线/分半 |" in rep)
check("report_formal_pass_0", "formal_pass=0" in rep)
check("report_ledger_16_fields", all(f"| {f} |" in rep for f in EXPECTED_FIELDS))
check("report_unverified_marked", "未经 2948 转述之处未核实" in rep and "未重算" in rep)
check("report_no_backtest_claim", "只核对不回测" in rep and "不新设判据" in rep)

passed = sum(1 for _, ok, _ in checks if ok)
print(f"ledger_fields={len(ledger)} scenario_groups={groups} checks_total={total} "
      f"template_fields=12 access_steps=8 fail_branches=4 all_synthetic=1 formal_pass=0")
print(f"CHECKS {passed}/{len(checks)} {'PASS' if passed == len(checks) else 'FAIL'}")
sys.exit(0 if passed == len(checks) else 1)
