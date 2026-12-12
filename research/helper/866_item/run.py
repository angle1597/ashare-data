#!/usr/bin/env python3
"""866: preregister definitions for the five 861 gaps. Definitions only; no rule/threshold change, no backtest."""
import hashlib, json

# Frozen rule descriptors (thresholds copied verbatim from HELPER_TODO 92/99; not altered here)
RULE92 = {"id": "92_W4", "start_signal_date": "2026-12-14", "open_band": [0.96, 0.97],
          "rp60_max": 0.5, "hold_days": 1, "cost": 0.005, "n_first": 50,
          "retire_mean_lt": 0.005, "maintain_mean_gte": 0.01, "maintain_weekly_t_gt": 2,
          "signal_version_recorded": "763_logger_current (lu_t_1 and lu_t_2 both non-limit-up); switching version = new version, count resets"}
RULE99 = {"id": "99_cold62", "start": "2026-12-14", "window": "[2026-12-14,2027-03-14) natural 3 months",
          "cost": 0.005, "downgrade_cum_lte": 0, "downgrade_exhaustion_ratio_gte": 0.5,
          "rule62_param_hash": "未核实(须2026-12-14首记前由62冻结件填入,不得事后补)"}

DEFS = {
 "G1_92-9_middle_zone": {
   "retire": "n=50 completed trades and mean_net<0.005 -> RETIRE (any t)",
   "maintain": "mean_net>=0.01 and weekly_t>2 -> MAINTAIN_OBSERVATION",
   "middle": "0.005<=mean_net<0.01, or mean_net>=0.01 with weekly_t<=2 or t undefined -> neither retire nor maintain at n=50: EXTEND_ONCE to n=100 completed, recompute on all 100 (not last 50 only)",
   "at_100": "still middle / t-fail at n=100 -> NOT_MAINTAINED, downgrade to observation-only, no further extension under 92; any continuation needs a new preregistration. mean<0.005 at 100 -> RETIRE; >=0.01 and t>2 -> MAINTAIN",
   "weekly_t_aux": "group completed trades by ISO week of entry_date; weekly value = mean net return that week; one-sample t of weekly values vs 0; <2 weeks or sd=0 -> t undefined (cannot maintain)",
   "no_early_stop": "no verdict before 50 completed except recording; no peeking-based stop/extend other than the single 50->100 extension above"},
 "G2_99-5_exhaustion_day": {
   "exhaustion_day": "a valid recorded trading day in window with formal_candidates_n==0 under frozen 62 rule (pre-gate candidate count)",
   "not_exhaustion": "gate closed with candidates>0; candidates>0 but none buyable; candidates>0 but no empty slot; zero buys for any other reason (all recorded as diagnostics only)",
   "denominator": "valid recorded trading days in [2026-12-14,2027-03-14); gate-closed and zero-candidate days included; missing-data days excluded from numerator and denominator and logged; if any missing day is unexplained at expiry, ratio verdict = 未核实",
   "ratio": "exhaustion_days/denominator; >=0.50 (inclusive) -> downgrade per 99",
   "cum_aux": "cumulative = formal NAV(0.5% cost, 812 convention incl. pre-deducted cost on open positions) - 1 at last trading day in window; per-trade net sum is memo only, never substituted"},
 "G3_99-12_pre_start_positions": {
   "excluded": "positions/signals before 2026-12-14 (incl. the 2 pre-start cold positions due to sell 2026-12-23) are EXCLUDED from 99 cumulative NAV, candidate counts and exhaustion ratio, and from 92's 50-trade count (92: signal_date>=2026-12-14 only; 99: entry_date>=2026-12-14 only)",
   "memo": "pre-start positions tracked in a separate prior_positions memo with own P&L; sale proceeds are not reinvested into the 99 paper NAV; starting NAV=1.0",
   "no_flip": "memo P&L can never flip a 92/99 verdict"},
 "G4_92-10_no_tuning_version_trace": {
   "freeze_manifest": "before first record: rule_id, version string, full parameter tuple, canonical-JSON sha256, freeze date, recorder code identifier; every trade/day row carries version + hash prefix",
   "change": "any change to signal, band, rp60, hold, cost, thresholds, 62 parameters, filters or counting in this file = new version: old segment closed as aborted, 50-trade count / 3-month clock restart from change date, segments never pooled",
   "non_change": "pure logging-format fixes that cannot alter any signal/selection/return are allowed only with a dated changelog entry; if in doubt, treat as change",
   "no_backfill": "no backfilled rows, no retroactive version/hash assignment; 846 START=2026-12-15 vs 99 start 2026-12-14 conflict must be resolved to 2026-12-14 before first record or 12-14 is a logged missing day (see G2)"},
 "G5_92-12_same_day_multi": {
   "count_all": "every same-day in-band W4 name counts as one trade, equal weight in the mean; no single-stock pick, no cap, no truncation (a pick rule would be new tuning); code order used only for deterministic listing",
   "trade_def": "a trade counts toward 50/100 only when completed: in-band, entered, and actually exited (postponed exit for limit-down/suspension counts on actual exit date at actual exit close); pending trades do not count yet",
   "unbuyable": "in-band but unbuyable names are recorded with reason, excluded from mean and from 50/100 count",
   "interpretation": "92 mean is per-trade signal quality, not a capital-weighted portfolio return; same-day clustering is disclosed via weekly_t grouping (G1) and a same-day cluster count memo",
   "cold99": "99 same-day multiple buys remain per frozen 62 basket rule, unchanged"},
}

def verdict92(mean, t, n):
    if mean < 0.005: return "RETIRE"
    if mean >= 0.01 and t is not None and t > 2: return "MAINTAIN_OBSERVATION"
    return "EXTEND_TO_100" if n == 50 else "NOT_MAINTAINED_DOWNGRADE_OBSERVATION"

def exhaustion_ratio(days):  # days: list of (valid, candidates_n or None)
    valid = [c for v, c in days if v]
    if not valid: return None
    return sum(1 for c in valid if c == 0) / len(valid)

def sha(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

def main():
    print("item=866_five_gap_preregistration date=2026-12-12 paper_start=2026-12-14 formal_paper_rows=0 backtest=none")
    print("source861=covered6/25 partial14/25 gap5/25 (92-9,92-10,92-12,99-5,99-12); rules92_99_thresholds_unchanged=1")
    for k, v in DEFS.items():
        assert len(v) >= 3 and all(isinstance(x, str) and x for x in v.values()), k
        print(f"{k} clauses={len(v)}")
        for ck, cv in v.items():
            print(f"  {ck}: {cv}")
    print(f"rule92_canonical_sha256={sha(RULE92)}")
    print(f"rule99_descriptor_sha256={sha(RULE99)} rule62_param_hash=未核实")
    cases92 = [(0.0049, 3.0, 50, "RETIRE"), (0.005, 3.0, 50, "EXTEND_TO_100"),
               (0.0099, 3.0, 50, "EXTEND_TO_100"), (0.01, 2.0, 50, "EXTEND_TO_100"),
               (0.01, 2.0001, 50, "MAINTAIN_OBSERVATION"), (0.02, None, 50, "EXTEND_TO_100"),
               (0.007, 3.0, 100, "NOT_MAINTAINED_DOWNGRADE_OBSERVATION"),
               (0.004, 3.0, 100, "RETIRE"), (0.012, 2.5, 100, "MAINTAIN_OBSERVATION")]
    for mean, t, n, exp in cases92:
        got = verdict92(mean, t, n); assert got == exp, (mean, t, n, got)
        print(f"case92 mean={mean} t={t} n={n} -> {got}")
    ex = exhaustion_ratio([(True, 0), (True, 3), (True, 0), (False, None)])
    assert ex == 0.6666666666666666
    print(f"case99 exhaustion valid_days=3 exhaustion_days=2 ratio={ex:.4f} missing_excluded=1 downgrade_at_gte_0.50=1")
    total_clauses = sum(len(v) for v in DEFS.values())
    print(f"gaps_defined=5/5 clauses={total_clauses} boundary_cases92={len(cases92)} all_assertions_pass=1")
    print("open_before_first_record=62_param_hash未核实; 846_start_12-15_vs_12-14须定版; W4_signal_version以763现行口径冻结留痕")
    print("verdict=DEFINED_ONLY_五gap口径写死可无歧义判别,阈值与规则未改,无过线候选(纸面期未开始)")

if __name__ == "__main__":
    main()
