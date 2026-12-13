#!/usr/bin/env python3
"""1497 12-14 three-ledger adjudication approval-checklist dry-run.
Input verdicts inherited from 1492: B01 reserved_seq reject, B03 retry_logged
reject, B02 rotation pending real log, B04 sentinel0 pending real log.
This run rehearses approval fields + evidence-taking order on synthetic
records only. No real log fetched, no approval applied, no rule adopted.
real_fetch=0 rules_adopted=0 approvals_applied=0 pick_n=0 orders=0."""
import copy

# ---- item specs: verdict from 1492, approval-field requirements per verdict ----
# common fields: item_id semantic recommendation decision approver decided_at
#   rationale evidence_ref effective_scope effective_from rule_change rollback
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
# decision -> additionally required non-empty fields
DECISION_REQUIRED = {
 "reject":            ["approver","decided_at","alternative","reopen_condition"],
 "pending_evidence":  ["evidence_checklist","missing_evidence_conclusion"],
 "adopt_conditional": ["approver","decided_at","evidence_ref","effective_scope",
                       "effective_from","rule_change","rollback_condition",
                       "evidence_completed_at"],
}
ALLOWED_DECISIONS = {  # decision must be consistent with 1492 recommendation
 "reject": {"reject"},
 "pending_12-14_real_log": {"pending_evidence","adopt_conditional"},
}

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
        # evidence must be completed strictly before the decision timestamp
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

# ---- synthetic well-formed records (rehearsal; approvals_applied stays 0) ----
def valid_records():
    r = []
    for iid in ("B01","B03"):  # reject records: closure-ready shape
        rec = base_rec(iid, "reject")
        rec.update(approver="synthetic_approver", decided_at="2026-12-14T10:00:00+08:00",
                   alternative=ITEMS[iid]["alternative"],
                   reopen_condition=ITEMS[iid]["reopen_condition"],
                   evidence_ref="", rule_change="", effective_from="")
        r.append((f"{iid}_reject_record", rec))
    for iid in ("B02","B04"):  # pending records: current real state
        rec = base_rec(iid, "pending_evidence")
        rec.update(evidence_checklist=ITEMS[iid]["extra_evidence"],
                   missing_evidence_conclusion="unverified_keep_current_rules",
                   approver="", decided_at="", evidence_ref="", rule_change="")
        r.append((f"{iid}_pending_record", rec))
    for iid, extra in (("B02","manifest_anchor_ref"), ("B04","sentinel_shape_ref")):
        rec = base_rec(iid, "adopt_conditional")  # hypothetical, NOT applied
        rec.update(approver="synthetic_approver", decided_at="2026-12-14T12:00:00+08:00",
                   evidence_ref="synthetic://12-14-log-rehearsal",
                   evidence_completed_at="2026-12-14T11:00:00+08:00",
                   effective_scope="audit_only", effective_from="2026-12-15T00:00:00+08:00",
                   rule_change="synthetic_rule_change_desc",
                   rollback_condition="any_leak_twin_passes_or_anchor_mismatch",
                   **{extra: "synthetic://anchor-rehearsal"})
        r.append((f"{iid}_adopt_conditional_rehearsal_not_applied", rec))
    return r

# ---- evidence-taking order rehearsal for the two pending items ----
# Each step: (step, what_to_fetch_first, pass_criterion). Steps are ordered:
# a step may only run after all previous steps passed; on missing/fail, stop
# and conclusion stays unverified (keep current rules, do not adopt).
EVIDENCE_ORDER = {
 "B02": [
  ("1_manifest", "segment_manifest_list", "manifest_exists_and_names_prev_and_current_segment"),
  ("2_anchor", "prev_segment_tail_hash_vs_current_head_prev_hash", "hashes_equal"),
  ("3_head_seq", "current_head_seq_vs_prev_tail_seq", "head_seq_eq_prev_tail_seq_plus_1"),
  ("4_continuity", "seq_list_inside_segment", "contiguous_no_gap_no_dup_physical_order_sorted"),
  ("5_hash_chain", "prev_hash_chain_inside_segment", "chain_unbroken_from_anchor"),
  ("6_refs", "cross_ledger_refs_of_segment", "no_ref_dangling_no_ref_forward"),
 ],
 "B04": [
  ("1_sentinel_count", "seq0_entries_in_ledger", "exactly_one_seq0"),
  ("2_sentinel_shape", "seq0_payload_ref_prev_hash", "payload_GENESIS_ref_None_prev_GENESIS"),
  ("3_position", "physical_position_of_seq0", "immediately_before_seq1"),
  ("4_chain_link", "seq1_prev_hash_vs_sentinel_hash", "seq1_prev_hash_eq_sentinel_hash"),
  ("5_body", "seq_list_excluding_seq0", "starts_at_1_contiguous_no_gap_no_dup"),
  ("6_no_other_seq0", "seq0_in_other_ledgers", "no_unexplained_seq0_elsewhere"),
 ],
}

def run_evidence(item_id, outcomes):
    """outcomes: dict step-> 'pass'|'missing'|'fail', in attempted order list
    of (step,outcome). Returns (conclusion, codes, steps_done)."""
    order = [s for s, _, _ in EVIDENCE_ORDER[item_id]]
    codes, done, expect = [], 0, 0
    for step, outcome in outcomes:
        if expect >= len(order) or step != order[expect]:
            codes.append(f"out_of_order:{step}_expected_{order[expect] if expect<len(order) else 'end'}")
            return "unverified_keep_current_rules", codes, done
        if outcome != "pass":
            codes.append(f"stop_at_{step}:{outcome}")
            return "unverified_keep_current_rules", codes, done
        done += 1; expect += 1
    if done == len(order):
        return "evidence_complete_eligible_for_approval_decision_not_yet_adopted", codes, done
    codes.append("evidence_incomplete")
    return "unverified_keep_current_rules", codes, done

def evidence_scenarios():
    b02 = [s for s, _, _ in EVIDENCE_ORDER["B02"]]
    b04 = [s for s, _, _ in EVIDENCE_ORDER["B04"]]
    return [
     ("B02_all_steps_pass_synthetic", "B02", [(s,"pass") for s in b02]),
     ("B02_manifest_missing", "B02", [("1_manifest","missing")]),
     ("B02_anchor_mismatch", "B02", [("1_manifest","pass"),("2_anchor","fail")]),
     ("B02_continuity_before_anchor_out_of_order", "B02",
      [("1_manifest","pass"),("4_continuity","pass")]),
     ("B04_all_steps_pass_synthetic", "B04", [(s,"pass") for s in b04]),
     ("B04_sentinel_shape_missing", "B04", [("1_sentinel_count","pass"),("2_sentinel_shape","missing")]),
     ("B04_body_before_shape_out_of_order", "B04",
      [("1_sentinel_count","pass"),("5_body","pass")]),
     ("B04_incomplete_stops_midway", "B04",
      [("1_sentinel_count","pass"),("2_sentinel_shape","pass"),("3_position","pass")]),
    ]

# ---- mutants: each must be detected (non-empty violation codes) ----
def mutants():
    valid = dict(valid_records())
    out = []
    def mut(name, src, **chg):
        rec = copy.deepcopy(valid[src]); rec.update(chg); out.append((name, rec))
    mut("M01_reject_missing_approver", "B01_reject_record", approver="")
    mut("M02_reject_missing_decided_at", "B03_reject_record", decided_at="")
    mut("M03_reject_carries_rule_change", "B01_reject_record", rule_change="drop_seq_out_of_order")
    mut("M04_reject_wrong_alternative", "B03_reject_record", alternative="same_idem_anyway")
    mut("M05_pending_missing_checklist", "B02_pending_record", evidence_checklist="")
    mut("M06_pending_conclusion_not_unverified", "B04_pending_record",
        missing_evidence_conclusion="assume_sentinel_adopt")
    mut("M07_pending_carries_rule_change", "B02_pending_record", rule_change="anchor_at_segment_start")
    mut("M08_adopt_missing_evidence_ref", "B02_adopt_conditional_rehearsal_not_applied", evidence_ref="")
    mut("M09_adopt_missing_manifest_anchor", "B02_adopt_conditional_rehearsal_not_applied",
        manifest_anchor_ref="")
    mut("M10_adopt_missing_sentinel_shape", "B04_adopt_conditional_rehearsal_not_applied",
        sentinel_shape_ref="")
    mut("M11_adopt_decided_before_evidence", "B02_adopt_conditional_rehearsal_not_applied",
        decided_at="2026-12-14T10:30:00+08:00")
    mut("M12_adopt_effective_before_decision", "B04_adopt_conditional_rehearsal_not_applied",
        effective_from="2026-12-14T00:00:00+08:00")
    mut("M13_adopt_scope_all_ledgers", "B02_adopt_conditional_rehearsal_not_applied",
        effective_scope="all_ledgers")
    mut("M14_adopt_missing_rollback", "B04_adopt_conditional_rehearsal_not_applied",
        rollback_condition="")
    mut("M15_reject_item_marked_adopt", "B01_reject_record", decision="adopt_conditional",
        evidence_ref="synthetic://x", evidence_completed_at="2026-12-14T09:00:00+08:00",
        effective_scope="audit_only", effective_from="2026-12-15T00:00:00+08:00",
        rule_change="drop_seq_out_of_order", rollback_condition="x")
    mut("M16_semantic_mismatch", "B02_pending_record", semantic="sentinel0")
    return out

# ---- closure conditions for the two reject items (checklist, synthetic) ----
CLOSURE = {
 "B01": ["reject_record_fields_complete","alternative_L01_documented_to_writer",
         "current_rule_seq_out_of_order_kept","reopen_only_with_reservation_credential"],
 "B03": ["reject_record_fields_complete","alternative_new_idem_ref_documented_to_writer",
         "current_rule_duplicate_append_idem_kept","reopen_only_with_writer_attempt_log_proof"],
}

print("CHECKLIST1497 items=4 reject=2(B01_reserved_seq,B03_retry_logged) pending=2(B02_rotation,B04_sentinel0) common_required=" + ",".join(COMMON_REQUIRED))
for dec, req in DECISION_REQUIRED.items():
    print(f"FIELDS1497 decision={dec} additionally_required={','.join(req)}")
for iid, it in ITEMS.items():
    extra = it.get("extra_evidence") or it.get("alternative")
    print(f"ITEM1497 {iid} semantic={it['semantic']} recommendation={it['recommendation']} key_field={extra}")

valid_ok = 0; valid_n = 0
for name, rec in valid_records():
    v = validate(rec); valid_n += 1; valid_ok += int(not v)
    print(f"VALID1497 {name} decision={rec['decision']} violations={','.join(v) or '-'} applied=0")

for iid, steps in EVIDENCE_ORDER.items():
    for step, fetch, crit in steps:
        print(f"EVIDENCE_ORDER1497 {iid} step={step} fetch_first={fetch} pass_criterion={crit} on_missing_or_fail=stop_conclusion_unverified_keep_current_rules")

ev_n = ev_complete = ev_unverified = 0
for name, iid, outcomes in evidence_scenarios():
    concl, codes, done = run_evidence(iid, outcomes); ev_n += 1
    ev_complete += int(concl.startswith("evidence_complete"))
    ev_unverified += int(concl.startswith("unverified"))
    print(f"EVIDENCE1497 {name} steps_done={done}/{len(EVIDENCE_ORDER[iid])} codes={','.join(codes) or '-'} conclusion={concl}")

for iid, conds in CLOSURE.items():
    print(f"CLOSURE1497 {iid} conditions={';'.join(conds)} closed_in_this_run=0_reason=no_real_approval_applied")

mut_n = mut_detected = 0
for name, rec in mutants():
    v = validate(rec); mut_n += 1; mut_detected += int(bool(v))
    print(f"MUTANT1497 {name} detected={int(bool(v))} violations={','.join(v) or '-'}")

trials = valid_n + ev_n + mut_n
print(f"SUMMARY1497 items=4 reject=2 pending=2 valid_records={valid_n} valid_ok={valid_ok} evidence_scenarios={ev_n} evidence_complete={ev_complete} evidence_unverified={ev_unverified} mutants={mut_n} mutants_detected={mut_detected} trials={trials} new_params=0 rules_adopted=0 approvals_applied=0 real_fetch=0 pick_n=0 orders=0")
print("NOTE1497 dry-run synthetic only; 12-14 real log unverified (not fetched), pending items stay unverified, reject items not closed by this run, no approval applied, no rule changed; no pass candidate.")
