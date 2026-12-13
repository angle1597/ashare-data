#!/usr/bin/env python3
"""2206 三前置明示位数据源命令补齐清单校验（只清单不真抓取，不编命令）。

口径: 2185 三前置缺任一 filled_verified 恒 None 落 NO_GO_REFUSE_DENOM 不填 0;
2202 三前置明示位数据源无已核实命令判首窗不可判。本项逐位 P1/P2/P3 列
真实数据源命令与期望值域; 无真实已核实命令明示未核实, 任一位仍无命令
维持首窗不可判。纯本地构造, 不联网、不抓取、不下单。
"""
import copy

# 逐位清单: verified_command 仅在有真实已核实命令时填字符串, 否则 None。
# 溯源: 2166 账本仅 filled=2 无 verified 单列/main_counted; 2179 明示
# 首日真实终类枚举/main_counted 落盘字段未核实; 2185 明示未核实真实首日
# 数据源是否能提供三前置明示位。故三位命令均未核实, 不编造。
BITS = [
    {
        "bit": "P1",
        "name": "逐行分类",
        "explicit_field": "classification_explicit + 每条 filled 行终类",
        "expected_domain": "classification_explicit is True 且每行终类 in "
                           "{filled_verified, filled_downgraded}（逐行, 非汇总数）",
        "domain_check": lambda rows: all(
            r in ("filled_verified", "filled_downgraded") for r in rows),
        "datasource_candidate": "首日纸面账本逐行终类落盘字段（候选, 未核实）",
        "verified_command": None,
        "command_status": "未核实: 2166 仅 attempt_filled 无 verified/downgraded 单列, "
                          "2179/2185 明示真实落盘字段未核实, 无已核实命令",
        "missing_value": None,
        "landing": "NO_GO_REFUSE_DENOM",
    },
    {
        "bit": "P2",
        "name": "main_counted 明示",
        "explicit_field": "main_counted_explicit + 每条 verified 行 main_counted",
        "expected_domain": "main_counted_explicit is True 且每条 verified 行 "
                           "type(main_counted) is bool; denom=count(verified 且 main_counted=True)",
        "domain_check": lambda vals: all(type(v) is bool for v in vals),
        "datasource_candidate": "首日纸面账本 verified 行 main_counted 落盘字段（候选, 未核实）",
        "verified_command": None,
        "command_status": "未核实: 2166 无 main_counted 字段, 2179 明示落盘字段未核实, "
                          "无已核实命令",
        "missing_value": None,
        "landing": "NO_GO_REFUSE_DENOM",
    },
    {
        "bit": "P3",
        "name": "对账 PASS",
        "explicit_field": "reconciliation_pass + issued/attempts/denom",
        "expected_domain": "reconciliation_pass is True 且 issued>=attempts>=denom>=0 "
                           "（三段不等式逐段成立, PASS 标签不能覆盖不等式破裂）",
        "domain_check": lambda t: t[0] >= t[1] >= t[2] >= 0,
        "datasource_candidate": "对账器 R1-R4 输出（2160/2166 规格/演练, 首日真实运行未核实）",
        "verified_command": None,
        "command_status": "未核实: 对账器仅规格与构造演练（2160/2166）, 首日真实数据源"
                          "命令未核实, 无已核实命令",
        "missing_value": None,
        "landing": "NO_GO_REFUSE_DENOM",
    },
]


def judge(bits):
    """任一位无已核实命令 -> 首窗不可判, filled_verified=None 不填 0。"""
    missing = [b["bit"] for b in bits if not b["verified_command"]]
    if missing:
        return {"first_window_judgeable": False, "filled_verified": None,
                "landing": "NO_GO_REFUSE_DENOM", "missing_bits": missing}
    return {"first_window_judgeable": True, "filled_verified": "待实抓值（构造逻辑）",
            "landing": "RECORDABLE", "missing_bits": []}


def main():
    checks = []

    def chk(name, cond):
        checks.append((name, bool(cond)))
        print(f"CHECK {name} {'PASS' if cond else 'FAIL'}")

    print("== 2206 三前置明示位数据源命令清单（只清单不真抓取）==")
    for b in BITS:
        print(f"{b['bit']} {b['name']} | 明示位={b['explicit_field']}")
        print(f"   期望值域: {b['expected_domain']}")
        print(f"   数据源候选: {b['datasource_candidate']}")
        print(f"   已核实命令: {b['verified_command']} | 状态: {b['command_status']}")
        print(f"   缺失落点: filled_verified={b['missing_value']} -> {b['landing']}（不填0）")

    chk("bits_exactly_p1_p2_p3", [b["bit"] for b in BITS] == ["P1", "P2", "P3"])
    chk("each_bit_has_domain_and_candidate",
        all(b["expected_domain"] and b["datasource_candidate"] for b in BITS))
    chk("no_fabricated_command",
        all(b["verified_command"] is None and "未核实" in b["command_status"]
            for b in BITS))
    chk("missing_value_none_not_zero",
        all(b["missing_value"] is None and b["missing_value"] != 0 for b in BITS))
    chk("landing_unique_no_go",
        all(b["landing"] == "NO_GO_REFUSE_DENOM" for b in BITS))

    # 值域校验器自测（构造值, 非真实抓取）
    chk("p1_domain_accepts_enum_rejects_unclassified",
        BITS[0]["domain_check"](["filled_verified", "filled_downgraded"])
        and not BITS[0]["domain_check"](["attempt_filled"])
        and not BITS[0]["domain_check"]([None]))
    chk("p2_domain_strict_bool_rejects_int1",
        BITS[1]["domain_check"]([True, False])
        and not BITS[1]["domain_check"]([1])
        and not BITS[1]["domain_check"]([None]))
    chk("p3_domain_inequality",
        BITS[2]["domain_check"]((6, 3, 2)) and BITS[2]["domain_check"]((0, 0, 0))
        and not BITS[2]["domain_check"]((3, 6, 2))
        and not BITS[2]["domain_check"]((6, 3, 4)))

    verdict = judge(BITS)
    print(f"VERDICT {verdict}")
    chk("any_bit_no_command_first_window_unjudgeable",
        verdict["first_window_judgeable"] is False
        and verdict["filled_verified"] is None
        and verdict["missing_bits"] == ["P1", "P2", "P3"])

    # 构造逻辑: 补齐任一/两位仍不可判; 三位全有已核实命令才可判（仅逻辑, 非真实命令）
    for k in (1, 2):
        hypo = copy.deepcopy(BITS)
        for b in hypo[:k]:
            b["verified_command"] = "<构造占位,非真实命令>"
        chk(f"hypo_{k}_of_3_still_unjudgeable",
            judge(hypo)["first_window_judgeable"] is False)
    hypo = copy.deepcopy(BITS)
    for b in hypo:
        b["verified_command"] = "<构造占位,非真实命令>"
    chk("hypo_3_of_3_judgeable_logic_only",
        judge(hypo)["first_window_judgeable"] is True)

    passed = sum(1 for _, ok in checks if ok)
    print(f"SUMMARY checks={len(checks)} pass={passed} fail={len(checks)-passed}")
    print("CONCLUSION P1/P2/P3逐位均无真实已核实数据源命令（未核实, 不编命令）, "
          "维持首窗不可判: filled_verified=None 落 NO_GO_REFUSE_DENOM 不填0, 正式过线0。")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
