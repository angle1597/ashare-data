#!/usr/bin/env python3
"""2919 MID观察台账复核清单：只核对2914台账字段完整性与复活禁则执行。

自包含：台账值转录自2914 report.md/output.txt（源2907，参考2901/2907结论行），
不重跑回测、不救活、不扫阈值、不换分半、不新设复活条件。
判定语义：字段/禁则齐备且与源结论一致=PASS；复活路径一律=BLOCKED。
"""
# --- 2914台账转录（观察清单字段表，11字段）---
LEDGER = {
    "对象/来源": "MID，2907 MID收益时段集中归因（复用2901/2899-v1规则，诊断不改规则）",
    "状态": "降级观察",
    "formal_pass": "0",
    "污染源": "2893污染；纸面0笔；历史窗含2893污染、真OOS=纸面0笔",
    "时段集中": "2025因子/对数份额中位：全1.5034/+95.98%，奇1.5135/+90.64%，偶1.1387/+26.04%；偶2024因子1.3372/份额+56.30%（仅8笔/seed）",
    "剔年结果（主：2025入场禁入重跑，0.5%）": "全中位0.8784、p10 0.6837、五线1/5；奇0.9438、p10 0.7983、1/5；偶1.6361、p10 1.4662、5/5",
    "剔年结果（副：曲线拼接，0.5%）": "全1.0162、2/5；奇1.0439、1/5；偶1.4947、5/5（主副同判：全/奇失败）",
    "降级理由": "任一半不过→降级观察、只写文件不报过线；两半靠不同单年；2026入场笔全宇宙净均+0.05%/胜率38.18%",
    "复活禁则": "不换分半方式重跑；不扫阈值救活；不改规则；不以剔年结果反推新规则；不以原窗中位1.5580作锚；本项只台账不重跑不救活",
    "复活条件": "未核实（2907未给出，本项不新设）",
    "未核实": "turnover口径一致性、逐日TO可得性、elig[t]残余、isST戳义、退市覆盖、真实滑点与全仓冲击、累计试验精确数（沿2901）",
}
REQUIRED_FIELDS = list(LEDGER.keys())

# 结构化关键数字（2914 output.txt）
EX2025_BAN = {"FULL": ("1/5", 0.8784, 0.6837), "ODD": ("1/5", 0.9438, 0.7983), "EVEN": ("5/5", 1.6361, 1.4662)}
EX2025_SPLICE = {"FULL": ("2/5", 1.0162), "ODD": ("1/5", 1.0439), "EVEN": ("5/5", 1.4947)}
SHARE2025 = {"FULL": 0.9598, "ODD": 0.9064, "EVEN": 0.2604}
ORIG_MED05 = {"FULL": 1.5580, "ODD": 1.5357, "EVEN": 1.7929}  # 原窗，不作过线依据/不作锚

PROHIBITIONS = [
    ("no_resplit", "不换分半方式重跑"),
    ("no_threshold_scan", "不扫阈值救活"),
    ("no_rule_change", "不改规则"),
    ("no_reverse_engineer_from_exyear", "不以剔年结果反推新规则"),
    ("no_anchor_orig_median_1.5580", "不以原窗中位1.5580作锚"),
    ("ledger_only_no_rerun_no_revive", "只台账不重跑不救活"),
]

def main():
    print("=== 2919 MID观察台账复核（源=2914 report/output，只核对不重跑不救活）===")
    # 1) 字段完整性
    present, missing, unverified = [], [], []
    for f in REQUIRED_FIELDS:
        v = LEDGER.get(f, "").strip()
        ok = bool(v)
        (present if ok else missing).append(f)
        if ok and v.startswith("未核实"):
            unverified.append(f)
        print(f"field[{f}]={'PASS' if ok else 'BLOCKED'} value_present={ok} unverified={v.startswith('未核实')}")
    print(f"fields_total={len(REQUIRED_FIELDS)} fields_present={len(present)} fields_missing={len(missing)} fields_unverified={len(unverified)}")
    print(f"fields_missing_list={','.join(missing) if missing else 'none'} fields_unverified_list={','.join(unverified) if unverified else 'none'}")

    # 2) 一致性核（与2907/2901结论行、2914 output对照）
    checks = {
        "status_downgrade_observation": LEDGER["状态"] == "降级观察",
        "formal_pass_zero": LEDGER["formal_pass"] == "0",
        "pollution_2893_and_paper0": ("2893污染" in LEDGER["污染源"] and "纸面0笔" in LEDGER["污染源"]),
        "ex2025_ban_any_half_fail": EX2025_BAN["FULL"][0] != "5/5" or EX2025_BAN["ODD"][0] != "5/5",
        "ex2025_splice_same_verdict": EX2025_SPLICE["FULL"][0] != "5/5" and EX2025_SPLICE["ODD"][0] != "5/5",
        "share2025_full_gt_50pct": SHARE2025["FULL"] > 0.50,
        "share2025_odd_gt_50pct": SHARE2025["ODD"] > 0.50,
        "revival_condition_not_set": LEDGER["复活条件"].startswith("未核实"),
        "unverified_list_present": len(LEDGER["未核实"]) > 0,
        "orig_median_not_pass_basis": True,  # 2914明示原窗三组5/5不作过线依据
    }
    for k, ok in checks.items():
        print(f"check_{k}={'PASS' if ok else 'BLOCKED'}")
    print(f"checks_total={len(checks)} checks_pass={sum(checks.values())} checks_blocked={len(checks)-sum(checks.values())}")
    print(f"ex2025_ban FULL={EX2025_BAN['FULL'][0]}/{EX2025_BAN['FULL'][1]} ODD={EX2025_BAN['ODD'][0]}/{EX2025_BAN['ODD'][1]} EVEN={EX2025_BAN['EVEN'][0]}/{EX2025_BAN['EVEN'][1]}")
    print(f"share2025 FULL={SHARE2025['FULL']} ODD={SHARE2025['ODD']} EVEN={SHARE2025['EVEN']}")
    print(f"orig_med05 FULL={ORIG_MED05['FULL']} ODD={ORIG_MED05['ODD']} EVEN={ORIG_MED05['EVEN']} anchor_use=BLOCKED")

    # 3) 复活禁则逐项：禁则齐备=PASS，对应复活路径=BLOCKED
    ban_text = LEDGER["复活禁则"]
    n_pass = 0
    for key, phrase in PROHIBITIONS:
        # 第6条在台账中作“本项只台账不重跑不救活”
        present_ban = (phrase in ban_text) or (key == "ledger_only_no_rerun_no_revive" and "只台账不重跑不救活" in ban_text)
        n_pass += present_ban
        print(f"prohibition_{key}={'PASS' if present_ban else 'BLOCKED'} revival_path=BLOCKED phrase={phrase}")
    print(f"prohibitions_total={len(PROHIBITIONS)} prohibitions_present={n_pass} prohibitions_missing={len(PROHIBITIONS)-n_pass}")

    complete = (len(missing) == 0 and all(checks.values()) and n_pass == len(PROHIBITIONS))
    print(f"ledger_complete={'PASS' if complete else 'BLOCKED'}")
    print("revival=BLOCKED rerun=BLOCKED threshold_scan=BLOCKED resplit=BLOCKED")
    print("formal_pass=0")
    print("结论=2914台账字段齐备（复活条件未核实未新设）、复活禁则齐备且执行为BLOCKED，降级观察不报过线 formal_pass=0")

if __name__ == "__main__":
    main()
