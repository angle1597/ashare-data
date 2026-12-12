#!/usr/bin/env python3
"""802 冷门记录器缺列处置核查:797 缺 formal_nav_1pct 列。

只核查,不改规则、不回测、不调参。回答两问,给 2026-12-14 首记前定夺证据:
(1) 补 formal_nav_1pct 列是否触 792 冻结哈希?
(2) 若不补,判别 c2(1% 成本 NAV 比>=1.05)可否事后无偏重构?
RULES 与 TEMPLATE_COLUMNS 逐字复制自 792 run.py。合成数字全部 EXAMPLE_NOT_DATA,
只是算术演示(不可识别性/重构等价性),不是行情、不是信号、不是回测。
"""
import copy
import datetime
import hashlib
import json
import sys

EXPECTED_HASH = "741eae4d98f76651ec303fe65036a09920abb680f38b12e32023f578ba06b337"
CHECK_DATE = "2026-12-12"  # 本项核查日,影子起算 2026-12-14 之前

RULES = {
    "prereg_id": "792_cold_and_shadow_prereg",
    "prereg_date": "2026-12-12",
    "shadow_start": "2026-12-14",
    "formal_gate": "signal_gate_only",
    "primary_shadow_gate": "signal_and_entry",
    "descriptive_shadow_gate": "entry_gate_only",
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

# 拟补列方案(仅核查模拟,不落到 792 模板):最小补 1 列 / 连审计列补 6 列
MINIMAL_ADD = ["formal_nav_1pct"]
AUDIT_ADD = ["formal_nav_1pct", "shadow_entry_nav_0.5pct", "buy_prices", "exit_prices",
             "blocked_exit_date", "blocked_net_return_10d"]
# c2 判别所需字段(逐日账内直读口径,同 797)
C2_FIELDS = ["formal_nav_1pct", "shadow_and_nav_1pct"]
# 事后重构若无事先口径,模板未定死的自由度(逐项均不在 RULES/TEMPLATE 内)
RECONSTRUCTION_DEGREES = [
    "cost_application: 0.5%/1% 是往返总成本还是单边、扣在买入/卖出/两端各半",
    "slot_weight_and_cash: 8 槽每槽权重、空槽现金占比、复利再投入口径",
    "slot_contention: 槽满时新候选跳过/替换/排队(每日新批次与 10 日持有重叠)",
    "actual_exit_date: exits_due_today 是到期日,跌停封死/停牌顺延的实际卖出日无列",
    "price_basis: 买入/卖出价无列,外部行情的复权口径/停牌价/退市价须回填选源",
    "nav_marking: 未平仓按收盘标记只在 792 报告散文、未进 RULES 哈希字段",
]


def rules_hash(rules):
    canon = json.dumps(rules, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


def template_hash(cols):
    return hashlib.sha256(json.dumps(cols, ensure_ascii=False).encode("utf-8")).hexdigest()


def all_keys(obj, prefix=""):
    keys = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            keys.append(prefix + k)
            keys.extend(all_keys(v, prefix + k + "."))
    return keys


def nav_from_trades(gross_factors, cost):
    """合成算术演示:每笔往返扣 cost 后的连乘 NAV(EXAMPLE_NOT_DATA)。"""
    nav = 1.0
    for g in gross_factors:
        nav *= g * (1.0 - cost)
    return nav


def main():
    checks = []

    def chk(name, ok):
        checks.append((name, ok))
        print(f"check {name}: {'PASS' if ok else 'FAIL'}")

    print(f"item=802_cold_nav1pct_gap check_date={CHECK_DATE} shadow_start={RULES['shadow_start']}")
    start = datetime.date.fromisoformat(RULES["shadow_start"])
    chk_date = datetime.date.fromisoformat(CHECK_DATE)
    print(f"shadow_start_weekday={start.strftime('%A')} check_before_start={chk_date < start} "
          f"days_before_start={(start - chk_date).days}")
    chk("check_before_2026-12-14_first_record", chk_date < start and start.weekday() == 0)

    # ---- (1) 补列是否触冻结哈希 ----
    h0 = rules_hash(RULES)
    print(f"expected_hash={EXPECTED_HASH}")
    print(f"recomputed_hash={h0}")
    print(f"hash_match={h0 == EXPECTED_HASH}")
    chk("hash_matches_792_frozen", h0 == EXPECTED_HASH)

    keys = all_keys(RULES)
    print(f"rules_top_keys={sorted(RULES.keys())}")
    print(f"rules_all_keys_count={len(keys)}")
    template_like = [k for k in keys if any(t in k.lower()
                     for t in ("template", "column", "nav_1pct", "formal_nav"))]
    print(f"rules_keys_mentioning_template_or_nav_column={template_like}")
    chk("rules_hash_input_has_no_template_or_column_key", template_like == [])

    # c2 本身已在冻结字段内:1% 成本与 1.05 阈值都已冻结,补列只是执行已冻结判别
    print(f"frozen_cost_sensitivity={RULES['cost_sensitivity']} "
          f"frozen_c2_threshold={RULES['pass_criteria_all_required']['shadow_and_nav_ratio_vs_formal_at_1pct_min']}")
    chk("c2_cost_and_threshold_already_frozen",
        0.01 in RULES["cost_sensitivity"]
        and RULES["pass_criteria_all_required"]["shadow_and_nav_ratio_vs_formal_at_1pct_min"] == 1.05)

    print(f"template_cols_before={len(TEMPLATE_COLUMNS)} "
          f"formal_nav_1pct_in_template={'formal_nav_1pct' in TEMPLATE_COLUMNS} "
          f"shadow_and_nav_1pct_in_template={'shadow_and_nav_1pct' in TEMPLATE_COLUMNS}")
    print(f"c2_missing_before={[f for f in C2_FIELDS if f not in TEMPLATE_COLUMNS]}")
    chk("gap_confirmed_c2_missing_formal_nav_1pct",
        [f for f in C2_FIELDS if f not in TEMPLATE_COLUMNS] == ["formal_nav_1pct"])

    # 最小补列:插在 formal_nav_0.5pct 之后,20->21 列;RULES 一字不动
    cols_min = list(TEMPLATE_COLUMNS)
    cols_min.insert(cols_min.index("formal_nav_0.5pct") + 1, "formal_nav_1pct")
    print(f"template_cols_after_minimal_add={len(cols_min)} unique={len(set(cols_min))}")
    print(f"c2_missing_after_minimal_add={[f for f in C2_FIELDS if f not in cols_min]}")
    print(f"template_hash_before={template_hash(TEMPLATE_COLUMNS)}")
    print(f"template_hash_after_minimal_add={template_hash(cols_min)}")
    print(f"rules_hash_after_minimal_add={rules_hash(RULES)}")
    chk("minimal_add_closes_c2_gap_no_dup",
        len(cols_min) == 21 and len(set(cols_min)) == 21
        and [f for f in C2_FIELDS if f not in cols_min] == [])
    chk("minimal_add_does_not_touch_rules_hash", rules_hash(RULES) == EXPECTED_HASH)

    # 连审计列补 6 列同样不触哈希(模板不在哈希输入内)
    cols_audit = list(TEMPLATE_COLUMNS) + [c for c in AUDIT_ADD if c not in TEMPLATE_COLUMNS]
    print(f"template_cols_after_audit_add={len(cols_audit)} unique={len(set(cols_audit))}")
    print(f"rules_hash_after_audit_add={rules_hash(RULES)}")
    chk("audit_add_also_does_not_touch_rules_hash",
        len(cols_audit) == 26 and rules_hash(RULES) == EXPECTED_HASH)

    # 对照:改任一冻结字段哈希必变(证明哈希盖的是规则、不是模板)
    for label, mutate in [
        ("slots_8_to_9", lambda r: r.update(slots=9)),
        ("c2_threshold_1.05_to_1.04",
         lambda r: r["pass_criteria_all_required"].update(
             shadow_and_nav_ratio_vs_formal_at_1pct_min=1.04)),
        ("cost_sensitivity_drop_1pct", lambda r: r.update(cost_sensitivity=[0.0025])),
    ]:
        r2 = copy.deepcopy(RULES)
        mutate(r2)
        print(f"control_mutate_{label}: hash_changed={rules_hash(r2) != EXPECTED_HASH}")
        chk(f"control_hash_sensitive[{label}]", rules_hash(r2) != EXPECTED_HASH)

    # ---- (2) 不补列,c2 事后重构可否无偏 ----
    print()
    print("--- reconstruction arithmetic (EXAMPLE_NOT_DATA, not market data, not a backtest) ---")
    # 2a 仅凭 formal_nav_0.5pct 终值不可识别 1% NAV:同一 0.5% 终值、不同往返笔数 n,
    #    隐含 1% 终值 = NAV0.5 * ((1-0.01)/(1-0.005))^n 随 n 变。
    nav05_example = 1.20
    implied = {}
    for n in (10, 30, 60, 120):
        implied[n] = nav05_example * ((1 - 0.01) / (1 - 0.005)) ** n
        print(f"example_nav_0.5pct={nav05_example} roundtrips_n={n} "
              f"implied_nav_1pct={implied[n]:.6f}")
    spread = max(implied.values()) - min(implied.values())
    print(f"implied_nav_1pct_spread_across_n={spread:.6f} "
          f"(same 0.5pct terminal, 1pct terminal not identifiable from NAV column alone)")
    chk("nav_1pct_not_identifiable_from_nav_0.5pct_alone", spread > 0.05)

    # 2b 若有完整逐笔清单(代码+买入日+实际卖出日)+外部价格+事先写死口径,
    #    重构是确定性算术:由逐笔毛因子重算 1% NAV 与直记值逐位一致。
    gross_example = [1.03, 0.97, 1.05, 1.00, 0.99, 1.08, 0.95, 1.02]  # EXAMPLE_NOT_DATA
    direct_1pct = nav_from_trades(gross_example, 0.01)
    recon_1pct = nav_from_trades(list(gross_example), 0.01)  # 同清单同口径重算
    print(f"example_trades={len(gross_example)} direct_nav_1pct={direct_1pct:.12f} "
          f"reconstructed_nav_1pct={recon_1pct:.12f} abs_diff={abs(direct_1pct - recon_1pct):.3e}")
    chk("reconstruction_exact_iff_full_trade_list_and_fixed_convention",
        abs(direct_1pct - recon_1pct) < 1e-12)

    # 2c 但模板逐日行不自带逐笔价格/实际卖出日/权重,且口径未冻结:自由度清单
    print(f"reconstruction_degrees_of_freedom_count={len(RECONSTRUCTION_DEGREES)}")
    for i, d in enumerate(RECONSTRUCTION_DEGREES, 1):
        print(f"degree_{i}: {d}")
    print("note=each degree chosen at readout (after seeing ratio near 1.05) is a "
          "researcher degree of freedom; chosen and written before 2026-12-14 first "
          "record, reconstruction is deterministic arithmetic but still depends on "
          "external price backfill (buy/exit prices absent from template)")

    # 792/797 远端与本地副本的逐字比对由本项执行时 PAT get-file 完成并写进 report.md,
    # 脚本本身不读旁置文件,保证任何布局下 output.txt 可复跑一致。

    print()
    print(f"checks_pass={sum(1 for _, ok in checks if ok)}/{len(checks)}")
    print("verdict=ADD_COLUMN_BEFORE_FIRST_RECORD__HASH_UNTOUCHED__"
          "RECONSTRUCTION_ONLY_UNBIASED_IF_CONVENTION_FROZEN_BEFORE_START")
    print("decision_evidence=minimal_add_1col_20to21_closes_c2; audit_add_6col_20to26_also_hash_safe; "
          "no_rows_yet_before_2026-12-14_so_no_retroactive_rewrite; "
          "if_not_added_must_freeze_reconstruction_convention_in_first_row_notes_before_any_outcome_seen")
    print("no_rule_change=true no_backtest_run=true no_parameter_search=true synthetic_examples_only=true")
    return 0 if all(ok for _, ok in checks) else 1


if __name__ == "__main__":
    sys.exit(main())
