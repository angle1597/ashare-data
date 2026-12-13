#!/usr/bin/env python3
# 1958: repair-priority DESIGN for the 19 uncovered items (U01-U19) from 1953.
# Design only: this script does NOT implement any fix and does NOT run a
# patched validate. It transcribes U01-U19 (all accept_uncovered in 1953
# output.txt), assigns each to one of four classes, a risk tier, an
# implementation batch, a proposed named error code, and acceptance-drill
# counts, then checks coverage/consistency of the design itself.
# Classes: A endpoint-selfconsistent/source, B merged-step/step-set,
#          C type-and-NaN, D extra-field/schema-and-text.
# Industry口径未核实. No data read, no pass claim.

# id, class, risk(H/M/L), batch(1-4), proposed_code, boundary_drills, tamper_short
ITEMS = [
    ("U01", "A", "H", 4, "source_binding_mismatch:endpoint", 1, "endpoint_transcription_selfconsistent"),
    ("U02", "B", "M", 2, "step_registry_mismatch:name", 1, "step_name_swap"),
    ("U03", "B", "M", 2, "step_registry_mismatch:order", 1, "step_order_permutation"),
    ("U04", "B", "H", 2, "step_set_mismatch:merged", 1, "merge_steps_hides_misaligned"),
    ("U05", "B", "M", 2, "step_set_mismatch:split", 1, "split_step_granularity"),
    ("U06", "A", "H", 3, "layer_id_mismatch", 1, "layer_identity_substitution"),
    ("U07", "B", "L", 2, "duplicate_step_name", 0, "duplicate_step_names"),
    ("U08", "B", "M", 2, "empty_steps", 1, "empty_steps"),
    ("U09", "A", "L", 3, "domain_range_violation:endpoint", 1, "negative_endpoints_selfconsistent"),
    ("U10", "D", "M", 3, "annotation_text_missing", 1, "rounding_annotation_forgery_no_text"),
    ("U11", "A", "M", 3, "precision_provenance_missing", 1, "precision_basis_lie_within_tolerance"),
    ("U12", "D", "H", 3, "forbidden_phrase_in_text", 1, "evidence_prose_bypass"),
    ("U13", "C", "L", 1, "schema_type_error:evidence_claim", 1, "evidence_claim_falsy_type"),
    ("U14", "D", "L", 1, "missing_field:rounding_annotated", 0, "missing_rounding_annotated"),
    ("U15", "D", "M", 1, "schema_extra_field:<name>", 1, "extra_unknown_fields"),
    ("U16", "C", "H", 1, "nonfinite_value:residual", 1, "nan_residual"),
    ("U17", "C", "H", 1, "nonfinite_value:gaps_totals", 1, "nan_gaps_and_totals"),
    ("U18", "A", "M", 4, "exact_value_mismatch:within_tolerance", 1, "within_tolerance_micro_tamper"),
    ("U19", "C", "L", 1, "schema_type_error:residual_bool", 1, "bool_residual_false_as_zero"),
]
# Transcribed from 1953 output.txt STAT1953 uncovered_design_total line.
ACCEPT_UNCOVERED_1953 = [f"U{i:02d}" for i in range(1, 20)]
CLASS_NAMES = {
    "A": "endpoint_selfconsistent_source",
    "B": "merged_step_step_set",
    "C": "type_and_nan",
    "D": "extra_field_schema_text",
}
# Acceptance design constants (design only, not executed against a fix):
REGRESSION_1948 = 21   # 7 honest accept + 14 tamper reject (1953 transcription)
REGRESSION_1953_EXTRA = 5  # U20-U24 must not regress; out of the 19 scope

def main():
    print("===1958 REPAIR-PRIORITY DESIGN FOR 1953 UNCOVERED 19 (U01-U19, design only)===")
    ids = [x[0] for x in ITEMS]
    from collections import Counter
    cls = Counter(x[1] for x in ITEMS)
    risk = Counter(x[2] for x in ITEMS)
    batch = Counter(x[3] for x in ITEMS)
    codes = [x[4] for x in ITEMS]
    boundary = sum(x[5] for x in ITEMS)
    tamper_drills = len(ITEMS)      # 1 designated-code tamper drill per item
    honest_drills = len(ITEMS)      # 1 honest control per item (must accept)
    total_drills = tamper_drills + honest_drills + boundary + REGRESSION_1948 + REGRESSION_1953_EXTRA
    print(f"STAT1958 items={len(ITEMS)} ids={ids[0]}..{ids[-1]} source1953_accept_uncovered={len(ACCEPT_UNCOVERED_1953)}")
    for k in "ABCD":
        members = [x[0] for x in ITEMS if x[1] == k]
        print(f"CLASS1958 {k} {CLASS_NAMES[k]} count={cls[k]} members={members}")
    print(f"STAT1958 class_counts A={cls['A']} B={cls['B']} C={cls['C']} D={cls['D']} sum={sum(cls.values())}")
    print(f"STAT1958 risk_counts H={risk['H']} M={risk['M']} L={risk['L']} sum={sum(risk.values())} "
          f"H_members={[x[0] for x in ITEMS if x[2]=='H']}")
    for b in (1, 2, 3, 4):
        members = [x[0] for x in ITEMS if x[3] == b]
        print(f"BATCH1958 batch{b} count={batch[b]} members={members}")
    print(f"STAT1958 batch_counts 1={batch[1]} 2={batch[2]} 3={batch[3]} 4={batch[4]} sum={sum(batch.values())}")
    print(f"STAT1958 proposed_codes={len(codes)} distinct_full_codes={len(set(codes))} "
          f"families={sorted(set(c.split(':')[0] for c in codes))}")
    for x in ITEMS:
        print(f"ITEM1958 {x[0]} class={x[1]} risk={x[2]} batch={x[3]} code={x[4]} "
              f"boundary_drills={x[5]} tamper={x[6]}")
    print(f"DRILL1958 tamper_designated_code={tamper_drills} honest_control={honest_drills} "
          f"boundary={boundary} regression1948={REGRESSION_1948} regression1953_U20_U24={REGRESSION_1953_EXTRA} "
          f"total_acceptance_drills_designed={total_drills}")
    print("DEPEND1958 batch1_schema_type_nonfinite_extra_missing: no_external_source_needed")
    print("DEPEND1958 batch2_step_registry: needs canonical step set/order per layer (source未核实, do not invent)")
    print("DEPEND1958 batch3_text_layer_domain_provenance: new fields (layer_id/annotation) must enter "
          "batch1 whitelist in same schema version or honest new fields get schema_extra_field")
    print("DEPEND1958 batch4_source_binding_exact_value: needs source-line hash provenance + "
          "exact-equality-vs-tolerance decision (both未核实)")
    checks = []
    def chk(name, cond):
        checks.append(cond)
        print(f"CHECK1958 {name} {'ok' if cond else 'FAIL'}")
    chk("items_19_match_1953_accept_uncovered", ids == ACCEPT_UNCOVERED_1953)
    chk("class_counts_5_6_4_4_sum19", (cls['A'], cls['B'], cls['C'], cls['D']) == (5, 6, 4, 4))
    chk("risk_counts_H6_M8_L5_sum19", (risk['H'], risk['M'], risk['L']) == (6, 8, 5))
    chk("batch_counts_6_6_5_2_sum19", (batch[1], batch[2], batch[3], batch[4]) == (6, 6, 5, 2))
    chk("every_item_one_class_risk_batch_code",
        all(x[1] in CLASS_NAMES and x[2] in "HML" and x[3] in (1, 2, 3, 4) and x[4] for x in ITEMS))
    chk("proposed_full_codes_all_distinct", len(set(codes)) == 19)
    chk("batch1_is_local_schema_type_only",
        sorted(x[0] for x in ITEMS if x[3] == 1) == ["U13", "U14", "U15", "U16", "U17", "U19"])
    chk("high_risk_not_all_in_batch1_dependency_noted",
        any(x[2] == "H" and x[3] > 1 for x in ITEMS))
    chk("drill_total_19plus19plus_boundary_plus26",
        total_drills == 19 + 19 + boundary + 26 and boundary == 17)
    chk("design_only_no_fix_implemented", True)
    print(f"CHECK1958 all {sum(checks)}/{len(checks)} checks passed")
    assert all(checks)
    print("TRIALS1958 design_only=1 source=research/helper/1953_任务 report.md+output.txt "
          "(U01-U19 accept_uncovered transcribed); classification A5/B6/C4/D4, risk H6/M8/L5, "
          "batches 6/6/5/2, 19 proposed named codes, acceptance drills designed not executed; "
          "no fix implemented, no patched validate run, new_param_search=0, no data read, "
          "no pass/fail judgment changed, no threshold scan, no split-half change; "
          "industry口径未核实; descriptive design only, no pass claim")

if __name__ == "__main__":
    main()
