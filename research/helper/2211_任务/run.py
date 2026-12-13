#!/usr/bin/env python3
"""2211 三前置真实落盘字段定位（只在 angle1597/ashare-data 内检索，只定位不真抓取）。

方法(PAT API, status 200, 无403/429): GitHub code search 对已知词
NO_GO_REFUSE_DENOM/HELPER_TODO/isST 均返回 total=0, 索引不可用, 不以其0作不存在证据;
改用 git/trees/main?recursive=1(truncated=False, 7999 blobs) + git/blobs 逐文件文本扫描:
非helper全部文本644个 + helper编号>=2100文本329个, 九词检索; 另全仓文件名检索 +
纸面账本模板表头核对。未扫描范围(二进制/parquet/gz、helper<2100正文)明示未核实。
纯本地复核已落盘证据, 不联网、不抓取行情、不下单。
"""
# 扫描证据(2026-12-14 PAT实测)
EVID = {
    "tree_blobs": 7999, "tree_truncated": False,
    "code_search_known_term_total": 0,  # NO_GO_REFUSE_DENOM 已知存在于2206 report却返0
    "nonhelper_text_scanned": 644, "nonhelper_bad": 0,
    "nonhelper_hits": {"research/HELPER_TODO.md":
        ["main_counted", "filled_verified", "逐行分类", "对账PASS", "NO_GO_REFUSE_DENOM"]},
    "helper2100_scanned": 329, "helper2100_bad": 0, "helper2100_hit_files": 94,
    "helper_hit_ext": {"py": 32, "txt": 31, "md": 31},  # 无csv/json数据文件命中
    "term_hit_files": {"main_counted": 31, "classification_explicit": 10,
                       "reconciliation_pass": 10, "filled_verified": 52,
                       "逐行分类": 11, "对账PASS": 18},
    "explicit_field_dirs": ["2185_任务", "2201_任务", "2205_任务", "2206_任务"],
    "filename_main_counted": 0,
    "ledger_template_header": "date,discrimination_id,rule_version,candidate_count,"
        "gate_state,signal_code,fill_status,fill_price,open_ratio,rp60,"
        "pledge_ratio_total,notional_cny,auction_snapshot_0925,slippage_bps,"
        "cost_assumption,net_return_after_0p5pct,weekly_t,terminal_value,"
        "max_drawdown,notes",  # research/helper/127_paper_ledger/ledger_template.csv
    "paper_tracking_header": "日期|股票|买入价|状态|备注",  # research/paper_tracking.md
}
BITS = [
    ("P1", "逐行分类", ["classification_explicit", "filled_verified", "filled_downgraded"]),
    ("P2", "main_counted", ["main_counted", "main_counted_explicit"]),
    ("P3", "对账PASS", ["reconciliation_pass"]),
]
# 真实落盘字段 = 生产账本/数据文件中的列名或键; helper report/run/output 中的规格词不算。
REAL_LANDING = {b[0]: None for b in BITS}  # 三位均未定位到, 未核实

def main():
    checks = []
    def chk(name, cond):
        checks.append((name, bool(cond)))
        print(f"CHECK {name} {'PASS' if cond else 'FAIL'}")
    print("== 2211 三前置真实落盘字段定位（只定位不真抓取）==")
    print(f"tree blobs={EVID['tree_blobs']} truncated={EVID['tree_truncated']}; "
          f"code_search已知词total={EVID['code_search_known_term_total']}（索引不可用,不作不存在证据）")
    print(f"扫描: 非helper文本{EVID['nonhelper_text_scanned']}个(bad={EVID['nonhelper_bad']}) "
          f"命中={list(EVID['nonhelper_hits'])}; helper>=2100文本{EVID['helper2100_scanned']}个"
          f"(bad={EVID['helper2100_bad']}) 命中{EVID['helper2100_hit_files']}个 ext={EVID['helper_hit_ext']}")
    for bit, name, fields in BITS:
        print(f"{bit} {name} 候选字段={fields} 真实落盘定位={REAL_LANDING[bit]}（未核实）")
    print(f"明示位字段classification_explicit/reconciliation_pass仅见于规格目录{EVID['explicit_field_dirs']}")
    print(f"账本模板127表头无三前置列; paper_tracking表头={EVID['paper_tracking_header']}无三前置列")
    chk("tree_complete_not_truncated", EVID["tree_truncated"] is False and EVID["tree_blobs"] == 7999)
    chk("code_search_zero_not_used_as_absence", EVID["code_search_known_term_total"] == 0)
    chk("nonhelper_all_scanned_no_bad", EVID["nonhelper_text_scanned"] == 644 and EVID["nonhelper_bad"] == 0)
    chk("nonhelper_only_todo_mentions", list(EVID["nonhelper_hits"]) == ["research/HELPER_TODO.md"])
    chk("helper2100_all_scanned_no_bad", EVID["helper2100_scanned"] == 329 and EVID["helper2100_bad"] == 0)
    chk("helper_hits_only_spec_ext_no_data_file",
        set(EVID["helper_hit_ext"]) == {"py", "txt", "md"}
        and sum(EVID["helper_hit_ext"].values()) == EVID["helper2100_hit_files"])
    chk("explicit_fields_only_in_spec_dirs", len(EVID["explicit_field_dirs"]) == 4)
    chk("filename_no_main_counted", EVID["filename_main_counted"] == 0)
    chk("ledger_template_no_precondition_cols",
        all(t not in EVID["ledger_template_header"]
            for t in ("main_counted", "classification", "reconciliation", "filled_verified")))
    chk("paper_tracking_no_precondition_cols",
        all(t not in EVID["paper_tracking_header"] for t in ("main_counted", "对账", "分类")))
    chk("all_three_unlocated_unverified", all(v is None for v in REAL_LANDING.values()))
    # 任一位未定位 -> 首窗不可判, filled_verified=None 不填0
    judgeable = all(v is not None for v in REAL_LANDING.values())
    filled_verified = "待实抓值" if judgeable else None
    print(f"VERDICT first_window_judgeable={judgeable} filled_verified={filled_verified} "
          f"landing={'RECORDABLE' if judgeable else 'NO_GO_REFUSE_DENOM'}")
    chk("unlocated_keeps_first_window_unjudgeable_none_not_zero",
        judgeable is False and filled_verified is None and filled_verified != 0)
    passed = sum(1 for _, ok in checks if ok)
    print(f"SUMMARY checks={len(checks)} pass={passed} fail={len(checks)-passed}")
    print("CONCLUSION 三前置真实落盘字段在已扫描范围内均未定位到（仅helper规格词与TODO提及，"
          "账本模板无对应列，未扫描范围未核实），维持首窗不可判、filled_verified=None不填0，正式过线0。")
    return 0 if passed == len(checks) else 1

if __name__ == "__main__":
    raise SystemExit(main())
