# 2286 2281归一清单版本判据 (SYNTHETIC)
# Rule: normalization-list version must exactly equal baseline version.
# Exact match only -> ENABLE_GATE_PASS (criterion layer only, no order).
# Mismatch / missing / both-missing / blank / case-only / prefix-suffix
# difference -> fail-closed NO_GO+STOP with reasons listed.

def _missing(v):
    return v is None or not isinstance(v, str) or v.strip() == ""

def decide(list_version, baseline_version):
    reasons = []
    if _missing(list_version):
        reasons.append("missing:list_version")
    if _missing(baseline_version):
        reasons.append("missing:baseline_version")
    if reasons:
        # both missing / both blank is NOT agreement
        return "NO_GO+STOP", reasons
    if list_version == baseline_version:
        return "ENABLE_GATE_PASS", ["version_exact_match"]
    reasons = ["mismatch:version"]
    if list_version.lower() == baseline_version.lower():
        reasons.append("case_only_difference")
    elif list_version.strip() == baseline_version.strip():
        reasons.append("whitespace_only_difference")
    elif list_version in baseline_version or baseline_version in list_version:
        reasons.append("prefix_suffix_difference")
    return "NO_GO+STOP", reasons

CASES = [
    # name, list_version, baseline_version, expected_decision, expected_reason_substr
    ("exact_match", "v2.1", "v2.1", "ENABLE_GATE_PASS", "version_exact_match"),
    ("version_mismatch", "v2.0", "v2.1", "NO_GO+STOP", "mismatch:version"),
    ("list_missing_none", None, "v2.1", "NO_GO+STOP", "missing:list_version"),
    ("baseline_missing_none", "v2.1", None, "NO_GO+STOP", "missing:baseline_version"),
    ("both_missing", None, None, "NO_GO+STOP", "missing:list_version"),
    ("list_blank", "   ", "v2.1", "NO_GO+STOP", "missing:list_version"),
    ("baseline_empty", "v2.1", "", "NO_GO+STOP", "missing:baseline_version"),
    ("both_blank_same", "  ", "  ", "NO_GO+STOP", "missing:baseline_version"),
    ("case_only_diff", "V2.1", "v2.1", "NO_GO+STOP", "case_only_difference"),
    ("prefix_diff", "rel-v2.1", "v2.1", "NO_GO+STOP", "prefix_suffix_difference"),
    ("suffix_diff", "v2.1-rc1", "v2.1", "NO_GO+STOP", "prefix_suffix_difference"),
    ("whitespace_padded_diff", " v2.1 ", "v2.1", "NO_GO+STOP", "whitespace_only_difference"),
]

def main():
    passed = 0
    for i, (name, lv, bv, exp_dec, exp_reason) in enumerate(CASES, 1):
        dec, reasons = decide(lv, bv)
        ok = (dec == exp_dec) and (exp_reason in reasons)
        # both-missing case must list both sides
        if name in ("both_missing", "both_blank_same"):
            ok = ok and "missing:list_version" in reasons and "missing:baseline_version" in reasons
        passed += ok
        print(f"CHECK{i} {name} SYNTHETIC list_version={lv!r} baseline_version={bv!r} "
              f"decision={dec} reasons={','.join(reasons)} {'PASS' if ok else 'FAIL'}")
    print(f"CHECKS {passed}/{len(CASES)} PASS")
    print("FORMAL_PASS_CANDIDATES 0")

if __name__ == "__main__":
    main()
