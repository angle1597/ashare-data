# 2288: 2283 dual-recalculation input snapshot criterion (SYNTHETIC only)
# Rule: both snapshot_time AND snapshot_hash present on both sides and
# exactly equal (after stripping surrounding whitespace) -> ENABLE_GATE_PASS
# (gate layer only, not a strategy pass, no orders).
# Any mismatch / missing / empty / blank / None / both-missing -> NO_GO+STOP
# with all reasons listed. Both-missing does NOT count as consistent.
# Timestamps are compared as exact strings (no timezone/format normalisation):
# same instant in different formats counts as mismatch (conservative).

FIELDS = ("snapshot_time", "snapshot_hash")

def _norm(v):
    if v is None:
        return None
    s = str(v).strip()
    return s if s else None

def judge(a, b):
    reasons = []
    for f in FIELDS:
        va, vb = _norm(a.get(f)), _norm(b.get(f))
        if va is None or vb is None:
            reasons.append(f"missing:{f}")
        elif va != vb:
            reasons.append(f"mismatch:{f}")
    if reasons:
        return "NO_GO+STOP", reasons
    return "ENABLE_GATE_PASS", ["all_consistent"]

T = "2026-12-14T06:00:00+08:00"
H = "sha256:aaa111"
BASE = {"snapshot_time": T, "snapshot_hash": H}

CASES = [
    ("all_consistent", dict(BASE), dict(BASE), "ENABLE_GATE_PASS", ["all_consistent"]),
    ("snapshot_time_mismatch", dict(BASE), {"snapshot_time": "2026-12-14T06:05:00+08:00", "snapshot_hash": H}, "NO_GO+STOP", ["mismatch:snapshot_time"]),
    ("snapshot_hash_mismatch", dict(BASE), {"snapshot_time": T, "snapshot_hash": "sha256:bbb222"}, "NO_GO+STOP", ["mismatch:snapshot_hash"]),
    ("both_mismatch", dict(BASE), {"snapshot_time": "2026-12-13T06:00:00+08:00", "snapshot_hash": "sha256:bbb222"}, "NO_GO+STOP", ["mismatch:snapshot_time", "mismatch:snapshot_hash"]),
    ("snapshot_time_missing_one_side", {"snapshot_hash": H}, dict(BASE), "NO_GO+STOP", ["missing:snapshot_time"]),
    ("snapshot_hash_missing_one_side", dict(BASE), {"snapshot_time": T}, "NO_GO+STOP", ["missing:snapshot_hash"]),
    ("snapshot_time_empty", {"snapshot_time": "", "snapshot_hash": H}, dict(BASE), "NO_GO+STOP", ["missing:snapshot_time"]),
    ("snapshot_hash_blank", dict(BASE), {"snapshot_time": T, "snapshot_hash": "   "}, "NO_GO+STOP", ["missing:snapshot_hash"]),
    ("snapshot_time_none", {"snapshot_time": None, "snapshot_hash": H}, dict(BASE), "NO_GO+STOP", ["missing:snapshot_time"]),
    ("both_missing_snapshot_time", {"snapshot_hash": H}, {"snapshot_hash": H}, "NO_GO+STOP", ["missing:snapshot_time"]),
    ("both_missing_snapshot_hash", {"snapshot_time": T}, {"snapshot_time": T}, "NO_GO+STOP", ["missing:snapshot_hash"]),
    ("both_missing_both_fields", {}, {}, "NO_GO+STOP", ["missing:snapshot_time", "missing:snapshot_hash"]),
    ("time_format_diff_not_normalised", dict(BASE), {"snapshot_time": "2026-12-14T06:00:00", "snapshot_hash": H}, "NO_GO+STOP", ["mismatch:snapshot_time"]),
    ("surrounding_whitespace_trimmed_consistent", {"snapshot_time": f"  {T} ", "snapshot_hash": f" {H} "}, dict(BASE), "ENABLE_GATE_PASS", ["all_consistent"]),
]

def main():
    print("2288 snapshot criterion SYNTHETIC")
    passed = 0
    for i, (name, a, b, exp_decision, exp_reasons) in enumerate(CASES, 1):
        decision, reasons = judge(a, b)
        ok = decision == exp_decision and reasons == exp_reasons
        passed += ok
        print(f"CHECK{i} {name} decision={decision} reasons={','.join(reasons)} {'PASS' if ok else 'FAIL'}")
    print(f"CHECKS {passed}/{len(CASES)} PASS")
    print("FORMAL_PASS_CANDIDATES 0")

if __name__ == "__main__":
    main()
