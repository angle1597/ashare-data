#!/usr/bin/env python3
"""2305: 2300 independence-declaration timing criterion (SYNTHETIC).

Rule: enable only if ALL hold for the same re-verification round:
  1) independence declaration present and declaration_time <= reverify_time
  2) reverifier differs from both registrar and freezer
  3) identity re-verification passes
Late declaration (declaration_time > reverify_time) is NOT retroactively
recognized for that round: maintain NO_GO+STOP even if 2) and 3) hold.
A later, new re-verification round after the declaration may be judged
afresh; it does not rewrite the earlier round's NO_GO+STOP.
Missing/blank fields fail closed. Criterion only; no orders.
"""
from datetime import datetime

NO_GO = "NO_GO+STOP"
ENABLE = "ENABLE_CRITERION_ONLY"


def parse(t):
    if t is None or (isinstance(t, str) and not t.strip()):
        return None
    if isinstance(t, datetime):
        return t
    try:
        return datetime.fromisoformat(str(t).strip())
    except ValueError:
        return None


def evaluate(declaration_time, reverify_time, reverifier, registrar,
             freezer, identity_pass):
    dt, rt = parse(declaration_time), parse(reverify_time)
    if dt is None or rt is None:
        return NO_GO, "missing_or_unparseable_time_fail_closed"
    if not all(isinstance(x, str) and x.strip()
               for x in (reverifier, registrar, freezer)):
        return NO_GO, "missing_identity_field_fail_closed"
    if dt > rt:
        return NO_GO, "late_declaration_no_retroactive_recognition"
    if reverifier.strip() == registrar.strip():
        return NO_GO, "reverifier_equals_registrar_conflict"
    if reverifier.strip() == freezer.strip():
        return NO_GO, "reverifier_equals_freezer_conflict"
    if identity_pass is not True:
        return NO_GO, "identity_reverification_not_passed"
    return ENABLE, "declaration_on_time_independent_identity_passed"


# SYNTHETIC cases: (name, kwargs, expected_status)
BASE = dict(declaration_time="2026-12-14T08:00:00",
            reverify_time="2026-12-14T08:10:00",
            reverifier="person_C", registrar="person_A",
            freezer="person_B", identity_pass=True)
CASES = [
    ("on_time_independent_pass", {}, ENABLE),
    ("declaration_equals_reverify_time",
     {"declaration_time": "2026-12-14T08:10:00"}, ENABLE),
    ("late_declaration_1s", {"declaration_time": "2026-12-14T08:10:01"}, NO_GO),
    ("late_declaration_despite_pass_and_independent",
     {"declaration_time": "2026-12-14T09:00:00"}, NO_GO),
    ("missing_declaration", {"declaration_time": None}, NO_GO),
    ("missing_reverify_time", {"reverify_time": ""}, NO_GO),
    ("unparseable_declaration_time", {"declaration_time": "not-a-time"}, NO_GO),
    ("reverifier_equals_registrar", {"reverifier": "person_A"}, NO_GO),
    ("reverifier_equals_freezer", {"reverifier": "person_B"}, NO_GO),
    ("identity_reverification_fails", {"identity_pass": False}, NO_GO),
    ("identity_reverification_unknown", {"identity_pass": None}, NO_GO),
    ("missing_reverifier", {"reverifier": " "}, NO_GO),
]


def main():
    passed = 0
    total = 0
    for name, override, expected in CASES:
        kw = {**BASE, **override}
        status, reason = evaluate(**kw)
        ok = status == expected
        total += 1
        passed += ok
        print(f"CASE {name}: status={status} reason={reason} "
              f"expected={expected} {'PASS' if ok else 'FAIL'}")

    # New-round distinction: late declaration does not revive round 1,
    # but a fresh re-verification after the declaration is judged afresh.
    round1, r1 = evaluate(**{**BASE,
                             "declaration_time": "2026-12-14T08:20:00",
                             "reverify_time": "2026-12-14T08:10:00"})
    round2, r2 = evaluate(**{**BASE,
                             "declaration_time": "2026-12-14T08:20:00",
                             "reverify_time": "2026-12-14T08:30:00"})
    ok = (round1 == NO_GO and round2 == ENABLE)
    total += 1
    passed += ok
    print(f"CASE late_then_new_round: round1={round1}({r1}) "
          f"round2={round2}({r2}) expected=round1 {NO_GO}/round2 {ENABLE} "
          f"{'PASS' if ok else 'FAIL'}")

    print(f"CHECKS {passed}/{total} PASS")
    print("FORMAL_PASS_CANDIDATES 0")
    print("SYNTHETIC only; criterion only; no orders; no real money")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
