# 2337 2332裁定理由复核判据 SYNTHETIC 合成验证，只判据不下单
BASE={"reason_traced":True, "reviewer_independent":True, "review_before_decision":True, "review_passed":True, "no_unresolved_disagreement":True, "evidence_complete":True}
def judge(kw):
    if kw.get("reason_traced") is not True: return False,"REASON_NOT_TRACED_NO_GO_STOP"
    if kw.get("reviewer_independent") is not True: return False,"REVIEWER_NOT_INDEPENDENT_NO_GO_STOP"
    if kw.get("review_before_decision") is not True: return False,"AFTER_DECISION_NO_GO_STOP"
    if kw.get("review_passed") is not True: return False,"REVIEW_NOT_PASSED_NO_GO_STOP"
    if kw.get("no_unresolved_disagreement") is not True: return False,"DISAGREEMENT_UNRESOLVED_NO_GO_STOP"
    if kw.get("evidence_complete") is not True: return False,"UNVERIFIED_NO_GO_STOP"
    return True,"ENABLED"
CASES=[('all_ok', {}, True, 'ENABLED'), ('all_ok_repeat', {}, True, 'ENABLED'), ('reason_traced_bad', {'reason_traced': False}, False, 'REASON_NOT_TRACED'), ('reviewer_independent_bad', {'reviewer_independent': False}, False, 'REVIEWER_NOT_INDEPENDENT'), ('review_before_decision_bad', {'review_before_decision': False}, False, 'AFTER_DECISION'), ('review_passed_bad', {'review_passed': False}, False, 'REVIEW_NOT_PASSED'), ('no_unresolved_disagreement_bad', {'no_unresolved_disagreement': False}, False, 'DISAGREEMENT_UNRESOLVED'), ('evidence_complete_bad', {'evidence_complete': False}, False, 'UNVERIFIED'), ('combo0_reason_traced', {'reason_traced': False, 'reviewer_independent': False}, False, 'REASON_NOT_TRACED'), ('combo1_reviewer_independent', {'reviewer_independent': False, 'review_before_decision': False}, False, 'REVIEWER_NOT_INDEPENDENT'), ('combo2_review_before_decision', {'review_before_decision': False, 'review_passed': False}, False, 'AFTER_DECISION'), ('combo3_review_passed', {'review_passed': False, 'no_unresolved_disagreement': False}, False, 'REVIEW_NOT_PASSED'), ('combo4_no_unresolved_disagreement', {'no_unresolved_disagreement': False, 'evidence_complete': False}, False, 'DISAGREEMENT_UNRESOLVED')]
def main():
    passed=0
    for name,over,exp,sub in CASES:
        kw=dict(BASE); kw.update(over)
        enabled,verdict=judge(kw)
        ok=(enabled==exp and sub in verdict); passed+=ok
        print(f"{name} enabled={enabled} verdict={verdict} expected_enabled={exp} {'OK' if ok else 'FAIL'}")
    print(f"CHECKS {passed}/{len(CASES)} {'PASS' if passed==len(CASES) else 'FAIL'}")
    print("FORMAL_PASS_CANDIDATES 0")
if __name__=="__main__": main()
