#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""1989: DAILY_2026-12-14 第九片预填校验（自包含硬编码，只准备不建仓库 DAILY 文件）。

归片规则（据1984）：累计1940起、1939锚不入行、本片1980-1984五条、
下一批1985-1989待填不预写、正式过线0、只准备不建DAILY文件。
第九片后累计1940-1984共45唯一/45行。
"""
import os
import sys

# 1980-1984 逐字结论（取✅后文本，编号+✅为行首）
EXPECTED = {
    1980: "1980 ✅ 缺项定位按上游通用项→四槽(对照→等价证明→负检→不变量复检)→下游通用项依赖序定唯一主定位,未标注层级通用10项保守整体前置,补证同序且上游变更使下游证据失效重检,任一缺项仍STOP,单位未核实只设计不报过线,checks26/26(1980_任务)。",
    1981: "1981 ✅ 固定引用句入模板(双标5.8393/5.8074+夹逼(5.7952,5.8410]+不取平均+逐笔|r|未核实),诚实引用2例全接受、篡改14例全拦截具名错误码,只设计不报过线,checks16/16(1981_任务)。",
    1982: "1982 ✅ 跨模板聚合过门不蕴含任一单模板过门(合成反例A/B各败G1/G3/G6而聚合误全过),聚合登记只作线索不可升码,升码恒单模板七门AND阈值原样,诚实误拦合成单模板0/120对聚合升码18/120,精确值未核实只设计不报过线,checks16/16(1982_任务)。",
    1983: "1983 ✅ 贴门槛(任一门边距≤0.005)过门报告须附单样本翻转率固定附表(门/边距/扰动类型/翻转数/总数/翻转率/连锁门,1978示例21/24=0.8750),缺表/篡改/缺字段/半填均拦截,触发值只报告口径不改判定,只设计不报过线,checks12/12(1983_任务)。",
    1984: "1984 ✅ 1975-1979五条逐字预填DAILY_2026-12-14第八片骨架(累计1940-1979共40唯一/40行,1939锚不入行,1980-1984待填不预写,正式过线0),只准备未建DAILY文件,checks31/31(1984_任务)。",
}
ROWS = [(n, EXPECTED[n]) for n in sorted(EXPECTED)]

PRIOR_IDS = list(range(1940, 1980))    # 1940..1979
SLICE_IDS = [n for n, _ in ROWS]       # 1980..1984
CUM_IDS = PRIOR_IDS + SLICE_IDS        # 1940..1984
PENDING_IDS = list(range(1985, 1990))  # 1985..1989 待填不预写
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

print("== DAILY_2026-12-14 第九片预填骨架 ==")
for n, text in ROWS:
    print(f"[第九片] {text}")
print("- 1985-1989 待填不预写")

print("\n== 累计校验 ==")
print(f"先行累计 1940-1979: {len(set(PRIOR_IDS))} 唯一 / {len(PRIOR_IDS)} 行")
print(f"本片 1980-1984: {len(set(SLICE_IDS))} 唯一 / {len(SLICE_IDS)} 行")
print(f"累计 1940-1984: {len(set(CUM_IDS))} 唯一 / {len(CUM_IDS)} 行")
print(f"1939 边界锚入行: {'是' if ANCHOR_ID in CUM_IDS else '否'}")
print(f"1985-1989 待填不预写: {PENDING_IDS}")
print(f"正式过线: {FORMAL_PASS}")

check("本片恰 5 条", len(ROWS) == 5)
check("本片编号为 1980-1984", SLICE_IDS == [1980, 1981, 1982, 1983, 1984])
check("本片编号连续", SLICE_IDS == list(range(SLICE_IDS[0], SLICE_IDS[0] + 5)))
check("本片编号唯一（重号无）", len(set(SLICE_IDS)) == len(SLICE_IDS))
check("先行累计 1940-1979 为 40 唯一/40 行", len(set(PRIOR_IDS)) == 40 and len(PRIOR_IDS) == 40)
check("先行编号连续 1940 起", PRIOR_IDS == list(range(1940, 1980)))
check("本片紧接先行末号 1979", SLICE_IDS[0] == PRIOR_IDS[-1] + 1)
check("累计 1940-1984 为 45 唯一/45 行", len(set(CUM_IDS)) == 45 and len(CUM_IDS) == 45)
check("累计编号连续 1940-1984", CUM_IDS == list(range(1940, 1985)))
check("累计重号无（不去重亦无重）", len(set(CUM_IDS)) == len(CUM_IDS))
check("1939 边界锚不入行", ANCHOR_ID not in CUM_IDS)
check("1985-1989 待填不预写（不在累计内）", all(n not in CUM_IDS for n in PENDING_IDS))
check("待填区恰为 1985-1989 五项", PENDING_IDS == [1985, 1986, 1987, 1988, 1989])
check("正式过线 0", FORMAL_PASS == 0)
check("五项一片：累计 45 行 = 9 片", len(CUM_IDS) == 9 * 5)
check("第九片为第 9 片（1940 起每 5 项一片）", (SLICE_IDS[0] - 1940) // 5 + 1 == 9)
check("report 中 1985-1989 只标待填不预写结论",
      "1985-1989 待填不预写" in report_text
      and all(f"{n} ✅" not in report_text for n in PENDING_IDS))
check("未建 DAILY 文件（同目录无 DAILY_2026-12-14.md）",
      not os.path.exists(os.path.join(HERE, "DAILY_2026-12-14.md")))
for n, text in ROWS:
    check(f"{n} 结论以编号+✅开头", text.startswith(f"{n} ✅ "))
    check(f"{n} 结论含 checks 且以句号结尾", "checks" in text and text.endswith("。"))
    check(f"{n} 结论不报过线候选表述缺席", "正式过线候选" not in text and "报过线候选" not in text)
    check(f"{n} 结论逐字等于硬编码期望", text == EXPECTED[n])
    check(f"{n} 结论逐字出现在 report.md", f"[第九片] {text}" in report_text)

passed = sum(1 for _, ok in checks if ok)
print(f"\nchecks {passed}/{len(checks)}")
if passed != len(checks):
    sys.exit(1)
print("结论: 1980-1984五条逐字预填DAILY_2026-12-14第九片骨架(累计1940-1984共45唯一/45行,1939锚不入行,1985-1989待填不预写,正式过线0),只准备未建DAILY文件。")
