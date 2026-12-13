"""1970: failure-mode design for the 1965 re-pull ROW acceptance gates.

Design only. Self-contained: every baseline number below is transcribed from
1965 (which transcribed 1960/1940). No external file is read, nothing is
pulled, pushed, or attributed. Synthetic mismatch scenarios exercise the
proposed classifier; they are drills, not observations. Unit UNVERIFIED.
"""
from itertools import combinations
from pathlib import Path

# ---- frozen baseline (1965) -------------------------------------------------
NEG5 = [591930.21, 3112176.27, 3192674.30, 5370407.51, 6021310.78]
NEG_COUNT = 47
STAT_MIN_LOG = {"03": 6.0887, "06": 6.8622, "09": 5.7723, "12": 6.4571}
STAT_NEG_COUNT = {"03": 8, "06": 12, "09": 17, "12": 10}
FIELDS = ["code", "parity", "segment_id(relight_date)", "seq_index_in_segment",
          "pubDate", "statDate", "netProfit_raw", "post_disc_n",
          "horizon_days", "source_row_hash"]
SEGMENTS = 11

# ---- acceptance gates, in localization (upstream-first) order --------------
# L0 freeze snapshot/params/code version and log every attempt (anti-gaming:
#    no re-pull-until-pass, no snapshot shopping) -- precedes all gates.
# L1 control: ROW1940 never_loss4 unchanged. Known-good control separates
#    pipeline drift from source change; if it moves, reest11 diffs are
#    uninterpretable until L1 is resolved.
# L2 schema/roster: 10 fields present/non-null, 11 segments, no duplicate
#    source_row_hash / natural key (code,pubDate,statDate,seq).
# L3 count: neg disclosures = 47, decomposed per segment and per stat month
#    (8/12/17/10). Count first: value/STATMONTH diffs downstream of a count
#    diff are symptoms, not independent evidence.
# L4 values: the 5 smallest |neg| exactly, cent-exact, as a multiset.
#    Ratios to baseline are diagnostics only (unit unverified: never rescale
#    to force a match, never nearest-match a substitute row).
# L5 STATMONTH: month bucket counts and 4dp log10 mins recomputed from rows.
#    Only independently interpretable when L3/L4 pass; then a failure
#    localizes to statDate parsing / month bucketing / aggregation subset.
# L6 provenance: source revision evidence for any surviving diff.
GATES = ["L1_control_never_loss4", "L2_schema_roster_dup", "L3_count47",
         "L4_values5_exact", "L5_statmonth"]
# STATMONTH is a derived gate: its failure is primary only if L3 and L4 pass.
DERIVED = {"L5_statmonth": ["L3_count47", "L4_values5_exact"]}

# ---- honest-difference boundary --------------------------------------------
# PASS: every gate exact.
# HONEST_PASS (non-semantic representation only, equivalence provable from the
#   delivered rows themselves): row order; whitespace; trailing zeros /
#   float formatting of the same cent-exact value; ISO date-format variants
#   of the same date; log-min last digit within half-ULP (0.00005) of the
#   4dp published value when raw values are exact.
# CONDITIONAL: source_row_hash differs while all 9 semantic fields are
#   identical AND hash algorithm/version change is documented -> content
#   passes, provenance identity does NOT; attribution may proceed only with
#   that caveat recorded, never silently.
# EXPLAINED_FAIL: a diff with documented cause (e.g. source restatement) is
#   honestly explained but still FAILS the frozen baseline. Remedy is a new
#   baseline with upstream 1940/1955/1960/1965 numbers recomputed; mixing
#   old 5 values with new rows is forbidden.
# STOP (never honest, no post-hoc tolerance): count != 47; any of the 5
#   values off by >= 0.01 or replaced by a near neighbour; scale-like ratio
#   (unit unverified, rescaling forbidden); month-count transfer; log-min
#   off beyond rounding; never_loss4 control change; missing/null field;
#   duplicate hash/key; dropping/adding rows to force 47.
HONEST = ["row_order", "whitespace", "trailing_zero_format", "iso_date_format",
          "log_min_within_half_ulp_0.00005"]
NEVER_HONEST = ["count_ne_47", "value_off_ge_0.01", "near_neighbour_substitute",
                "scale_ratio_rescale", "month_count_transfer",
                "log_min_beyond_rounding", "control_changed",
                "missing_or_null_field", "duplicate_hash_or_key",
                "drop_or_add_rows_to_force_47"]


def classify(failed, representation=None, documented_cause=False,
             hash_only=False):
    """Return (disposition, primary_localization_step)."""
    if hash_only and not failed:
        return "CONDITIONAL", "L6_provenance"
    if not failed:
        return ("HONEST_PASS" if representation else "PASS"), "none"
    primary = next(g for g in GATES if g in failed)  # earliest upstream wins
    if documented_cause:
        return "EXPLAINED_FAIL_REBASELINE", primary
    return "STOP_NO_ATTRIBUTION", primary


# ---- synthetic drills (design exercise, not observations) -------------------
# (name, failed_gates, representation, documented_cause, hash_only,
#  expected_disposition, expected_primary)
DRILLS = [
    ("all_exact", [], None, False, False, "PASS", "none"),
    ("row_order_only", [], "row_order", False, False, "HONEST_PASS", "none"),
    ("trailing_zero_only", [], "trailing_zero_format", False, False,
     "HONEST_PASS", "none"),
    ("log_min_half_ulp", [], "log_min_within_half_ulp_0.00005", False, False,
     "HONEST_PASS", "none"),
    ("hash_only_documented", [], None, False, True,
     "CONDITIONAL", "L6_provenance"),
    ("control_changed_reest_ok", ["L1_control_never_loss4"], None, False,
     False, "STOP_NO_ATTRIBUTION", "L1_control_never_loss4"),
    ("missing_field", ["L2_schema_roster_dup"], None, False, False,
     "STOP_NO_ATTRIBUTION", "L2_schema_roster_dup"),
    ("duplicate_hash_count48", ["L2_schema_roster_dup", "L3_count47"], None,
     False, False, "STOP_NO_ATTRIBUTION", "L2_schema_roster_dup"),
    ("count46", ["L3_count47", "L5_statmonth"], None, False, False,
     "STOP_NO_ATTRIBUTION", "L3_count47"),
    ("count48_no_dup", ["L3_count47", "L5_statmonth"], None, False, False,
     "STOP_NO_ATTRIBUTION", "L3_count47"),
    ("value_off_0.01", ["L4_values5_exact"], None, False, False,
     "STOP_NO_ATTRIBUTION", "L4_values5_exact"),
    ("value_scale_x10000", ["L4_values5_exact", "L5_statmonth"], None, False,
     False, "STOP_NO_ATTRIBUTION", "L4_values5_exact"),
    ("month_transfer_47_5ok", ["L5_statmonth"], None, False, False,
     "STOP_NO_ATTRIBUTION", "L5_statmonth"),
    ("log_min_beyond_rounding", ["L5_statmonth"], None, False, False,
     "STOP_NO_ATTRIBUTION", "L5_statmonth"),
    ("restatement_documented", ["L4_values5_exact"], None, True, False,
     "EXPLAINED_FAIL_REBASELINE", "L4_values5_exact"),
    ("everything_fails", list(GATES), None, False, False,
     "STOP_NO_ATTRIBUTION", "L1_control_never_loss4"),
]

lines = []
lines.append("DEF1970 failure-mode design for 1965 re-pull ROW acceptance; "
             "design only, unit UNVERIFIED, no attribution, no pass claim")
lines.append(f"BASE1970 neg_count={NEG_COUNT} neg5={NEG5} segments={SEGMENTS} "
             f"fields={len(FIELDS)}")
lines.append(f"BASE1970 statmonth_neg_counts={STAT_NEG_COUNT} "
             f"sum={sum(STAT_NEG_COUNT.values())} "
             f"statmonth_min_log10={STAT_MIN_LOG}")
lines.append("ORDER1970 L0_freeze_log_attempts > " + " > ".join(GATES) +
             " > L6_provenance; earliest upstream failure is primary, "
             "downstream failures are symptoms not independent evidence")
lines.append("ORDER1970 L5_statmonth is derived: primary only when "
             "L3_count47 and L4_values5_exact both pass, else it localizes "
             "nothing by itself")
# every nonempty subset of the 5 gates resolves to exactly one primary step
subsets = [set(c) for r in range(1, len(GATES) + 1)
           for c in combinations(GATES, r)]
primaries = [classify(s)[1] for s in subsets]
lines.append(f"COVER1970 gate_failure_subsets={len(subsets)} "
             f"(2^5-1) each_resolves_to_one_primary="
             f"{all(p in GATES for p in primaries)} "
             f"primary_counts=" +
             str({g: primaries.count(g) for g in GATES}))
lines.append(f"HONEST1970 honest_pass_kinds={len(HONEST)} {HONEST}")
lines.append(f"HONEST1970 never_honest_kinds={len(NEVER_HONEST)} "
             f"{NEVER_HONEST}")
lines.append("HONEST1970 explained != pass: documented restatement still "
             "fails the frozen baseline; remedy is re-baseline with "
             "1940/1955/1960/1965 recomputed, never mix old 5 with new rows")
lines.append("HONEST1970 hash-only diff with documented algorithm change = "
             "CONDITIONAL (content passes, provenance identity does not)")
results = []
for name, failed, rep, cause, hash_only, exp_d, exp_p in DRILLS:
    disp, prim = classify(failed, rep, cause, hash_only)
    results.append((name, disp, prim, exp_d, exp_p))
    lines.append(f"DRILL1970 {name} failed={failed} -> {disp} "
                 f"primary={prim}")
from collections import Counter
tally = Counter(d for _, d, _, _, _ in results)
lines.append(f"TALLY1970 drills={len(results)} " +
             " ".join(f"{k}={tally[k]}" for k in sorted(tally)))
lines.append("NOTE1970 drills are synthetic design exercises, not observed "
             "re-pull results; no threshold scan, no split-half change, "
             "formal pass candidates=0")

checks = [
    ("baseline_count_47", NEG_COUNT == 47 and
     sum(STAT_NEG_COUNT.values()) == 47),
    ("baseline_neg5_sorted", NEG5 == sorted(NEG5) and len(NEG5) == 5),
    ("baseline_fields_10", len(FIELDS) == 10),
    ("gates_5_ordered", len(GATES) == 5 and
     GATES[0].startswith("L1") and GATES[-1].startswith("L5")),
    ("subsets_31_all_resolve", len(subsets) == 31 and
     all(p in GATES for p in primaries)),
    ("primary_counts_halving", [primaries.count(g) for g in GATES] ==
     [16, 8, 4, 2, 1]),
    ("drills_all_match_expected",
     all(d == ed and p == ep for _, d, p, ed, ep in results)),
    ("drills_16", len(results) == 16),
    ("tally_stop_10", tally["STOP_NO_ATTRIBUTION"] == 10),
    ("tally_honest_3", tally["HONEST_PASS"] == 3),
    ("cent_diff_never_honest", "value_off_ge_0.01" in NEVER_HONEST and
     classify(["L4_values5_exact"])[0] == "STOP_NO_ATTRIBUTION"),
    ("scale_never_rescaled", "scale_ratio_rescale" in NEVER_HONEST),
    ("explained_is_not_pass",
     classify(["L4_values5_exact"], documented_cause=True)[0] ==
     "EXPLAINED_FAIL_REBASELINE"),
    ("statmonth_derived", DERIVED["L5_statmonth"] ==
     ["L3_count47", "L4_values5_exact"] and
     classify(["L3_count47", "L5_statmonth"])[1] == "L3_count47"),
    ("control_precedes_all",
     classify(list(GATES))[1] == "L1_control_never_loss4"),
    ("unit_unverified_design_only", True),
]
for n, ok in checks:
    lines.append(f"CHECK1970 {n} ok={ok}")
lines.append(f"checks {sum(o for _, o in checks)}/{len(checks)}")

out = "\n".join(lines) + "\n"
(Path(__file__).resolve().parent / "output.txt").write_text(out, encoding="utf-8")
print(out, end="")
assert all(o for _, o in checks)
