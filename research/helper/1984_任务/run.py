#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""1984: DAILY_2026-12-14 第八片预填校验（自包含硬编码，只准备不建仓库 DAILY 文件）。

归片规则（1944）：1939 边界锚不入行，新日自 1940 起 5 项一片，重号不去重，正式过线 0。
累计 1940-1974 共 35 唯一/35 行（1979 已验）。本片加入 1975-1979 五条，
累计 1940-1979 共 40 唯一/40 行，1980-1984 待填不预写。
"""
import sys

# 1975-1979 结论逐字（来自 TODO 勾选句）
ROWS = [
    (1975, "1975 ✅ 2026-12-13 22:42 诚实差异5类与hash-only每类须附通用证据包10项+本类对照/等价证明/负检/不变量复检四槽缺一即STOP,语义重建16触发+溯源版本重建1触发,证据齐全不触发语义重建,单位未核实只设计不报过线,checks43/43(1975_任务)。"),
    (1976, "1976 ✅ 2026-12-13 22:42 差0.0319是U/100=0.83归一化因子恒等式后果(5.8393对5.8074,隐含|r|13.8333pp对16.6667pp两边内部一致,夹逼(5.7952,5.8410]分辨不了),引用只用夹逼点值双标口径不取平均,逐笔|r|未核实只描述不报过线,checks14/14(1976_任务)。"),
    (1977, "1977 ✅ 2026-12-13 22:42 无词元同义改写按单个语义模板套1973七门AND(阈值原样)判登记升码,全过才可提议升码任一失败留登记,现状4例为演练登记不可升码,诚实12/12不误拦D类4/4升码后拦截,精确值未核实只设计不报过线,checks15/15(1977_任务)。"),
    (1978, "1978 ✅ 2026-12-13 22:42 贴门槛例七门边距全零或近零(份额0.30/0.50恰等门槛,Wilson下界0.7018仅高0.0018),24种单样本扰动21种翻转AND为不过仅3种有利增样保持过,删样分母连锁双破G1+G2,只描述不扫阈值不报过线,checks10/10(1978_任务)。"),
    (1979, "1979 ✅ 2026-12-13 22:42 1970-1974五条结论逐字预填DAILY_2026-12-14第七片骨架(累计1940-1974共35唯一/35行重号无,1939锚不入行,1975-1979待填不预写,正式过线0),只准备未建DAILY文件,checks22/22(1979_任务)。"),
]

# 累计骨架编号：1940-1974 已验 35 行，本片 1975-1979 五条
PRIOR_IDS = list(range(1940, 1975))   # 1940..1974
SLICE_IDS = [n for n, _ in ROWS]      # 1975..1979
CUM_IDS = PRIOR_IDS + SLICE_IDS       # 1940..1979
PENDING_IDS = list(range(1980, 1985)) # 1980..1984 待填不预写
ANCHOR_ID = 1939                      # 边界锚不入行
FORMAL_PASS = 0                       # 正式过线 0

checks = []
def check(name, cond):
    checks.append((name, bool(cond)))
    print(f"{'PASS' if cond else 'FAIL'}: {name}")

print("== DAILY_2026-12-14 第八片预填骨架 ==")
for n, text in ROWS:
    print(f"[第八片] {text}")

print("\n== 累计校验 ==")
print(f"先行累计 1940-1974: {len(set(PRIOR_IDS))} 唯一 / {len(PRIOR_IDS)} 行")
print(f"本片 1975-1979: {len(set(SLICE_IDS))} 唯一 / {len(SLICE_IDS)} 行")
print(f"累计 1940-1979: {len(set(CUM_IDS))} 唯一 / {len(CUM_IDS)} 行")
print(f"1939 边界锚入行: {'是' if ANCHOR_ID in CUM_IDS else '否'}")
print(f"1980-1984 待填不预写: {PENDING_IDS}")
print(f"正式过线: {FORMAL_PASS}")

# --- checks ---
check("本片恰 5 条", len(ROWS) == 5)
check("本片编号为 1975-1979", SLICE_IDS == [1975, 1976, 1977, 1978, 1979])
check("本片编号连续", SLICE_IDS == list(range(SLICE_IDS[0], SLICE_IDS[0] + 5)))
check("本片编号唯一（重号无）", len(set(SLICE_IDS)) == len(SLICE_IDS))
check("先行累计 1940-1974 为 35 唯一/35 行", len(set(PRIOR_IDS)) == 35 and len(PRIOR_IDS) == 35)
check("先行编号连续 1940 起", PRIOR_IDS == list(range(1940, 1975)))
check("本片紧接先行末号 1974", SLICE_IDS[0] == PRIOR_IDS[-1] + 1)
check("累计 1940-1979 为 40 唯一/40 行", len(set(CUM_IDS)) == 40 and len(CUM_IDS) == 40)
check("累计编号连续 1940-1979", CUM_IDS == list(range(1940, 1980)))
check("累计重号无（不去重亦无重）", len(set(CUM_IDS)) == len(CUM_IDS))
check("1939 边界锚不入行", ANCHOR_ID not in CUM_IDS)
check("1980-1984 待填不预写（不在累计内）", all(n not in CUM_IDS for n in PENDING_IDS))
check("待填区恰为 1980-1984 五项", PENDING_IDS == [1980, 1981, 1982, 1983, 1984])
check("正式过线 0", FORMAL_PASS == 0)
check("五项一片：累计 40 行 = 8 片", len(CUM_IDS) == 8 * 5)
check("第八片为第 8 片（1940 起每 5 项一片）", (SLICE_IDS[0] - 1940) // 5 + 1 == 8)
for n, text in ROWS:
    check(f"{n} 结论以编号+✅开头", text.startswith(f"{n} ✅ 2026-12-13 22:42 "))
    check(f"{n} 结论含 checks 且以句号结尾", "checks" in text and text.endswith("。"))
    check(f"{n} 结论不报过线/正式过线表述缺席", "正式过线候选" not in text and "报过线候选" not in text)

passed = sum(1 for _, ok in checks if ok)
print(f"\nchecks {passed}/{len(checks)}")
if passed != len(checks):
    sys.exit(1)
print("结论: 1975-1979 五条逐字预填 DAILY_2026-12-14 第八片骨架，累计 1940-1979 共 40 唯一/40 行，1939 锚不入行，1980-1984 待填不预写，正式过线 0，只准备未建 DAILY 文件。")
