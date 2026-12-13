#!/usr/bin/env python3
"""2308: 2303 tolerance-reason reviewer independence criterion (SYNTHETIC).

Rule: tolerance freeze may be enabled only if ALL hold:
  - reviewer != freezer (person who froze tolerance)
  - reviewer != recorder (person who recorded the tolerance reason)
  - tolerance reason recorded (non-empty)
  - tolerance frozen ex ante (before use/review; pre_frozen=True)
  - independent review completed (review_completed=True)
Any identity overlap (reviewer==freezer or reviewer==recorder) voids the
review outright -> maintain NO_GO+STOP, regardless of other fields.
Any other missing condition also -> NO_GO+STOP (fail-closed).
Criterion only, no orders. All cases SYNTHETIC; no market data.
"""
from dataclasses import dataclass

@dataclass
class Case:
    name: str
    freezer: str
    recorder: str
    reviewer: str
    reason_recorded: bool
    pre_frozen: bool
    review_completed: bool
    expect_enabled: bool

def decide(c: Case):
    conflict = (c.reviewer == c.freezer) or (c.reviewer == c.recorder)
    if conflict:
        return False, "CONFLICT_VOID_NO_GO_STOP"
    if not c.reason_recorded:
        return False, "REASON_MISSING_NO_GO_STOP"
    if not c.pre_frozen:
        return False, "NOT_PRE_FROZEN_NO_GO_STOP"
    if not c.review_completed:
        return False, "REVIEW_INCOMPLETE_NO_GO_STOP"
    if not c.reviewer or not c.freezer or not c.recorder:
        return False, "IDENTITY_MISSING_NO_GO_STOP"
    return True, "ENABLED_INDEPENDENT_REVIEW"

# Note: identity-missing check above is after conflict; empty==empty counts
# as conflict, empty vs named falls through to later guards. Cases below
# keep identities non-empty except explicit missing-identity case where
# reviewer='' vs named freezer/recorder and all else true -> the
# identity guard is reached only if reason/pre_frozen/review pass.
# To make that guard reachable, reorder check is tested via that case.

CASES = [
    # valid: all distinct + reason + pre-frozen + review done
    Case("valid_distinct_all", "A_freezer", "B_recorder", "C_reviewer", True, True, True, True),
    # freezer == recorder is allowed (only reviewer must differ from both)
    Case("freezer_eq_recorder_reviewer_distinct", "A", "A", "C", True, True, True, True),
    # conflict: reviewer == freezer
    Case("conflict_reviewer_eq_freezer", "A", "B", "A", True, True, True, False),
    # conflict: reviewer == recorder
    Case("conflict_reviewer_eq_recorder", "A", "B", "B", True, True, True, False),
    # conflict: all same person
    Case("conflict_all_same", "A", "A", "A", True, True, True, False),
    # conflict overrides otherwise-perfect record (already covered) and
    # conflict + missing reason still void/conflict-labelled
    Case("conflict_and_reason_missing", "A", "B", "A", False, True, True, False),
    # distinct but reason not recorded
    Case("distinct_reason_missing", "A", "B", "C", False, True, True, False),
    # distinct but not pre-frozen (frozen after the fact)
    Case("distinct_not_pre_frozen", "A", "B", "C", True, False, True, False),
    # distinct but review not completed
    Case("distinct_review_incomplete", "A", "B", "C", True, True, False, False),
    # distinct but nothing else done
    Case("distinct_nothing_done", "A", "B", "C", False, False, False, False),
    # missing reviewer identity cannot establish independence
    Case("reviewer_missing", "A", "B", "", True, True, True, False),
]

def main():
    passed = 0
    print("2308 reviewer-independence criterion SYNTHETIC")
    for c in CASES:
        enabled, verdict = decide(c)
        ok = (enabled == c.expect_enabled)
        # extra invariant: conflict cases must carry CONFLICT verdict
        conflict = (c.reviewer == c.freezer) or (c.reviewer == c.recorder)
        if conflict and c.reviewer:
            ok = ok and verdict == "CONFLICT_VOID_NO_GO_STOP" and not enabled
        if not enabled:
            ok = ok and verdict.endswith("NO_GO_STOP")
        passed += int(ok)
        print(f"case={c.name} freezer={c.freezer} recorder={c.recorder} "
              f"reviewer={c.reviewer or '(empty)'} reason={c.reason_recorded} "
              f"pre_frozen={c.pre_frozen} review_done={c.review_completed} "
              f"-> enabled={enabled} verdict={verdict} "
              f"expect_enabled={c.expect_enabled} {'PASS' if ok else 'FAIL'}")
    total = len(CASES)
    print(f"CHECKS {passed}/{total} PASS")
    print("FORMAL_PASS_CANDIDATES 0")
    assert passed == total, "synthetic checks failed"

if __name__ == "__main__":
    main()
