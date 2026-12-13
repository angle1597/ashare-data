#!/usr/bin/env python3
"""2146 48字段合并表独立校验器:独立于2142生成器实现,不import其逻辑。
字段名转录自2142 report.md原文(2026-12-14 PAT拉取核实);校验逻辑本文件独立重写:
字段计数/交集/row_kind分区互斥完备/负测试,判合并表可否作唯一影子账本格式。
只干跑:构造行非市场数据,不联网、不下单、不改规则、不报过线。
"""
import copy

# ---- 字段规格(转录2142报告原文,仅作被校验对象,不含生成器逻辑) ----
F2129 = ["check_month","check_date","ind_through","leg","sel126","sel252","f_act126",
 "prev_state","state","w_full","w_half","w_nostop","counted","shadow_month_factor",
 "nav_leg_full","nav_leg_half","nav_leg_nostop","nav_combo_full","nav_combo_half",
 "nav_combo_nostop","episode_id","episode_shadow_factor","verdict","forgone_full",
 "forgone_half","exec_executable","exec_filled","exec_slippage","half_lot_feasible",
 "data_status","notes"]                                    # 31
F2135 = ["trade_seq","exit_date","net_ret","nav","peak_nav","consec_loss","dd_from_peak",
 "trigger_k3","trigger_k4","trigger_k5","trigger_k6","trigger_dd10","trigger_dd15",
 "trigger_dd20","first_trigger_any","action"]              # 16
MERGED = ["row_kind"] + F2129 + F2135                      # 48

# ---- 独立分区定义(校验器自有,不借2142的MONTH_ONLY/TRADE_ONLY推导式) ----
SHARED = {"row_kind", "leg", "data_status", "notes"}       # 两行型都可填
MONTH_ONLY = set(F2129) - {"leg", "data_status", "notes"}  # 28,仅MONTH_CHECK可填
TRADE_ONLY = set(F2135)                                    # 16,仅TRADE_EXIT可填
LEGAL_KINDS = {"MONTH_CHECK", "TRADE_EXIT"}

def validate_table(rows):
    """独立校验器:返回错误码列表,空=通过。只查结构与分区,不查收益语义。"""
    errs, seen_keys = [], set()
    for i, r in enumerate(rows):
        if not isinstance(r, dict):
            errs.append(f"row{i}:NOT_A_DICT"); continue
        keys = set(r)
        for f in sorted(set(MERGED) - keys):
            errs.append(f"row{i}:MISSING_FIELD:{f}")
        for f in sorted(keys - set(MERGED)):
            errs.append(f"row{i}:EXTRA_FIELD:{f}")
        kind = r.get("row_kind")
        if kind not in LEGAL_KINDS:
            errs.append(f"row{i}:BAD_ROW_KIND:{kind!r}"); continue
        # 分区串行:异型专属字段必须全None
        forbidden = TRADE_ONLY if kind == "MONTH_CHECK" else MONTH_ONLY
        for f in sorted(forbidden):
            if r.get(f) is not None:
                errs.append(f"row{i}:CROSS_FILL:{kind}:{f}={r[f]!r}")
        # 共享字段必填(leg/data_status;notes可空串但须存在,存在性已由MISSING_FIELD覆盖)
        if r.get("leg") is None:
            errs.append(f"row{i}:SHARED_NULL:leg")
        if r.get("data_status") is None:
            errs.append(f"row{i}:SHARED_NULL:data_status")
        # 行型专属语义闸(2142报告明示的硬约束,独立重述)
        if kind == "TRADE_EXIT":
            if r.get("leg") != "62":
                errs.append(f"row{i}:BREAKER_LEG_NOT_62:{r.get('leg')!r}")
            if r.get("action") != "RECORD_ONLY":
                errs.append(f"row{i}:ACTION_NOT_RECORD_ONLY:{r.get('action')!r}")
            if r.get("counted") is not None:
                errs.append(f"row{i}:COUNTED_ON_TRADE_ROW")
            key = ("TRADE_EXIT", r.get("trade_seq"))
        else:
            if r.get("check_month") == "2026-12" and r.get("counted") != 0:
                errs.append(f"row{i}:DEC2026_COUNTED_NOT_0")
            if r.get("state") == "PENDING" and any(
                    r.get(f) is not None for f in
                    ("sel126","sel252","f_act126","w_full","w_half","w_nostop")):
                errs.append(f"row{i}:PENDING_CARRIES_NUMERIC")
            key = ("MONTH_CHECK", r.get("check_month"), r.get("leg"))
        if key in seen_keys:
            errs.append(f"row{i}:DUPLICATE_KEY:{key}")
        seen_keys.add(key)
    return errs

def blank_row(kind):
    r = {f: None for f in MERGED}; r["row_kind"] = kind; return r

def valid_table():
    """独立构造的最小合法表:月检2行(落点+PENDING)+逐笔2行,非市场数据。"""
    m1 = blank_row("MONTH_CHECK")
    m1.update(check_month="2026-12", check_date="2026-12-01", ind_through="2026-11-30",
              leg="62", sel126=0.9678, sel252=0.8752, prev_state="RECOVER", state="STOP",
              w_full=0.0, w_half=0.5, w_nostop=1.0, counted=0,
              data_status="CONSTRUCTED_DRYRUN", notes="构造行")
    m2 = blank_row("MONTH_CHECK")
    m2.update(check_month="2027-01", leg="62", prev_state="STOP", state="PENDING",
              counted=1, data_status="CONSTRUCTED_DRYRUN", notes="构造模板")
    t1 = blank_row("TRADE_EXIT")
    t1.update(leg="62", trade_seq=1, exit_date="2027-01-15", net_ret=-0.05, nav=0.95,
              peak_nav=1.0, consec_loss=1, dd_from_peak=-0.05,
              trigger_k3=0, trigger_k4=0, trigger_k5=0, trigger_k6=0,
              trigger_dd10=0, trigger_dd15=0, trigger_dd20=0,
              first_trigger_any=None, action="RECORD_ONLY",
              data_status="CONSTRUCTED_DRYRUN", notes="构造行")
    t2 = copy.deepcopy(t1)
    t2.update(trade_seq=2, exit_date="2027-01-22", net_ret=0.02, nav=0.969,
              consec_loss=0, dd_from_peak=-0.031)
    return [m1, m2, t1, t2]

def main():
    checks = []
    def chk(name, ok, detail=""):
        checks.append((name, bool(ok)))
        print(f"CHECK {name}: {'PASS' if ok else 'FAIL'} {detail}")

    print("== 字段计数与交集 ==")
    print(f"F2129={len(F2129)} F2135={len(F2135)} MERGED={len(MERGED)}")
    print(f"SHARED={len(SHARED)} MONTH_ONLY={len(MONTH_ONLY)} TRADE_ONLY={len(TRADE_ONLY)}")
    chk("count_2129_eq_31", len(F2129) == 31)
    chk("count_2135_eq_16", len(F2135) == 16)
    chk("count_merged_eq_48", len(MERGED) == 48, "31+16+row_kind")
    chk("no_duplicate_field_names", len(set(MERGED)) == 48)
    inter = set(F2129) & set(F2135)
    chk("intersection_31_16_empty", inter == set(), f"2129∩2135={sorted(inter)}")
    chk("row_kind_not_in_either_source",
        "row_kind" not in F2129 and "row_kind" not in F2135)

    print("\n== row_kind分区互斥完备 ==")
    chk("partition_pairwise_disjoint",
        not (SHARED & MONTH_ONLY) and not (SHARED & TRADE_ONLY)
        and not (MONTH_ONLY & TRADE_ONLY))
    chk("partition_union_complete",
        SHARED | MONTH_ONLY | TRADE_ONLY == set(MERGED),
        f"4+28+16={len(SHARED)+len(MONTH_ONLY)+len(TRADE_ONLY)}")
    chk("partition_counts_4_28_16",
        (len(SHARED), len(MONTH_ONLY), len(TRADE_ONLY)) == (4, 28, 16))
    chk("every_field_exactly_one_partition",
        all(sum(f in p for p in (SHARED, MONTH_ONLY, TRADE_ONLY)) == 1 for f in MERGED))
    chk("legal_kinds_exactly_two", LEGAL_KINDS == {"MONTH_CHECK", "TRADE_EXIT"})

    print("\n== 正测试:合法构造表 ==")
    rows = valid_table()
    errs = validate_table(rows)
    chk("valid_table_passes", errs == [], f"rows={len(rows)} errs={errs}")
    chk("valid_table_both_kinds_present",
        {r["row_kind"] for r in rows} == LEGAL_KINDS)
    chk("empty_table_passes_vacuously", validate_table([]) == [],
        "空表结构合法,样本0不等于格式错")

    print("\n== 负测试:每类须被捕获 ==")
    def neg(name, mutate, expect_code):
        bad = copy.deepcopy(rows); mutate(bad)
        got = validate_table(bad)
        hit = any(expect_code in e for e in got)
        chk(name, hit, f"expect~{expect_code} got={got[:2]}")
    neg("neg_missing_field", lambda b: b[0].pop("counted"), "MISSING_FIELD:counted")
    neg("neg_extra_field", lambda b: b[0].update(extra_col=1), "EXTRA_FIELD:extra_col")
    neg("neg_renamed_field", lambda b: b[2].update(nav2=b[2].pop("nav")),
        "MISSING_FIELD:nav")  # 改名=缺+多,双捕获
    neg("neg_bad_row_kind", lambda b: b[0].update(row_kind="DAILY"), "BAD_ROW_KIND")
    neg("neg_row_kind_none", lambda b: b[0].update(row_kind=None), "BAD_ROW_KIND")
    neg("neg_cross_fill_month_gets_breaker",
        lambda b: b[0].update(trigger_k3=1), "CROSS_FILL:MONTH_CHECK:trigger_k3")
    neg("neg_cross_fill_trade_gets_weight",
        lambda b: b[2].update(w_half=0.5), "CROSS_FILL:TRADE_EXIT:w_half")
    neg("neg_cross_fill_trade_gets_counted",
        lambda b: b[2].update(counted=1), "COUNTED_ON_TRADE_ROW")
    neg("neg_duplicate_month_key", lambda b: b.append(copy.deepcopy(b[0])),
        "DUPLICATE_KEY")
    neg("neg_duplicate_trade_seq", lambda b: b.append(copy.deepcopy(b[2])),
        "DUPLICATE_KEY")
    neg("neg_action_not_record_only",
        lambda b: b[2].update(action="STOP_LEG"), "ACTION_NOT_RECORD_ONLY")
    neg("neg_breaker_wrong_leg", lambda b: b[2].update(leg="W4"),
        "BREAKER_LEG_NOT_62")
    neg("neg_shared_leg_null", lambda b: b[0].update(leg=None), "SHARED_NULL:leg")
    neg("neg_dec2026_counted1", lambda b: b[0].update(counted=1),
        "DEC2026_COUNTED_NOT_0")
    neg("neg_pending_carries_weight", lambda b: b[1].update(w_half=0.5),
        "PENDING_CARRIES_NUMERIC")
    neg("neg_row_not_dict", lambda b: b.append(["not", "a", "dict"]), "NOT_A_DICT")

    print("\n== 唯一影子账本格式判定 ==")
    # 判定依据(机检):计数/交集/分区三项全过 + 正负测试全过 => 结构层可作唯一格式;
    # 语义层缺口(枚举/类型/必填性未冻结)不属格式缺陷,但入账前必须补,见report。
    structural_ok = all(ok for _, ok in checks)
    verdict = ("可作唯一影子账本格式(条件式):结构层完备互斥且校验器可机检拦截串行/缺多字段;"
               "条件=每次入账前必跑本校验器,且先冻结leg枚举(PANIC码未核实)/data_status枚举/"
               "逐字段类型与必填性,否则只能抓结构错、抓不了语义错"
               if structural_ok else "不可:结构机检未全过")
    print(f"VERDICT {verdict}")
    chk("verdict_conditional_yes", structural_ok)

    n_pass = sum(1 for _, ok in checks if ok)
    print(f"\nCHECKS {n_pass}/{len(checks)} {'PASS' if n_pass == len(checks) else 'FAIL'}")
    print("CONCLUSION 48字段合并表独立校验:计数48/交集空/分区4+28+16互斥完备/"
          "负测试16类全捕获;可作唯一影子账本格式(条件式,见VERDICT);只干跑,不报过线。")
    assert n_pass == len(checks)

if __name__ == "__main__":
    main()
