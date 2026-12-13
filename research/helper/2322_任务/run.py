# 2322 2317消解理由复核判据 SYNTHETIC 合成验证，只判据不下单
# 冲突消解理由未经独立复核处置，未复核维持 fail-closed。
def judge(reason_traced, reviewed, reviewer, submitter, approver,
          review_before_judgment, one_to_one_no_conflict, review_agrees):
    if not reason_traced:
        return False, "REASON_NOT_TRACED_NO_GO_STOP"
    if not reviewed or not reviewer:
        return False, "UNREVIEWED_NO_GO_STOP"
    if reviewer in (submitter, approver):
        return False, "REVIEWER_CONFLICT_NO_GO_STOP"
    if not review_before_judgment:
        return False, "REVIEW_LATE_NO_GO_STOP"
    if not review_agrees:
        return False, "REVIEW_DISAGREES_NO_GO_STOP"
    if not one_to_one_no_conflict:
        return False, "POST_RESOLUTION_CONFLICT_NO_GO_STOP"
    return True, "ENABLED_INDEPENDENTLY_REVIEWED_RESOLUTION"


BASE = dict(reason_traced=True, reviewed=True, reviewer="R",
            submitter="S", approver="A", review_before_judgment=True,
            one_to_one_no_conflict=True, review_agrees=True)

def case(**over):
    kw = dict(BASE)
    kw.update(over)
    return kw

CASES = [
    ("all_ok", case(), True, "ENABLED"),
    ("reason_not_traced", case(reason_traced=False), False, "REASON_NOT_TRACED"),
    ("unreviewed", case(reviewed=False, reviewer=None), False, "UNREVIEWED"),
    ("reviewer_is_submitter", case(reviewer="S"), False, "REVIEWER_CONFLICT"),
    ("reviewer_is_approver", case(reviewer="A"), False, "REVIEWER_CONFLICT"),
    ("review_late", case(review_before_judgment=False), False, "REVIEW_LATE"),
    ("review_disagrees", case(review_agrees=False), False, "REVIEW_DISAGREES"),
    ("post_resolution_conflict", case(one_to_one_no_conflict=False), False, "POST_RESOLUTION_CONFLICT"),
]

def main():
    passed = 0
    for name, kw, exp_enabled, exp_sub in CASES:
        enabled, verdict = judge(**kw)
        ok = (enabled == exp_enabled and exp_sub in verdict)
        passed += ok
        print(f"{name} enabled={enabled} verdict={verdict} expected_enabled={exp_enabled} {'OK' if ok else 'FAIL'}")
    print(f"CHECKS {passed}/{len(CASES)} {'PASS' if passed == len(CASES) else 'FAIL'}")
    print("FORMAL_PASS_CANDIDATES 0")

if __name__ == "__main__":
    main()
