#!/usr/bin/env python3
"""1975: evidence-checklist design for 1970's 5 honest-diff classes + CONDITIONAL hash-only.
Design only. Transcribes 1970/1965 published numbers; no new data, no thresholds scanned.
Mechanical checks: checklist completeness, trigger coverage, tamper/missing-evidence drills.
"""
from decimal import Decimal

# ---- frozen baseline transcribed from 1970/1965 reports ----
BASE = dict(neg_count=47,
            neg5=[591930.21, 3112176.27, 3192674.3, 5370407.51, 6021310.78],
            segments=11, fields=10,
            statmonth_neg_counts={'03': 8, '06': 12, '09': 17, '12': 10},
            statmonth_min_log10={'03': 6.0887, '06': 6.8622, '09': 5.7723, '12': 6.4571})
FIELDS10 = ["code", "parity", "segment_id", "seq_index_in_segment", "pubDate",
            "statDate", "netProfit_raw", "post_disc_n", "horizon_days", "source_row_hash"]
SEMANTIC9 = [f for f in FIELDS10 if f != "source_row_hash"]

HONEST5 = ["row_order", "whitespace", "trailing_zero_format",
           "iso_date_format", "log_min_within_half_ulp_0.00005"]
NEVER10 = ["count_ne_47", "value_off_ge_0.01", "near_neighbour_substitute",
           "scale_ratio_rescale", "month_count_transfer", "log_min_beyond_rounding",
           "control_changed", "missing_or_null_field", "duplicate_hash_or_key",
           "drop_or_add_rows_to_force_47"]

# Common evidence pack required for EVERY class (incl. CONDITIONAL).
COMMON = ["frozen_baseline_id", "old_snapshot_id", "new_snapshot_id", "attempt_log_all_tries",
          "gate_results_L0_L6", "control_never_loss4_result", "funnel_counts",
          "normalization_rule_preregistered", "reviewer_reproduction_step",
          "disposition_if_evidence_missing"]

# Per-class specific evidence: (paired对照, equivalence proof, negative check, invariants rechecked)
CHECKLIST = {
 "row_order": dict(
   paired="old/new full row sets keyed by natural key (code,pubDate,statDate,seq)",
   proof="permutation map + sorted-multiset equality over all 10 fields",
   negative="no dup/drop/add hidden by sorting; dup check run BEFORE sorting",
   invariants=["count47", "neg5_exact", "statmonth_counts", "segments11", "no_dup"]),
 "whitespace": dict(
   paired="per-cell raw repr (old,new) for every differing cell, field named",
   proof="predeclared strip rule; after strip all semantic fields byte-exact",
   negative="no internal-whitespace change inside code/date/number tokens; no encoding change",
   invariants=["count47", "neg5_exact", "statmonth_counts", "control_unchanged"]),
 "trailing_zero_format": dict(
   paired="per-cell raw numeric strings (old,new) for every differing cell",
   proof="Decimal equality exact; diff only trailing zeros after decimal point, no rounding",
   negative="no scale change (unit unverified: rescale forbidden); no value_off_ge_0.01",
   invariants=["count47", "neg5_exact_decimal", "statmonth_counts", "control_unchanged"]),
 "iso_date_format": dict(
   paired="per-cell raw date strings (old,new) for pubDate/statDate/segment_id",
   proof="both parse to same calendar date under predeclared format list",
   negative="no date shift; no ambiguous format (e.g. 03/04); stat-month bucket unchanged",
   invariants=["count47", "neg5_exact", "statmonth_counts", "segments11"]),
 "log_min_within_half_ulp_0.00005": dict(
   paired="unrounded log10abs minima recomputed from raw rows, old and new, per stat month",
   proof="raw values verbatim exact first; |diff|<=0.00005; rounding mode stated",
   negative="raw value diff of any size disqualifies; month counts unchanged",
   invariants=["count47", "neg5_exact", "statmonth_counts", "raw_rows_exact"]),
 "CONDITIONAL_hash_only": dict(
   paired="row-by-row old/new for all 10 fields, correspondence by natural key",
   proof="9 semantic fields exact per row + hash algo/version change evidence + "
         "cross-recompute: old rows under new algo == new hashes (or new rows under old algo == old hashes)",
   negative="any 1 of 9 semantic fields differing disqualifies; control hashes must behave "
            "consistently with claimed algo change",
   invariants=["count47", "neg5_exact", "statmonth_counts", "segments11", "no_dup",
               "semantic9_exact", "control_semantics_unchanged"]),
}

# Rebuild-baseline triggers: name -> scope. Semantic = rebuild 1940/1955/1960/1965 numbers,
# no old/new mixing. Provenance = new hash baseline version only, semantic baseline untouched.
REBUILD_TRIGGERS = {name: "semantic" for name in NEVER10}
REBUILD_TRIGGERS.update({
 "explained_source_restatement": "semantic",      # even if count stays 47 (1970)
 "hash_diff_without_algo_evidence": "semantic",   # not CONDITIONAL; unexplained provenance break
 "hash_diff_with_semantic_diff": "semantic",
 "novel_representation_not_in_honest5": "semantic",  # no ad-hoc tolerance; amend design first
 "normalization_rule_invented_post_hoc": "semantic",
 "equivalence_proof_fails_for_any_class": "semantic",
 "confirmed_hash_algo_change_full_evidence": "provenance_only",
})
NON_TRIGGERS = HONEST5[:]  # with full evidence: no rebuild; CONDITIONAL full: provenance version bump only

def classify(claim):
    """claim: dict(cls, evidence:set, semantic_diff:bool, extra:dict) -> disposition str."""
    cls, ev = claim["cls"], claim.get("evidence", set())
    if cls in NEVER10:
        return "STOP_NO_ATTRIBUTION+REBASELINE_semantic"
    if cls == "explained_source_restatement":
        return "EXPLAINED_FAIL_REBASELINE_semantic"
    if cls not in CHECKLIST:
        return "STOP_NO_ATTRIBUTION+REBASELINE_semantic"  # novel representation
    required = set(COMMON) | {"paired", "proof", "negative", "invariants"}
    if not required.issubset(ev):
        return "STOP_NO_ATTRIBUTION"  # missing evidence != honest; no rebuild decision yet
    if claim.get("semantic_diff"):
        return "STOP_NO_ATTRIBUTION+REBASELINE_semantic"
    x = claim.get("extra", {})
    if cls == "log_min_within_half_ulp_0.00005" and x.get("log_diff", 0) > 0.00005:
        return "STOP_NO_ATTRIBUTION+REBASELINE_semantic"
    if cls == "trailing_zero_format" and x.get("decimal_equal") is not True:
        return "STOP_NO_ATTRIBUTION+REBASELINE_semantic"
    if cls == "whitespace" and x.get("internal_ws_change"):
        return "STOP_NO_ATTRIBUTION+REBASELINE_semantic"
    if cls == "iso_date_format" and (x.get("date_shift") or x.get("ambiguous_format")):
        return "STOP_NO_ATTRIBUTION+REBASELINE_semantic"
    if cls == "row_order" and (x.get("dup") or x.get("drop_or_add")):
        return "STOP_NO_ATTRIBUTION+REBASELINE_semantic"
    if cls == "CONDITIONAL_hash_only":
        if not x.get("algo_evidence") or not x.get("cross_recompute_ok"):
            return "STOP_NO_ATTRIBUTION+REBASELINE_semantic"
        return "CONDITIONAL+REBASELINE_provenance_only"
    return "HONEST_PASS"

FULL = set(COMMON) | {"paired", "proof", "negative", "invariants"}
checks = []
def chk(name, cond):
    checks.append((name, bool(cond)))

# completeness
chk("honest5_exactly_5", len(HONEST5) == 5)
chk("never10_exactly_10", len(NEVER10) == 10)
chk("honest_never_disjoint", not set(HONEST5) & set(NEVER10))
chk("checklist_5plus1", set(CHECKLIST) == set(HONEST5) | {"CONDITIONAL_hash_only"})
chk("every_class_4_evidence_slots",
    all(set(v) == {"paired", "proof", "negative", "invariants"} and all(v.values())
        for v in CHECKLIST.values()))
chk("every_class_invariants_nonempty", all(v["invariants"] for v in CHECKLIST.values()))
chk("common_pack_10_items", len(COMMON) == 10 and len(set(COMMON)) == 10)
chk("semantic9_is_fields10_minus_hash", len(SEMANTIC9) == 9 and "source_row_hash" not in SEMANTIC9)
chk("baseline_counts_consistent",
    sum(BASE["statmonth_neg_counts"].values()) == BASE["neg_count"] == 47
    and len(BASE["neg5"]) == 5 and BASE["segments"] == 11 and BASE["fields"] == 10)
# trigger coverage
chk("all_never10_trigger_semantic_rebuild",
    all(REBUILD_TRIGGERS.get(n) == "semantic" for n in NEVER10))
chk("explained_restatement_triggers_semantic",
    REBUILD_TRIGGERS["explained_source_restatement"] == "semantic")
chk("honest5_not_rebuild_triggers", not set(HONEST5) & set(REBUILD_TRIGGERS))
chk("only_provenance_trigger_is_confirmed_algo_change",
    [k for k, v in REBUILD_TRIGGERS.items() if v == "provenance_only"]
    == ["confirmed_hash_algo_change_full_evidence"])
# decimal sanity for trailing-zero class (illustrative, not observed data)
chk("trailing_zero_decimal_equality_example",
    Decimal("591930.210") == Decimal("591930.21") and Decimal("591930.22") != Decimal("591930.21"))

# drills: (claim, expected)
drills = [
 (dict(cls=c, evidence=FULL, extra=dict(decimal_equal=True, log_diff=0.00003)), "HONEST_PASS")
 for c in HONEST5
] + [
 (dict(cls="CONDITIONAL_hash_only", evidence=FULL,
       extra=dict(algo_evidence=True, cross_recompute_ok=True)),
  "CONDITIONAL+REBASELINE_provenance_only"),
 # missing evidence / tamper drills must be intercepted
 (dict(cls="row_order", evidence=FULL - {"paired"}), "STOP_NO_ATTRIBUTION"),
 (dict(cls="whitespace", evidence=FULL - {"attempt_log_all_tries"}), "STOP_NO_ATTRIBUTION"),
 (dict(cls="row_order", evidence=FULL, extra=dict(dup=True)),
  "STOP_NO_ATTRIBUTION+REBASELINE_semantic"),
 (dict(cls="whitespace", evidence=FULL, extra=dict(internal_ws_change=True)),
  "STOP_NO_ATTRIBUTION+REBASELINE_semantic"),
 (dict(cls="trailing_zero_format", evidence=FULL, extra=dict(decimal_equal=False)),
  "STOP_NO_ATTRIBUTION+REBASELINE_semantic"),
 (dict(cls="iso_date_format", evidence=FULL, extra=dict(date_shift=True)),
  "STOP_NO_ATTRIBUTION+REBASELINE_semantic"),
 (dict(cls="iso_date_format", evidence=FULL, extra=dict(ambiguous_format=True)),
  "STOP_NO_ATTRIBUTION+REBASELINE_semantic"),
 (dict(cls="log_min_within_half_ulp_0.00005", evidence=FULL, extra=dict(log_diff=0.0002)),
  "STOP_NO_ATTRIBUTION+REBASELINE_semantic"),
 (dict(cls="CONDITIONAL_hash_only", evidence=FULL,
       extra=dict(algo_evidence=False, cross_recompute_ok=True)),
  "STOP_NO_ATTRIBUTION+REBASELINE_semantic"),
 (dict(cls="CONDITIONAL_hash_only", evidence=FULL,
       extra=dict(algo_evidence=True, cross_recompute_ok=False)),
  "STOP_NO_ATTRIBUTION+REBASELINE_semantic"),
 (dict(cls="CONDITIONAL_hash_only", evidence=FULL, semantic_diff=True,
       extra=dict(algo_evidence=True, cross_recompute_ok=True)),
  "STOP_NO_ATTRIBUTION+REBASELINE_semantic"),
 (dict(cls="explained_source_restatement", evidence=FULL),
  "EXPLAINED_FAIL_REBASELINE_semantic"),
 (dict(cls="novel_representation_not_in_honest5", evidence=FULL),
  "STOP_NO_ATTRIBUTION+REBASELINE_semantic"),
] + [
 (dict(cls=n, evidence=FULL), "STOP_NO_ATTRIBUTION+REBASELINE_semantic") for n in NEVER10
]
for i, (claim, exp) in enumerate(drills):
    chk(f"drill{i}_{claim['cls']}", classify(claim) == exp)

for name, ok in checks:
    print(f"{'PASS' if ok else 'FAIL'} {name}")
tally = {}
for claim, _ in drills:
    d = classify(claim); tally[d] = tally.get(d, 0) + 1
print(f"TALLY1975 drills={len(drills)} " + " ".join(f"{k}={v}" for k, v in sorted(tally.items())))
print(f"checklist classes={len(CHECKLIST)} common={len(COMMON)} "
      f"rebuild_triggers={len(REBUILD_TRIGGERS)} "
      f"semantic={sum(1 for v in REBUILD_TRIGGERS.values() if v=='semantic')} "
      f"provenance_only={sum(1 for v in REBUILD_TRIGGERS.values() if v=='provenance_only')}")
passed = sum(1 for _, ok in checks if ok)
print(f"checks {passed}/{len(checks)}")
assert passed == len(checks)
