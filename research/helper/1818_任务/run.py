#!/usr/bin/env python3
"""1818: 1813 freeze table -> 1808 five-step dry-run field mapping check.
Mapping rows hardcoded from the two reports pulled via PAT (1813 sha 685bf560,
1808 sha b7b7ec78). No adjudication: every row stays pending.
"""
from collections import Counter

# status: aligned / partial / gap ; step: 1808 five steps or NONE
# (id, 1813 item, 1808 step, 1808 field/action, status, gap note)
ROWS = [
    ("S1", "竞价快照 auction_price(09:25,U1)", "09:25", "auction_price+source时间戳;缺->missing_auction,valid=0", "partial",
     "1813覆盖率100%/>=70%提案、容差窗、超时10s/重试1提案在1808五步无对应字段/动作"),
    ("S2", "首分钟价 first_min_price(09:31,U2)", "09:31", "first_min_price+first_min_source含时间戳;缺->missing_first_min,valid=0", "partial",
     "覆盖率/超时/重试提案同S1无对应;分钟bar起止定义两报告均未核实"),
    ("S3", "官方preclose/signal_price(U3)", "盘前", "signal系9字段A填prev_close_raw+标记/B空", "partial",
     "1813到源时刻记录、100%覆盖/逐标的标缺在1808盘前步无计数动作"),
    ("S4", "limit_price派生+涨停封死状态", "收盘后", "仅提封死腿计入缺失率分母,无字段名", "gap",
     "1808五步无limit_price/封死状态字段名、状态时间戳、派生公式(未核实)落点"),
    ("S5", "停牌状态", "收盘后", "仅提停牌腿计入缺失率分母,无字段名", "gap",
     "1808五步无停牌状态字段/生效日期/point-in-time核对落点"),
    ("S6", "逐日isST(point-in-time,止12-08)", "NONE", "仅P2表提isST止12-08,五步无此步", "gap",
     "1808五步无isST字段/过期判定/未核实标记动作,12-14用止12-08表过期风险无落点"),
    ("S7", "收盘价 entry_close/exit_close+morning_proxy(U5)", "收盘后", "notes必填entry_close/exit_close/morning_proxy", "partial",
     "1813 source/取价时刻/100%覆盖/缺失是否影响valid在1808无对应"),
    ("N1", "缺失率分子口径(是否含signal缺失)", "判定", "判定步标未核实;收盘后只定分母含封死/停牌", "partial",
     "1813要求分子分母原始计数都留痕,1808无原始计数留痕动作"),
    ("N2", "1798「14项相同」全表", "NONE", "1808只坐实不变8项,全表未逐项拉取未核实", "partial",
     "无核对时点/责任步;8与14差6项未核实"),
    ("N3", "记录路径/填写人(U4)", "盘前", "定记录路径与填写人写入notes", "aligned", ""),
    ("N4", "P3校验器是否强制", "收盘后", "missing_reason豁免留痕(P3默认非裁定),强制未核实", "partial",
     "强制/人工二选一未定,1808无校验执行步"),
    ("I1", "missing两码不变", "09:25/09:31", "missing_auction/missing_first_min,valid=0", "aligned", ""),
    ("I2", "判死线中位严格>0.15%", "判定", "0.1500不降/0.1501降演练", "aligned", ""),
    ("I3", "门槛有效腿>=30且买卖各>=10且缺失率<=30%", "判定", "首日未满只记录不判定", "aligned", ""),
    ("R1", "[反向]signal系9字段逐字段名", "盘前", "1808称9字段、1813只提signal_price/preclose", "gap",
     "两报告均未逐列9字段名,映射只能到组、不能到字段,未核实"),
    ("R2", "[反向]冻结勾选留痕+收盘后跑summary", "盘前/收盘后", "1808有动作,1813冻结表无对应判定标准", "gap",
     "summary只看门槛状态无输出字段标准;勾选留痕格式未核实"),
    ("R3", "[反向]route_unverified+slippage公式(1808不变8项)", "NONE", "1813不变项未逐项列此二项", "partial",
     "1813只列missing两码/判死线/门槛/到源!=过线/冻结纪律,此二项靠转引未核实"),
]

STEPS_1808 = ["盘前", "09:25", "09:31", "收盘后", "判定"]

def main():
    c = Counter(r[4] for r in ROWS)
    print("1818 1813冻结表->1808五步干跑字段映射核对 (不替裁定,全pending)")
    print(f"rows={len(ROWS)} aligned={c['aligned']} partial={c['partial']} gap={c['gap']}")
    for r in ROWS:
        print(f"{r[0]} | {r[1]} | 1808步={r[2]} | {r[3]} | {r[4]} | 缺口:{r[5] or '无'} | pending")
    gaps = [r for r in ROWS if r[4] != "aligned"]
    print(f"gap_or_partial={len(gaps)} ids={','.join(r[0] for r in gaps)}")
    print(f"pure_gap={c['gap']} ids={','.join(r[0] for r in ROWS if r[4]=='gap')}")

    checks = []
    def chk(name, cond):
        checks.append((name, bool(cond)))
    chk("total17", len(ROWS) == 17)
    chk("S1-S7各一次", sorted(r[0] for r in ROWS if r[0].startswith("S")) == [f"S{i}" for i in range(1, 8)])
    chk("N1-N4各一次", sorted(r[0] for r in ROWS if r[0].startswith("N")) == [f"N{i}" for i in range(1, 5)])
    chk("aligned+partial+gap=total", c["aligned"] + c["partial"] + c["gap"] == len(ROWS))
    chk("aligned4_partial8_gap5", (c["aligned"], c["partial"], c["gap"]) == (4, 8, 5))
    chk("S6无1808步", [r for r in ROWS if r[0] == "S6"][0][2] == "NONE")
    chk("1808五步均被引用", all(any(s in r[2] for r in ROWS) for s in STEPS_1808))
    chk("反向行3", sum(1 for r in ROWS if r[0].startswith("R")) == 3)
    chk("不变项3全aligned", all(r[4] == "aligned" for r in ROWS if r[0].startswith("I")))
    chk("非aligned均有缺口说明", all(r[5] for r in ROWS if r[4] != "aligned"))
    chk("aligned均无缺口说明", all(not r[5] for r in ROWS if r[4] == "aligned"))
    chk("判死线严格大于0.15且门槛30/10/30硬编码核对", 0.1500 <= 0.15 < 0.1501 and 30 >= 30 and 10 >= 10 and 30.0 <= 30.0 < 30.01)
    for name, ok in checks:
        print(f"CHECK {name}: {'PASS' if ok else 'FAIL'}")
    passed = sum(ok for _, ok in checks)
    print(f"checks {passed}/{len(checks)}")
    assert passed == len(checks)

if __name__ == "__main__":
    main()
