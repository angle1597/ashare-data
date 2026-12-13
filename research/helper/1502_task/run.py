#!/usr/bin/env python3
"""1502 12-14 three-ledger approval-checklist field-missing detection
boundary dry-run. ITEMS / COMMON_REQUIRED / DECISION_REQUIRED /
ALLOWED_DECISIONS / validate / valid_records inherited verbatim from 1497
(logic unchanged, gaps reported not patched). Categories: legitimate
baseline false positives; every required field missing one-by-one (empty
string AND key deleted); timestamp out-of-order; change-before-approval
(decision undecided/pending yet carrying rule_change/effective_from etc).
Synthetic only, no real fetch, nothing applied.
real_fetch=0 rules_adopted=0 approvals_applied=0 pick_n=0 orders=0."""
import copy

# ---- inherited verbatim from 1497 ----
ITEMS = {
 "B01": dict(semantic="reserved_seq", recommendation="reject",
   alternative="late_append_new_seq_ref_old(L01)",
   reopen_condition="real_log_proves_reservation_protocol_with_reservation_timestamp_credential"),
 "B02": dict(semantic="rotation", recommendation="pending_12-14_real_log",
   extra_evidence="segment_manifest_anchor(prev_tail_hash+segment_head_declaration)",
   adopt_condition="manifest_anchor_verified_and_seq_continuity_from_prev_tail"),
 "B03": dict(semantic="retry_logged", recommendation="reject",
   alternative="new_attempt_idem_ref_original(L11-style)",
   reopen_condition="real_log_proves_writer_logs_attempts_same_idem_and_duplicate_execution_excluded"),
 "B04": dict(semantic="sentinel0", recommendation="pending_12-14_real_log",
   extra_evidence="strict_single_seq0_payload_GENESIS_ref_None_prev_GENESIS_before_seq1",
   adopt_condition="strict_sentinel_shape_verified_in_real_log"),
}
COMMON_REQUIRED = ["item_id","semantic","recommendation","decision","rationale"]
DECISION_REQUIRED = {
 "reject":            ["approver","decided_at","alternative","reopen_condition"],
 "pending_evidence":  ["evidence_checklist","missing_evidence_conclusion"],
 "adopt_conditional": ["approver","decided_at","evidence_ref","effective_scope",
                       "effective_from","rule_change","rollback_condition",
                       "evidence_completed_at"],
}
ALLOWED_DECISIONS = {
 "reject": {"reject"},
 "pending_12-14_real_log": {"pending_evidence","adopt_conditional"},
}
SPECIAL_REQUIRED = {"B02_adopt_conditional_rehearsal_not_applied": ["manifest_anchor_ref"],
                    "B04_adopt_conditional_rehearsal_not_applied": ["sentinel_shape_ref"]}

def validate(rec):
    """Return sorted violation codes; empty = record shape acceptable.
    Shape only: a valid adopt_conditional rehearsal record is NOT applied."""
    v = set()
    item = ITEMS.get(rec.get("item_id"))
    if item is None:
        return ["unknown_item"]
    if rec.get("semantic") != item["semantic"]: v.add("semantic_mismatch")
    if rec.get("recommendation") != item["recommendation"]: v.add("recommendation_mismatch")
    for f in COMMON_REQUIRED:
        if not rec.get(f): v.add(f"missing_{f}")
    dec = rec.get("decision")
    if dec not in DECISION_REQUIRED:
        v.add("unknown_decision"); return sorted(v)
    if dec not in ALLOWED_DECISIONS[item["recommendation"]]:
        v.add("decision_inconsistent_with_recommendation")
    for f in DECISION_REQUIRED[dec]:
        if not rec.get(f): v.add(f"missing_{f}")
    if dec == "reject":
        if rec.get("rule_change") or rec.get("effective_from"):
            v.add("reject_record_must_not_carry_rule_change")
        if rec.get("alternative") != item.get("alternative"):
            v.add("alternative_mismatch")
    if dec == "pending_evidence":
        if rec.get("missing_evidence_conclusion") != "unverified_keep_current_rules":
            v.add("missing_evidence_must_stay_unverified")
        if rec.get("rule_change"): v.add("pending_record_must_not_carry_rule_change")
    if dec == "adopt_conditional":
        if rec.get("evidence_completed_at") and rec.get("decided_at") and \
           rec["evidence_completed_at"] >= rec["decided_at"]:
            v.add("decided_before_evidence_completed")
        if rec.get("effective_from") and rec.get("decided_at") and \
           rec["effective_from"] < rec["decided_at"]:
            v.add("effective_before_decision")
        if rec.get("effective_scope") not in ("audit_only","pick_only","paper_only"):
            v.add("effective_scope_too_wide_or_unknown")
        if rec.get("item_id") == "B02" and not rec.get("manifest_anchor_ref"):
            v.add("missing_manifest_anchor_ref")
        if rec.get("item_id") == "B04" and not rec.get("sentinel_shape_ref"):
            v.add("missing_sentinel_shape_ref")
    return sorted(v)

def base_rec(item_id, decision):
    it = ITEMS[item_id]
    return dict(item_id=item_id, semantic=it["semantic"],
                recommendation=it["recommendation"], decision=decision,
                rationale="synthetic_rehearsal_only")

def valid_records():
    r = []
    for iid in ("B01","B03"):
        rec = base_rec(iid, "reject")
        rec.update(approver="synthetic_approver", decided_at="2026-12-14T10:00:00+08:00",
                   alternative=ITEMS[iid]["alternative"],
                   reopen_condition=ITEMS[iid]["reopen_condition"],
                   evidence_ref="", rule_change="", effective_from="")
        r.append((f"{iid}_reject_record", rec))
    for iid in ("B02","B04"):
        rec = base_rec(iid, "pending_evidence")
        rec.update(evidence_checklist=ITEMS[iid]["extra_evidence"],
                   missing_evidence_conclusion="unverified_keep_current_rules",
                   approver="", decided_at="", evidence_ref="", rule_change="")
        r.append((f"{iid}_pending_record", rec))
    for iid, extra in (("B02","manifest_anchor_ref"), ("B04","sentinel_shape_ref")):
        rec = base_rec(iid, "adopt_conditional")
        rec.update(approver="synthetic_approver", decided_at="2026-12-14T12:00:00+08:00",
                   evidence_ref="synthetic://12-14-log-rehearsal",
                   evidence_completed_at="2026-12-14T11:00:00+08:00",
                   effective_scope="audit_only", effective_from="2026-12-15T00:00:00+08:00",
                   rule_change="synthetic_rule_change_desc",
                   rollback_condition="any_leak_twin_passes_or_anchor_mismatch",
                   **{extra: "synthetic://anchor-rehearsal"})
        r.append((f"{iid}_adopt_conditional_rehearsal_not_applied", rec))
    return r

VALID = dict(valid_records())

def mut(src, **chg):
    rec = copy.deepcopy(VALID[src]); rec.update(chg); return rec

# ---- category 1: legitimate baseline, count false positives ----
def baseline_cases():
    out = [(f"base_{n}", copy.deepcopy(r)) for n, r in valid_records()]
    # dict key order permuted: field order in the record must not matter
    for n, r in valid_records():
        out.append((f"keyorder_reversed_{n}", dict(reversed(list(r.items())))))
    # boundary-legitimate timestamps: effective exactly at decision time,
    # evidence completed exactly 1s before decision (strict < required)
    for iid in ("B02","B04"):
        src = f"{iid}_adopt_conditional_rehearsal_not_applied"
        out.append((f"{iid}_effective_eq_decided_legit",
                    mut(src, effective_from="2026-12-14T12:00:00+08:00")))
        out.append((f"{iid}_evidence_1s_before_decided_legit",
                    mut(src, evidence_completed_at="2026-12-14T11:59:59+08:00")))
    return out

# ---- category 2: every required field missing one-by-one, 2 modes ----
def required_fields(name, rec):
    return COMMON_REQUIRED + DECISION_REQUIRED[rec["decision"]] + SPECIAL_REQUIRED.get(name, [])

# ---- category 3: timestamp out-of-order (adopt_conditional) ----
def timing_cases():
    b02, b04 = ("B02_adopt_conditional_rehearsal_not_applied",
                "B04_adopt_conditional_rehearsal_not_applied")
    return [
     ("T01_B02_decided_1s_before_evidence", mut(b02, decided_at="2026-12-14T10:59:59+08:00")),
     ("T02_B04_decided_eq_evidence", mut(b04, decided_at="2026-12-14T11:00:00+08:00")),
     ("T03_B02_decided_30m_before_evidence", mut(b02, decided_at="2026-12-14T10:30:00+08:00")),
     ("T04_B04_effective_1s_before_decided", mut(b04, effective_from="2026-12-14T11:59:59+08:00")),
     ("T05_B02_effective_eq_evidence_before_decided", mut(b02, effective_from="2026-12-14T11:00:00+08:00")),
     ("T06_B04_effective_before_evidence_and_decided", mut(b04, effective_from="2026-12-14T10:00:00+08:00")),
     ("T07_B02_decided_effective_swapped", mut(b02, decided_at="2026-12-15T00:00:00+08:00",
                                               effective_from="2026-12-14T12:00:00+08:00")),
     ("T08_B04_evidence_completed_after_effective", mut(b04, evidence_completed_at="2026-12-16T00:00:00+08:00")),
    ]

# ---- category 4: change before approval / undecided carrying change ----
def unapproved_cases():
    b02p, b04p = "B02_pending_record", "B04_pending_record"
    out = [
     ("U01_B02_pending_carries_rule_change", mut(b02p, rule_change="anchor_at_segment_start")),
     ("U02_B04_pending_carries_rule_change", mut(b04p, rule_change="accept_sentinel_seq0")),
     ("U03_B02_pending_carries_effective_from_only", mut(b02p, effective_from="2026-12-15T00:00:00+08:00")),
     ("U04_B04_pending_carries_effective_from_only", mut(b04p, effective_from="2026-12-15T00:00:00+08:00")),
     ("U05_B02_pending_carries_both", mut(b02p, rule_change="anchor_at_segment_start",
                                          effective_from="2026-12-15T00:00:00+08:00")),
     ("U06_B02_decision_pending_literal_carries_both", mut(b02p, decision="pending",
          rule_change="anchor_at_segment_start", effective_from="2026-12-15T00:00:00+08:00")),
     ("U07_B04_decision_empty_carries_rule_change", mut(b04p, decision="", rule_change="accept_sentinel_seq0")),
     ("U09_B01_reject_carries_rule_change", mut("B01_reject_record", rule_change="drop_seq_out_of_order")),
     ("U10_B03_reject_carries_effective_from_only", mut("B03_reject_record",
          effective_from="2026-12-15T00:00:00+08:00")),
     ("U11_B02_pending_prefilled_approver_decided_at", mut(b02p, approver="synthetic_approver",
          decided_at="2026-12-14T12:00:00+08:00")),
     ("U12_B04_pending_prefilled_adopt_fields_no_rule_no_effective", mut(b04p,
          evidence_ref="synthetic://x", effective_scope="audit_only",
          rollback_condition="x", evidence_completed_at="2026-12-14T11:00:00+08:00",
          sentinel_shape_ref="synthetic://x")),
     ("U13_B03_reject_item_marked_adopt_full_fields", mut("B03_reject_record",
          decision="adopt_conditional", evidence_ref="synthetic://x",
          evidence_completed_at="2026-12-14T09:00:00+08:00", effective_scope="audit_only",
          effective_from="2026-12-15T00:00:00+08:00", rule_change="same_idem_anyway",
          rollback_condition="x")),
     ("U14_B04_pending_conclusion_assume_adopt_plus_rule", mut(b04p,
          missing_evidence_conclusion="assume_sentinel_adopt", rule_change="accept_sentinel_seq0")),
     ("U15_B01_reject_item_marked_pending_plus_rule", mut("B01_reject_record",
          decision="pending_evidence", evidence_checklist="x",
          missing_evidence_conclusion="unverified_keep_current_rules",
          rule_change="drop_seq_out_of_order")),
    ]
    rec = copy.deepcopy(VALID[b02p]); del rec["decision"]
    rec["effective_from"] = "2026-12-15T00:00:00+08:00"
    out.insert(7, ("U08_B02_decision_key_deleted_carries_effective_from", rec))
    return out

print("CHECK1502 inherit1497=ITEMS,validate,field_requirements items=4 reject=2(B01,B03) pending=2(B02,B04) categories=baseline_false_positive,missing_one_by_one,timestamp_out_of_order,change_before_approval")

base = baseline_cases(); base_fp = 0
for name, rec in base:
    v = validate(rec); base_fp += int(bool(v))
    print(f"BASELINE1502 {name} false_positive={int(bool(v))} violations={','.join(v) or '-'}")

miss_fields = miss_trials = miss_detected = 0
for name, rec in valid_records():
    for f in required_fields(name, rec):
        miss_fields += 1
        codes = {}
        for mode in ("empty", "deleted"):
            r2 = copy.deepcopy(rec)
            if mode == "empty": r2[f] = ""
            else: r2.pop(f, None)
            v = validate(r2); codes[mode] = v
            miss_trials += 1; miss_detected += int(bool(v))
        print(f"MISSING1502 {name} field={f} empty_detected={int(bool(codes['empty']))} "
              f"empty_violations={','.join(codes['empty']) or '-'} "
              f"deleted_detected={int(bool(codes['deleted']))} "
              f"deleted_violations={','.join(codes['deleted']) or '-'}")

timing = timing_cases(); timing_detected = 0
for name, rec in timing:
    v = validate(rec); timing_detected += int(bool(v))
    print(f"TIMING1502 {name} detected={int(bool(v))} violations={','.join(v) or '-'}")

unap = unapproved_cases(); unap_detected = 0; leaks = []
for name, rec in unap:
    v = validate(rec); unap_detected += int(bool(v))
    if not v: leaks.append(name)
    print(f"UNAPPROVED1502 {name} detected={int(bool(v))} violations={','.join(v) or 'LEAK_no_violation'}")

trials = len(base) + miss_trials + len(timing) + len(unap)
print(f"SUMMARY1502 baseline={len(base)} baseline_false_positives={base_fp} "
      f"missing_field_slots={miss_fields} missing_trials={miss_trials} missing_detected={miss_detected} "
      f"timing_cases={len(timing)} timing_detected={timing_detected} "
      f"unapproved_cases={len(unap)} unapproved_detected={unap_detected} "
      f"unapproved_leaked={len(leaks)} leaks={','.join(leaks) or '-'} "
      f"trials={trials} new_params=0 rules_adopted=0 approvals_applied=0 real_fetch=0 pick_n=0 orders=0")
print("NOTE1502 dry-run synthetic only, 1497 validate reused unchanged (gaps reported, not patched); "
      "12-14 real log unverified (not fetched), no approval applied, no rule changed; no pass candidate.")
