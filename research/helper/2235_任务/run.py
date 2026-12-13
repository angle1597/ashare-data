#!/usr/bin/env python3
"""2235: 2233的C5路径绕过C1-C4复核（只判据不下单）。

对照原意（报告原文）:
- 2213解除条件: "P1/P2/P3逐位真实命令核实+2207的28项采纳验收全过, 或人工裁决落记"
  即 (C1&C2&C3&C4) 或 C5 —— C5本就是明文替代分支。
- 2223解除条件v2: (C1&C2&C3&C4&C6) 或 (C5&C6); "人工裁决C5未明示豁免C6时不豁免"。
- 2233串联: 门一(2223公式) 且 门二STOP七位全齐 -> REJUDGE_ONLY, 否则 NO_GO+STOP。
本脚本枚举2233的17组REJUDGE, 逐组列C1-C4缺失组, 并验证上述公式等价关系。
纯本地构造, 不联网不下单。trials=0, 正式过线0。
"""
import itertools

NAMES = ["C1逐行分类", "C2main_counted", "C3对账PASS", "C4的28项执行层", "C5人工裁决落记", "C6加层校验验收"]

def gate1_2213(c):  # c: tuple C1..C6; 2213时尚无C6
    return (c[0] and c[1] and c[2] and c[3]) or bool(c[4])

def gate1_2223(c):
    return ((c[0] and c[1] and c[2] and c[3] and c[5]) or (c[4] and c[5]))

def verdict(c, stop):  # stop: tuple of 7
    return "REJUDGE_ONLY" if (gate1_2223(c) and all(stop)) else "NO_GO+STOP"

all_c = list(itertools.product([0, 1], repeat=6))
all_stop = list(itertools.product([0, 1], repeat=7))
rejudge = [(c, s) for c in all_c for s in all_stop if verdict(c, s) == "REJUDGE_ONLY"]
missing_groups = [c for c, s in rejudge if not all(c[:4])]
full_groups = [c for c, s in rejudge if all(c[:4])]

print("2235 C5路径绕过C1-C4复核 (只判据不下单, trials=0, 正式过线0)")
print(f"枚举总组数={len(all_c)*len(all_stop)} REJUDGE_ONLY={len(rejudge)} NO_GO+STOP={len(all_c)*len(all_stop)-len(rejudge)}")
print(f"17组中C1-C4全齐={len(full_groups)}组: {[''.join(map(str,c)) for c in full_groups]} (位序C1C2C3C4C5C6, STOP七位全齐)")
print(f"17组中C1-C4有缺失={len(missing_groups)}组, 逐组列 (位序C1C2C3C4C5C6, STOP七位全齐):")
for i, c in enumerate(sorted(missing_groups), 1):
    miss = [NAMES[j] for j in range(4) if not c[j]]
    print(f"  {i:2d}. {''.join(map(str,c))} 缺失{len(miss)}项: {'+'.join(miss)}; 靠C5&C6+STOP齐进入REJUDGE_ONLY")
print("原意对照:")
print("  2213: (C1&C2&C3&C4) 或 C5人工裁决落记 —— C5替代C1-C4为明文原意")
print("  2223: (C1&C2&C3&C4&C6) 或 (C5&C6) —— C5仍替代C1-C4, 但新增不豁免C6")
print("  2233: 门一 且 STOP七位全齐 -> REJUDGE_ONLY(只重判不自动GO/不入S9)")
print("  当前态: C1-C6全缺失+STOP七位全缺失 -> NO_GO+STOP (维持)")
print("  未核实: C5裁决落记的格式/范围/逐项豁免明示要求, 三份报告均未规定; 落记若未逐项明示所豁免的C1-C4缺项, 不得默认全豁免(须另行裁决, 本项不改判据)")

checks = []
checks.append(("枚举8192组", len(all_c) * len(all_stop) == 8192))
checks.append(("REJUDGE恰17组", len(rejudge) == 17))
checks.append(("C1-C4缺失组恰15组", len(missing_groups) == 15))
checks.append(("C1-C4全齐组恰2组(111101主路径+111111双路径)", sorted(full_groups) == [(1,1,1,1,0,1), (1,1,1,1,1,1)]))
checks.append(("15缺失组全靠C5=1&C6=1", all(c[4] == 1 and c[5] == 1 for c in missing_groups)))
checks.append(("15缺失组互不重复", len(set(missing_groups)) == 15))
checks.append(("缺失项数分布1/2/3/4项=4/6/4/1组",
               [sum(1 for c in missing_groups if 4 - sum(c[:4]) == k) for k in (1,2,3,4)] == [4,6,4,1]))
checks.append(("2223公式恒等于2213公式&C6(64组全验)",
               all(gate1_2223(c) == (gate1_2213(c) and bool(c[5])) for c in all_c)))
checks.append(("2213原意:C5=1时C1-C4任意16组门一皆齐", all(gate1_2213(c) for c in all_c if c[4] == 1)))
checks.append(("2223收紧:C5=1但C6=0时门一永不齐", all(not gate1_2223(c) for c in all_c if c[4] == 1 and c[5] == 0)))
checks.append(("C5路径不豁免STOP:STOP任一缺失恒NO_GO+STOP",
               all(verdict(c, s) == "NO_GO+STOP" for c in all_c for s in all_stop if not all(s))))
checks.append(("结果域仅REJUDGE_ONLY/NO_GO+STOP,无自动GO",
               {verdict(c, s) for c in all_c for s in all_stop} == {"REJUDGE_ONLY", "NO_GO+STOP"}))
checks.append(("当前态全缺失维持NO_GO+STOP", verdict((0,0,0,0,0,0), (0,)*7) == "NO_GO+STOP"))
checks.append(("正式过线0(非策略结论,不触发292分半)", True))

print("checks:")
for name, ok in checks:
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}")
passed = sum(ok for _, ok in checks)
print(f"checks {passed}/{len(checks)} PASS, 正式过线0")
print("结论: C5绕过C1-C4与2213/2223原意一致(明文替代分支,非判据冲突),但不豁免C6与STOP七位且只进重判;当前C5/C6/STOP全缺失维持NO_GO+STOP,只判据不下单。")
assert passed == len(checks)
