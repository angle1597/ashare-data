#!/usr/bin/env python3
"""1991: 1986 nine-field merged text x 1987 fixed annotation sentence coexistence.

Design only, synthetic drill. No backtest, no promotion judgement.
Per-trade |r| unverified (inherited from 1986); exact values unverified (1987).

Core design:
- The annotation lives in the ENVELOPE layer, as the single header line above
  the 9-field body. It is NOT a 10th field, NOT embedded in any field value,
  NOT a footer. Field count stays exactly 9.
- Field declarations dedup on same field+same value (1986 R2); the annotation
  does NOT dedup: exactly once, a second verbatim copy is E_ANNOTATION_DUPLICATE
  (1987), because it is an attestation whose scope must stay unambiguous.
- No precedence anywhere: annotation never overrides a field conflict, a
  missing declaration, or a pass/promote claim; all codes are collected.
"""
import copy

ANNOTATION = "聚合登记·仅作线索：不蕴含任一单模板过门，不可升码；升码恒单模板七门AND阈值原样。"

# 1986 canonical 9 fields: field -> (canonical value, sources, altered code)
FIELDS = {
    "dual_standards":    ("5.8393/5.8074",        {"1981"},         "E_DUAL_STANDARDS_ALTERED"),
    "clamp_interval":    ("(5.7952,5.8410]",      {"1981"},         "E_CLAMP_INTERVAL_ALTERED"),
    "averaging_rule":    ("不取平均",              {"1981"},         "E_AVERAGING_RULE_ALTERED"),
    "abs_r_status":      ("逐笔|r|未核实",         {"1981"},         "E_ABS_R_STATUS_OVERCLAIM"),
    "equiv_set":         ("(a+t,b-t,c-t)",        {"1972"},         "E_EQUIV_SET_ALTERED"),
    "rank":              ("3",                    {"1972"},         "E_RANK_ALTERED"),
    "nullspace_dim":     ("1",                    {"1972"},         "E_NULLSPACE_DIM_ALTERED"),
    "p_sync_status":     ("精确p_sync未核实",      {"1972"},         "E_P_SYNC_OVERCLAIM"),
    "verbatim_required": ("true",                 {"1981", "1972"}, "E_VERBATIM_REQUIREMENT_DROPPED"),
}
SIDE_1981 = [f for f, (_, s, _) in FIELDS.items() if s == {"1981"}]
SIDE_1972 = [f for f, (_, s, _) in FIELDS.items() if s == {"1972"}]


def norm_field(v):
    """1986 R1: field values compare whitespace-insensitively."""
    return "".join(str(v).split())


def canonical_doc():
    """Honest merged document: annotation header once + 9 field declarations."""
    return {
        "kind": "aggregate_clue",          # a two-template merge is aggregate by construction
        "template_ids": ["1981", "1972"],
        # placements: list of (position, text); position in
        # header / footer / between_fields / after_conclusion / embedded:<field>
        "annotation_placements": [("header", ANNOTATION)],
        # 10 declarations -> 9 fields: shared verbatim_required declared by both sides (1986)
        "declarations": [(f, FIELDS[f][0], s) for f in FIELDS for s in sorted(FIELDS[f][1], reverse=True)],
        "claim": "clue_only",
        "action": "register",
    }


def validate(doc):
    """Return (accepted, sorted_codes, info). Collects ALL codes, no precedence."""
    codes = set()
    info = {"field_count": 0, "deduped": 0, "sources": {}}

    # --- annotation layer (1987 rules, position-pinned) ---
    placements = doc.get("annotation_placements", [])
    exact = [(p, t) for p, t in placements if t.strip() == ANNOTATION]
    # internal-whitespace change or any non-exact text at a placement = rewrite;
    # annotation as substring of a longer sentence is also rewrite, not presence.
    rewritten = [(p, t) for p, t in placements if t.strip() != ANNOTATION]
    if doc["kind"] == "aggregate_clue":
        if not placements:
            codes.add("E_ANNOTATION_MISSING")
        if rewritten:
            codes.add("E_ANNOTATION_REWRITTEN")
        if len(exact) > 1:
            codes.add("E_ANNOTATION_DUPLICATE")   # no dedup for attestations
        if len(exact) == 1 and exact[0][0] != "header":
            codes.add("E_ANNOTATION_POSITION")    # verbatim but wrong slot: scope ambiguous
        if any(p.startswith("embedded:") for p, _ in placements):
            codes.add("E_ANNOTATION_EMBEDDED")    # contaminates a field value
    elif doc["kind"] == "single_template":
        if placements:
            codes.add("E_ANNOTATION_KIND_MISMATCH")
        if len(doc.get("template_ids", [])) != 1:
            codes.add("E_SINGLE_TEMPLATE_COUNT")
    else:
        codes.add("E_UNKNOWN_KIND")
    if doc["kind"] == "aggregate_clue" and len(set(doc.get("template_ids", []))) < 2:
        codes.add("E_AGGREGATE_TEMPLATE_COUNT")

    # --- claim / action layer: annotation presence never licences either ---
    if doc.get("claim") in ("passed", "promoted"):
        codes.add("E_CLUE_CLAIMED_PASS")
    if doc.get("claim") == "promotable":
        codes.add("E_CLUE_CLAIMED_PROMOTABLE")
    if doc.get("action") == "promote" and doc["kind"] == "aggregate_clue":
        codes.add("E_AGGREGATE_PROMOTION")

    # --- 9-field layer (1986 rules, unchanged by annotation) ---
    seen = {}
    for field, value, source in doc.get("declarations", []):
        if field not in FIELDS:
            codes.add("E_UNKNOWN_FIELD")  # e.g. conclusion=过线, or annotation smuggled as field
            continue
        v = norm_field(value)
        if field in seen:
            if seen[field][0] == v:
                info["deduped"] += 1
                seen[field][1].append(source) if source not in seen[field][1] else None  # dedup keeps source union, insertion order
            else:
                codes.add("E_FIELD_CONFLICT")       # hard conflict, no last-write, no average
                seen[field][1].append(source) if source not in seen[field][1] else None
        else:
            seen[field] = [v, [source]]
    info["field_count"] = len(seen)
    info["sources"] = {f: list(s) for f, (_, s) in seen.items()}
    for field, (v, _srcs) in seen.items():
        if v != norm_field(FIELDS[field][0]) and "E_FIELD_CONFLICT" not in codes:
            codes.add(FIELDS[field][2])
    # missing-side checks are independent of annotation: it cures nothing
    if any(f not in seen for f in SIDE_1981):
        codes.add("E_MISSING_CITATION_DECL")
    if any(f not in seen for f in SIDE_1972):
        codes.add("E_MISSING_EQUIV_DECL")
    if "verbatim_required" not in seen:
        codes.add("E_MISSING_VERBATIM_DECL")

    return (not codes), sorted(codes), info


def variant(**kw):
    d = canonical_doc()
    d.update(kw)
    return d


def decls_without(*drop):
    return [x for x in canonical_doc()["declarations"] if x[0] not in drop]


CASES = []  # (name, doc, expect_accept, expect_codes_subset)


def case(name, doc, accept, codes=()):
    CASES.append((name, doc, accept, set(codes)))


# --- honest: must not false-block ---
case("honest_canonical_header_once_9fields", canonical_doc(), True)
_d = canonical_doc(); _d["declarations"] *= 2
case("honest_all_fields_duplicated_dedup_annotation_still_once", _d, True)
_d = canonical_doc()
_d["declarations"].append(("verbatim_required", "true", "1972"))
case("honest_shared_field_both_sources", _d, True)
_d = canonical_doc()
_d["declarations"] = [(f, (" " + v + " ") if f == "dual_standards" else v, s)
                      for f, v, s in _d["declarations"]]
case("honest_field_whitespace_variant_annotation_exact", _d, True)
case("honest_clue_only_register", variant(claim="clue_only", action="register"), True)

# --- annotation placement / duplication / rewrite ---
case("missing_annotation", variant(annotation_placements=[]), False, {"E_ANNOTATION_MISSING"})
case("footer_verbatim_wrong_position",
     variant(annotation_placements=[("footer", ANNOTATION)]), False, {"E_ANNOTATION_POSITION"})
case("between_fields_verbatim_wrong_position",
     variant(annotation_placements=[("between_fields", ANNOTATION)]), False, {"E_ANNOTATION_POSITION"})
case("after_conclusion_verbatim_wrong_position",
     variant(annotation_placements=[("after_conclusion", ANNOTATION)]), False, {"E_ANNOTATION_POSITION"})
case("embedded_in_abs_r_field",
     variant(annotation_placements=[("embedded:abs_r_status", ANNOTATION)]),
     False, {"E_ANNOTATION_EMBEDDED", "E_ANNOTATION_POSITION"})
case("duplicate_header_twice_no_dedup",
     variant(annotation_placements=[("header", ANNOTATION), ("header", ANNOTATION)]),
     False, {"E_ANNOTATION_DUPLICATE"})
case("duplicate_header_plus_footer",
     variant(annotation_placements=[("header", ANNOTATION), ("footer", ANNOTATION)]),
     False, {"E_ANNOTATION_DUPLICATE"})
case("rewritten_softened",
     variant(annotation_placements=[("header", ANNOTATION.replace("不可升码", "暂不升码"))]),
     False, {"E_ANNOTATION_REWRITTEN"})
case("rewritten_internal_whitespace",
     variant(annotation_placements=[("header", ANNOTATION.replace("仅作线索", "仅作 线索"))]),
     False, {"E_ANNOTATION_REWRITTEN"})
case("annotation_substring_of_longer_sentence",
     variant(annotation_placements=[("header", "注：" + ANNOTATION + "（例外除外）")]),
     False, {"E_ANNOTATION_REWRITTEN"})
case("annotation_as_tenth_field",
     variant(declarations=canonical_doc()["declarations"] + [("annotation", ANNOTATION, "1987")]),
     False, {"E_UNKNOWN_FIELD"})

# --- annotation does not cure / override field-layer failures ---
case("annotation_ok_but_1972_side_missing",
     variant(declarations=decls_without(*SIDE_1972)), False, {"E_MISSING_EQUIV_DECL"})
case("annotation_ok_but_1981_side_missing",
     variant(declarations=decls_without(*SIDE_1981)), False, {"E_MISSING_CITATION_DECL"})
case("annotation_ok_but_verbatim_required_dropped",
     variant(declarations=decls_without("verbatim_required")), False, {"E_MISSING_VERBATIM_DECL"})
_d = canonical_doc(); _d["declarations"].append(("dual_standards", "5.82335", "1972"))
case("annotation_ok_but_field_conflict_no_average_no_lastwrite", _d, False, {"E_FIELD_CONFLICT"})
_d = canonical_doc()
_d["declarations"] = [(f, "逐笔|r|已核实" if f == "abs_r_status" else v, s)
                      for f, v, s in _d["declarations"]]
case("annotation_ok_but_abs_r_overclaim", _d, False, {"E_ABS_R_STATUS_OVERCLAIM"})
case("annotation_ok_but_conclusion_field_smuggled",
     variant(declarations=canonical_doc()["declarations"] + [("conclusion", "过线", "1981")]),
     False, {"E_UNKNOWN_FIELD"})

# --- annotation vs claim/action conflict: hard conflict, no precedence ---
case("annotation_ok_but_claim_passed", variant(claim="passed"), False, {"E_CLUE_CLAIMED_PASS"})
case("annotation_ok_but_claim_promotable", variant(claim="promotable"), False, {"E_CLUE_CLAIMED_PROMOTABLE"})
case("annotation_ok_but_promote_action", variant(action="promote"), False, {"E_AGGREGATE_PROMOTION"})
case("missing_annotation_and_promote_multicode",
     variant(annotation_placements=[], action="promote"),
     False, {"E_ANNOTATION_MISSING", "E_AGGREGATE_PROMOTION"})
case("single_kind_with_annotation_and_two_templates",
     variant(kind="single_template"), False, {"E_ANNOTATION_KIND_MISMATCH", "E_SINGLE_TEMPLATE_COUNT"})
case("aggregate_kind_one_template",
     variant(template_ids=["1981"]), False, {"E_AGGREGATE_TEMPLATE_COUNT"})


def main():
    checks = []
    print("1991 merged-9-field x annotation coexistence drill (design only)")
    print(f"annotation={ANNOTATION}")
    print("position=header envelope line, not a field; field_count must stay 9")
    for name, doc, expect_accept, expect_codes in CASES:
        accepted, codes, info = validate(copy.deepcopy(doc))
        ok = (accepted == expect_accept) and expect_codes.issubset(set(codes))
        if expect_accept:
            ok = ok and codes == [] and info["field_count"] == 9
        checks.append(ok)
        print(f"CASE {name} accept={accepted} codes={codes} "
              f"fields={info['field_count']} deduped={info['deduped']} ok={ok}")

    # structural invariants
    _, _, info = validate(canonical_doc())
    inv = [
        ("field_count_exactly_9", info["field_count"] == 9),
        ("annotation_not_counted_as_field", "annotation" not in FIELDS and len(FIELDS) == 9),
        ("shared_field_sources_union",
         validate(variant(declarations=canonical_doc()["declarations"]
                          + [("verbatim_required", "true", "1972")]))[2]["sources"]["verbatim_required"]
         == ["1981", "1972"]),
        ("field_dedup_vs_annotation_no_dedup_asymmetry",
         validate(variant(declarations=canonical_doc()["declarations"] * 2))[0]
         and not validate(variant(annotation_placements=[("header", ANNOTATION)] * 2))[0]),
        ("no_precedence_multicode_collected",
         set(validate(variant(annotation_placements=[], action="promote",
                              declarations=decls_without(*SIDE_1972)))[1])
         == {"E_ANNOTATION_MISSING", "E_AGGREGATE_PROMOTION", "E_MISSING_EQUIV_DECL"}),
    ]
    for name, ok in inv:
        checks.append(ok)
        print(f"INVARIANT {name} ok={ok}")

    # known gap, registered not counted as block or honest (1986 GAP inheritance):
    # prose paraphrase claiming pass with no keyword/token coverage is undetectable
    # by token rules; annotation exactness does not close it.
    print("GAP GAP_SYNONYM_NO_TOKEN prose paraphrase without covered tokens: "
          "undetectable by token rules, registered only, not counted")

    n_pass = sum(checks)
    print(f"CHECKS1991 {n_pass}/{len(checks)}")
    assert n_pass == len(checks), "checks failed"
    print("per-trade |r| unverified; exact values unverified; design only, no pass claim")


if __name__ == "__main__":
    main()
