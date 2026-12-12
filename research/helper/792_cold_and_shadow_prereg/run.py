#!/usr/bin/env python3
"""792 冷门双开AND影子预注册：规则冻结哈希 + 记录模板生成 + 自检。

只做预注册文件自检/规则冻结/模板生成。不读行情、不跑回测、不选参。
历史数字引 787 报告（事后浮现/选择层前视），本脚本不复算历史终值。
"""
import hashlib
import json
import os
import sys

# ---- 冻结规则（改任一字段 = 新预注册，哈希随之改变，旧影子记录作废重记）----
RULES = {
    "prereg_id": "792_cold_and_shadow_prereg",
    "prereg_date": "2026-12-12",
    "shadow_start": "2026-12-14",
    "formal_gate": "signal_gate_only",  # 正式口径:信号门(P1冻结,买入前一日已知)
    "primary_shadow_gate": "signal_and_entry",  # 唯一可晋级判别的影子:双开AND
    "descriptive_shadow_gate": "entry_gate_only",  # 入场门影子只记录,不参与晋级判别
    "gate_definition": "mainboard_equal_weight_index > MA20",
    "signal_gate_timing": "signal_day_close_known_before_entry",
    "entry_gate_timing": "entry_day_close_known_only_at_buy_close_NOT_cleanly_executable",
    "candidate_source": "identical_to_formal_signal_gate_paper_same_day_same_list",
    "entry": "next_trading_day_close_lag1_skip_sealed_limit_up_or_suspension",
    "exit": "hold_10_trading_days_close_sell_defer_if_sealed_limit_down_or_suspension",
    "slots": 8,
    "cost_primary": 0.005,
    "cost_sensitivity": [0.0025, 0.01],
    "universe": "mainboard_point_in_time_isST_excluded_price_ge_3_nhist_ge_120_bad60_eq_0",
    "readout": {
        "min_trading_days_from_start": 120,
        "min_completed_formal_trades": 30,
        "min_completed_blocked_trades": 10,
        "extend_block_trading_days": 60,
        "max_trading_days": 240,
        "interim_looks": "descriptive_only_no_early_efficacy_stop_no_rule_change",
    },
    "pass_criteria_all_required": {
        "shadow_and_nav_ratio_vs_formal_at_0.5pct_min": 1.10,
        "shadow_and_nav_ratio_vs_formal_at_1pct_min": 1.05,
        "blocked_cohort_mean_net_10d_max": -0.01,
        "blocked_cohort_win_rate_max": 0.45,
        "drawdown_tolerance_pp_vs_formal": 0.05,
        "shadow_trade_count_min_frac_of_formal": 0.60,
    },
    "on_pass": "qualifies_only_to_preregister_execution_feasibility_test_no_auto_switch",
    "on_fail_or_inconclusive": "formal_signal_gate_unchanged_and_shadow_retired_or_repreregistered",
    "historical_selection_disclosure": "AND_surfaced_post_hoc_among_5_variants_in_787",
}

TEMPLATE_COLUMNS = [
    "entry_date", "signal_date", "signal_gate_open", "entry_gate_open", "and_gate_open",
    "signal_index_level", "signal_ma20", "entry_index_level", "entry_ma20",
    "formal_candidates", "formal_buys", "shadow_and_buys", "shadow_entry_buys_descriptive",
    "blocked_by_and", "exits_due_today", "formal_nav_0.5pct", "shadow_and_nav_0.5pct",
    "shadow_and_nav_1pct", "data_source_and_timestamp", "notes",
]


def rules_hash():
    canon = json.dumps(RULES, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


def main():
    h = rules_hash()
    print(f"prereg_id={RULES['prereg_id']} date={RULES['prereg_date']} shadow_start={RULES['shadow_start']}")
    print(f"rules_sha256={h}")
    print("formal=signal_gate_only primary_shadow=signal_and_entry descriptive_shadow=entry_gate_only")
    print("entry_gate_timing=known_only_at_buy_close (shadow ledger hypothetical, not cleanly executable)")
    r = RULES["readout"]
    print(f"readout: >={r['min_trading_days_from_start']} trading days AND >={r['min_completed_formal_trades']} "
          f"completed formal trades AND >={r['min_completed_blocked_trades']} completed blocked trades; "
          f"extend {r['extend_block_trading_days']}d blocks, max {r['max_trading_days']}d then inconclusive")
    print("pass(all): " + json.dumps(RULES["pass_criteria_all_required"], ensure_ascii=False))
    print("on_pass=" + RULES["on_pass"])
    print()
    print("--- daily record template (one row per trading day from 2026-12-14; do not fabricate calendar) ---")
    print(",".join(TEMPLATE_COLUMNS))
    print("EXAMPLE_NOT_DATA,EXAMPLE,,,,,,,,,,,,,,,,,,,example row only - delete before use")
    print()
    # 自检:同目录 report.md 若存在,须含哈希与关键冻结语;不存在则只提示(首次生成顺序)
    here = os.path.dirname(os.path.abspath(__file__))
    report = os.path.join(here, "report.md")
    checks = []
    checks.append(("slots==8", RULES["slots"] == 8))
    checks.append(("cost_primary==0.005", RULES["cost_primary"] == 0.005))
    checks.append(("single_primary_shadow", RULES["primary_shadow_gate"] == "signal_and_entry"))
    checks.append(("template_cols>=20", len(TEMPLATE_COLUMNS) >= 20))
    if os.path.exists(report):
        text = open(report, encoding="utf-8").read()
        for token in [h, "事后浮现", "选择层前视", "待纸面期", "2026-12-14", "不自动切换"]:
            checks.append((f"report_contains[{token[:24]}]", token in text))
    else:
        print("report.md not beside run.py yet: hash/section check skipped this run")
    ok = True
    for name, passed in checks:
        print(f"check {name}: {'PASS' if passed else 'FAIL'}")
        ok = ok and passed
    print("SELF_CHECK=" + ("PASS" if ok else "FAIL"))
    print("no_backtest_run=true no_parameter_search=true historical_numbers_cited_from_787_only=true")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
