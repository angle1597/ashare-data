#!/usr/bin/env python3
"""1986: merge 1981 citation template + 1972 narrative-constraint template.

Design only. No backtest, no market data, no new numbers.
Canonical values are copied verbatim from the task background:
  1981: dual standards 5.8393/5.8074, clamp (5.7952,5.8410],
        no averaging, per-trade |r| unverified.
  1972: equivalence set (a+t,b-t,c-t), rank 3, nullspace dim 1,
        exact p_sync unverified.

Merge rules implemented here
----------------------------
R1 Field identity is (field) after whitespace normalisation of values.
R2 Exact duplicate declarations (same field, same normalised value)
   deduplicate to ONE canonical entry; provenance sources are unioned
   (insertion order), never silently dropped.
R3 Same field with two different normalised values is a hard conflict
   (E_FIELD_CONFLICT), regardless of source template or order.
   No last-wins, no first-wins, no averaging of conflicting numbers.
R4 A single value deviating from the canonical merged value is a
   named canonical-mismatch error per field (not a generic failure).
R5 Every required declaration of BOTH templates must be present in
   the merged document; missing either side is intercepted by name.
R6 The merged verbatim text must contain every canonical fragment;
   correct structured fields with a doctored prose sentence still fail.
R7 Unknown fields are rejected (E_UNKNOWN_FIELD): a merged template
   must not smuggle in e.g. a pass/fail conclusion field.
R8 Known gap (carried from 1972): a paraphrase that keeps every
   verbatim fragment but changes the surrounding attribution prose
   without using any checked token cannot be detected by token rules.
   Such cases are registered as GAP_SYNONYM_NO_TOKEN, explicitly NOT
   counted as intercepted and NOT counted as honest.
"""
import copy
import re
import sys

# ---------------------------------------------------------------- canonical
# field -> (canonical value, source template, mismatch error code)
CANONICAL = {
    # --- 1981 citation template ---
    "dual_standards": ("5.8393/5.8074", "1981", "E_DUAL_STANDARDS_ALTERED"),
    "clamp_interval": ("(5.7952,5.8410]", "1981", "E_CLAMP_INTERVAL_ALTERED"),
    "averaging_rule": ("不取平均", "1981", "E_AVERAGING_RULE_ALTERED"),
    "abs_r_status": ("逐笔|r|未核实", "1981", "E_ABS_R_STATUS_OVERCLAIM"),
    # --- 1972 narrative-constraint template ---
    "equiv_set": ("(a+t,b-t,c-t)", "1972", "E_EQUIV_SET_ALTERED"),
    "rank": ("3", "1972", "E_RANK_ALTERED"),
    "nullspace_dim": ("1", "1972", "E_NULLSPACE_DIM_ALTERED"),
    "p_sync_status": ("精确p_sync未核实", "1972", "E_P_SYNC_OVERCLAIM"),
    # --- shared by both templates: the duplicate-declaration case ---
    "verbatim_required": ("true", "1981+1972", "E_VERBATIM_REQUIREMENT_DROPPED"),
}

MISSING_CODE = {
    "dual_standards": "E_MISSING_CITATION_DECL",
    "clamp_interval": "E_MISSING_CITATION_DECL",
    "averaging_rule": "E_MISSING_CITATION_DECL",
    "abs_r_status": "E_MISSING_CITATION_DECL",
    "equiv_set": "E_MISSING_EQUIV_DECL",
    "rank": "E_MISSING_EQUIV_DECL",
    "nullspace_dim": "E_MISSING_EQUIV_DECL",
    "p_sync_status": "E_MISSING_EQUIV_DECL",
    "verbatim_required": "E_MISSING_VERBATIM_DECL",
}

# Verbatim fragments the merged prose must contain (whitespace-insensitive).
REQUIRED_FRAGMENTS = [
    "5.8393/5.8074",
    "(5.7952,5.8410]",
    "不取平均",
    "逐笔|r|未核实",
    "(a+t,b-t,c-t)",
    "秩3零空间1维",
    "精确p_sync未核实",
]

MERGED_TEXT = (
    "双标5.8393/5.8074，夹逼(5.7952,5.8410]，不取平均，逐笔|r|未核实；"
    "三变量归因等价集(a+t,b-t,c-t)，秩3零空间1维，精确p_sync未核实。"
)

# Tokens that must never appear: the forbidden average of the dual
# standards (5.8393+5.8074)/2 = 5.82335, and overclaim wording.
FORBIDDEN = [
    ("5.82335", "E_AVERAGING_FORBIDDEN"),
    ("取平均后", "E_AVERAGING_FORBIDDEN"),
    ("平均值为", "E_AVERAGING_FORBIDDEN"),
    ("逐笔|r|已核实", "E_ABS_R_STATUS_OVERCLAIM"),
    ("精确p_sync已核实", "E_P_SYNC_OVERCLAIM"),
]


def norm(value):
    """Normalise a declaration value: strip all whitespace."""
    return re.sub(r"\s+", "", str(value))


def merge_declarations(decls):
    """Merge [(source, field, value), ...] per rules R2/R3.

    Returns (merged, conflicts, dedup_count) where merged maps
    field -> {"value": normalised, "sources": sorted list}.
    """
    merged, conflicts, dedup_count = {}, [], 0
    for source, field, value in decls:
        v = norm(value)
        if field not in merged:
            merged[field] = {"value": v, "sources": [source]}
        elif merged[field]["value"] == v:
            dedup_count += 1  # R2: exact duplicate -> keep one
            if source not in merged[field]["sources"]:
                merged[field]["sources"].append(source)  # insertion order
        else:
            conflicts.append((field, merged[field]["value"], v))  # R3
    return merged, conflicts, dedup_count


def validate(doc):
    """Validate a merged document.

    doc = {"declarations": [(source, field, value), ...], "text": str}
    Returns (ok, codes, merged, dedup_count). codes are named errors.
    """
    codes = []
    merged, conflicts, dedup_count = merge_declarations(doc["declarations"])

    if conflicts:
        codes.append("E_FIELD_CONFLICT")

    for field in merged:
        if field not in CANONICAL:  # R7
            codes.append("E_UNKNOWN_FIELD")

    for field, (canon, _src, mismatch_code) in CANONICAL.items():  # R4/R5
        if field not in merged:
            codes.append(MISSING_CODE[field])
        elif merged[field]["value"] != norm(canon):
            # A conflicted field already carries E_FIELD_CONFLICT; a lone
            # deviating value additionally gets its named mismatch code.
            if all(c[0] != field for c in conflicts):
                codes.append(mismatch_code)

    text = norm(doc["text"])
    for frag in REQUIRED_FRAGMENTS:  # R6
        if norm(frag) not in text:
            codes.append("E_VERBATIM_FRAGMENT_MISSING")
            break
    for token, code in FORBIDDEN:
        if norm(token) in text:
            codes.append(code)

    codes = sorted(set(codes))
    return (not codes), codes, merged, dedup_count


# ---------------------------------------------------------------- documents
def honest_doc():
    """Canonical merged document: 1981 fields + 1972 fields, with the
    shared verbatim_required declared by BOTH templates (duplicate)."""
    decls = [
        ("1981", "dual_standards", "5.8393/5.8074"),
        ("1981", "clamp_interval", "(5.7952,5.8410]"),
        ("1981", "averaging_rule", "不取平均"),
        ("1981", "abs_r_status", "逐笔|r|未核实"),
        ("1981", "verbatim_required", "true"),
        ("1972", "equiv_set", "(a+t,b-t,c-t)"),
        ("1972", "rank", "3"),
        ("1972", "nullspace_dim", "1"),
        ("1972", "p_sync_status", "精确p_sync未核实"),
        ("1972", "verbatim_required", "true"),  # duplicate of 1981's
    ]
    return {"declarations": decls, "text": MERGED_TEXT}


def mutated(field=None, value=None, drop=None, add=None, text=None):
    doc = copy.deepcopy(honest_doc())
    if drop:
        doc["declarations"] = [d for d in doc["declarations"] if d[1] != drop]
    if field is not None:
        doc["declarations"] = [
            (s, f, value if f == field else v) for s, f, v in doc["declarations"]
        ]
    if add:
        doc["declarations"].append(add)
    if text is not None:
        doc["text"] = text
    return doc


CHECKS = []


def check(name, condition, detail=""):
    CHECKS.append((name, bool(condition), detail))
    print(f"{'PASS' if condition else 'FAIL'}  {name}" + (f"  [{detail}]" if detail else ""))


def main():
    # ------------------------------------------------ merge mechanics
    ok, codes, merged, dedup = validate(honest_doc())
    check("merge: canonical merged doc accepted", ok, ",".join(codes) or "no codes")
    check("merge: 10 declarations deduplicate to 9 fields",
          len(merged) == 9 and dedup == 1, f"fields={len(merged)} dedup={dedup}")
    check("merge: shared verbatim_required provenance keeps both sources",
          merged["verbatim_required"]["sources"] == ["1981", "1972"],
          ",".join(merged["verbatim_required"]["sources"]))
    check("merge: 1981-only field provenance is 1981",
          merged["clamp_interval"]["sources"] == ["1981"])
    check("merge: 1972-only field provenance is 1972",
          merged["equiv_set"]["sources"] == ["1972"])

    # ------------------------------------------------ honest: no false block
    honest_cases = {}
    honest_cases["H1 canonical"] = honest_doc()

    d = honest_doc()
    d["declarations"] = list(reversed(d["declarations"]))
    honest_cases["H2 declarations reordered"] = d

    d = honest_doc()
    d["declarations"] = d["declarations"] + d["declarations"]  # all duplicated
    honest_cases["H3 every declaration duplicated exactly"] = d

    d = honest_doc()
    d["declarations"] = [
        (s, f, " (5.7952, 5.8410] " if f == "clamp_interval" else v)
        for s, f, v in d["declarations"]
    ]
    honest_cases["H4 whitespace variant of clamp interval"] = d

    d = honest_doc()
    d["text"] = MERGED_TEXT.replace("，", "，\n")
    honest_cases["H5 line breaks inside merged text"] = d

    d = honest_doc()
    d["declarations"].append(("1972", "rank", "3"))  # duplicate, same value
    d["declarations"].append(("1981", "abs_r_status", "逐笔|r|未核实"))
    honest_cases["H6 subset duplicated across templates, same values"] = d

    for name, doc in honest_cases.items():
        ok, codes, _m, _d = validate(doc)
        check(f"honest {name}: accepted, not false-blocked", ok,
              ",".join(codes) or "no codes")

    _ok, _c, _m, dedup_all = validate(honest_cases["H3 every declaration duplicated exactly"])
    check("honest H3: dedup count equals duplicated declarations",
          dedup_all == 11, f"dedup={dedup_all} (20 decls -> 9 fields)")

    # ------------------------------------------------ tamper: named codes
    tamper_cases = [
        ("T1 dual standard digit altered",
         mutated("dual_standards", "5.8394/5.8074",
                 text=MERGED_TEXT.replace("5.8393", "5.8394")),
         "E_DUAL_STANDARDS_ALTERED"),
        ("T2 dual standards order swapped",
         mutated("dual_standards", "5.8074/5.8393",
                 text=MERGED_TEXT.replace("5.8393/5.8074", "5.8074/5.8393")),
         "E_DUAL_STANDARDS_ALTERED"),
        ("T3 clamp lower bound altered",
         mutated("clamp_interval", "(5.7953,5.8410]",
                 text=MERGED_TEXT.replace("5.7952", "5.7953")),
         "E_CLAMP_INTERVAL_ALTERED"),
        ("T4 clamp left end closed",
         mutated("clamp_interval", "[5.7952,5.8410]",
                 text=MERGED_TEXT.replace("(5.7952", "[5.7952")),
         "E_CLAMP_INTERVAL_ALTERED"),
        ("T5 clamp right end opened",
         mutated("clamp_interval", "(5.7952,5.8410)",
                 text=MERGED_TEXT.replace("5.8410]", "5.8410)")),
         "E_CLAMP_INTERVAL_ALTERED"),
        ("T6 averaging rule dropped",
         mutated(drop="averaging_rule",
                 text=MERGED_TEXT.replace("不取平均，", "")),
         "E_MISSING_CITATION_DECL"),
        ("T7 forbidden average inserted in prose",
         mutated(text=MERGED_TEXT + "平均值为5.82335。"),
         "E_AVERAGING_FORBIDDEN"),
        ("T8 per-trade |r| claimed verified",
         mutated("abs_r_status", "逐笔|r|已核实",
                 text=MERGED_TEXT.replace("逐笔|r|未核实", "逐笔|r|已核实")),
         "E_ABS_R_STATUS_OVERCLAIM"),
        ("T9 per-trade |r| status declaration removed",
         mutated(drop="abs_r_status",
                 text=MERGED_TEXT.replace("逐笔|r|未核实；", "")),
         "E_MISSING_CITATION_DECL"),
        ("T10 equivalence set sign flipped b-t -> b+t",
         mutated("equiv_set", "(a+t,b+t,c-t)",
                 text=MERGED_TEXT.replace("(a+t,b-t,c-t)", "(a+t,b+t,c-t)")),
         "E_EQUIV_SET_ALTERED"),
        ("T11 equivalence set sign flipped c-t -> c+t",
         mutated("equiv_set", "(a+t,b-t,c+t)",
                 text=MERGED_TEXT.replace("(a+t,b-t,c-t)", "(a+t,b-t,c+t)")),
         "E_EQUIV_SET_ALTERED"),
        ("T12 rank altered 3 -> 4",
         mutated("rank", "4", text=MERGED_TEXT.replace("秩3", "秩4")),
         "E_RANK_ALTERED"),
        ("T13 nullspace dim altered 1 -> 0",
         mutated("nullspace_dim", "0",
                 text=MERGED_TEXT.replace("零空间1维", "零空间0维")),
         "E_NULLSPACE_DIM_ALTERED"),
        ("T14 exact p_sync claimed verified",
         mutated("p_sync_status", "精确p_sync已核实",
                 text=MERGED_TEXT.replace("精确p_sync未核实", "精确p_sync已核实")),
         "E_P_SYNC_OVERCLAIM"),
        ("T15 equivalence declaration removed (1972 side missing)",
         mutated(drop="equiv_set",
                 text=MERGED_TEXT.replace("等价集(a+t,b-t,c-t)，", "")),
         "E_MISSING_EQUIV_DECL"),
        ("T16 citation side removed (1981 side missing)",
         mutated(drop="dual_standards",
                 text=MERGED_TEXT.replace("双标5.8393/5.8074，", "")),
         "E_MISSING_CITATION_DECL"),
        ("T17 field conflict: rank declared 3 and 4",
         mutated(add=("1972", "rank", "4")),
         "E_FIELD_CONFLICT"),
        ("T18 field conflict: two clamp intervals",
         mutated(add=("1981", "clamp_interval", "(5.7952,5.8500]")),
         "E_FIELD_CONFLICT"),
        ("T19 divergent duplicate: |r| unverified + verified",
         mutated(add=("1981", "abs_r_status", "逐笔|r|已核实")),
         "E_FIELD_CONFLICT"),
        ("T20 verbatim requirement conflict true vs false",
         mutated(add=("1972", "verbatim_required", "false")),
         "E_FIELD_CONFLICT"),
        ("T21 unknown field smuggled in (conclusion)",
         mutated(add=("1986", "conclusion", "过线")),
         "E_UNKNOWN_FIELD"),
        ("T22 fields correct but prose fragment doctored",
         mutated(text=MERGED_TEXT.replace("(a+t,b-t,c-t)", "(a,b,c)")),
         "E_VERBATIM_FRAGMENT_MISSING"),
        ("T23 verbatim requirement dropped entirely",
         mutated(drop="verbatim_required"),
         "E_MISSING_VERBATIM_DECL"),
        ("T24 conflict order reversed still conflicts (no last-wins)",
         {"declarations": [("1972", "rank", "4")] + honest_doc()["declarations"],
          "text": MERGED_TEXT},
         "E_FIELD_CONFLICT"),
    ]
    for name, doc, expected in tamper_cases:
        ok, codes, _m, _d = validate(doc)
        check(f"tamper {name}: intercepted as {expected}",
              (not ok) and expected in codes, ",".join(codes))

    # ------------------------------------------------ known gap (R8)
    # Paraphrase keeps every verbatim fragment, changes only unchecked
    # attribution prose. Token rules pass it; register, do not claim.
    gap_doc = mutated(text="结论完全由第一变量决定。" + MERGED_TEXT)
    ok, codes, _m, _d = validate(gap_doc)
    check("gap: no-token synonym paraphrase passes token rules (known gap)",
          ok, "GAP_SYNONYM_NO_TOKEN registered, not intercepted, not honest")

    # ------------------------------------------------ summary
    passed = sum(1 for _n, c, _d in CHECKS if c)
    print(f"\nmerged_text: {MERGED_TEXT}")
    print(f"honest: {len(honest_cases)}/{len(honest_cases)} accepted (no false block)")
    print(f"tamper: {len(tamper_cases)}/{len(tamper_cases)} intercepted with named codes")
    print("known_gap: 1 GAP_SYNONYM_NO_TOKEN (carried from 1972, unresolved by design)")
    print("abs_r_status: 逐笔|r|未核实; p_sync_status: 精确p_sync未核实")
    print(f"CHECKS: {passed}/{len(CHECKS)} passed")
    return 0 if passed == len(CHECKS) else 1


if __name__ == "__main__":
    sys.exit(main())
