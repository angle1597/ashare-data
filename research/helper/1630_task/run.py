#!/usr/bin/env python3
"""1630: validate frozen_62_corrected.json completeness + paper record template.

No backtest rerun, no parameter search (0 new configs). Checks every field a
paper operator needs from 2026-12-14 is present and equals the 1625 full
caliber (gate lag 1, mask_both thresholds, NEXT substitute, 8 slots, hold 10,
costs 0.25/0.5/1%), and that the CSV template carries the required columns
with 8 prefilled slot rows for 2026-12-14. Prints funnel of checks.
"""
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
fails = []
checks_run = 0


def chk(name, cond, detail=""):
    global checks_run; checks_run += 1
    print(f"CHECK {name}: {'PASS' if cond else 'FAIL'} {detail}".rstrip())
    if not cond:
        fails.append(name)


with open(os.path.join(HERE, "frozen_62_corrected.json"), encoding="utf-8") as f:
    z = json.load(f)

# top-level completeness
for k in ["strategy_id", "version", "frozen_on", "paper_effective_from", "source",
          "status", "universe", "eligibility_elig_both", "features_at_signal_day_s",
          "mask", "gate", "entry", "sealed_limit_up", "substitute_next", "exit",
          "accounting", "daily_record", "reference_backtest_1625_full",
          "unverified_residuals", "change_control"]:
    chk(f"top.{k}", k in z)
chk("effective_from", z["paper_effective_from"] == "2026-12-14", z["paper_effective_from"])
chk("paper_only", "paper_only" in z["status"], z["status"])

# universe / eligibility (1625 elig_both)
chk("prefixes", z["universe"]["code_prefixes_first3_of_last6"] ==
    ["600", "601", "603", "605", "000", "001", "002", "003"])
c = z["eligibility_elig_both"]["conditions"]
chk("hist>=120", c["hist_min_traded_days"] == 120)
chk("raw>=3", c["raw_price_min"] == 3.0 and "close_bs" in c["raw_price_field"])
chk("isST_daily", "isST" in c["isST"])
chk("amt20>0", "amt20" in c["amt20_positive"])

# features / mask thresholds (1625 build(): pct within own elig)
th = z["mask"]["thresholds"]
chk("mask_thresholds", th == {"r20_pct_gt": 0.6, "amt20_pct_lte": 0.2, "off60_pct_lte": 0.2}, str(th))
chk("mask_pool_elig_both", "elig_both" in z["mask"]["percentile_pool"])
chk("amt20_real_div100", "amt / 100" in z["features_at_signal_day_s"]["amt20"])

# gate lag
chk("gate_lag_1", z["gate"]["gate_lag_trading_days"] == 1)
chk("gate_above_t-1", "above[t-1]" in z["gate"]["gate_evaluated_on"])
chk("gate_ma20", z["gate"]["ma_window"] == 20)

# entry / slots / selection
chk("slots_8", z["entry"]["slots"] == 8 and z["entry"]["slot_initial_weight"] == 0.125)
chk("elig_t_recheck_flagged", "RETAINED" in z["entry"]["elig_t_recheck_residual"])
chk("paper_draw_labelled_new", "NEW 1630" in
    z["entry"]["selection_paper_single_path_1630_new_convention"]["note"])

# sealed + substitute NEXT caliber
chk("sealed_def", "0.095" in z["sealed_limit_up"]["definition"])
s = z["substitute_next"]
chk("substitute_NEXT", s["mode"].startswith("NEXT"))
chk("substitute_no_recheck", s["substitute_recheck"].startswith("none"))
chk("substitute_first_buyable_gt_t", "> t" in s["substitute_entry"])
chk("nosub_rule", "empty" in s["no_substitute_available"])

# exit / accounting
chk("hold_10", z["exit"]["hold_trading_days"] == 10)
chk("exit_defer_ld_halt", "defer" in z["exit"]["deferral"])
a = z["accounting"]
chk("costs", a["cost_roundtrip_primary"] == 0.005 and
    a["cost_roundtrip_sensitivity"] == [0.0025, 0.005, 0.01], str(a["cost_roundtrip_sensitivity"]))
chk("cost_at_exit", "1 + gross_return - cost" in a["cost_application"])

# 1625 anchors copied, not recomputed
r = z["reference_backtest_1625_full"]
chk("anchor_terminal_0.005", r["terminal_median_by_cost"]["0.005"] == 2.1868)
chk("anchor_costs", r["terminal_median_by_cost"] ==
    {"0.0025": 2.6965, "0.005": 2.1868, "0.01": 1.4379})
chk("anchor_mdd", r["max_drawdown_median_cost_0.005"] == -0.2656)
chk("residuals_nonempty", len(z["unverified_residuals"]) >= 5,
    f"n={len(z['unverified_residuals'])}")

# CSV template
with open(os.path.join(HERE, "paper_record_template.csv"), encoding="utf-8", newline="") as f:
    rows = list(csv.reader(f))
header, body = rows[0], rows[1:]
required = ["date", "slot", "state_before", "signal_date", "gate_above_signal",
            "n_elig_signal", "n_mask_signal", "n_candidates", "candidate_codes",
            "shuffle_order", "pick_code", "pick_sealed", "substitute_code",
            "pending_since", "action", "held_code", "entry_date",
            "entry_close_raw", "entry_close_qfq", "planned_exit_date", "exit_date",
            "exit_close_raw", "exit_close_qfq", "gross_return",
            "slot_cap_cost_0.0025", "slot_cap_cost_0.005", "slot_cap_cost_0.01",
            "portfolio_equity_cost_0.005", "benchmark_ew_level", "notes"]
missing = [x for x in required if x not in header]
chk("csv_required_columns", not missing, f"missing={missing} ncols={len(header)}")
chk("csv_row_widths", all(len(r_) == len(header) for r_ in body),
    f"widths={[len(r_) for r_ in body]}")
chk("csv_8_rows_2026-12-14", len(body) == 8 and
    all(r_[0] == "2026-12-14" for r_ in body) and
    [r_[1] for r_ in body] == [str(i) for i in range(1, 9)])
cap_idx = header.index("slot_cap_cost_0.005")
chk("csv_initial_cap_0.125", all(r_[cap_idx] == "0.125" for r_ in body))
chk("json_daily_fields_in_csv",
    all(x in header or x in ("n_elig", "n_mask") for x in z["daily_record"]["required_daily_fields"]))

print(f"FUNNEL checks_run={checks_run} fails={len(fails)} fail_names={fails}")
print("RESULT PASS" if not fails else "RESULT FAIL")
sys.exit(1 if fails else 0)
