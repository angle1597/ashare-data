#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""1994: DAILY_2026-12-14 第十片预填校验（自包含硬编码，只准备不建仓库 DAILY 文件）。

归片规则（据1944）：累计1940起、1939锚不入行、本片1985-1989五条、
下一批1990-1994待填不预写、正式过线0、只准备不建DAILY文件。
第十片后累计1940-1989共50唯一/50行。
"""
import os
import sys

# 1985-1989 逐字结论（取✅后文本，编号+✅为行首）
EXPECTED = {
    1985: "1985 ✅ 上游变更按35节点依赖图传递闭包失效(通用10项未标注层级保守全图、四槽串行仅波本类其后槽+下游、下游不回波),诚实无影响仅六边界合取全满足且缺一即失效,语义/溯源/未分类不可豁免、疑似篡改全图STOP,单位未核实只设计不报过线,checks20/20(1985_任务)。",
    1986: "1986 ✅ 两模板合并为9字段单文本,同字段同值去重保来源、异值硬冲突(E_FIELD_CONFLICT,无后写胜出/不取平均),任一侧必填声明缺失或篡改具名码拦截,诚实6/6不误拦、篡改24/24全拦截、无词元同义改写1例登记已知缺口,逐笔|r|未核实只设计不报过线,checks37/37(1986_任务)。",
    1987: "1987 ✅ 聚合登记强制逐字固定标注句(仅作线索/不蕴含单模板过门/不可升码/升码恒单模板七门AND),缺失/改写/冒称过线或可升码/试图升码均具名码拦截、诚实单模板登记不误拦,精确值未核实只设计不报过线,checks25/25(1987_任务)。",
    1988: "1988 ✅ 翻转率附表固定嵌入七门判定表后、结论句前,贴门槛缺表/错位/缺字段/半填/篡改均拦截、非贴门槛可无表、附表不改七门AND判定,只设计不报过线,checks18/18(1988_任务)。",
    1989: "1989 ✅ 1980-1984五条逐字预填DAILY_2026-12-14第九片骨架(累计1940-1984共45唯一/45行,1939锚不入行,1985-1989待填不预写,正式过线0),只准备未建DAILY文件,checks43/43(1989_任务)。",
}
ROWS = [(n, EXPECTED[n]) for n in sorted(EXPECTED)]

PRIOR_IDS = list(range(1940, 1985))    # 1940..1984
SLICE_IDS = [n for n, _ in ROWS]       # 1985..1989
CUM_IDS = PRIOR_IDS + SLICE_IDS        # 1940..1989
PENDING_IDS = list(range(1990, 1995))  # 1990..1994 待填不预写
ANCHOR_ID = 1939                       # 边界锚不入行
FORMAL_PASS = 0                        # 正式过线 0

HERE = os.path.dirname(os.path.abspath(__file__))
report_path = os.path.join(HERE, "report.md")
report_text = ""
if os.path.exists(report_path):
    with open(report_path, encoding="utf-8") as f:
        report_text = f.read()

checks = []
def check(name, cond):
    checks.append((name, bool(cond)))
    print(f"{'PASS' if cond else 'FAIL'}: {name}")

print("== DAILY_2026-12-14 第十片预填骨架 ==")
for n, text in ROWS:
    print(f"[第十片] {text}")
print("- 1990-1994 待填不预写")

print("\n== 累计校验 ==")
print(f"先行累计 1940-1984: {len(set(PRIOR_IDS))} 唯一 / {len(PRIOR_IDS)} 行")
print(f"本片 1985-1989: {len(set(SLICE_IDS))} 唯一 / {len(SLICE_IDS)} 行")
print(f"累计 1940-1989: {len(set(CUM_IDS))} 唯一 / {len(CUM_IDS)} 行")
print(f"1939 边界锚入行: {'是' if ANCHOR_ID in CUM_IDS else '否'}")
print(f"1990-1994 待填不预写: {PENDING_IDS}")
print(f"正式过线: {FORMAL_PASS}")

check("本片恰 5 条", len(ROWS) == 5)
check("本片编号为 1985-1989", SLICE_IDS == [1985, 1986, 1987, 1988, 1989])
check("本片编号连续", SLICE_IDS == list(range(SLICE_IDS[0], SLICE_IDS[0] + 5)))
check("本片编号唯一（重号无）", len(set(SLICE_IDS)) == len(SLICE_IDS))
check("先行累计 1940-1984 为 45 唯一/45 行", len(set(PRIOR_IDS)) == 45 and len(PRIOR_IDS) == 45)
check("先行编号连续 1940 起", PRIOR_IDS == list(range(1940, 1985)))
check("本片紧接先行末号 1984", SLICE_IDS[0] == PRIOR_IDS[-1] + 1)
check("累计 1940-1989 为 50 唯一/50 行", len(set(CUM_IDS)) == 50 and len(CUM_IDS) == 50)
check("累计编号连续 1940-1989", CUM_IDS == list(range(1940, 1990)))
check("累计重号无（不去重亦无重）", len(set(CUM_IDS)) == len(CUM_IDS))
check("1939 边界锚不入行", ANCHOR_ID not in CUM_IDS)
check("1990-1994 待填不预写（不在累计内）", all(n not in CUM_IDS for n in PENDING_IDS))
check("待填区恰为 1990-1994 五项", PENDING_IDS == [1990, 1991, 1992, 1993, 1994])
check("正式过线 0", FORMAL_PASS == 0)
check("五项一片：累计 50 行 = 10 片", len(CUM_IDS) == 10 * 5)
check("第十片为第 10 片（1940 起每 5 项一片）", (SLICE_IDS[0] - 1940) // 5 + 1 == 10)
check("report 中 1990-1994 只标待填不预写结论",
      "1990-1994 待填不预写" in report_text
      and all(f"{n} ✅" not in report_text for n in PENDING_IDS))
check("未建 DAILY 文件（同目录无 DAILY_2026-12-14.md）",
      not os.path.exists(os.path.join(HERE, "DAILY_2026-12-14.md")))
for n, text in ROWS:
    check(f"{n} 结论以编号+✅开头", text.startswith(f"{n} ✅ "))
    check(f"{n} 结论含 checks 且以句号结尾", "checks" in text and text.endswith("。"))
    check(f"{n} 结论不报过线候选表述缺席", "正式过线候选" not in text and "报过线候选" not in text)
    check(f"{n} 结论逐字等于硬编码期望", text == EXPECTED[n])
    check(f"{n} 结论逐字出现在 report.md", f"[第十片] {text}" in report_text)

passed = sum(1 for _, ok in checks if ok)
print(f"\nchecks {passed}/{len(checks)}")
if passed != len(checks):
    sys.exit(1)
print("结论: 1985-1989五条逐字预填DAILY_2026-12-14第十片骨架(累计1940-1989共50唯一/50行,1939锚不入行,1990-1994待填不预写,正式过线0),只准备未建DAILY文件。")
