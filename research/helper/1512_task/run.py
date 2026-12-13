#!/usr/bin/env python3
"""1512 dry-run drill: pre-implementation checklist for the 1507 pending patch.

Inherited 10 forbidden fields (1507 output.txt CHECK1507 line, verbatim set):
effective_from, approver, decided_at, evidence_ref, effective_scope,
rule_change, rollback_condition, evidence_completed_at,
manifest_anchor_ref, sentinel_shape_ref.

Dry run only: simulates checklist state transitions on synthetic records.
No real fetch, no implementation, no production file is touched.
"""
# (field, source role per 1507 report.md, implementation step)
# Order: direct leak fields first (U03/U04, U11), then U12 adopt-field pack,
# then manifest_anchor_ref, rule_change last (already checked by original
# validate in 1502/1507; patch entry is retain-and-verify only).
PLAN = [
    ("effective_from", "leak_U03_U04", 1),
    ("approver", "leak_U11", 2),
    ("decided_at", "leak_U11", 3),
    ("evidence_ref", "leak_U12_pack", 4),
    ("evidence_completed_at", "leak_U12_pack", 5),
    ("effective_scope", "leak_U12_pack", 6),
    ("rollback_condition", "leak_U12_pack", 7),
    ("sentinel_shape_ref", "leak_U12_pack", 8),
    ("manifest_anchor_ref", "B02_adopt_exclusive", 9),
    ("rule_change", "already_checked_by_original_retain_only", 10),
]
FIELDS = [f for f, _, _ in PLAN]
ITEMS = ["B02", "B04"]  # pending items per 1507
# Inherited 1507 SUMMARY1507 gate values (preconditions, not re-measured here)
GATE_1507 = dict(baseline=16, baseline_fp_patched=0,
                 unapproved_detected_patched=15, unapproved_cases=15,
                 leak4_detected_patched=4, isolation_detected_patched=20,
                 empty_absent_fp_patched=0, forbidden_fields=10)


def monitoring_counters(field):
    """Proposed false-positive monitoring counters (dry-run proposal only,
    mechanically derived from the field name; not claimed to exist)."""
    return [
        f"hits_pending_must_not_carry_{field}",
        f"fp_pending_empty_or_absent_{field}",
        f"fp_nonpending_carries_{field}",
        f"alert_fp_gt0_{field}",
    ]


def checklist_entry(field, role, step):
    return {
        "field": field,
        "role": role,
        "impl_step": step,
        "violation_code": f"pending_must_not_carry_{field}",
        "impl_action": f"add_{field}_to_pending_forbidden_tuple",
        "impl_verify": f"isolation_B02_B04_pending_only_{field}_detected_2of2",
        "rollback_action": f"remove_{field}_from_pending_forbidden_tuple",
        "rollback_verify": f"isolation_{field}_reopens_unless_original_covers",
        "monitoring": monitoring_counters(field),
    }


def patch_violations(rec, active):
    """1507 patch semantics: only decision==pending_evidence, nonempty only."""
    if rec.get("decision") != "pending_evidence":
        return []
    return [f"pending_must_not_carry_{f}" for f in FIELDS
            if f in active and rec.get(f)]


def orig_detects_isolation(field):
    # Per 1507 ISOLATION lines: original validate already detects
    # rule_change isolation (2/2); the other 9 fields 0/2.
    return field == "rule_change"


def isolation_detected(active):
    n = 0
    for f in FIELDS:
        if f in active or orig_detects_isolation(f):
            n += len(ITEMS)
    return n


def completeness_errors(entries):
    errs = []
    seen = [e["field"] for e in entries]
    if len(seen) != len(set(seen)):
        errs.append("duplicate_field")
    for e in entries:
        for key in ("impl_action", "impl_verify", "rollback_action",
                    "rollback_verify", "violation_code"):
            if not e.get(key):
                errs.append(f"missing_{key}_{e['field']}")
        if len(e.get("monitoring", [])) != 4:
            errs.append(f"monitoring_count_ne4_{e['field']}")
    steps = sorted(e["impl_step"] for e in entries)
    if steps != list(range(1, len(entries) + 1)):
        errs.append("impl_steps_not_1_to_n")
    return errs


def main():
    entries = [checklist_entry(f, r, s) for f, r, s in PLAN]
    assert len(FIELDS) == 10 and len(set(FIELDS)) == 10
    assert completeness_errors(entries) == []
    print("CHECK1512 fields=10 unique=10 source=1507_CHECK1507_line "
          "dry_run_only=1 real_fetch=0 implemented=0 production_touched=0")
    print("PRE1512 gate_from_1507 " + " ".join(
        f"{k}={v}" for k, v in GATE_1507.items()) +
        " preconditions=snapshot_original_validate,record_baseline_fp,"
        "confirm_pending_scope_only,confirm_rollback_owner "
        "abort_if=any_fp_gt0_or_isolation_below_expected_or_missing_counter")
    for e in entries:
        print(f"FIELD1512 step={e['impl_step']} field={e['field']} "
              f"role={e['role']} violation={e['violation_code']} "
              f"impl={e['impl_action']} verify={e['impl_verify']} "
              f"rollback={e['rollback_action']} "
              f"rollback_verify={e['rollback_verify']} "
              f"monitoring={','.join(e['monitoring'])}")

    # Implementation drill: activate one field per step, in plan order.
    active = set()
    impl_ok = 0
    print(f"IMPL1512 step=0 active=0 isolation_detected="
          f"{isolation_detected(active)}/20 note=original_covers_rule_change_only")
    for e in entries:
        active.add(e["field"])
        det = isolation_detected(active)
        # synthetic scope checks at this state, for this field
        hits = sum(1 for it in ITEMS if patch_violations(
            {"decision": "pending_evidence", e["field"]: "x"}, active))
        fp_empty = sum(1 for it in ITEMS for v in ("", None)
                       if patch_violations(
                           {"decision": "pending_evidence",
                            e["field"]: v}, active))
        fp_nonpending = sum(1 for it in ITEMS if patch_violations(
            {"decision": "adopt_conditional", e["field"]: "x"}, active))
        ok = (hits == 2 and fp_empty == 0 and fp_nonpending == 0)
        impl_ok += ok
        print(f"IMPL1512 step={e['impl_step']} add={e['field']} "
              f"active={len(active)} isolation_detected={det}/20 "
              f"field_hits={hits}/2 fp_empty_absent={fp_empty}/4 "
              f"fp_nonpending={fp_nonpending}/2 step_ok={int(ok)}")
    assert len(active) == 10 and isolation_detected(active) == 20
    assert impl_ok == 10

    # False-positive monitoring drill at full activation.
    mon_total = 0
    mon_names = []
    scope_cases = 0
    for e in entries:
        f = e["field"]
        hits = sum(1 for _ in ITEMS if patch_violations(
            {"decision": "pending_evidence", f: "x"}, active))
        fp_empty = sum(1 for _ in ITEMS for v in ("", None)
                       if patch_violations(
                           {"decision": "pending_evidence", f: v}, active))
        fp_nonpending = sum(1 for _ in ITEMS if patch_violations(
            {"decision": "adopt_conditional", f: "x"}, active))
        scope_cases += 2 + 4 + 2
        counters = e["monitoring"]
        mon_total += len(counters)
        mon_names += counters
        alert = int(fp_empty > 0 or fp_nonpending > 0)
        assert hits == 2 and fp_empty == 0 and fp_nonpending == 0
        assert alert == 0
        print(f"MONITOR1512 field={f} counters={len(counters)} "
              f"hits_pending_must_not_carry_{f}={hits} "
              f"fp_pending_empty_or_absent_{f}={fp_empty} "
              f"fp_nonpending_carries_{f}={fp_nonpending} "
              f"alert_fp_gt0_{f}={alert}")
    assert mon_total == 40 and len(set(mon_names)) == 40
    assert scope_cases == 80

    # Rollback drill: reverse order; rule_change removal does not reopen
    # detection because the original validate already covers it (1507).
    rollback_ok = 0
    for e in reversed(entries):
        active.discard(e["field"])
        det = isolation_detected(active)
        reopened = 0 if orig_detects_isolation(e["field"]) else 2
        ok = det == 20 - 2 * (10 - len(active)) + (2 if "rule_change" not in active else 0)
        rollback_ok += ok
        print(f"ROLLBACK1512 remove={e['field']} active={len(active)} "
              f"isolation_detected={det}/20 reopened_cases={reopened} "
              f"note={'original_still_covers' if reopened == 0 else 'leak_reopens_until_reapplied'} "
              f"step_ok={int(ok)}")
    assert len(active) == 0 and isolation_detected(active) == 2
    assert rollback_ok == 10

    # Negative completeness drills: omit impl / rollback / one monitoring
    # counter per field on a copy; checker must flag every omission.
    neg_trials = neg_detected = 0
    for i, e in enumerate(entries):
        for key in ("impl_action", "rollback_action"):
            broken = [dict(x) for x in entries]
            broken[i][key] = ""
            neg_trials += 1
            neg_detected += bool(completeness_errors(broken))
        broken = [dict(x) for x in entries]
        broken[i]["monitoring"] = broken[i]["monitoring"][:3]
        neg_trials += 1
        neg_detected += bool(completeness_errors(broken))
    assert neg_trials == 30 and neg_detected == 30
    print(f"NEG1512 omission_trials={neg_trials} "
          f"omission_detected={neg_detected} "
          f"kinds=impl_action,rollback_action,monitoring_counter")

    print("SUMMARY1512 fields=10 impl_steps=10 impl_ok=10 "
          "rollback_steps=10 rollback_ok=10 monitoring_counters=40 "
          "monitoring_unique=40 scope_cases=80 hits=20 fp_empty_absent=0 "
          "fp_nonpending=0 alerts=0 isolation_start=2 isolation_full=20 "
          "isolation_after_full_rollback=2 omission_trials=30 "
          "omission_detected=30 new_params=0 real_fetch=0 implemented=0 "
          "production_touched=0 approvals_applied=0 rules_adopted=0 "
          "pick_n=0 orders=0")
    print("NOTE1512 dry-run checklist drill only; patch not implemented, "
          "12-14 real log unverified (not fetched); monitoring counter "
          "names are a mechanical proposal, not existing fields; "
          "no pass candidate.")


if __name__ == "__main__":
    main()
