#!/usr/bin/env python3
"""1987: fixed annotation for aggregate-clue registration + promotion block drill.

Design only. No backtest, no threshold definition: the seven gates (G1..G7)
arrive as booleans judged elsewhere (1973 seven-gate AND, per 1977);
this module only enforces labelling and who may be promoted.
Exact figures from 1982 are unverified and are not used here.
"""

FIXED_ANNOTATION = (
    "聚合登记·仅作线索：不蕴含任一单模板过门，不可升码；"
    "升码恒单模板七门AND阈值原样。"
)

GATES = ("G1", "G2", "G3", "G4", "G5", "G6", "G7")
KINDS = ("aggregate_clue", "single_template")
ACTIONS = ("register", "promote")
CLAIMS = ("clue_only", "observation", "passed", "promotable", "promoted")

# Affirmative wordings that turn a clue into a pass / promotable claim.
# Negated forms are stripped first so honest notes are not false-blocked.
NEGATED = (
    "未曾过线", "未过线", "不过线", "非过线",
    "未曾过门", "未过门", "不过门", "非过门",
    "不可升码", "不能升码", "未升码", "不升码", "非升码",
)
PASS_PHRASES = ("已过线", "过线候选", "过线", "已过门", "七门全过", "通过七门", "过门")
PROMOTABLE_PHRASES = ("可升码", "升码候选", "准予升码", "已升码", "升码")


def _note_claim_codes(note):
    """Scan free text outside the fixed annotation for affirmative claims."""
    text = (note or "").replace(FIXED_ANNOTATION, "")
    for neg in NEGATED:
        text = text.replace(neg, "")
    codes = []
    if any(p in text for p in PASS_PHRASES):
        codes.append("E_CLUE_CLAIMED_PASS")
    if any(p in text for p in PROMOTABLE_PHRASES):
        codes.append("E_CLUE_CLAIMED_PROMOTABLE")
    return codes


def validate(record):
    """Return a list of named error codes; empty list means accepted."""
    kind = record.get("kind")
    action = record.get("action", "register")
    claim = record.get("claim", "clue_only")
    annotation = record.get("annotation")
    template_ids = record.get("template_ids") or []
    gates = record.get("gates") or {}

    if kind not in KINDS:
        return ["E_UNKNOWN_KIND"]
    errors = []
    if action not in ACTIONS:
        errors.append("E_UNKNOWN_ACTION")
    if claim not in CLAIMS:
        errors.append("E_UNKNOWN_CLAIM")

    if kind == "aggregate_clue":
        if len(set(template_ids)) < 2:
            errors.append("E_AGGREGATE_TEMPLATE_COUNT")
        # Fixed annotation: exact, whole-field, exactly once.
        if annotation is None or not str(annotation).strip():
            errors.append("E_ANNOTATION_MISSING")
        elif str(annotation).count(FIXED_ANNOTATION) > 1:
            errors.append("E_ANNOTATION_DUPLICATE")
        elif str(annotation).strip() != FIXED_ANNOTATION:
            errors.append("E_ANNOTATION_REWRITTEN")
        # Structured claim: a clue may only claim to be a clue.
        if claim in ("passed", "promoted"):
            errors.append("E_CLUE_CLAIMED_PASS")
        if claim in ("promotable", "promoted"):
            errors.append("E_CLUE_CLAIMED_PROMOTABLE")
        # Free-text claim, annotation itself excluded from the scan.
        for code in _note_claim_codes(record.get("note", "")):
            if code not in errors:
                errors.append(code)
        # Promotion is blocked outright, however good the aggregate
        # numbers or the annotation look. Promotion is single-template only.
        if action == "promote":
            errors.append("E_AGGREGATE_PROMOTION")
        return errors

    # kind == "single_template": honest registration is never blocked
    # for failing gates; only promotion / pass claims need all seven.
    if len(set(template_ids)) != 1:
        errors.append("E_SINGLE_TEMPLATE_COUNT")
    if annotation is not None and str(annotation).strip():
        errors.append("E_ANNOTATION_KIND_MISMATCH")
    all_pass = all(gates.get(g) is True for g in GATES)
    if action == "register" and claim in ("passed", "promotable", "promoted") \
            and not all_pass:
        errors.append("E_SINGLE_TEMPLATE_CLAIM_UNSUPPORTED")
    if action == "promote":
        if any(g not in gates for g in GATES):
            errors.append("E_SINGLE_TEMPLATE_GATES_INCOMPLETE")
        elif not all_pass:
            errors.append("E_SINGLE_TEMPLATE_GATE_FAILED")
    return errors


def agg(**over):
    rec = {
        "kind": "aggregate_clue",
        "action": "register",
        "claim": "clue_only",
        "annotation": FIXED_ANNOTATION,
        "template_ids": ["A", "B"],
        "gates": {g: True for g in GATES},  # claimed aggregate gates: irrelevant
        "note": "",
    }
    rec.update(over)
    return rec


def single(**over):
    rec = {
        "kind": "single_template",
        "action": "register",
        "claim": "observation",
        "annotation": None,
        "template_ids": ["A"],
        "gates": {},
        "note": "",
    }
    rec.update(over)
    return rec


ALL_TRUE = {g: True for g in GATES}
ONE_FAIL = dict(ALL_TRUE, G3=False)
MISSING_ONE = {g: True for g in GATES if g != "G6"}

CHECKS = [
    # Aggregate clue, correctly labelled: accepted as a clue.
    ("agg_ok", agg(), ()),
    ("agg_negated_note_ok", agg(note="未过线、不可升码，仅作线索跟进"), ()),
    # Missing / rewritten annotation.
    ("agg_annotation_missing", agg(annotation=None), ("E_ANNOTATION_MISSING",)),
    ("agg_annotation_blank", agg(annotation="   "), ("E_ANNOTATION_MISSING",)),
    ("agg_annotation_softened", agg(annotation=FIXED_ANNOTATION.replace("不可升码", "暂不升码")),
     ("E_ANNOTATION_REWRITTEN",)),
    ("agg_annotation_punctuation", agg(annotation=FIXED_ANNOTATION.replace("。", "！")),
     ("E_ANNOTATION_REWRITTEN",)),
    ("agg_annotation_suffix", agg(annotation=FIXED_ANNOTATION + "（例外情况除外）"),
     ("E_ANNOTATION_REWRITTEN",)),
    ("agg_annotation_duplicate", agg(annotation=FIXED_ANNOTATION * 2),
     ("E_ANNOTATION_DUPLICATE",)),
    # Clue dressed up as pass / promotable, structured or free text.
    ("agg_claim_passed", agg(claim="passed"), ("E_CLUE_CLAIMED_PASS",)),
    ("agg_note_passed", agg(note="聚合口径已过线"), ("E_CLUE_CLAIMED_PASS",)),
    ("agg_claim_promotable", agg(claim="promotable"), ("E_CLUE_CLAIMED_PROMOTABLE",)),
    ("agg_note_promotable", agg(note="建议可升码"), ("E_CLUE_CLAIMED_PROMOTABLE",)),
    ("agg_claim_promoted", agg(claim="promoted"),
     ("E_CLUE_CLAIMED_PASS", "E_CLUE_CLAIMED_PROMOTABLE")),
    # Promotion attempt: blocked even with perfect annotation and
    # claimed all-pass aggregate gates; missing annotation adds its code.
    ("agg_promote_blocked", agg(action="promote", claim="promotable"),
     ("E_CLUE_CLAIMED_PROMOTABLE", "E_AGGREGATE_PROMOTION")),
    ("agg_promote_no_annotation", agg(action="promote", annotation=None),
     ("E_ANNOTATION_MISSING", "E_AGGREGATE_PROMOTION")),
    ("agg_singleton", agg(template_ids=["A"]), ("E_AGGREGATE_TEMPLATE_COUNT",)),
    # Honest single-template registration: not false-blocked.
    ("single_register_no_gates_ok", single(), ()),
    ("single_register_failed_gate_ok",
     single(gates=ONE_FAIL, claim="observation"), ()),
    ("single_register_pass_claim_ok",
     single(gates=ALL_TRUE, claim="passed"), ()),
    ("single_promote_all_seven_ok",
     single(action="promote", claim="promotable", gates=ALL_TRUE), ()),
    # Single-template promotion still needs the seven-gate AND, as-is.
    ("single_promote_one_fail",
     single(action="promote", claim="promotable", gates=ONE_FAIL),
     ("E_SINGLE_TEMPLATE_GATE_FAILED",)),
    ("single_promote_missing_gate",
     single(action="promote", claim="promotable", gates=MISSING_ONE),
     ("E_SINGLE_TEMPLATE_GATES_INCOMPLETE",)),
    ("single_claim_unsupported",
     single(claim="passed", gates=ONE_FAIL),
     ("E_SINGLE_TEMPLATE_CLAIM_UNSUPPORTED",)),
    ("single_aggregate_annotation_mismatch",
     single(annotation=FIXED_ANNOTATION), ("E_ANNOTATION_KIND_MISMATCH",)),
    ("unknown_kind", {"kind": "portfolio"}, ("E_UNKNOWN_KIND",)),
]


def main():
    print("1987 aggregate-clue annotation drill (design only, figures unverified)")
    print(f"fixed_annotation: {FIXED_ANNOTATION}")
    passed = 0
    for name, record, expected in CHECKS:
        got = tuple(validate(record))
        ok = got == expected
        passed += ok
        print(f"{'PASS' if ok else 'FAIL'} {name}: "
              f"{','.join(got) if got else 'OK'} (expected "
              f"{','.join(expected) if expected else 'OK'})")
    print(f"ALL CHECKS PASSED: {passed}/{len(CHECKS)}" if passed == len(CHECKS)
          else f"CHECKS FAILED: {passed}/{len(CHECKS)}")
    return 0 if passed == len(CHECKS) else 1


if __name__ == "__main__":
    raise SystemExit(main())
