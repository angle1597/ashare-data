#!/usr/bin/env python3
"""812 冷门记录器补列执行件:21 列模板(加 formal_nav_1pct)+6 项口径写死+哈希不变验证。

承接 807(802 补列建议未落地、无执行项承接):本项在新目录交付 21 列模板,
供 2026-12-14 首记采用。不改 792 原文件、不改规则、不回测、不调参。
RULES 逐字复制自 792 run.py;模板 = 792 的 20 列在 formal_nav_0.5pct 后
插入 formal_nav_1pct(802 最小补列方案),20->21 列。
6 项重构口径(802 列的自由度)写死在本脚本 CONVENTIONS 与模板文件
cold_shadow_template21.csv 首行 notes,首记前冻结,读出时不得临时改口径。
合成行全部 EXAMPLE_NOT_DATA,不是行情、不是信号。
"""
import copy
import csv
import datetime
import hashlib
import io
import json
import os
import sys

EXPECTED_HASH = "741eae4d98f76651ec303fe65036a09920abb680f38b12e32023f578ba06b337"
DELIVER_DATE = "2026-12-12"  # 本项交付日,影子首记 2026-12-14 之前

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

# 792 原 20 列(逐字),本项只在其 formal_nav_0.5pct 后插入 formal_nav_1pct
TEMPLATE_COLUMNS_792 = [
    "entry_date", "signal_date", "signal_gate_open", "entry_gate_open", "and_gate_open",
    "signal_index_level", "signal_ma20", "entry_index_level", "entry_ma20",
    "formal_candidates", "formal_buys", "shadow_and_buys", "shadow_entry_buys_descriptive",
    "blocked_by_and", "exits_due_today", "formal_nav_0.5pct", "shadow_and_nav_0.5pct",
    "shadow_and_nav_1pct", "data_source_and_timestamp", "notes",
]
TEMPLATE_COLUMNS = list(TEMPLATE_COLUMNS_792)
TEMPLATE_COLUMNS.insert(TEMPLATE_COLUMNS.index("formal_nav_0.5pct") + 1, "formal_nav_1pct")

# 802 的 6 项重构自由度,本项在首记前逐项写死(记账口径,非规则变更;
# 正式账与 AND 影子账同法,0.5%/1% 两列同法仅 cost 不同)。
CONVENTIONS = [
    ("1_cost_application",
     "往返总成本:每笔净因子=(卖出价/买入价)*(1-cost);cost 取 0.005 记 0.5% 列、"
     "0.01 记 1% 列;未平仓标记时即预扣全额往返成本,卖出日不重复扣"),
    ("2_slot_weight_and_cash",
     "8 槽等权:每笔入场分配额=入场前当日 NAV/8;空槽为现金收益 0 不计息;"
     "NAV=现金+全部持仓标记值;复利经后续入场分配额体现;首记前起始 NAV=1.0"),
    ("3_slot_contention",
     "槽满处置:8 槽全满时新候选跳过不买、不替换、不排队;同日候选多于空槽数时"
     "按 formal_candidates 原顺序取前空槽数;被跳过代码记当日 notes 的 slot_full_skip=代码清单;"
     "正式账与 AND 影子账各自独立 8 槽同法;blocked 队列只跟踪不占影子槽"),
    ("4_actual_exit_date",
     "实际卖出日:exits_due_today 记到期代码;到期日可卖则当日收盘卖,跌停封死/停牌"
     "顺延至首个可卖交易日收盘;卖出当日行 notes 记 actual_exit=代码@实际卖出日(到期日);"
     "blocked 同法记 blocked_actual_exit=代码@实际卖出日(到期日)"),
    ("5_price_basis",
     "价格源与复权:买入/卖出/标记收益用后复权收盘价;封涨停/跌停封死判定用不复权价;"
     "价格源与时间戳逐日记 data_source_and_timestamp,全程同一源不得中途换源;"
     "停牌标记用最近可得后复权收盘价;退市用最后可得收盘价并在 notes 标注 delisted_last_close"),
    ("6_nav_marking",
     "未平仓标记:逐日收盘标记,NAV 含未平仓;单笔标记值=分配额*(标记价/买入价)*(1-cost);"
     "正式与影子同法;无候选/双关日照常记行;缺数据日 notes 标注缺失原因不得事后补记门状态"),
]
# 模板首行 notes 的紧凑版(与上逐项对应,分号分隔,保留不删)
CONVENTION_NOTES = (
    "CONVENTION_FROZEN_2026-12-12_before_first_record_2026-12-14;"
    "1_cost=roundtrip_total_net_factor=(exit/entry)*(1-cost)_cost_0.005_or_0.01_"
    "pre-deducted_in_marking_no_double_charge_at_exit;"
    "2_slot_weight=8_slots_each_entry_alloc=NAV_before_entry/8_empty_slot_cash_0_no_interest_"
    "NAV=cash+marked_positions_start_NAV=1.0;"
    "3_slot_full=skip_no_replace_no_queue_same_day_take_in_formal_candidates_order_"
    "skipped_in_notes_slot_full_skip=;formal_and_shadow_each_own_8_slots_blocked_no_slot;"
    "4_actual_exit=due_in_exits_due_today_defer_sealed_limit_down_or_suspension_to_first_sellable_close_"
    "notes_actual_exit=code@actual(due)_blocked_actual_exit=code@actual(due);"
    "5_price=hfq_close_for_returns_unadjusted_for_limit_lock_judgement_"
    "source_in_data_source_and_timestamp_same_source_throughout_suspension_last_close_"
    "delisted_last_close_noted;"
    "6_nav_marking=daily_close_incl_open_positions_alloc*(mark/entry)*(1-cost)_"
    "formal_shadow_same_method_record_row_even_no_candidate_or_both_closed"
)

CRITERION_FIELDS = {
    "c1_nav_ratio_0.5pct>=1.10": ["formal_nav_0.5pct", "shadow_and_nav_0.5pct"],
    "c2_nav_ratio_1pct>=1.05": ["formal_nav_1pct", "shadow_and_nav_1pct"],
    "c3_blocked_mean<=-1pct_win<=45pct": ["blocked_by_and", "exits_due_today"],
    "c4_drawdown_tol_5pp": ["formal_nav_0.5pct", "shadow_and_nav_0.5pct"],
    "c5_shadow_trades>=60pct_formal": ["formal_buys", "shadow_and_buys"],
}


def rules_hash(rules):
    canon = json.dumps(rules, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


def synthetic_rows():
    """5 种门状态合成行(同 797 场景,适配 21 列)。"""
    base = {c: "" for c in TEMPLATE_COLUMNS}
    cand = "EXAMPLE_A;EXAMPLE_B"
    rows = []

    def mk(name, sig, ent, candidates, formal, and_buys, entry_buys, blocked):
        r = dict(base)
        r.update(entry_date="EXAMPLE_NOT_DATA", signal_date="EXAMPLE",
                 signal_gate_open=str(sig), entry_gate_open=str(ent),
                 and_gate_open=str(sig and ent),
                 signal_index_level="EXAMPLE", signal_ma20="EXAMPLE",
                 entry_index_level="EXAMPLE", entry_ma20="EXAMPLE",
                 formal_candidates=candidates, formal_buys=formal,
                 shadow_and_buys=and_buys, shadow_entry_buys_descriptive=entry_buys,
                 blocked_by_and=blocked, exits_due_today="",
                 data_source_and_timestamp="EXAMPLE_NOT_DATA",
                 notes=f"dry_run_scenario={name}")
        for nav_col in ("formal_nav_0.5pct", "formal_nav_1pct",
                        "shadow_and_nav_0.5pct", "shadow_and_nav_1pct"):
            r[nav_col] = "EXAMPLE"
        return r

    rows.append(mk("both_open", True, True, cand, cand, cand, cand, ""))
    rows.append(mk("signal_only_blocked", True, False, cand, cand, "", "", cand))
    rows.append(mk("entry_only", False, True, cand, "", "", cand, ""))
    rows.append(mk("both_closed", False, False, cand, "", "", "", ""))
    rows.append(mk("both_open_no_candidate", True, True, "", "", "", "", ""))
    return rows


def main():
    checks = []

    def chk(name, ok):
        checks.append((name, ok))
        print(f"check {name}: {'PASS' if ok else 'FAIL'}")

    print(f"item=812_cold_template21 deliver_date={DELIVER_DATE} shadow_start={RULES['shadow_start']}")
    start = datetime.date.fromisoformat(RULES["shadow_start"])
    deliver = datetime.date.fromisoformat(DELIVER_DATE)
    print(f"shadow_start_weekday={start.strftime('%A')} deliver_before_start={deliver < start} "
          f"days_before_start={(start - deliver).days}")
    chk("deliver_before_2026-12-14_first_record", deliver < start and start.weekday() == 0)

    # ---- 冻结哈希不变(与 792/797/802 一致)----
    h = rules_hash(RULES)
    print(f"expected_hash={EXPECTED_HASH}")
    print(f"recomputed_hash={h}")
    print(f"hash_match={h == EXPECTED_HASH}")
    chk("hash_matches_792_797_802_frozen", h == EXPECTED_HASH)
    r2 = copy.deepcopy(RULES)
    r2.update(slots=9)
    print(f"control_mutate_slots_8_to_9: hash_changed={rules_hash(r2) != EXPECTED_HASH}")
    chk("control_hash_sensitive[slots_8_to_9]", rules_hash(r2) != EXPECTED_HASH)

    # ---- 21 列模板 ----
    print(f"template_cols_792={len(TEMPLATE_COLUMNS_792)} "
          f"formal_nav_1pct_in_792={'formal_nav_1pct' in TEMPLATE_COLUMNS_792}")
    print(f"template_cols={len(TEMPLATE_COLUMNS)} unique={len(set(TEMPLATE_COLUMNS))} "
          f"formal_nav_1pct_in_template={'formal_nav_1pct' in TEMPLATE_COLUMNS} "
          f"formal_nav_1pct_index={TEMPLATE_COLUMNS.index('formal_nav_1pct')} "
          f"prev_col={TEMPLATE_COLUMNS[TEMPLATE_COLUMNS.index('formal_nav_1pct') - 1]} "
          f"next_col={TEMPLATE_COLUMNS[TEMPLATE_COLUMNS.index('formal_nav_1pct') + 1]}")
    print("template=" + ",".join(TEMPLATE_COLUMNS))
    only_added = [c for c in TEMPLATE_COLUMNS if c not in TEMPLATE_COLUMNS_792]
    order_preserved = [c for c in TEMPLATE_COLUMNS if c != "formal_nav_1pct"] == TEMPLATE_COLUMNS_792
    print(f"only_added_vs_792={only_added} original_20_order_preserved={order_preserved}")
    chk("template_21_cols_no_dup", len(TEMPLATE_COLUMNS) == 21
        and len(set(TEMPLATE_COLUMNS)) == 21)
    chk("only_addition_is_formal_nav_1pct_after_formal_nav_0.5pct",
        only_added == ["formal_nav_1pct"] and order_preserved
        and TEMPLATE_COLUMNS[TEMPLATE_COLUMNS.index("formal_nav_1pct") - 1] == "formal_nav_0.5pct")

    gaps = []
    for crit, fields in CRITERION_FIELDS.items():
        missing = [f for f in fields if f not in TEMPLATE_COLUMNS]
        print(f"criterion {crit}: needs={fields} missing_in_template={missing}")
        if missing:
            gaps.append((crit, missing))
    print(f"criterion_field_gaps={gaps}")
    chk("all_5_criteria_fields_in_template_c2_closed", gaps == [])

    # ---- 6 项口径写死 ----
    print(f"conventions_count={len(CONVENTIONS)}")
    for key, text in CONVENTIONS:
        print(f"convention {key}: {text}")
    print(f"convention_notes={CONVENTION_NOTES}")
    keys = [k for k, _ in CONVENTIONS]
    chk("six_conventions_defined",
        keys == ["1_cost_application", "2_slot_weight_and_cash", "3_slot_contention",
                 "4_actual_exit_date", "5_price_basis", "6_nav_marking"])
    chk("convention_notes_cover_6_items",
        all(tok in CONVENTION_NOTES for tok in
            ("1_cost=", "2_slot_weight=", "3_slot_full=", "4_actual_exit=",
             "5_price=", "6_nav_marking=")))

    # ---- 模板文件核查(同目录 cold_shadow_template21.csv)----
    here = os.path.dirname(os.path.abspath(__file__))
    tpl_path = os.path.join(here, "cold_shadow_template21.csv")
    if os.path.exists(tpl_path):
        with open(tpl_path, encoding="utf-8", newline="") as f:
            rows = list(csv.reader(f))
        header, first = rows[0], rows[1] if len(rows) > 1 else []
        print(f"template_file=cold_shadow_template21.csv rows={len(rows)} "
              f"header_cols={len(header)} first_row_cols={len(first)} "
              f"first_row_entry_date={first[0] if first else ''}")
        chk("template_file_header_eq_21_cols", header == TEMPLATE_COLUMNS)
        chk("template_file_first_row_is_convention_row",
            len(first) == 21 and first[0] == "CONVENTION_FROZEN_NOT_DATA"
            and first[-1] == CONVENTION_NOTES)
    else:
        print("template_file cold_shadow_template21.csv not beside run.py: file check skipped "
              "(header/convention constants above are the template definition)")
        chk("template_file_header_eq_21_cols", False)
        chk("template_file_first_row_is_convention_row", False)

    # ---- dry-run 5 场景不变量(21 列)----
    rows = synthetic_rows()
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=TEMPLATE_COLUMNS, lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow(r)
    print("--- dry-run synthetic rows (EXAMPLE_NOT_DATA, not market data, not signals) ---")
    print(buf.getvalue(), end="")
    inv_ok = True
    for r in rows:
        sig = r["signal_gate_open"] == "True"
        ent = r["entry_gate_open"] == "True"
        cand = [x for x in r["formal_candidates"].split(";") if x]
        formal = [x for x in r["formal_buys"].split(";") if x]
        andb = [x for x in r["shadow_and_buys"].split(";") if x]
        entryb = [x for x in r["shadow_entry_buys_descriptive"].split(";") if x]
        blocked = [x for x in r["blocked_by_and"].split(";") if x]
        ok = (r["and_gate_open"] == str(sig and ent)
              and formal == (cand if sig else [])
              and andb == (cand if (sig and ent) else [])
              and entryb == (cand if ent else [])
              and blocked == (cand if (sig and not ent) else [])
              and len(r) == 21 and r["formal_nav_1pct"] == "EXAMPLE")
        inv_ok = inv_ok and ok
        print(f"scenario {r['notes'].split('=')[1]}: signal={sig} entry={ent} "
              f"formal={len(formal)} and={len(andb)} entry_desc={len(entryb)} "
              f"blocked={len(blocked)} invariants={'PASS' if ok else 'FAIL'}")
    chk("dry_run_5_scenarios_gate_invariants_21col", inv_ok and len(rows) == 5)

    print()
    print(f"checks_pass={sum(1 for _, ok in checks if ok)}/{len(checks)}")
    print("verdict=TEMPLATE21_DELIVERED__FORMAL_NAV_1PCT_ADDED__6_CONVENTIONS_FROZEN__"
          "HASH_UNCHANGED__READY_FOR_2026-12-14_FIRST_RECORD")
    print("adoption=use cold_shadow_template21.csv from 2026-12-14; keep CONVENTION row, "
          "record from next row; skip entry_date starting with CONVENTION at readout; "
          "792 original files untouched; rule change would need new preregistration")
    print("no_rule_change=true no_792_file_change=true no_backtest_run=true "
          "no_parameter_search=true synthetic_rows_only=true")
    return 0 if all(ok for _, ok in checks) else 1


if __name__ == "__main__":
    sys.exit(main())
