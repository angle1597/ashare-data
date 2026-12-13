"""2285 2280 identity-change criterion (SYNTHETIC only, gate only, no orders).

Rule: ENABLE_GATE_PASS (criterion layer only) iff frozen_id and current_id
are both present, non-blank, and exactly equal (case-sensitive, no stripping
for comparison, no alias substitution). Any change, unregistered alias,
registered-but-not-exact alias, missing, both-missing, or blank voids the
freeze and maintains NO_GO+STOP with all reasons listed.
Formal pass candidates: 0. This does not authorize trading.
"""

def _blank(v):
    return v is None or (isinstance(v, str) and v.strip() == "")

def judge(frozen_id, current_id, alias_registered=None, current_is_alias=False):
    reasons = []
    if _blank(frozen_id) and _blank(current_id):
        reasons.append("both_missing")
    else:
        if _blank(frozen_id):
            reasons.append("missing:frozen_id")
        if _blank(current_id):
            reasons.append("missing:current_id")
    if not _blank(frozen_id) and not _blank(current_id):
        if frozen_id != current_id:
            reasons.append("identifier_changed")
            if current_is_alias and alias_registered is not True:
                reasons.append("alias_unregistered")
            elif current_is_alias and alias_registered is True:
                reasons.append("alias_not_exact")
    if reasons:
        return "NO_GO+STOP", reasons
    return "ENABLE_GATE_PASS", ["exact_match"]

CASES = [
    # name, frozen, current, alias_registered, is_alias, expected_decision, expected_reasons
    ("exact_match", "ID-001", "ID-001", None, False, "ENABLE_GATE_PASS", ["exact_match"]),
    ("id_changed", "ID-001", "ID-002", None, False, "NO_GO+STOP", ["identifier_changed"]),
    ("alias_unregistered", "ID-001", "ALIAS-A", False, True, "NO_GO+STOP", ["identifier_changed", "alias_unregistered"]),
    ("alias_registered_not_exact", "ID-001", "ALIAS-A", True, True, "NO_GO+STOP", ["identifier_changed", "alias_not_exact"]),
    ("alias_registration_unknown", "ID-001", "ALIAS-A", None, True, "NO_GO+STOP", ["identifier_changed", "alias_unregistered"]),
    ("frozen_missing", None, "ID-001", None, False, "NO_GO+STOP", ["missing:frozen_id"]),
    ("current_missing", "ID-001", None, None, False, "NO_GO+STOP", ["missing:current_id"]),
    ("both_missing", None, None, None, False, "NO_GO+STOP", ["both_missing"]),
    ("frozen_blank", "", "ID-001", None, False, "NO_GO+STOP", ["missing:frozen_id"]),
    ("current_blank_whitespace", "ID-001", "   ", None, False, "NO_GO+STOP", ["missing:current_id"]),
    ("both_blank", "", "  ", None, False, "NO_GO+STOP", ["both_missing"]),
    ("case_difference", "ID-001", "id-001", None, False, "NO_GO+STOP", ["identifier_changed"]),
    ("suffix_change", "ID-001", "ID-001A", None, False, "NO_GO+STOP", ["identifier_changed"]),
    ("padded_not_exact", "ID-001", " ID-001 ", None, False, "NO_GO+STOP", ["identifier_changed"]),
]

def main():
    print("2285 identity-change criterion SYNTHETIC")
    passed = 0
    for i, (name, frozen, current, reg, is_alias, exp_d, exp_r) in enumerate(CASES, 1):
        decision, reasons = judge(frozen, current, reg, is_alias)
        ok = (decision == exp_d and reasons == exp_r)
        passed += ok
        print(f"CHECK{i} {name} decision={decision} reasons={','.join(reasons)} {'PASS' if ok else 'FAIL'}")
    print(f"CHECKS {passed}/{len(CASES)} PASS")
    print("FORMAL_PASS_CANDIDATES 0")
    print("CONCLUSION exact frozen/current identity only ENABLE_GATE_PASS; any change/alias/missing/blank voids freeze, maintain NO_GO+STOP")

if __name__ == "__main__":
    main()
