#!/usr/bin/env python3
"""797 冷门影子记录器就绪核查:792冻结哈希重算 + 三账字段齐全性 + 12-14前dry-run。

只核查,不改规则、不回测、不调参。合成行全部标 EXAMPLE_NOT_DATA,不是行情、不是信号。
RULES 与 TEMPLATE_COLUMNS 逐字复制自 792 run.py;改任一冻结字段哈希即变,本脚本会报 FAIL。
"""
import csv
import datetime
import hashlib
import io
import json
import os
import sys

EXPECTED_HASH = "741eae4d98f76651ec303fe65036a09920abb680f38b12e32023f578ba06b337"
DRY_RUN_DATE = "2026-12-12"  # 本项核查日(影子起算 2026-12-14 之前)

RULES = {
    "candidate_source": "identical_to_formal_signal_gate_paper_same_day_same_list",
    "cost_primary": 0.005,
    "cost_sensitivity": [
        0.0025,
        0.01
    ],
    "descriptive_shadow_gate": "entry_gate_only",
    "entry": "next_trading_day_close_lag1_skip_sealed_limit_up_or_suspension",
    "entry_gate_timing": "entry_day_close_known_only_at_buy_close_NOT_cleanly_executable",
    "exit": "hold_10_trading_days_close_sell_defer_if_sealed_limit_down_or_suspension",
    "formal_gate": "signal_gate_only",
    "gate_definition": "mainboard_equal_weight_index > MA20",
    "historical_selection_disclosure": "AND_surfaced_post_hoc_among_5_variants_in_787",
    "on_fail_or_inconclusive": "formal_signal_gate_unchanged_and_shadow_retired_or_repreregistered",
    "on_pass": "qualifies_only_to_preregister_execution_feasibility_test_no_auto_switch",
    "pass_criteria_all_required": {
        "blocked_cohort_mean_net_10d_max": -0.01,
        "blocked_cohort_win_rate_max": 0.45,
        "drawdown_tolerance_pp_vs_formal": 0.05,
        "shadow_and_nav_ratio_vs_formal_at_0.5pct_min": 1.1,
        "shadow_and_nav_ratio_vs_formal_at_1pct_min": 1.05,
        "shadow_trade_count_min_frac_of_formal": 0.6
    },
    "prereg_date": "2026-12-12",
    "prereg_id": "792_cold_and_shadow_prereg",
    "primary_shadow_gate": "signal_and_entry",
    "readout": {
        "extend_block_trading_days": 60,
        "interim_looks": "descriptive_only_no_early_efficacy_stop_no_rule_change",
        "max_trading_days": 240,
        "min_completed_blocked_trades": 10,
        "min_completed_formal_trades": 30,
        "min_trading_days_from_start": 120
    },
    "shadow_start": "2026-12-14",
    "signal_gate_timing": "signal_day_close_known_before_entry",
    "slots": 8,
    "universe": "mainboard_point_in_time_isST_excluded_price_ge_3_nhist_ge_120_bad60_eq_0"
}

TEMPLATE_COLUMNS = [
    "entry_date",
    "signal_date",
    "signal_gate_open",
    "entry_gate_open",
    "and_gate_open",
    "signal_index_level",
    "signal_ma20",
    "entry_index_level",
    "entry_ma20",
    "formal_candidates",
    "formal_buys",
    "shadow_and_buys",
    "shadow_entry_buys_descriptive",
    "blocked_by_and",
    "exits_due_today",
    "formal_nav_0.5pct",
    "shadow_and_nav_0.5pct",
    "shadow_and_nav_1pct",
    "data_source_and_timestamp",
    "notes"
]

# 三账字段映射:共享列 + 各账专属列。入场门影子按792为描述账,不参与晋级。
SHARED = ["entry_date", "signal_date", "signal_gate_open", "entry_gate_open", "and_gate_open",
          "signal_index_level", "signal_ma20", "entry_index_level", "entry_ma20",
          "formal_candidates", "exits_due_today", "data_source_and_timestamp", "notes"]
LEDGERS = {
    "formal_signal_gate": SHARED + ["formal_buys", "formal_nav_0.5pct"],
    "shadow_and_primary": SHARED + ["shadow_and_buys", "blocked_by_and",
                                    "shadow_and_nav_0.5pct", "shadow_and_nav_1pct"],
    "shadow_entry_descriptive": SHARED + ["shadow_entry_buys_descriptive"],
}
# 792五条判别标准逐条所需字段(逐日账内直接可读口径)
CRITERION_FIELDS = {
    "c1_nav_ratio_0.5pct>=1.10": ["formal_nav_0.5pct", "shadow_and_nav_0.5pct"],
    "c2_nav_ratio_1pct>=1.05": ["formal_nav_1pct", "shadow_and_nav_1pct"],
    "c3_blocked_mean<=-1pct_win<=45pct": ["blocked_by_and", "exits_due_today"],
    "c4_drawdown_tol_5pp": ["formal_nav_0.5pct", "shadow_and_nav_0.5pct"],
    "c5_shadow_trades>=60pct_formal": ["formal_buys", "shadow_and_buys"],
}
# 审计字段(账内无此列则NAV/收益只能靠外部行情按代码+日期回填重构)
AUDIT_FIELDS = ["formal_nav_1pct", "shadow_entry_nav_0.5pct", "buy_prices", "exit_prices",
                "blocked_exit_date", "blocked_net_return_10d"]


def rules_hash():
    canon = json.dumps(RULES, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


def synthetic_rows():
    """5种门状态合成行:双开/仅信号开(blocked)/仅入场开/双关/双开无候选。"""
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
                 **{"formal_nav_0.5pct": "EXAMPLE", "shadow_and_nav_0.5pct": "EXAMPLE",
                    "shadow_and_nav_1pct": "EXAMPLE"},
                 data_source_and_timestamp="EXAMPLE_NOT_DATA",
                 notes=f"dry_run_scenario={name}")
        return r
    rows.append(mk("both_open", True, True, cand, cand, cand, cand, ""))
    rows.append(mk("signal_only_blocked", True, False, cand, cand, "", "", cand))
    rows.append(mk("entry_only", False, True, cand, "", "", cand, ""))
    rows.append(mk("both_closed", False, False, cand, "", "", "", ""))
    rows.append(mk("both_open_no_candidate", True, True, "", "", "", "", ""))
    return rows


def main():
    h = rules_hash()
    print(f"item=797_cold_shadow_ready dry_run_date={DRY_RUN_DATE} shadow_start={RULES['shadow_start']}")
    print(f"expected_hash={EXPECTED_HASH}")
    print(f"recomputed_hash={h}")
    print(f"hash_match={h == EXPECTED_HASH}")
    start = datetime.date.fromisoformat(RULES["shadow_start"])
    dry = datetime.date.fromisoformat(DRY_RUN_DATE)
    print(f"shadow_start_weekday={start.strftime('%A')} dry_run_before_start={dry < start} "
          f"days_before_start={(start - dry).days}")
    print(f"template_cols={len(TEMPLATE_COLUMNS)} unique={len(set(TEMPLATE_COLUMNS))}")
    print("template=" + ",".join(TEMPLATE_COLUMNS))
    print()
    checks = []
    def chk(name, ok):
        checks.append((name, ok))
        print(f"check {name}: {'PASS' if ok else 'FAIL'}")
    chk("hash_matches_792_frozen", h == EXPECTED_HASH)
    chk("dry_run_before_2026-12-14", dry < start)
    chk("shadow_start_is_monday", start.weekday() == 0)
    chk("template_20_cols_no_dup", len(TEMPLATE_COLUMNS) == 20 and len(set(TEMPLATE_COLUMNS)) == 20)
    for ledger, fields in LEDGERS.items():
        missing = [f for f in fields if f not in TEMPLATE_COLUMNS]
        print(f"ledger {ledger}: fields={len(fields)} missing={missing}")
        chk(f"ledger_fields_present[{ledger}]", not missing)
    print()
    gaps = []
    for crit, fields in CRITERION_FIELDS.items():
        missing = [f for f in fields if f not in TEMPLATE_COLUMNS]
        print(f"criterion {crit}: needs={fields} missing_in_template={missing}")
        if missing:
            gaps.append((crit, missing))
    for f in AUDIT_FIELDS:
        print(f"audit_field {f}: in_template={f in TEMPLATE_COLUMNS}")
    print()
    rows = synthetic_rows()
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=TEMPLATE_COLUMNS)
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
              and blocked == (cand if (sig and not ent) else []))
        inv_ok = inv_ok and ok
        print(f"scenario {r['notes'].split('=')[1]}: signal={sig} entry={ent} "
              f"formal={len(formal)} and={len(andb)} entry_desc={len(entryb)} "
              f"blocked={len(blocked)} invariants={'PASS' if ok else 'FAIL'}")
    chk("dry_run_5_scenarios_gate_invariants", inv_ok and len(rows) == 5)
    # 若同仓792报告在旁,核对哈希出现在报告中(本地hidden布局无此文件则跳过并明说)
    here = os.path.dirname(os.path.abspath(__file__))
    for cand_path in [os.path.join(here, "..", "792_cold_and_shadow_prereg", "report.md")]:
        if os.path.exists(cand_path):
            text = open(cand_path, encoding="utf-8").read()
            chk("792_report_beside_contains_hash", EXPECTED_HASH in text)
        else:
            print("792 report.md not beside run.py in this layout: beside-check skipped "
                  "(hash verified against EXPECTED_HASH constant copied from 792 report)")
    print()
    print(f"checks_pass={sum(1 for _, ok in checks if ok)}/{len(checks)}")
    print(f"criterion_field_gaps={gaps}")
    print("verdict=HASH_AND_THREE_LEDGERS_READY_WITH_GAPS" if gaps and all(ok for _, ok in checks)
          else ("READY" if all(ok for _, ok in checks) else "NOT_READY"))
    print("gap_note=formal_nav_1pct absent: criterion c2 ratio at 1pct cannot be read "
          "directly from daily row; reconstructable only from buys/exits + external prices. "
          "No buy/exit price or blocked-return columns: NAV/blocked audit needs external price backfill. "
          "Entry descriptive ledger has buys but no NAV column (descriptive-only by 792 design).")
    print("no_rule_change=true no_backtest_run=true no_parameter_search=true synthetic_rows_only=true")
    return 0 if all(ok for _, ok in checks) else 1


if __name__ == "__main__":
    sys.exit(main())
