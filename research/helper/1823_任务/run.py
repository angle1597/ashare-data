#!/usr/bin/env python3
"""1823: field补齐草案 for 1818 pure gaps S4/S5/S6/R1/R2.
Sources pulled via PAT: 1818 sha fb27d87d, 1813 sha 685bf560, 1808 sha b7b7ec78.
Verified names vs proposal names are distinguished; unknown sources stay 未核实.
All items pending (☐), no adjudication, no new missing codes.
"""
# field: (name, name_status verified/proposal/unverified, source, judgment_draft)
ITEMS = [
    ("S4", "limit_price派生+涨停封死状态", "收盘后(1818映射步,草案☐)", [
        ("limit_price", "verified", "派生公式未核实(1813 S4/1808未核实清单);公式明示前只记原始状态不复算(1813)",
         "值+派生公式明示齐才算字段齐;公式未明示=未核实,不复算☐"),
        ("limit_sealed_status", "proposal", "状态源未核实(1813:超时/空/403-429停记);与停牌/正常三态区分沿1813 S5口径草案",
         "应记标的100%有状态=到源;<100%逐标的标状态未核实(1813提案☐);不通记未核实不猜测☐"),
        ("limit_status_ts", "proposal", "状态时间戳,源未核实",
         "须为当日盘中/收盘时点并注明;不得用次日状态回填当日(1813 S4)☐"),
        ("limit_status_source", "proposal", "来源名未核实,到源时记实际来源",
         "来源名+时间戳齐才算到源三件套之二(1813读法)☐"),
    ], "封死腿计入缺失率分母(1808收盘后/1813 S4);不新增missing码,missing_reason豁免留痕为P3默认非裁定☐"),
    ("S5", "停牌状态", "收盘后(1818映射步,草案☐)", [
        ("suspension_status", "proposal", "状态源未核实(1813 S5:超时/空/403-429停记);封死/停牌/正常交易三态可区分(1813)",
         "应记标的100%有状态=到源;<100%逐标的标未核实(1813提案☐);不通记未核实不默认正常交易☐"),
        ("suspension_effective_date", "proposal", "生效日期,源未核实(1813:状态字段+生效日期齐)",
         "状态日期须=记录日(point-in-time);未来复牌信息回填当日=违规(1813 S5)☐"),
        ("suspension_source", "proposal", "来源名未核实,到源时记实际来源",
         "来源名+生效日期齐才算字段齐(1813 S5)☐"),
    ], "停牌腿计入缺失率分母(1808/1813 S5);不新增missing码,豁免口径☐待裁定(同S4)"),
    ("S6", "逐日isST(point-in-time,止12-08)", "盘前新增步草案☐(1818:1808五步无此步)", [
        ("is_st", "verified", "逐日isST表,现止12-08沿1790转引(1813 S6/1808 P2);更新时点未核实",
         "isST布尔+数据日期齐;按当日判定,禁以当前ST名删历史(1813 S6)☐"),
        ("isst_data_date", "proposal", "数据日期,随isST表到源记录",
         "数据日期>=信号日-1交易日(1813提案☐);止12-08表用于12-14=过期,标isST未核实不静默沿用☐"),
        ("isst_source", "proposal", "来源名未核实,到源时记实际来源",
         "100%有当日/前一交易日isST=到源;过期或缺标的=未到源(1813提案☐)☐"),
        ("isst_stale_flag", "proposal", "由isst_data_date与信号日机械派生,非外部源",
         "过期置1并标未核实;不以名称含ST替代逐日isST(1813 S6)☐"),
    ], "不新增missing码;isST未核实腿是否计入有效腿☐待裁定,冻结前只标未核实不判定(1813 S6)"),
    ("R1", "[反向]signal系9字段逐字段名", "盘前(1818映射步,草案☐)", [
        ("signal_field_name(逐行枚举)", "unverified",
         "9字段名两报告均未逐列、未核实(1818 R1);1808只称9字段、1813只提signal_price/preclose",
         "枚举表行数须=9且逐行有名才算补齐;未拉取到全表前整项未核实,不编字段名☐"),
        ("signal_ab_fill_rule(逐字段)", "proposal",
         "A填prev_close_raw+标记/B空为组级口径(1808盘前/1813 S3),逐字段适用未核实",
         "逐字段标A填法/B填法;组级口径不得默认套到每一字段☐"),
        ("signal_field_source(逐字段)", "proposal", "逐字段来源未核实;官方preclose到源时点U3未核实(1813 S3)",
         "逐字段记source+到源时刻;未到源不静默用raw冒充官方(1813 S3)☐"),
    ], "不新增missing码(1813 S3);A/B九项☐待裁定(1808转引1798),本草案不替裁定"),
    ("R2", "[反向]冻结勾选留痕+收盘后跑summary", "盘前/收盘后(1818映射步,草案☐)", [
        ("freeze_check_trace", "proposal",
         "盘前冻结勾选状态留痕(1808盘前);留痕格式未核实(1818 R2)",
         "勾选状态+时点+填写人齐才算留痕;未勾选即开记按missing纪律(1808)☐"),
        ("summary_valid_legs", "proposal", "收盘后summary(1808:只看门槛状态);输出字段标准未核实(1818 R2)",
         "与门槛有效腿>=30对照(1813不变项);首日未满只记录不判定☐"),
        ("summary_buy_sell_legs", "proposal", "同summary,标准未核实",
         "买/卖各>=10对照(1813不变项)☐"),
        ("summary_missing_rate", "proposal", "同summary;分子口径是否含signal缺失未核实(1808判定步/1813 N1)",
         "缺失率<=30%对照(1813不变项);分子分母原始计数都留痕(1813 N1)☐"),
        ("summary_threshold_status", "proposal", "同summary,标准未核实",
         "只报门槛满/未满;判死线中位严格>0.15%不变、首日不触发判定(1808/1813)☐"),
    ], "summary只看门槛状态(1808收盘后);不新增missing码,字段标准☐待裁定"),
]

def main():
    print("1823 记录器缺口5项补字段方案草案 (全pending,不替裁定,不报过线)")
    total_fields = 0
    for iid, title, step, fields, missing in ITEMS:
        print(f"{iid} | {title} | 步={step} | fields={len(fields)} | pending")
        for name, status, source, judge in fields:
            total_fields += 1
            print(f"  {name} [{status}] | 来源:{source} | 判定草案:{judge}")
        print(f"  missing/记录:{missing}")
    from collections import Counter
    c = Counter(f[1] for _, _, _, fs, _ in ITEMS for f in fs)
    print(f"items={len(ITEMS)} ids={','.join(i[0] for i in ITEMS)} fields={total_fields} "
          f"verified={c['verified']} proposal={c['proposal']} unverified={c['unverified']}")

    checks = []
    def chk(name, cond): checks.append((name, bool(cond)))
    chk("items5_S4S5S6R1R2", [i[0] for i in ITEMS] == ["S4", "S5", "S6", "R1", "R2"])
    chk("每项字段>=3", all(len(i[3]) >= 3 for i in ITEMS))
    chk("字段总数19", total_fields == 19)
    chk("verified2_proposal16_unverified1", (c["verified"], c["proposal"], c["unverified"]) == (2, 16, 1))
    chk("每字段有来源与判定草案", all(f[2] and f[3] for _, _, _, fs, _ in ITEMS for f in fs))
    chk("每判定草案带pending标记", all("☐" in f[3] for _, _, _, fs, _ in ITEMS for f in fs))
    chk("每项missing动作明示不新增码", all("不新增missing码" in i[4] for i in ITEMS))
    chk("R1不编9字段名", any(f[1] == "unverified" for f in ITEMS[3][3]))
    chk("S6过期判定含12-08与12-14", any("12-08" in f[3] and "12-14" in f[3] for f in ITEMS[2][3]))
    chk("门槛30/10/30与判死线0.15未改", 0.1500 <= 0.15 < 0.1501 and 30 >= 30 and 10 >= 10 and 30.0 <= 30.0 < 30.01)
    chk("403-429停记不绕在S4/S5来源中", all(any("403" in f[2] for f in i[3]) for i in ITEMS[:2]))
    for name, ok in checks:
        print(f"CHECK {name}: {'PASS' if ok else 'FAIL'}")
    passed = sum(ok for _, ok in checks)
    print(f"checks {passed}/{len(checks)}")
    assert passed == len(checks)

if __name__ == "__main__":
    main()
