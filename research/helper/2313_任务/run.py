# 2313 2308复核结论撤回判据 SYNTHETIC 合成验证，只判据不下单
def judge(withdrawn,new_review_before_judgment,reviewer_independent,reason_recorded,pre_frozen):
    if withdrawn and not new_review_before_judgment: return False,"REVIEW_WITHDRAWN_NO_GO_STOP"
    if not(reviewer_independent and reason_recorded and pre_frozen): return False,"GATE_MISSING_NO_GO_STOP"
    return True,"ENABLED_REVIEW_STANDING"

CASES=[('all_ok', {'withdrawn': False, 'new_review_before_judgment': False, 'reviewer_independent': True, 'reason_recorded': True, 'pre_frozen': True}, True, 'ENABLED'), ('withdrawn_new_review', {'withdrawn': True, 'new_review_before_judgment': True, 'reviewer_independent': True, 'reason_recorded': True, 'pre_frozen': True}, True, 'ENABLED'), ('withdrawn_no_new', {'withdrawn': True, 'new_review_before_judgment': False, 'reviewer_independent': True, 'reason_recorded': True, 'pre_frozen': True}, False, 'REVIEW_WITHDRAWN'), ('reviewer_conflict', {'withdrawn': False, 'new_review_before_judgment': False, 'reviewer_independent': False, 'reason_recorded': True, 'pre_frozen': True}, False, 'GATE_MISSING'), ('reason_missing', {'withdrawn': False, 'new_review_before_judgment': False, 'reviewer_independent': True, 'reason_recorded': False, 'pre_frozen': True}, False, 'GATE_MISSING'), ('not_pre_frozen', {'withdrawn': False, 'new_review_before_judgment': False, 'reviewer_independent': True, 'reason_recorded': True, 'pre_frozen': False}, False, 'GATE_MISSING'), ('withdrawn_new_but_conflict', {'withdrawn': True, 'new_review_before_judgment': True, 'reviewer_independent': False, 'reason_recorded': True, 'pre_frozen': True}, False, 'GATE_MISSING')]
def main():
    passed=0
    for name,kw,exp_enabled,exp_sub in CASES:
        enabled,verdict=judge(**kw)
        ok=(enabled==exp_enabled and exp_sub in verdict)
        passed+=ok
        print(f"{name} enabled={enabled} verdict={verdict} expected_enabled={exp_enabled} {'OK' if ok else 'FAIL'}")
    print(f"CHECKS {passed}/{len(CASES)} {'PASS' if passed==len(CASES) else 'FAIL'}")
    print("FORMAL_PASS_CANDIDATES 0")
if __name__=="__main__": main()
