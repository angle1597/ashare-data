#!/usr/bin/env python3
"""4881 公告窄门3组通过样本纸面跟踪规格冻结 (续4859, 台账字段续4851 v2).
只建规格: 不入账、不测收益、不扫参. 3组以4859报告原文为准解析;
113组isST空fail-closed HOLD, 不入样本, 不得事后回填进本批.
"""
import re

# --- 源文摘录 (PAT拉取原文, 2026-12-16; 解析对象, 非手填结论) ---
SRC_4859_PASS = "通过3组不变：001239 restructure、001365 increase、002146 increase（均signal 2026-12-07→入场2026-12-08）。"
SRC_4859_HOLD = ("verdict分布（已映射121组）：PASS_precheck_isST0 3组、"
                 "HOLD_isST_fail_closed 113组、EXCLUDE_real_ST 1组、ABSENT_ROW_HOLD 4组；HOLD隔离20组不变。")
SRC_4859_HOLD_CAT = "空113组按类：buyback 41、contract 20、ctrl_change 13、increase 20、restructure 19；唯一代码106个。"
SRC_4851_HEADER = ("date,code,direction,signal_price,p0927,p0932,fill_price,slippage_pct,"
                   "sealed_deferred,downgrade_mark,candidate,point_in_time_isST,p0927_time,"
                   "p0927_source,p0932_time,p0932_source,fill_time,fill_source,fill_is_proxy,"
                   "ledger_header_version")

# --- 解析3组 ---
groups = re.findall(r"(\d{6}) (buyback|contract|ctrl_change|increase|restructure)", SRC_4859_PASS)
sig, entry = re.search(r"signal (\d{4}-\d{2}-\d{2})→入场(\d{4}-\d{2}-\d{2})", SRC_4859_PASS).groups()
hold_n = int(re.search(r"HOLD_isST_fail_closed (\d+)组", SRC_4859_HOLD).group(1))
pass_n = int(re.search(r"PASS_precheck_isST0 (\d+)组", SRC_4859_HOLD).group(1))
hold_cat = {k: int(v) for k, v in re.findall(r"(buyback|contract|ctrl_change|increase|restructure) (\d+)", SRC_4859_HOLD_CAT)}
print(f"parsed_groups={groups}")
print(f"signal_date={sig} entry_date={entry}")
print(f"pass_n={pass_n} hold_isST_fail_closed={hold_n} hold_by_cat={hold_cat} hold_cat_sum={sum(hold_cat.values())}")
assert groups == [("001239", "restructure"), ("001365", "increase"), ("002146", "increase")]
assert pass_n == 3 and hold_n == 113 and sum(hold_cat.values()) == 113
assert sig == "2026-12-07" and entry == "2026-12-08"

# --- 台账表头: 4851 v2 20字段为底, candidate枚举改ann_narrow3, 尾部追加6字段 ---
base = SRC_4851_HEADER.split(",")
assert len(base) == 20, base
tail = ["ann_category", "signal_date", "sample_group_id",
        "planned_holding_trading_days", "planned_exit_rule", "sample_status"]
header = base + tail
VERSION = "4881-ann3-v1-26col"
print(f"base_4851_fields={len(base)} tail_fields={len(tail)} total_fields={len(header)}")
print(f"ledger_header_version={VERSION}")
print("header=" + ",".join(header))
assert len(header) == 26 and len(set(header)) == 26

# --- 冻结规格 (预注册, 看任何收益前固定; 本项不执行) ---
SPEC = {
    "candidate_enum": "ann_narrow3_only",          # 填62/548/632/其他一律拒绝, 不套用旧枚举
    "universe": "mainboard_incl_delisted",         # 含退市; 退市处理细则未核实/HOLD
    "st_rule": "point_in_time_isST_explicit_0_required_missing_fail_closed_1_reject",
    "entry_rule": "signal_next_verified_trading_day_decide_0927_fill_recorded",  # 沿4859入场口径
    "entry_price_fields": "p0927_slippage_denominator_p0932_reconcile_only_fill_price_booked",
    "holding_trading_days": 10,                    # 入场日=D0, D+10收盘离场为唯一主口径
    "exit_rule": "D_plus_10_close_Tplus1_satisfied_sealed_or_suspended_defer_next_tradable_close_record",
    "checkpoints_record_only": "D_plus_1_D_plus_5_close_record_only_not_exit_decision",
    "no_discretionary_exit": "no_stop_no_takeprofit_no_early_exit_in_primary_spec",
    "slippage_buy": "(fill-p0927)/p0927*100_pct_points_adverse_positive",
    "slippage_sell": "(p0927-fill)/p0927*100_pct_points_adverse_positive",
    "downgrade_mark": "derived_strict_gt_0.15_not_self_filled_single_leg_mark_not_verdict",
    "sealed": "fill_blank_never_0_slippage_NA_deferred_not_booked_not_counted",
    "fill_proxy": "fill_is_proxy_explicit_consistent_with_fill_source_proxy_fill_eq_p0932_if_p0932_proxy",
    "cost_tiers_future_eval": "0.25/0.5/1pct_roundtrip_each_reported_not_tested_here",
    "future_eval": "weekly_equal_weight_t_two_segments_control_group_rolling_oos_when_n_suffices",
    "hold_113": "excluded_from_this_batch_even_if_isST_backfilled_later_new_batch_preregistration_required",
    "retroactive_booking": "forbidden_entry_2026-12-08_p0927_fill_unverified_no_backfill_no_proxy_substitution",
}
for k, v in SPEC.items():
    print(f"spec.{k}={v}")

# --- 3组规格表行 (规格行, 非台账行: 无fill/无滑点/未入账) ---
for code, cat in groups:
    print(f"spec_row code={code} ann_category={cat} signal_date={sig} entry_date={entry} "
          f"planned_holding_trading_days=10 sample_status=PASS_precheck_isST0_spec_only booked=0")
print(f"spec_rows={len(groups)} booked_real=0 paper_legs=0 hold_113_in_sample=0")

# --- 合成校验 (规格逻辑自检, 非真实腿) ---
def validate(row):
    if row.get("candidate") != "ann_narrow3":
        return "REJECT_FAIL_CLOSED_candidate_enum"
    if row.get("point_in_time_isST") not in ("0", "1"):
        return "REJECT_FAIL_CLOSED_isST_missing"
    if row["point_in_time_isST"] == "1":
        return "REJECT_FAIL_CLOSED_real_ST"
    if row.get("ledger_header_version") != VERSION:
        return "REJECT_FAIL_CLOSED_version"
    if row.get("sealed_deferred") == "1":
        return "DEFERRED_SEALED_NOT_BOOKED" if not row.get("fill_price") else "REJECT_CONFLICT_sealed_with_fill"
    if not row.get("p0927") or not row.get("fill_price"):
        return "REJECT_FAIL_CLOSED_price_missing"
    p, f = float(row["p0927"]), float(row["fill_price"])
    slip = (f - p) / p * 100 if row["direction"] == "buy" else (p - f) / p * 100
    mark = "1" if slip > 0.15 else "0"
    if row.get("downgrade_mark") not in (None, mark):
        return "REJECT_CONFLICT_downgrade_mark"
    return f"ACCEPT_SPEC_ONLY slip={slip:.4f} mark={mark}"

base_row = dict(candidate="ann_narrow3", point_in_time_isST="0", ledger_header_version=VERSION,
                sealed_deferred="0", direction="buy", p0927="10.00", fill_price="10.01", downgrade_mark="0")
cases = [
    ("A_legal_buy", dict(base_row)),
    ("B_candidate_62", dict(base_row, candidate="62")),
    ("C_isST_missing", dict(base_row, point_in_time_isST="")),
    ("D_isST_1", dict(base_row, point_in_time_isST="1")),
    ("E_sealed_blank", dict(base_row, sealed_deferred="1", fill_price="")),
    ("F_sealed_with_fill", dict(base_row, sealed_deferred="1")),
    ("G_hold113_row_attempt", dict(base_row, point_in_time_isST="")),  # 113组无点时isST, 入账尝试必拒
]
for name, row in cases:
    print(f"case {name}: {validate(row)}")
assert validate(cases[0][1]).startswith("ACCEPT_SPEC_ONLY")
assert all(validate(r).startswith(("REJECT", "DEFERRED")) for _, r in cases[1:])
print("synthetic_cases=7 accept_spec_only=1 reject_or_deferred=6 booked_real=0")
print("returns_tested=0 formal_pass=0")
print("ALL_ASSERTIONS=PASS")
