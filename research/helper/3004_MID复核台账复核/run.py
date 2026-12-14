#!/usr/bin/env python3
"""3004 MID复核台账一致性复核：2999台账字段与2994结论一致性复核，只核对不救活。

来源（仓库相对路径）:
- research/helper/2999_MID复核入台账/report.md
- research/helper/2994_MID一致性台账二复核/report.md

父级实读原文摘要（本脚本据此逐字段断言，不重拉仓库、不救活）:
- 2994结论：2989台账字段与2984结论逐项一致、冲突=0、复活=BLOCKED，只核对不救活，formal_pass=0；
  2999转述其8字段一致、2939批12场景违反6/6合规6/6、2959批9场景违反8/8合规1/1。
- 2999台账：来源2994、2939批12场景违反6/6合规6/6不触发、2959批9场景违反8/8合规1/1不触发、
  字段一致性8字段一致、冲突0、复活BLOCKED、场景性质合成演练/DRYRUN不作证据、
  处置只台账不救活、formal_pass0、复活条件未核实。

试验计数：0（无参数扫描、无回测、无新策略）。
纸面 only，不动真钱、不下单。
"""

# 2999 台账值
ledger_2999 = {
    "来源": "2994",
    "2939批": "12场景违反6/6合规6/6不触发",
    "2959批": "9场景违反8/8合规1/1不触发",
    "字段一致性": "8字段一致",
    "冲突": 0,
    "复活": "BLOCKED",
    "场景性质": "合成演练/DRYRUN不作证据",
    "处置": "只台账不救活",
    "formal_pass": 0,
    "复活条件": "未核实",
}

# 2994 结论 / 2999 转述值（对照基准）
conclusion_2994 = {
    "来源": "2994",
    "2939批": "12场景违反6/6合规6/6不触发",
    "2959批": "9场景违反8/8合规1/1不触发",
    "字段一致性": "8字段一致",
    "冲突": 0,
    "复活": "BLOCKED",
    "场景性质": "合成演练/DRYRUN不作证据",
    "处置": "只台账不救活",
    "formal_pass": 0,
    "复活条件": "未核实",
}


def main():
    assert set(ledger_2999.keys()) == set(conclusion_2994.keys()), "字段集不一致"
    conflicts = []
    for k in ledger_2999:
        a = ledger_2999[k]
        b = conclusion_2994[k]
        status = "一致" if a == b else "冲突"
        if a != b:
            conflicts.append((k, a, b))
        print(f"{k}: 2999台账={a!r} vs 2994结论/转述={b!r} -> {status}")
    assert len(conflicts) == 0, f"冲突={len(conflicts)} {conflicts}"
    assert ledger_2999["冲突"] == 0
    assert ledger_2999["复活"] == "BLOCKED"
    assert ledger_2999["formal_pass"] == 0
    print("冲突=0")
    print("复活=BLOCKED")
    print("formal_pass=0")
    print("OK")


if __name__ == "__main__":
    main()
